# 驗證報告：recorder-fixes（整合分片，`7879422`，第 3 輪）

- 驗證對象：`feature/recorder-fixes` @ `7879422643efd8f95585388bd319c431a5b38c46`。產品程式與 skill 從 `b38912e` 起沒有差異，之後只多了文件與一支測試。
- 比對基準：`origin/main`＝`ed90c94`。
- 依據：`spec.md` §4。子計劃條文由各分片逐條判定。
- log 都在 `_tpm/runs/20261225-sdlc-recorder-fixes/test/logs/`，下文只寫檔名。
- **結果：pass 11、fail 0、not_verifiable 13。** 安全重點沒有找到要擋下的問題。上一輪在同一個 HEAD 的測試，這輪全部重跑，結果相同。

## 1. 機械檢查

| 指令 | 結果 | log |
|---|---|---|
| `bash bin/_lint.sh` | 回 0，26 個檔 | `verify-integration-10-lint.log` |
| `bash bin/meeting.sh doctor`（隔離路徑） | 有 `✓ mlx-whisper（系統 Python）`；另有一行 ⚠ 說還沒裝專用環境 | `verify-integration-10-doctor.log` |
| Python 全量 | 651 支全過，沒有略過，1,101 秒 | `verify-integration-10-py.log` |
| `Tests/run.sh` | 247 支，失敗 0 支 | `verify-integration-10-swift.log` |
| `build.sh`（輸出到暫存目錄） | 回 0，沒有啟動 | `verify-integration-10-build.log` |
| 契約、行數、status、文件、doctor PATH（`-v`） | 27 支全過 | `verify-integration-10-contract.log` |
| 改壞檢查：這輪新寫的 5 種 | 都變紅，對照全綠 | `verify-integration-10-mutate.log` |
| 改壞檢查：重跑上一輪的 9 種 | 都變紅，2 組對照全綠 | `verify-integration-10-mutate-r9.log` |

改壞檢查只改 `git archive` 的暫存複本，沒有動 repo。

## 2. 逐條結果

| 條 | 結果 | 證據 |
|---|---|---|
| 4.1.1 | not_verifiable | 由 pipeline 分片逐條判定，本片沒有逐條驗 |
| 4.1.2 | not_verifiable | 由 capture 分片逐條判定。本片只核對 C-4.1.21 的文件更新，見 §4 |
| 4.1.3 | not_verifiable | 由 app 分片逐條判定，本片沒有逐條驗 |
| 4.2.1 | pass | `NoticeContract` 2 支；Swift 端或 Python 端任一邊改值都變紅 |
| 4.2.2 | pass | `SilenceContract` 2 支；`Sources/` 搜不到「15 秒」與 `seconds: 15`；`Detectors.swift:164` 是 180，`PreflightRunner.swift:206,219` 都是 180 秒。改常數、改提示、只在註解留 15 秒，都變紅 |
| 4.2.3 | pass | `test_skill_seconds`；`meeting-record/SKILL.md:121,122,230` 都是 180 秒；只改其中一處也變紅 |
| 4.2.4 | pass | `TakeoverContract` 2 支；`finish` 不接手 `recording`、worker 不看 pid，兩種改壞都變紅 |
| 4.2.5 | pass | `test_install_command`；`README.md:71,78` 的指令相同；改字或多加參數都變紅。沒有真的安裝 |
| 4.2.6 | pass | `SleepContract` 2 支；遇到短段落就停的改壞會變紅 |
| 4.2.7 | pass | Swift 的 `testRFClearedAlertRestoresRecording`、`testRFHudAlertText`、`testRFLatestAlertMessageActiveOnly`、`testRFClearingAndActiveAlerts`，以及 `test_status_counts_active_alerts_only`。實際畫面由 4.4.4 看 |
| 4.3.1 | pass | 見 §1 |
| 4.3.2 | pass | 見 §1；沒有紅燈，沒有用到 `spec.md` §6 第 4 項的例外 |
| 4.3.3 | pass（靠例外） | 本 epic 改到 10 個既有檔：條文列的 8 個，加上 §6 第 5 項的 2 個。以 `5b7fd6e` 為起點會多列 `tests/governance/` 6 個檔；與 `origin/main` 比較時沒有，是合入 main 帶進來的 |
| 4.3.4 | pass | `bin/` 頂層 26 個檔；`MenuBar.swift` 997 行、`RecordingSession.swift` 983 行；`_record_finalize.py` 與 `5b7fd6e` 相同 |
| 4.3.5 | not_verifiable | `plan.md` §3.2 規定由主 session 在 push 前掃描，agent 不跑。只用路徑樣式搜尋，結果見 §3.4 |
| 4.4.1 | not_verifiable | 要實機，由主 session 之後做，未實測 |
| 4.4.2 | not_verifiable | 同上 |
| 4.4.3 | not_verifiable | 同上 |
| 4.4.4 | not_verifiable | 同上，要看畫面 |
| 4.4.5 | not_verifiable | 同上 |
| 4.4.6 | not_verifiable | 同上，要看畫面 |
| 4.4.7 | not_verifiable | 同上，要看畫面 |
| 4.4.8 | not_verifiable | 同上 |
| 4.4.9 | not_verifiable | 同上 |

## 3. 安全重點

### 3.1 skill 文件

本 epic 改了 **4 份** `SKILL.md`，不是派工單寫的 3 份：`meeting-record`、`meeting-speakers`、`meeting-summary`、`meeting-transcribe`。

- 四份的檔頭與 `origin/main` 相同，沒有新增工具權限。
- 看過整份 skill 差異：沒有新的外部網址、`sudo`、下載後執行，也沒有要求略過檢查或讀 token。整條 diff 的新增行沒有隱藏字元。
- 「不得編造」「聽過錄音再採信」是收緊，符合本專案的鐵則。

### 3.2 轉錄環境的供應鏈

- 這輪自己以 `uv pip compile` 對官方 PyPI 重新解析：36 個套件的名稱與版本完全相同，鎖定檔的 45 個雜湊全部在官方結果裡，每個套件都有雜湊。
- 安裝時用 `--require-hashes`（`bin/lib/_asr_env.py:211`）。
- 這只證明和官方索引一致，不代表套件本身無害。沒有執行真的安裝。

### 3.3 通知與紀錄

- 這輪讀了前處理、睡眠、異常中止三種通知的文字：只有固定句、秒數、結束碼、步驟名與場次代號，沒有場次名、視窗標題或路徑。
- `prep.notice` 只認兩個固定值，其他內容不會進通知。
- 異常中止通知的 `userInfo` 帶場次路徑，不會顯示在畫面上；`origin/main` 就這樣寫。
- log 檔的內容這輪沒有全部重讀。擷取失敗的 log 會寫音訊裝置名稱（C-4.4.3 的需求），名稱可能含人名，貼到公開處前要先看過。

### 3.4 機敏值與路徑

- 新增行沒有命中常見的金鑰與 token 樣式。沒有比對實際的機敏值清單，push 前仍要做。
- 已提交的 `verifier.md:11-14` 有 4 行本機絕對路徑，含使用者帳號名，產生時可改成相對路徑。
- 其餘 `/Users/` 只命中測試用的 `/Users/example`；commit 訊息沒有命中。

## 4. 文件更新是否與程式相符

對照 `1993bc3` 改的 ADR、capture spec §6 與 `SegmentScheduler.swift`、`SegmentAudioFormat.swift`：

- 同時留幾個舊段（`olds` 陣列）、晚到的聲音依起點分到各段（`distribute`）、格式不同先轉成該段的格式（`matched`），都相符。
- **一處寫得比程式滿**：spec 說「不會變調」，但 `matched` 轉換失敗時會照原樣交出（`SegmentAudioFormat.swift:41-45`），那時仍可能變調。不影響判定。

寫檔再解碼的抽查**不是本片跑的**。主 session 在 `b38912e` 跑過，本片讀了 `main-r4-pause-analyze.log`、`main-r4-fmt-analyze.log`、`main-r4-r7-analyze.log` 的前 30 行：

- 看到少聲音的是 `J`（晚到 6.5 秒，已知例外）與 `S`。
- `S` 的麥克風少 0.3 秒、系統聲音多 0.3 秒，與主 session「量測腳本對錯音軌」的說明一致；本片沒有獨立重現。
- `K`、`L` 檔裡的聲音比「送入」多 1.4 秒（4.00 對 2.60）。報告沒有「少掉」，但多出來的原因本片沒有查，可能只是計算方式。

## 5. 反作弊檢查

範圍是 `git diff origin/main...HEAD`（104 個檔）。

| 項目 | 結果 |
|---|---|
| 測試輔助 2 檔 | **提醒**：`ms_slow_ffmpeg.sh` 改成一次寫完一行，`procs_mentioning` 容許異常位元組。沒有放寬斷言。intent §5.2 要求改其他既有測試須另請使用者核准，這 2 檔是主 session 代決（`spec.md` §6 第 5 項）；依決定保留 |
| 既有斷言的修改 | 逐段看過既有測試檔的差異，只有 intent §5.2 的 7 項 |
| `e2e_check.py` 的判準 | 沒有 `sleepEvents` 時，0.5 秒與 60 秒判準和原本相同；只有睡眠邊界與緊接的下一個邊界不套 |
| skip、only、刪除測試 | 沒有 |
| 設定放寬 | `_lint.sh`、`.github`、`.claude/teams/`、`tests/governance` 沒有差異 |
| 新增壓制註解 | **2 處**：`bin/lib/_asr_env.py` 的 `noqa: E402`（匯入順序）與 `noqa: BLE001`（doctor 攔下例外）。都有理由 |
| 吞掉錯誤 | **1 處**：`bin/meeting.sh:427` 的 `prep-notice … \|\| true`。寫不進 `notice` 時，`meeting local` 不會跳過這一場，會繼續呼叫本機總結（`meeting.sh:524` 只看 `notice`）。只由程式讀出，沒有重現 |
| 新增重試 | 產品程式的重試是 A5（步驟逾時）與 C2（音訊檢查）的需求；測試沒有加重試 |

## 6. 沒有驗的部分

- 名稱清單掃描、實機項目、真的安裝轉錄環境。
- 子計劃條文的逐條判定；C-4.1.21 接上真的 `RecordingSession` 後的行為。
- 沒有重跑 capture 的改壞檢查，也沒有以 `MH_ASR_VENV` 再跑一次 Python 全量。
