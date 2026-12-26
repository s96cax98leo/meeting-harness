# 驗證報告：recorder-fixes／capture 分片（派工第 3 輪）

- 驗證對象：`feature/recorder-fixes` @ `b38912ece1f67ea33d76ca8aa81d13ee4bc12bd2`；開工與測試跑完後各查一次，相同。worktree 只有未提交的 verifier 報告。
- 比對基準：`origin/main`。驗收依據：`sub/capture/spec.md` §4，共 47 條。
- 結果：**pass 46、fail 0、not_verifiable 1（C-4.1.17，要實機闔蓋）**。
- **限制：這個 HEAD 沒有做「寫成檔案再解碼」的抽查**，編譯被守門擋下，見 §3.3。
- 本檔取代同一個 HEAD 的前一份報告；測試全部重跑，沒有沿用前一份的結果。

## 1. 機械檢查（全部自己重跑）

log 都在 `_tpm/runs/20261225-sdlc-recorder-fixes/test/logs/`。

| 指令 | 結果 | log |
|---|---|---|
| `bash bin/_lint.sh` | 回 0，26 個檔 | `verify-capture-4-lint.log` |
| `bash bin/meeting.sh doctor`（`MH_DIARIZE_VENV`、`MH_RECORD_HOME` 指到不存在的路徑） | 回 0 | `verify-capture-4-doctor.log` |
| `/bin/bash tools/MeetingRecorder/Tests/run.sh` | 247 支，失敗 0 | `verify-capture-4-swift.log` |
| capture 相關的 18 個 Python 測試模組 | 249 支全部通過，沒有略過 | `verify-capture-4-py.log` |
| `tools/MeetingRecorder/build.sh`，`MH_RECORDER_DEST` 指到暫存目錄 | 回 0，沒有啟動產出的 app | `verify-capture-4-build.log` |

## 2. 逐條結果

「static」類測試只看程式形狀，不代表實際錄製時觀察過。條文「測試」欄列的測試名稱都逐一在上面的 log 裡找到，而且都通過。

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
| C-4.1.21 | pass | 條文列的測試都通過，見 §3；沒有寫檔解碼的證據 |
| C-4.2.1 | pass | `StartGateStatic.test_samples_gated` |
| C-4.2.2 | pass | `StartGateStatic.test_accept_after_start_capture`。條文指定只查形狀，兩次開錄失敗沒有實際造過 |
| C-4.2.3 | pass | `StartGateStatic.test_did_stop_gated`、`test_user_stopped_stream_is_normal_stop` |
| C-4.3.1 | pass | `testRFSilenceConstant`、`SilenceStatic.test_single_source`；搜尋 `Sources/` 只有 `Detectors.swift:164` 一處定義 |
| C-4.3.2 | pass | `testRFSilence179And180` |
| C-4.3.3 | pass | `testRFSilenceFromStart` |
| C-4.3.4 | pass | `testRFSilenceIntermittent` |
| C-4.3.5 | pass | `testRFSilenceMessage`、`PreflightTextStatic.test_matches_constant`、`SilenceStatic.test_no_15_seconds`；搜尋整個 `Sources/` 沒有「15 秒」 |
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
| C-4.7.2 | pass | capture 的測試 commit（`4e389c6`、`c7feefb`）只改 6 個既有檔，`main.swift` 只多一列。`143049a` 另改的 2 個測試輔助檔依總覽 spec §6 第 5 項處理 |

## 3. C-4.1.21

### 3.1 判通過的依據

| 情況 | 這輪自己跑過的測試 |
|---|---|
| 畫面先開新段、聲音晚到 | `testRFSchedulerPrevAwaitsAudioAfterWake`：早於新段起點的聲音寫進舊段，兩路都到才收尾 |
| 等聲音時暫停、繼續、再暫停、又睡著、停止 | `testRFSchedulerPauseKeepsAwaitingAudio`、`testRFSchedulerAwaitingAcrossSwitches` |
| 等聲音時輸出裝置變更或格式變更 | `testRFSchedulerDeviceChangeWaitsForHeldAudio`、`testRFSchedulerFormatChangeKeepsAwaitingAudio` |
| 沒確認就寫出 | `testRFAudioHoldReleasedUndecided`、`testRFAudioHoldBriefThenGap`、`testRFAudioHoldBurstThenSteady`、`testRFAudioHoldBurstReleasedAsIs` |
| 晚到的聲音以新取樣率寫進舊段 | `testRFSegmentAudioFormatConverts`、`testRFSegmentAudioFormatWritten`（寫成 AAC 再解碼）、`testRFSegmentAudioFormatGap` |
| `RecordingSession` 的接線 | `test_held_audio_released`、`test_rf_capture_hold_static` 7 支 |

### 3.2 讀程式核對（輔助，不是實測）

- 暫停、繼續、停止、又睡著之前都先呼叫 `releaseHeldAudio()`；停止時在收段之前寫出。
- 舊段每秒檢查一次，第 5 秒一定收尾；排程器逐段分流，沒看到漏寫的路徑。
- 沒睡過時 `awaitsAudio` 恆為 false，換段與暫停照舊只留一個舊段。
- 格式轉換器會留住最後約 1 毫秒，換回原格式或時間戳跳開時不補出。照字面不是「完全不丟」，但量極小，我不判不通過。

### 3.3 沒有做到的抽查

- 編譯寫檔抽查程式（`_tpm/runs/20261225-sdlc-recorder-fixes/test/verify-capture-2-probe/e2e-r6/main.swift`，11 種情境）時，`swiftc` 被守門擋下。照派工單停下，沒有繞過，所以那支程式沒有執行過。
- 我看過 `main-prev-wait-e2e.log` 的末段（E 到 H 情境）：留著聲音的版本沒有少聲音。但那是 `55408e2`、`b38912e` 之前的程式，也不是我跑的，只當線索。
- 因此「正式 `SegmentWriter` 在這些情境寫出的檔沒有少聲音、沒有錯位」在這個 HEAD 沒有獨立證據。

### 3.4 條文是否合理

合理。5 秒上限、分不清時的判斷、裝置變更要等，都有寫明，例外也列在 §6。有兩處文字落後於程式，不影響判定：

- capture spec §6 說格式變更時另一路的聲音「可能少掉，最多約 2 秒」。現在還在等聲音的舊段會留著。
- `adr-rf-sleep-switch.md` 說「排程器只留一個舊段」。現在可以同時留幾段。

C-4.1.21 的修訂與兩個測試輔助檔的修改由主 session 依全權授權代決，**使用者沒有逐條看過**，請在 test 閘門列出。

## 4. 反作弊檢查

capture 範圍沒有發現：

- 沒有新增 skip、only、壓制註解，沒有刪除測試檔，沒有放寬 lint、型別或覆蓋率設定。整個 epic 的 diff 有 2 處 `# noqa`，都不在這一片。
- `b9d7ea1` 之後，`RFCaptureTests.swift` 只新增測試與改一行註解，沒有刪改斷言。
- 測試輔助沒有放寬：`ms_slow_ffmpeg.sh` 寫的內容不變，只改成一次寫完；`test_r3_finalize_guard.py` 只把 `ps` 輸出的異常位元組換成替代字元，比對條件不變。
- `e2e_check.py` 的放寬限於核准的第 7 項；沒有睡眠紀錄時判準不變。
- Swift 測試直接用正式的 Core 程式，沒有替身。
- 格式轉換失敗時照原樣寫，但會計數並寫進收尾 log，沒有吞掉。

## 5. 沒有驗的

- 所有實機項目：闔蓋睡眠、兩次開錄失敗、藍牙裝置重試、播放聲音時的視窗順序。
- 真正的 `RecordingSession`：只有靜態檢查與讀程式。
- 寫檔再解碼的抽查（§3.3）。
- 全量 Python 測試，以及 app、pipeline 子計劃。
