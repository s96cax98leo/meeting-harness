# 驗證報告：recorder-fixes（整合分片，`b38912e`）

- 驗證對象：`feature/recorder-fixes` @ `b38912ece1f67ea33d76ca8aa81d13ee4bc12bd2`。前一份報告驗的是同一個 HEAD；這次全部重跑，不沿用。
- 比對基準：`origin/main`＝`ed90c94`。
- 依據：`spec.md` §4。子計劃條文由各分片逐條判定；本片判跨子計劃與整體的條文，另外查 C-4.1.21。
- log 都在 `_tpm/runs/20261225-sdlc-recorder-fixes/test/logs/`，下文只寫檔名。
- **結果：pass 11、fail 0、not_verifiable 13。** 醒後聲音「真的寫成檔再解碼」的整套情境，在這個 HEAD 仍**沒有跑過**：編譯被守門擋下（§3.2）。

## 1. 機械檢查

| 指令 | 結果 | log |
|---|---|---|
| `bash bin/_lint.sh` | 回 0，26 個檔 | `verify-integration-7-lint.log` |
| `bash bin/meeting.sh doctor`（隔離路徑） | 有 `✓ mlx-whisper（系統 Python）` 一行；另有一行 ⚠ 說還沒裝專用環境 | `verify-integration-7-doctor.log` |
| Python 全量 | 650 支全過，沒有略過，1,226 秒 | `verify-integration-7-py.log` |
| `Tests/run.sh` | 247 支，失敗 0 支 | `verify-integration-7-swift.log` |
| `build.sh`（輸出到暫存目錄） | 回 0，沒有啟動 | `verify-integration-7-build.log` |
| 契約、行數、capture 靜態、status、finalize guard（`-v`） | 58 支全過 | `verify-integration-7-contract.log` |

## 2. 逐條結果

| 條 | 結果 | 證據 |
|---|---|---|
| 4.1.1 | not_verifiable | 由 pipeline 分片逐條判定，本片沒有逐條驗 |
| 4.1.2 | not_verifiable | 由 capture 分片逐條判定。本片只查 C-4.1.21：沒有找到仍成立的缺陷，但寫檔情境沒有重跑，見 §3 |
| 4.1.3 | not_verifiable | 由 app 分片逐條判定，本片沒有逐條驗 |
| 4.2.1 | pass | `NoticeContract` 2 支；把 Swift 端的值改掉就變紅 |
| 4.2.2 | pass | `SilenceContract` 2 支；另以 grep 核對：`Sources/` 沒有「15 秒」或 `seconds: 15`，`Detectors.swift:164` 是 180，`PreflightRunner.swift:206,219` 都是 180 秒 |
| 4.2.3 | pass | `test_skill_seconds`；`SKILL.md:121,122,230` 都是 180 秒 |
| 4.2.4 | pass | `TakeoverContract` |
| 4.2.5 | pass | `test_install_command`；`README.md:71,78` 的指令相同，`_asr_env.py:366` 有 `install`。沒有真的安裝 |
| 4.2.6 | pass | `SleepContract` |
| 4.2.7 | pass | Swift 的 `testRFClearedAlertRestoresRecording`、`testRFHudAlertText`、`testRFClearingAndActiveAlerts`，以及 `test_status_counts_active_alerts_only`。實際畫面由 4.4.4 看 |
| 4.3.1 | pass | 見 §1 |
| 4.3.2 | pass | 見 §1；沒有紅燈，沒有用到 `spec.md` §6 第 4 項的例外 |
| 4.3.3 | pass（靠例外） | 本 epic 改到 10 個既有檔：條文列的 8 個，加上 §6 第 5 項的 2 個。條文的指令以 `5b7fd6e` 為起點，會多列 `tests/governance/` 6 個檔，是合入 main 帶進來的（`git diff --name-only 5b7fd6e ed90c94 -- tests`） |
| 4.3.4 | pass | `bin/` 頂層 26 個檔；`MenuBar.swift` 997 行、`RecordingSession.swift` 983 行；`_record_finalize.py` 與 `5b7fd6e` 相同 |
| 4.3.5 | not_verifiable | `plan.md` §3.2 規定由主 session 在 push 前掃描，agent 不跑。只以路徑樣式搜尋新增行與 commit 訊息，唯一命中的是測試用的 `/Users/example` |
| 4.4.1 至 4.4.9 | not_verifiable | 共 9 條，都要實機，由主 session 之後做；沒有實測 |

## 3. C-4.1.21

### 3.1 有沒有丟聲音或錯位

| 情況 | 現在的做法 | 這次的證據 |
|---|---|---|
| 畫面先開新段，聲音晚 1 秒以上才到 | 睡醒換段後舊段最多等 5 秒 | `testRFSchedulerPrevAwaitsAudioAfterWake`、`test_prev_timeout_waits_for_audio` |
| 等聲音時又暫停、換段或換格式 | 還在等的舊段都留著，各自收尾 | `testRFSchedulerPauseKeepsAwaitingAudio`、`…AwaitingAcrossSwitches`、`…FormatChangeKeepsAwaitingAudio` |
| 換了取樣率的聲音寫進舊段 | 先轉成該段原本的格式 | `testRFSegmentAudioFormatWritten` 真的寫成 AAC 再解碼，長度與音高不變；`testRFSegmentAudioFormatConverts` 試 6 種格式組合 |

讀 `SegmentScheduler.swift`、`SegmentAudioFormat.swift`、`RecordingSession+Segments.swift` 沒有另外找到會丟聲音的路徑。這只是輔助，不能代替實測。

改壞檢查（在暫存複本改）：

- `verify-integration-7-mutate.log`：16 種有 15 種讓測試變紅，兩個對照組全綠。沒變紅的是拿掉「單聲道放進每個聲道」的設定；測試有比對兩個聲道的波形而且仍通過，推論是那行多餘，不是測試漏洞。
- `verify-integration-7-mutate-contract.log`：契約兩邊不一致的 4 種都變紅，對照全綠。

### 3.2 沒有跑的部分

這次試著編譯 `test/main-prev-wait-probe/main.swift`（以正式的 `SegmentWriter` 寫檔），被守門擋下，照派工單不繞過，也沒有換寫法再試。

`main-prev-wait-e2e.log` 與 `verify-integration-5-e2e-analyze.log` 是 `b38912e` 之前的結果，不能當成這個 HEAD 的證據。所以「換格式」與「幾個舊段」只有分開測過，沒有在同一條寫檔流程上一起量過；也沒有跑真的 `RecordingSession`。

### 3.3 條文修訂是否合理

- **舊段最多等 5 秒：合理。** 只用在睡醒換段，有上限，兩路聲音都到了就不再等。代價是舊段晚幾秒收尾，ADR 有寫。晚到超過 5 秒仍會少掉，已列為已知例外。
- **「只看最後 0.1 秒」：合理。** 改回看整段時 `testRFAudioHoldBurstThenSteady` 會變紅；一口氣送達而時間戳正確的情況仍然不補。
- 三次修訂都由主 session 依全權授權決定，使用者沒有逐條看過，閘門摘要應列出來。

### 3.4 文件落後於程式（不影響判定）

- capture `spec.md:199` 的已知例外寫「格式變更時另一路最多約少 2 秒」；排程器現在會留住還在等聲音的舊段，這句至少部分過時。
- `adr-rf-sleep-switch.md:62` 寫「排程器只留一個舊段」；現在可以留幾段。

## 4. 反作弊檢查

範圍是 `git diff origin/main...HEAD`。

| 項目 | 結果 |
|---|---|
| 測試輔助 2 檔 | **沒有放寬檢查。** `ms_slow_ffmpeg.sh` 的紀錄內容與格式不變，只改成一次寫完；`procs_mentioning` 只把無法解讀的位元組換成替代字元，比對條件不變。沒有改斷言，沒有加重試 |
| 核准狀態 | **提醒**：intent §5.2 寫「若還要改其他既有測試，停下來另請使用者核准」。這 2 檔是主 session 依全權授權代決（`spec.md` §6 第 5 項），使用者沒有逐條看過 |
| 既有斷言的修改 | 逐段看過，只有 intent §5.2 的 7 項；`R3SyncTests.swift` 另多一個 `rawValue` 斷言，是加嚴 |
| `ea4e061` 之後的測試 | 只有新增（Swift 6 支、靜態 2 支），沒有刪改任何一行 |
| skip、only、刪除測試 | 沒有新增 skip，沒有刪除檔案 |
| 設定放寬 | `_lint.sh`、`.github`、`.claude/teams/`、`tests/governance` 沒有差異 |
| 新增壓制註解 | **2 處**：`bin/lib/_asr_env.py:33` 的 `noqa: E402` 是匯入順序；`:380` 的 `noqa: BLE001` 是 doctor 攔下例外。都有理由 |
| 吞掉錯誤 | **1 處**：`bin/meeting.sh:427` 的 `prep-notice … \|\| true`。寫不進 `notice` 時前處理照樣算完成，只剩 stderr。符合「prep 失敗仍回 0」的既有契約，列出供參考。`bin/transcribe.sh:148,156` 也有 `\|\| true`，但失敗時會印 WARN 並退回系統的 `mlx_whisper`，沒有吞掉 |
| 格式轉換失敗 | 照原樣寫入並計數，收尾的 log 會註明次數與「可能變調」，沒有吞掉 |
| 新增重試 | 產品程式的重試是 A5、C2 的需求；測試沒有加重試 |

## 5. 沒有驗的部分

- §3.2 的寫檔情境；C-4.1.21 接上真的 `RecordingSession` 與實機後的行為。
- 子計劃條文的逐條判定、名稱清單掃描、實機項目、真的安裝轉錄環境。
- 沒有以 `MH_ASR_VENV` 再跑一次 Python 全量。
