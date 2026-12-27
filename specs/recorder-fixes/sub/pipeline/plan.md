# plan：pipeline（前處理、增量轉錄與 doctor）

- 上游：`spec.md`、`design.md`、`adr/adr-rf-asr-env.md`。子任務 id 是短名，不是任務編號。

## 1. 子任務

| 層 | id | kind | owns | 依賴 | Story |
|---|---|---|---|---|---|
| Red | `pipeline-tests` | test | `tests/record/test_rf_pipeline_*.py`（新） | — | A1、A2、A4、A5 |
| 1 | `pipeline-asr-env` | code | `bin/lib/_asr_env.py`（新）、`bin/lib/_asr_env.txt`（新）、`bin/lib/_asr_worker.py` | `pipeline-tests` | A1、A2、A5 |
| 1 | `pipeline-no-speech` | code | `bin/_diarize_pyannote.py`、`bin/diarize.sh`、`bin/_merge_speakers.py`、`bin/_render.py`、`bin/lib/_record_lib.py` | `pipeline-tests` | A4 |
| 2 | `pipeline-prep` | code | `bin/meeting.sh`、`bin/transcribe.sh`、`.claude/skills/` 的 `meeting-transcribe`、`meeting-speakers`、`meeting-summary` | `pipeline-asr-env`、`pipeline-no-speech` | A1、A2、A4、A5 |

- 拆法理由：四個 Story 都會動到 `meeting.sh` 或 `transcribe.sh`，每支檔只能有一個擁有者，而且要呼叫另外兩個子任務的新介面，所以放第 2 層。第 1 層的兩個子任務檔案不重疊，可以同時做。
- 測試檔七個：`support`（輔助，沒有測試）、`env`、`worker`、`nospeech`、`doctor`、`prep`、`docs`。

## 2. 要點

### 共通
- 只改 `owns`；不改既有測試與替身。需要改就停下來回報，列為 blocking。
- 不執行真的 `install`、不寫 `~/.meeting-harness/`、不碰場次資料、不動執行中的 app。
- Python 用 `PY=/Library/Frameworks/Python.framework/Versions/3.12/bin/python3`；先設 `TMPDIR="$(mktemp -d)"`、`LC_ALL=en_US.UTF-8`。
- repo 是 public：測試素材與訊息只用範例名稱。

### `pipeline-tests`
- 替身都在測試的暫存目錄產生（假的 `uv`、轉錄環境、`caffeinate`、`curl`、ffprobe、pyannote 結果），不新增 `fakes/` 檔案。
- doctor 的測試用暫存 `HOME`（內含 `.zprofile`）與 `MH_RECORD_HOME` 控制「app 看到的環境」。
- P4.1 用 `MH_FFPROBE` 指向第一次會睡過頭的替身，搭配 `MH_FINALIZE_STEP_TIMEOUT`。
- 新模組還不存在時以 assert 失敗，不得匯入錯誤或跳過。
- 有些條件現在就成立（例如 P4.3、P3.3 的「仍回 3」），交件時逐支列出，不算紅燈。

### `pipeline-asr-env`
- `_asr_env.txt` 的產生指令寫在檔頭註解：在本機執行 `uv pip compile --generate-hashes --python-version 3.12 --exclude-newer 2026-12-26`，輸入為 `mlx-whisper==0.4.3`。**不要**加 `--python-platform`：實測會選到較舊的 mlx。
- 重新執行只放在 `if __name__ == "__main__"` 而且只對 `run`；以 `sys.prefix` 判斷是否已在目標環境，避免無限重啟。
- `doctor` 在沒有 `/bin/zsh` 或 `record.defaults.json` 的機器上也要回 0、不得丟例外：CI（Ubuntu）的 `test_regression.py` 會跑 `meeting.sh doctor`。
- 重試間隔、600 與 1,800 秒寫成模組常數，測試才能縮短。

### `pipeline-no-speech`
- 取 pyannote 結果改用 `is not None` 判斷，抽成可單獨測試的函式。
- `prep-notice` 要在同一把鎖內讀、改、寫 `prep`，不得覆蓋 `runId`、`startedAt`、`expect`。

### `pipeline-prep`
- `caffeinate` 的輸出入都導到 `/dev/null`，否則呼叫端會等它關閉管線。
- 分離結果出來後才能判斷「沒有文字但有人聲」；`prep-notice` 放在該場所有 stage 之後。
- 不做分離時（`prep.expect` 沒有 `diarize`），「沒有文字」直接算 `done`；`prep-notice` 依 `expect` 決定用哪一種判定（spec §2.2），不得因為場次裡留有舊的 `diarization.json` 就拿來用。
- `_asr_env.py cli` 自己執行失敗時，退回 PATH 上的 `mlx_whisper`。

## 3. 每層合併後要跑的指令

1. `bash bin/_lint.sh && bash bin/meeting.sh doctor`。第 2 層合併後，輸出要有 `✓ mlx-whisper`（doctor 永遠回 0，不看結束碼）。
2. `$PY -m unittest discover -s tests/record -t .`。第 1 層合併後，只允許 §4 表中由 `pipeline-prep` 轉綠的測試仍紅。整合分支上另有 `capture` 的紅燈時，照總覽 `plan.md` §3.1 的表判斷。
3. 第 2 層合併後，另以 `MH_ASR_VENV` 指向可用的替身環境，再跑一次第 2 項（P5.1）。
4. `git diff --name-only <起點> <終點>`（起點與終點照總覽 `plan.md` §3.1），確認只有本表的檔案。

## 4. 驗收條件與測試

| 條文 | 測試檔 | 轉綠的子任務 |
|---|---|---|
| P1.1–P1.4、P1.8–P1.12、P5.2 | `test_rf_pipeline_env.py` | `pipeline-asr-env` |
| P1.5 | `test_rf_pipeline_worker.py`、`test_rf_pipeline_prep.py` | `pipeline-asr-env`、`pipeline-prep` |
| P1.6、P4.1–P4.8 | `test_rf_pipeline_worker.py` | `pipeline-asr-env` |
| P1.7、P3.6、P3.8–P3.13、P3.15、P3.16、P4.9 | `test_rf_pipeline_prep.py` | `pipeline-prep` |
| P2.1–P2.8 | `test_rf_pipeline_doctor.py` | P2.1–P2.5 `pipeline-asr-env`；P2.6–P2.8 `pipeline-prep` |
| P3.1–P3.5 | `test_rf_pipeline_nospeech.py` | `pipeline-no-speech` |
| P3.14 | `test_rf_pipeline_docs.py` | `pipeline-prep` |
| P1.13、P3.7、P5.1 | 指令與既有測試 | 每層整合 |
| P5.3、P5.4 | 實機 | 主 session，使用者同意後 |

## 5. 合併後的實機步驟（主 session，每一步都要使用者當下同意）

1. 執行 `python3 bin/lib/_asr_env.py install`。
2. 在互動 shell 與 `zsh -lc` 各跑一次 doctor（P5.3）。
3. 補跑缺逐字稿的 8 場（P5.4）。
