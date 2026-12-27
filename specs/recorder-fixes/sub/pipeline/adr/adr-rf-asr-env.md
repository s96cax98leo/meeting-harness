# ADR：轉錄用哪一個 Python 環境

- 狀態：已採用（閘門 2，使用者 2026-12-26 核准）
- 日期：2026-12-26
- 範圍：`bin/lib/_asr_env.py`（新）、`bin/lib/_asr_env.txt`（新，版本鎖定檔）、`bin/lib/_asr_worker.py`、`bin/transcribe.sh`、`bin/meeting.sh` 的 `doctor`

## 背景

- 增量轉錄 worker 用 `record.defaults.json` 的 `python3`（`Capture/RecordingSession+AsrWorker.swift:32`），自動前處理經 `zsh -lc` 用 PATH 上的 `mlx_whisper`（`Trigger/Completion.swift:152-159`、`bin/transcribe.sh:146,198`）。兩者在 app 裡都落到同一支 Python 3.12。
- 2026-12-26 重現：這支 Python 直接匯入 `mlx_whisper` 失敗，訊息為「Numba needs NumPy 2.0 or less. Got NumPy 2.5.」；加 `PYTHONNOUSERSITE=1` 後 numpy 為 2.0.1、匯入成功。互動 shell 的 `python3` 是另一支 3.13，本來就正常。
- 要達到的結果（intent G1）：使用者的全域套件日後變動，不會再讓轉錄壞掉。全域套件包含使用者 site-packages，也包含那支 Python 自己的 site-packages。
- 限制：不改使用者的全域套件；`record.defaults.json` 的 `python3` 意義不變、不改 `record.sh`；`bin/` 頂層維持 26 個檔；不改既有測試。

## 選項

| 選項 | 做法 | 好處 | 代價 |
|---|---|---|---|
| A. 轉錄專用環境 | 用 `uv` 建 `~/.meeting-harness/asr-venv`，版本鎖定，比照 `diarize-venv` | 全域套件怎麼變都不影響；版本可重現；升級是明確的動作 | 要安裝一次，環境約 1.1 GB；多一個要維護的鎖定檔；套件的安全更新不會自動進來 |
| B. 只設 `PYTHONNOUSERSITE=1` | 照用現在的 Python，排除使用者 site-packages | 不必安裝，改動最小，立刻修好目前的故障 | 只隔離一半：對那支 Python 本身執行 `pip install -U numpy` 或換 Python 版本，會再壞一次，不符合 G1 |
| C. 改用 `diarize-venv` | 把 `mlx-whisper` 裝進分離用的環境 | 少一個環境 | 兩組依賴互相牽制，`bin/setup-diarize.sh:4-5` 就是為了避免這件事才分開；升級一邊可能弄壞另一邊 |

## 決定

採 **A**，並以 **B 當作還沒安裝時的退路**。只選 B 不能滿足 G1；只選 A 會讓「更新程式後、安裝環境前」的這段時間仍然不能轉錄。

### 解析規則（唯一一份，在 `bin/lib/_asr_env.py`）

環境路徑是 `MH_ASR_VENV`，沒設就用 `~/.meeting-harness/asr-venv`。「可用」的條件是 `bin/python` 與 `bin/mlx_whisper` 可執行，而且有安裝完成標記 `mh-asr-env.json`。判斷只看檔案、不匯入套件。

| 順序 | worker（`_asr_worker.py run`） | 整檔轉錄（`transcribe.sh`） |
|---|---|---|
| 1 | — | PATH 上第一個 `mlx_whisper` 是**包裝程式**時，照用 |
| 2 | 專用環境可用 → 以它的 `python` 重新執行自己（`os.execve`，pid 與 nice 不變） | 專用環境可用 → 它的 `bin/mlx_whisper` |
| 3 | 不可用 → 目前的 Python 加 `PYTHONNOUSERSITE=1` | 不可用 → PATH 上的 `mlx_whisper` 加 `PYTHONNOUSERSITE=1` |

- 走到第 3 列時，stderr 印一行警告與安裝指令，轉錄照常進行。
- 「包裝程式」是指開頭兩行沒有寫死某一支 Python 直譯器絕對路徑的腳本。`pip`、`uv`、conda 裝出來的 `mlx_whisper` 都會寫死，所以不算；使用者自己放的包裝，以及測試用的替身，都是 `#!/usr/bin/env …`。
- 最後一層退路 `openai-whisper` 不裝進專用環境，仍用 PATH 上的 `whisper` 加 `PYTHONNOUSERSITE=1`。這樣專用環境壞掉時，還有一個不同環境的引擎可退。

### 為什麼既有測試不會改跑真的模型

- 整檔轉錄的測試把替身放在 PATH 最前面，會落在第 1 列。
- worker 的測試用 `PYTHONPATH` 換掉 `mlx_whisper` 套件；重新執行時保留環境變數，`PYTHONPATH` 仍排在專用環境的套件之前。
- 可用與否不靠匯入判斷，所以「一次執行只匯入一次」的測試（`test_ms_incremental_asr.py:239-247`）不受影響。
- 以上是讀碼的結論，已由 spec P5.1 實跑驗證（`7879422`，有、沒有替身轉錄環境各 651 支全過）。不需要改任何既有測試。

### 安裝與升級

指令只有一個，第一次安裝與日後升級都用它，可重跑：

```
python3 bin/lib/_asr_env.py install
```

1. 用 `uv venv --managed-python --python 3.12` 建立新目錄 `asr-venv-<鎖定檔雜湊前 8 碼>`。用 uv 自己管理的 Python，不依賴使用者的 Python 版本。
2. 依 `_asr_env.txt`（精確版本加雜湊）安裝，再實際匯入 `mlx_whisper` 驗證。
3. 通過後寫標記，並以原子方式把 `asr-venv` 這個 symlink 指向新目錄。任何一步失敗都不動舊的環境。
4. 舊目錄不自動刪，只印出路徑，由使用者決定。正在跑的 worker 因此不受升級影響。

| 既有安裝的狀態 | 行為 |
|---|---|
| 更新程式、還沒安裝環境 | 走退路，轉錄可用；doctor 提示安裝 |
| 環境比鎖定檔舊 | 繼續用舊環境；doctor 提示用同一指令升級 |
| 環境被刪或 Python 不見 | 視為不可用，走退路 |
| 環境看起來可用、但匯入失敗 | 該引擎失敗，走 `transcribe.sh` 既有退回鏈；doctor 顯示 ✗ 與重裝指令 |

worker 的切換寫在 Python 裡，Swift 不必改，所以 A1 不需要重建 app 就能生效。

## 可行性驗證（2026-12-26，在暫存目錄安裝）

- 依 `mlx-whisper==0.4.3` 解析並安裝：mlx 0.33.0、numpy 2.5.5、numba 0.68.1、torch 2.16.0、huggingface-hub 2.8.0，Python 3.12.13；環境 1.1 GB。
- 匯入成功，第一次約 11 秒、之後約 1 秒。
- 以本機已快取的 Breeze-ASR-25 離線轉錄一段合成語音，文字正確。
- 沒有驗證：長會議的速度與字差異率。

## 後果

- 修訂 MS §3.9、§4.7.3、§4.11.1（見 `../spec.md` §3）。
- README 要寫安裝指令（`app` 子計劃）。
- 第一次安裝會下載套件並寫入 `~/.meeting-harness/`，由主 session 在使用者同意後執行，開發中的 agent 不執行。
- 升級套件要改 `_asr_env.txt`，走一般 PR。
