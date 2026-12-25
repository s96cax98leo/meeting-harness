# plan：capture

- 上游：`spec.md`、`design.md`、`adr/`。子任務 id 是短名，不是任務編號。
- 路徑縮寫：`Core/`、`Capture/` 在 `tools/MeetingRecorder/Sources/` 底下；`Tests/` 是 `tools/MeetingRecorder/Tests/`。

## 1. 子任務

| id | kind | 依賴 | Story | 擁有的檔案 |
|---|---|---|---|---|
| `capture-red` | test | — | B1、B2、C1、C2、C3、C4 | `tests/record/test_rf_capture_static.py`、`test_rf_capture_e2e.py`、`test_rf_capture_finalize.py`（新）；`tests/record/test_t7_fixes.py`、`test_static_rules.py`、`e2e_check.py`；`Tests/RFCaptureTests.swift`（新）、`Tests/main.swift`、`Tests/ControlTests.swift`、`Tests/R3SyncTests.swift` |
| `capture-core` | code | `capture-red` | B1、C1、C2、C3、C4 | `Core/` 的 `Detectors`、`Records`、`Segments`、`SegmentScheduler`、`Preflight`、`WindowList`、`SleepWatch`（新）、`AudibleApps`（新）；`Capture/RecordingSession+Segments.swift` |
| `capture-session` | code | `capture-core` | B1、B2、C1、C3 | `Capture/RecordingSession.swift`、`RecordingSession+Monitor.swift`、`RecordingSession+Stop.swift`、`RecordingSession+Sleep.swift`（新）；`bin/lib/_finalize_state.py` |
| `capture-preflight` | code | `capture-core` | C1、C2、C4 | `Capture/PreflightRunner.swift`、`WindowSource.swift`、`AudioProcesses.swift`（新） |

順序：`capture-red` → `capture-core` → `capture-session` 與 `capture-preflight` 同時做。

為什麼這樣切：
- 測試獨立一個：profile 要求驗收測試先行，而且 `Tests/main.swift` 與已核准的測試修改只能有一個擁有者。
- `Core/` 不再細分：名稱互相引用，分開反而要排隊。
- `RecordingSession+Segments.swift` 歸 `capture-core`：`SwitchReason` 多一個 case，這個檔的 `switch` 不同時補上就編譯不過。它只需要補這一處。
- 最後兩個改的檔案不重疊，可以並行。
- `Sources/main.swift` 不屬於任何子任務，也不改：它只分派子指令，視窗清單都經 `WindowSource.swift` 的 `WindowListing`。

## 2. 要點

**共通**
- 只改自己擁有的檔；發現還要改其他既有測試時停下回報，不自行決定。
- 不停止或替換執行中的 app：建置一律用 `MH_RECORDER_DEST` 指到暫存目錄。
- 檔案與 commit 不得有場次路徑、客戶名稱、視窗標題、人名。

**`capture-red`**
- 測試名稱照 `spec.md` §4。Swift 測試組名 `mrtRFCaptureTests`，`Tests/main.swift` 只加一列登記。
- 分兩個 commit，才能照總覽 `plan.md` §4 拆 PR：Swift 測試、`e2e_check.py` 與 `test_rf_capture_e2e.py` 一個，其餘 Python 測試一個。
- `e2e_check.py` 只動 `c_gap`、`c_segment_cadence` 與一個讀 `sleepEvents` 的小函式。
- 完成時的紅燈必須是預期的原因：Swift 因缺 `spec.md` §3 的名稱而編譯失敗；Python 的 `static`、`finalize` 新測試與「180 秒」兩支失敗；`e2e` 新測試已綠。

**`capture-core`**
- `RecordWarning` 與 `RecordMeta` 的新欄位靠合成的 Codable 省略 nil，不要自訂 `encode(to:)`（`Records.swift:5-6`）；`SleepEvent` 的 `segmentStartedAt` 則要寫 null。
- `SilenceDetector` 的行為與簽名不改，既有測試直接用它。

**`capture-session`**
- 「採用中的 stream」只在 `q` 上讀寫；在 `startCapture()` 成功後、寫「開始錄製」之前設定。
- `sysSilence.reset()`、`micSilence.reset()` 這兩個字樣要留在 `RecordingSession.swift`（`test_r2_static.py` 有測），所以變數名不變，只換型別。
- 睡眠的程式放 `RecordingSession+Sleep.swift`，主檔只加呼叫與狀態變數。`SleepLedger` 的兩個呼叫點是 `startNewSegment`（主檔）與 `drainWriters`（`+Stop`），都在本子任務的檔案內。
- 停止時的睡眠通知同樣不得在 `q` 上同步呼叫 `Notifier.post(`。

**`capture-preflight`**
- 兩處提示維持字串原文「180 秒」。
- `PreflightRunner.run` 本體上限 80 行；目標視窗那一段不得播測試音（既有測試有查）。

## 3. 測試對應與指令

| 驗收 | 測試檔 | 由誰轉綠 |
|---|---|---|
| C-4.1.1–4.1.8、4.1.10 與 4.1.19 的 `swift:` 部分、4.1.13、4.1.20，C-4.3.1–4.3.4，C-4.4.1，C-4.5.1–4.5.4，C-4.6.1–4.6.4 | `Tests/RFCaptureTests.swift` 等 Swift 測試 | `capture-core` |
| C-4.1.9–4.1.12、4.1.18、4.1.19，C-4.2.*，C-4.3.1，C-4.3.5 的 `RecordingSession*.swift` 部分，C-4.5.5 | `test_rf_capture_static.py` 的 `SleepStatic`、`StartGateStatic`、`SilenceStatic` | `capture-session` |
| C-4.1.14 | `test_rf_capture_finalize.py` | `capture-session` |
| C-4.1.15、4.1.16 | `test_rf_capture_e2e.py` | `capture-red` |
| C-4.3.5，C-4.4.2、4.4.3，C-4.6.5、4.6.6 | `test_rf_capture_static.py` 的 `PreflightTextStatic`、`ProbeStatic`、`AudibleStatic`；`test_t7_fixes.py`、`test_static_rules.py` | `capture-preflight` |
| C-4.4.4，C-4.6.7 | 既有測試（不改，本來就綠）：`PreflightTests.swift`、`test_ms_app_static.py`、`test_record_sh.py` | `capture-preflight` 完成後仍須全綠 |
| C-4.7.1、4.7.2 | 指令與 `git diff` | 每層整合 |
| C-4.1.17 | 實機闔蓋 | 主 session，使用者同意後 |

`static` 的類別依擁有者分開，最後兩個子任務各自有完整的類別可以判綠。

```
PY=/Library/Frameworks/Python.framework/Versions/3.12/bin/python3
export TMPDIR="$(mktemp -d)" LC_ALL=en_US.UTF-8
/bin/bash tools/MeetingRecorder/Tests/run.sh
MH_RECORDER_DEST="$(mktemp -d)" bash tools/MeetingRecorder/build.sh
$PY -m unittest discover -s tests/record -t .
bash bin/_lint.sh && bash bin/meeting.sh doctor
```

- 最後一層合併後，以上全部要通過，沒有允許的紅燈（`pipeline`、`app` 的新測試除外）。
- `doctor` 永遠回 0，不能當證據；CI 不跑 Swift 測試，要看本機結果。
