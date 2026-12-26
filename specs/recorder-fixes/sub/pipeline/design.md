# design：pipeline（前處理、增量轉錄與 doctor）

- 上游：`../../intent.md`（已核准）、`../../outline.md`。縮寫與行號同 intent（`MR`、`MS`、`5b7fd6e`）。
- 驗收條件在 `spec.md`，分工在 `plan.md`，A1 的取捨在 `adr/adr-rf-asr-env.md`。
- **判斷：功能層。** 都是本機腳本的修正，沒有新服務、新資料儲存或跨服務呼叫；新增的只有一個本機 Python 環境與一個狀態檔欄位。因此不做四步完整的系統設計，量級只列與決定有關的數字。

## 1. 用例與已知數字

| 項 | 用例 | 相關數字 |
|---|---|---|
| A1 | 錄完會議後自動得到逐字稿 | 2026-12-09 起 8 次全部失敗（intent §1.1） |
| A2 | 執行 doctor 就知道 app 能不能轉錄 | 互動 shell 與 `zsh -lc` 是兩支不同的 Python |
| A4 | 錄到沒有人聲的場次 | 能讀到音量紀錄的 35 場中，3 場系統聲音整場為空：1 場有分離結果，2 場沒有（2026-12-26 唯讀統計） |
| A5 | 停止錄製後沿用增量結果，不整檔重轉 | 單次 ffprobe 31.3 秒超過 30 秒；`autoprep.log` 有 10 次放棄等待 |

## 2. 流程

```
錄製器 ─起─> _asr_worker.py run ──┐ 換到轉錄環境
                                  ├─ _asr_env.py（唯一的解析規則）
meeting.sh prep ─> transcribe.sh ─┤
meeting.sh doctor ────────────────┘ 在 app 的環境裡問同一支程式

prep：防閒置睡眠 → 背景分離 ＋（等 worker → 拼接，或整檔轉錄）→ 合併講者 → 判斷 notice → 結尾摘要
```

## 3. A2：doctor

- doctor 不看目前 shell，改為**重建 app 的環境再問 `_asr_env.py`**：只帶 `HOME`、`USER`、`LOGNAME`、`TMPDIR`、`LANG`、`MH_RECORD_HOME`，PATH 用 app 的底線值。worker 那條用 `record.defaults.json` 的 `python3`，前處理那條經 `/bin/zsh -lc`。兩條都實際匯入一次，每次最多等 60 秒。
- 因為環境是重建的，從哪個 shell 執行答案都一樣。目前 shell 若設了 `MH_ASR_VENV`，另印一行說明 app 不一定看得到。
- 第一行回答「app 能不能轉錄」，第二行才說環境狀態：

| 情況 | 第一行 | 第二行 |
|---|---|---|
| 專用環境可用 | `✓ mlx-whisper（轉錄環境 <路徑>）` | 版本較舊時 `⚠` 加升級指令 |
| 沒有專用環境，兩條都能匯入 | `✓ mlx-whisper（系統 Python）` | `⚠` 尚未隔離，加安裝指令 |
| 任一條不能匯入 | `✗ mlx-whisper（<增量轉錄｜自動前處理>不能用：<錯誤最後一行>）` | 安裝指令 |

- **講者分離的授權**：找得到 token 時，先看本機快取。`refs/main` 指到的 snapshot 有 `config.yaml`，而且裡面的連結都沒有斷，就顯示「模型已在本機」，不再查線上。快取不完整才查；查不過時依 HTTP 碼說明，不一律寫「尚未授權」。
  - 依據：`diarize-venv` 裡的 huggingface_hub 在線上查詢失敗時會先找本機檔案，找到就用（`file_download.py:1138-1148`）。
  - 沒有 token 時照舊警告：`bin/_diarize_pyannote.py` 的 `load_pipeline()` 沒有 token 就以 4 結束，與快取無關。
  - 401 的原因仍未知。線索（推論）：huggingface-hub 2.8.0 執行時提示「無法更新 access token」，可能是登入取得的 token 已過期，而 doctor 直接拿檔案裡的舊值去查。

## 4. A4：沒有人聲

### 4.1 以誰為準

| 逐字稿 | 分離 | 結果 |
|---|---|---|
| 沒有文字 | 沒有人聲 | 兩個 stage 都 `done`，寫 `notice` |
| 有文字 | 沒有人聲 | 同上。文字多半是雜訊誤認；raw 不動，`transcript.speakers.md` 檔頭註明要先聽過再採信 |
| 沒有文字 | 有人聲 | `transcribe` 記 `failed`：可能漏轉，不能報成功 |
| 沒有文字 | 這場不做分離 | `transcribe` 為 `done`，寫 `notice`（種類照 §4.2）。沒有分離可以對照，分不出是不是漏轉 |
| 有文字 | 這場不做分離 | 照舊 `done`，不寫 `notice` |
| 任一步真的失敗 | — | 照舊 `failed`，不寫 `notice` |

以分離結果為準，是因為轉錄模型在靜音段會自己編出文字（`meeting-transcribe/SKILL.md:39-40`）。放棄的是：分離漏掉很小聲的人聲時，會被報成沒有人聲；所以文字一律保留。

「沒有文字」是指引擎成功、段落 JSON 合法，但每段文字都是空白。實測 20 秒靜音檔的結果就是一段空字串、`.txt` 只有一個換行，現行程式會走到結束碼 4（`bin/transcribe.sh:317-322`）。引擎失敗、沒有 JSON 仍是失敗。

### 4.2 哪一種 notice

`manifest.json.levels.system` 有資料，而且沒有任何一格大於 -60 dBFS（`null` 視為無聲）→ `no_meeting_audio`；其他（包含匯入的音檔沒有音量紀錄）→ `no_speech`。門檻固定用 `VAD_THRESHOLD_DB`，不受 `MH_VAD_THRESHOLD_DB` 影響。

### 4.3 下游

- `_diarize_pyannote.py` 沒有人聲時照常寫 `segments: []` 並回 0；不寫語者向量，所以不會做聲紋比對。
- `_merge_speakers.py`：講者段是空陣列時照常輸出，文字歸 `SPEAKER_?`；沒有逐字段、但有講者段時仍回 3（`test_ms_iron_rules.py:321` 釘住）。
- `_render.py`：講者段為空時全部歸 `SPEAKER_?`，「（聽不清）」標記才加得上去（鐵則 4）。VTT 內容不變。
- 全離線流程（`meeting.sh local`）遇到有 `notice` 的場次不做本機總結，也不發佈，避免模型憑空寫紀錄（使用者 2026-12-26 決定）。代價是分離漏聽時那一場也沒有總結；補救是手動執行 `meeting summarize-local <場次>`。
- `notice` 由 `state-begin` 重寫 `prep` 時自動清掉，不會留到下一次。

## 5. A5：增量結果不輕易作廢

### 5.1 單步逾時

- worker 對 ffprobe／ffmpeg 的步驟逾時重試：總共 5 次，間隔 5、10、20、40 秒。每次的上限照舊（ffprobe 30 秒，MR §4.28.4 不變）。等待中若場次已捨棄就結束。
- 5 次都逾時才記 `failed`，prep 照舊整檔重轉（MS §4.11.7 不變）。其他錯誤不重試。
- 不做的替代方案：失敗後由 prep 接續未完成的窗。它能救 worker 真的死掉的情況，但會改變「不完整就整檔重轉」這個使用者決定，列為衍生工作。

### 5.2 worker 還在不在

- **以鎖為準，不以心跳為準。** `worker.lock` 是 flock，程序結束時系統會自動釋放，所以鎖被持有就代表程序還在。
- 2026-12-01 的 worker 在 prep 放棄後又活了約 9 分鐘，鎖應該一直被持有，因此推論當時放棄的原因是心跳超過 60 秒，不是鎖。心跳為何停頓仍未知。
- 鎖被持有就繼續等，只在下列情況放棄：
  - 等待端**醒著的時間**連續 600 秒看不到心跳或窗數變化。用單調時鐘計，電腦睡眠的時間不算。
  - 錄製已停止，且 1,800 秒沒有完成新的窗。這是防心跳正常、但主執行緒卡死。
- 鎖沒被持有時，再讀一次 `state.json` 才下結論，避免 worker 剛好在兩次讀取之間完成。
- 訊息分三種：worker 已不在、還在但沒有進展、worker 回報失敗（附錯誤）。
- 代價：worker 真的卡死時，整檔重轉最多晚 10 分鐘（心跳也停）或 30 分鐘（心跳還在）才開始。600 與 1,800 是設計選定的值，沒有實測依據。

### 5.3 前處理期間的睡眠

採用 `caffeinate -i -w <meeting.sh 的 pid>`（經 PATH 尋找，測試才換得成替身）：prep 開始時起一次，meeting.sh 結束時跟著結束。

| 選項 | 評估 |
|---|---|
| `caffeinate -i`（採用） | 系統內建；只擋閒置睡眠；主程式當掉也不會殘留。代價是用電池時前處理期間比較耗電 |
| 不防睡眠，只靠 5.2 | 結果仍正確，但 2026-11-02 那類場次會拖到隔天 |
| 在 app 裡宣告 | 命令列執行的 prep 涵蓋不到，而且要重建 app |

它**擋不住闔蓋睡眠**，與 B1「不防止闔蓋」不衝突。沒有 `caffeinate` 的系統直接略過。

## 6. 不變的部分

`record.sh`、Swift、`config.json`、`bin/setup-diarize.sh` 都不改。`meeting.sh prep` 與 `doctor` 仍回 0；`transcribe.sh`、`diarize.sh` 的結束碼集合不變。
