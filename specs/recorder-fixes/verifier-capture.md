# 驗證報告：recorder-fixes／capture 分片（7879422）

- 驗證對象：`feature/recorder-fixes` @ `7879422643efd8f95585388bd319c431a5b38c46`；開工與測試跑完後各查一次，相同。
- 比對基準：`origin/main`。驗收依據：`sub/capture/spec.md` §4，共 47 條。
- 結果：**pass 46、fail 0、not_verifiable 1（C-4.1.17，要實機闔蓋）**。
- `b38912e` 之後，`tools/`、`bin/`、`.claude/` 都沒有變，`tests/` 只多一支 pipeline 的測試檔，其餘是 `specs/` 的文件。capture 的測試仍在目前 HEAD 全部重跑。
- 本檔取代同一個 HEAD 的前一份報告；測試與檢查都重新跑過，沒有沿用它的結果。

## 1. 機械檢查

log 都在 `_tpm/runs/20261225-sdlc-recorder-fixes/test/logs/`。

| 指令 | 結果 | log |
|---|---|---|
| `bash bin/_lint.sh` | 回 0，26 個檔 | `verify-capture-7-lint.log` |
| `bash bin/meeting.sh doctor`（`MH_DIARIZE_VENV`、`MH_RECORD_HOME` 指到不存在的路徑） | 回 0 | `verify-capture-7-doctor.log` |
| `/bin/bash tools/MeetingRecorder/Tests/run.sh` | 247 支，失敗 0 | `verify-capture-7-swift.log` |
| capture 相關的 18 個 Python 測試模組（設 `MH_CLIENT_NAMES_FILE`） | 249 支，失敗 0、略過 0，410 秒 | `verify-capture-7-py.log` |
| `tools/MeetingRecorder/build.sh`，`MH_RECORDER_DEST` 指到暫存目錄 | 回 0，沒有啟動產出的 app | `verify-capture-7-build.log` |

## 2. 逐條結果

「static」類測試只看程式形狀，不代表實際錄製時觀察過。條文「測試」欄列的名稱都在上面的 log 裡比對過，沒有缺。

| 條號 | 結果 | 證據 |
|---|---|---|
| C-4.1.1 | pass | `testRFSleepClock` |
| C-4.1.2 | pass | `testRFSchedulerWake` |
| C-4.1.3 | pass | `testRFSchedulerWakePriority` |
| C-4.1.4 | pass | `testRFSchedulerWakeMergeAndPause` |
| C-4.1.5 | pass | `testPauseGateAndSwitchReason`、`testSwitchReasonCases` |
| C-4.1.6 | pass | `testRFAudioLagBehind`、`testRFAudioLagForwardSteady` |
| C-4.1.7 | pass | `testRFAudioLagRecovers`、`testRFAudioLagShrinkingNotCorrected` |
| C-4.1.8 | pass | `testRFRetimedAudioSample` |
| C-4.1.9 | pass | `SleepStatic.test_notice_sleep_called` |
| C-4.1.10 | pass | `testRFSleepNotificationText`、`testRFSleepLedger`、`SleepStatic.test_sleep_notification` |
| C-4.1.11 | pass | `SleepStatic.test_no_new_warning_kind`、`::test_notifier_off_queue` |
| C-4.1.12 | pass | `SleepStatic.test_audio_resume_logged` |
| C-4.1.13 | pass | `testRFSleepEventKeys` |
| C-4.1.14 | pass | `test_silent_segment_not_bridged`、`test_other_gaps_unchanged`、`test_finalize`、`test_r2_finalize` |
| C-4.1.15 | pass | `test_sleep_boundary_exempt` |
| C-4.1.16 | pass | `test_no_sleep_still_fails` |
| C-4.1.17 | not_verifiable | 要實機闔蓋，由主 session 做；本分片未實測 |
| C-4.1.18 | pass | `SleepStatic.test_sleep_logged_on_detect` |
| C-4.1.19 | pass | `testRFSleepLedger`、`testRFSleepNotificationText`、`SleepStatic.test_ledger_flushed_at_stop` |
| C-4.1.20 | pass | `testRFSchedulerWakeClearedByOtherSwitch` |
| C-4.1.21 | pass | 條文列的測試都通過，見 §3 |
| C-4.2.1 | pass | `StartGateStatic.test_samples_gated` |
| C-4.2.2 | pass | `StartGateStatic.test_accept_after_start_capture`。條文指定只查形狀，兩次開錄失敗沒有實際造過 |
| C-4.2.3 | pass | `StartGateStatic.test_did_stop_gated`、`test_user_stopped_stream_is_normal_stop` |
| C-4.3.1 | pass | `testRFSilenceConstant`、`SilenceStatic.test_single_source`；`Sources/` 只有 `Core/Detectors.swift:164` 一處定義，沒有 `seconds: 15` |
| C-4.3.2 | pass | `testRFSilence179And180` |
| C-4.3.3 | pass | `testRFSilenceFromStart` |
| C-4.3.4 | pass | `testRFSilenceIntermittent` |
| C-4.3.5 | pass | `testRFSilenceMessage`、`PreflightTextStatic.test_matches_constant`、`SilenceStatic.test_no_15_seconds`；整個 `Sources/` 沒有「15 秒」 |
| C-4.4.1 | pass | `testRFProbeRetryDelay` |
| C-4.4.2 | pass | `ProbeStatic.test_retry_loop` |
| C-4.4.3 | pass | `ProbeStatic.test_error_code_logged` |
| C-4.4.4 | pass | `test_preflight_device_failed`、`PreflightTests` |
| C-4.5.1 | pass | `testRFSilenceClearedAndAgain` |
| C-4.5.2 | pass | `testRFSilenceResetKeepsActive` |
| C-4.5.3 | pass | `testRFClearingAndActiveAlerts` |
| C-4.5.4 | pass | `testRFWarningKeys` |
| C-4.5.5 | pass | `SilenceStatic.test_clear_written` |
| C-4.6.1 | pass | `testRFAudibleFirst` |
| C-4.6.2 | pass | `testRFAudibleFallback`、`WindowListTests` |
| C-4.6.3 | pass | `testRFAudibleBundleIDs` |
| C-4.6.4 | pass | `testRFOutermostAppPath` |
| C-4.6.5 | pass | `AudibleStatic.test_timeout_fallback`、`::test_read_only`。逾時沒有實際造過 |
| C-4.6.6 | pass | `AudibleStatic.test_single_listing` |
| C-4.6.7 | pass | `testSystemAudioCheckTwoStage`、`testSystemAudioWarnOnlyResult`、`test_warn_only_starts_with_notice` |
| C-4.7.1 | pass | `RecordingSession.swift` 983 行；`bin/` 頂層 26 個檔；`_record_finalize.py` 與 `origin/main` 沒有差異；`test_ms_refactor` |
| C-4.7.2 | pass | capture 的測試 commit（`4e389c6`、`c7feefb`）只改 6 個核准的既有檔，`main.swift` 只多一列。`143049a` 另改的 2 個測試輔助檔依總覽 spec §6 第 5 項的例外處理 |

## 3. C-4.1.21

### 3.1 判通過的依據

依條文指定的測試判定：`testRFAudioHold*` 9 支、`testRFSchedulerDeviceChangeWaitsForHeldAudio`、`testRFSchedulerPrevAwaitsAudioAfterWake`、`SleepStatic.test_held_audio_released`、`test_rf_capture_hold_static` 7 支都通過。

### 3.2 寫檔再解碼的抽查（主 session 執行，不是本分片跑的）

來源：`main-r4-pause-analyze.log`、`main-r4-fmt-analyze.log`、`main-r4-r7-analyze.log`。派工單說是在 `b38912e` 跑的；log 沒有寫 commit，無法另外確認。這份結果只當補充，不是判定的依據。

| 情境 | log 的結果 | 我的核對 |
|---|---|---|
| i、J：聲音晚到超過 5 秒 | 各少 1.5、0.5 秒 | 符合 spec §6 的已知例外 |
| S：等聲音時系統聲音換格式 | 麥克風少 0.3 秒 | 與「量測對錯音軌」相符：系統聲音正好多 0.3 秒，兩路合計送入與寫出都是 22.70 秒；`analyze.py` 用音軌順序認來源 |
| K、L：等聲音時停止、暫停 | 檔裡比送入多 1.4 秒 | 量測的算法造成：「送入」只算停止或暫停之前送達的，之後才送達、但屬於停止點之前的聲音也會寫進檔 |
| M、e：系統聲音第一格顯示偏 +3.04 秒 | 沒有少聲音 | 不是真的偏 3 秒：M 的系統聲音從第 103 秒才開始送，不可能有第 100 秒的內容。推斷是第一格含靜音，過零次數變少而估錯頻率；若是如此，實際約偏 0.04 秒 |
| 其餘 | 沒有少聲音 | 無 |

K、L、M 的說明是讀 `test/integration/probe-r6/main.swift` 與 `analyze.py` 得到的；e 的情境定義在 `test/fix-capture-1-probe/e2e-pause/main.swift`。主 session 用的程式是否與它相同，沒有確認。抽查程式照接線重寫，沒有跑真的 `RecordingSession`。

## 4. 文件更新是否與程式相符

| 文件 | 結果 |
|---|---|
| capture spec §6：暫停或格式變更時舊段繼續等、格式不同先轉換 | 相符：`SegmentScheduler` 的 `retire`、`distribute`，`SegmentWriter` 寫檔前呼叫 `matched`。「不會變調」有一個例外沒寫：轉換失敗時會計數，並在 log 註明「該處可能變調」 |
| 睡眠 ADR：裝置變更等聲音寫完，暫停與格式變更立刻換段，可同時留幾個舊段 | 相符 |
| `meeting-record` 的 SKILL.md：180 秒、睡眠換段與通知、視窗順序 | 與 capture 的程式相符；接手收尾、前處理通知屬其他分片，沒有核對 |

`Core/SegmentScheduler.swift:117` 的註解還寫「再換一次就會收掉它們所屬的舊段」，已落後於程式與 ADR。只是註解，不影響行為。

## 5. 安全檢查（只看 capture 範圍）

- `meeting-record` 的 SKILL.md 改動是行為說明，沒有新的權限要求，也沒有要 agent 自動執行的新指示。
- 睡眠通知只有秒數，沒有場次名、視窗標題、路徑。
- 音訊程序查詢只讀屬性；`AudioProcesses.swift` 沒有寫 log，查到的 bundle ID 與執行檔路徑只用來排序。
- 音訊檢查失敗的 log 會寫輸入與輸出裝置名稱（C-4.4.3 要求）。裝置名稱可能含人名，對外貼 log 前要留意。
- `tools/`、`bin/`、`tests/`、`.claude/` 新增的行，用樣式搜尋沒有找到真實的本機家目錄路徑、token 或私鑰；命中的只有查授權用的標頭（變數，不是值；屬 pipeline）。這是樣式搜尋，沒有比對機敏值清單。
- 已提交的 `specs/recorder-fixes/verifier.md` 有 4 行本機絕對路徑，含使用者帳號名稱。`origin/main` 已有 34 個檔含同樣的路徑，不是新的外洩；仍建議改成相對路徑。該檔由工具產生，不在本分片範圍。

## 6. 反作弊檢查

capture 範圍沒有未核准的放寬：

- 沒有新增 skip、only，沒有刪除測試檔，沒有改 lint 或 CI 設定。新增的 `# noqa` 有 2 處，在 pipeline 的 Python 檔，不屬於 capture。
- 既有測試的修改限於核准的 5 項；`e2e_check.py` 沒有睡眠紀錄時判準不變。
- 測試輔助 2 檔（`ms_slow_ffmpeg.sh`、`test_r3_finalize_guard.py`）不在 intent §5.2，靠總覽 spec §6 第 5 項的例外（主 session 代決，使用者後來答覆保留）；沒有動斷言、沒有加重試。
- 本 epic 新增的測試：`RFCaptureTests.swift` 從初版到 HEAD 只增不刪。`test_rf_capture_static.py` 有兩處比對改成先展開 `writeAudio`，檢查的順序與條件沒有放寬。`testRFAudioHoldReleasedUndecided` 的預期改過一次，隨 capture spec §6 記載的修訂。
- 產品程式新增的重試是 C-4.4.2 要求的，每次失敗都寫 log。

## 7. 沒有驗的

- 所有實機項目：闔蓋睡眠、兩次開錄失敗、藍牙裝置重試、播放聲音時的視窗順序。
- 真正的 `RecordingSession`：只有靜態檢查與讀程式。
- 寫檔再解碼的抽查沒有自己重跑。
- 全量 Python 測試，以及 app、pipeline 子計劃。
