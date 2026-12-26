# 驗證報告：recorder-fixes／app 分片（第 7 次驗證）

- 驗證對象：`feature/recorder-fixes` @ `b38912ece1f67ea33d76ca8aa81d13ee4bc12bd2`；開工與全部測試跑完後各查一次 HEAD，兩次相同。
- 依據：`sub/app/spec.md` §1，共 40 條。
- 結論：**pass 35、fail 0、not_verifiable 5**（A3-5、A3-6、A3-7、C3-5、C3-12，都要實機）。
- 本片擁有的程式、文件與測試檔，從 `b9d7ea1` 起沒有變更。測試與抽查仍全部在這個 HEAD 重跑，沒有沿用舊證據。
- log 都在 `_tpm/runs/20261225-sdlc-recorder-fixes/test/logs/`，下表只寫檔名。Python 用 framework 的 3.12。
- 沒有啟動選單 app，沒有碰執行中的 app。

## 1. 機械檢查

| # | 指令 | 結果 | log |
|---|---|---|---|
| V1 | `bash bin/_lint.sh && bash bin/meeting.sh doctor`（`MH_DIARIZE_VENV`、`MH_RECORD_HOME` 指到不存在的路徑） | 回 0；lint 26 個檔；提醒還沒裝專用轉錄環境 | `verify-app-7-verify.log` |
| V2 | `bash tools/MeetingRecorder/Tests/run.sh` | 回 0；247 支，失敗 0 | `verify-app-7-swift.log` |
| V3 | `python3 -m unittest discover -v -s tests/record -t .`（Z-2 要求全量；有設 `MH_CLIENT_NAMES_FILE`），跑 1 次 | 回 0；650 支全過，沒有略過，1226 秒 | `verify-app-7-full.log` |
| V4 | `MH_RECORDER_DEST=<暫存目錄> bash tools/MeetingRecorder/build.sh` | 回 0；編譯 59 個檔 | `verify-app-7-build.log` |
| V5 | 邊界與改壞測試（沿用 `test/verify-app-2-probe/adv.py`，重跑） | 邊界 2 組全過；改壞 19 處都轉紅 | `verify-app-7-adv.log` |
| V6 | 快照讀取器的執行期抽查（沿用 `test/verify-app-2-probe/main.swift`，重新編譯並執行） | 21 項全過 | `verify-app-7-probe.log` |
| V7 | 並行 8 個呼叫 ffmpeg 替身（沿用 `test/verify-app-4-probe/stub_race.py`） | 5 種長度各 50 輪，壞 0 輪 | `verify-app-7-stubrace.log` |

## 2. 逐條結果

「測試」指 V2、V3 裡的同名測試，都通過（已用腳本逐一比對 spec 測試欄的名稱在 log 內為 ok）；「讀碼」指在 HEAD 或本片 diff 核對過的實作。

### 2.1 A3

| 條 | 結果 | 證據 |
|---|---|---|
| A3-1 | pass | `test_image_set_only_on_key_change`；讀碼：全 `Trigger/` 只有 `MenuBar.swift:413` 設圖，在 `key != shownIconKey` 分支內 |
| A3-2 | pass | `testRFIconKeyIdleIgnoresAppearance` |
| A3-3 | pass | `testRFIconKeyChangesWithInputs` |
| A3-4 | pass | `testRFAppearanceDebounce`、`test_appearance_observer_debounced` |
| A3-5 | not_verifiable | 要在實機量 600 秒 CPU，未實測 |
| A3-6 | not_verifiable | 同上，而且要在錄製中量 |
| A3-7 | not_verifiable | 原生 app 要在實機看畫面，未實測。輔助線索：A3-3、A3-4 的測試通過 |

### 2.2 C3(a)

| 條 | 結果 | 證據 |
|---|---|---|
| C3-1 | pass | `testRFClearedAlertRestoresRecording` |
| C3-2 | pass | `testRFOtherActiveAlertKeepsWarning` |
| C3-3 | pass | `testRFPausedAndFinalizingCountActiveOnly` |
| C3-4 | pass | `testRFLatestAlertMessageActiveOnly` |
| C3-5 | not_verifiable | 自動部分通過（`testRFHudAlertText`、`test_hud_uses_active_alerts`）；外框與文字要在實機看畫面，未實測 |
| C3-6 | pass | `testRFClearedIsNotNewAlert` |
| C3-7 | pass | `test_all_alert_displays_use_active_alerts`；搜尋 `Sources/`：`kind.isAlert` 只剩 `activeAlerts` 本身（`Records.swift:38`）與找新告警的 `newAlertWarnings`（`Appearance.swift:175`） |
| C3-8 | pass | `test_status_counts_active_alerts_only`；V5 的 status 邊界 |

### 2.3 C3(b)

| 條 | 結果 | 證據 |
|---|---|---|
| C3-9 | pass | `test_routine_paths_do_not_read_files`；讀碼：`refresh` 套用階段、HUD、圖示檢查與通知都只用快照 |
| C3-10 | pass | `test_snapshot_reader_off_main`；既有 `test_refresh_overlays_jobs` 通過；V6：讀檔不在主執行緒 |
| C3-11 | pass | `testRFRefreshGateCoalesces`、`testRFRefreshGateTokens`；V6：4 次要求只讀 2 輪，讀取中帶的後續動作在第 2 輪套用後才執行 |
| C3-12 | not_verifiable | 自動部分通過：指定的 4 個 Swift 測試檔與 2 個靜態測試檔對 `origin/main` 無變更且通過；選單外觀要在實機看，未實測 |
| C3-13 | pass | `test_notification_start_waits_for_snapshot`、`test_no_model_read_after_refresh`、`testRFRefreshGateTokens`。按通知到開錄沒有端到端測試（spec §5 第 13 點） |
| C3-14 | pass | `test_stop_reapplies_snapshot`、`testRFAbnormalStopWatch`；讀碼：`performStop` 先套用現有快照再 `refresh()` |
| C3-15 | pass | `test_start_requires_first_snapshot`；讀碼 `startRecording`、`recordWindow` 與偵測的 `enabled` |

### 2.4 C1、B2、A4

| 條 | 結果 | 證據 |
|---|---|---|
| C1-1 | pass | `test_silence_text_uses_constant`；讀碼：兩句字面與 spec 相同，秒數取自 `silenceAlertSeconds`；`Sources/` 搜尋不到「15 秒」 |
| C1-2 | pass | `test_skill_silence_seconds`；讀 diff 核對命中的是檢查表第 5、6 項與「錄製中會告警的情況」那一行 |
| B2-1 | pass | `test_no_arg_recording_phase_takeover`、`test_no_arg_uses_abnormal_session`；V5：暫停中消失也會接手 |
| B2-2 | pass | `test_no_arg_other_phase_exit2`、`test_no_arg_recording_live_pid_exit2`；V5：pid 不合法（6 種）、沒有段落、目錄不存在、已收尾都不接手 |
| B2-3 | pass | `testMSAbnormalStopNotWhenOtherPhase`、`testMSAbnormalStopDetected`；V6 以真的狀態檔與已結束的程序驗過 |
| B2-4 | pass | `testRFAbnormalStopWatch`、`test_abnormal_stop_observed_in_refresh`；V6：第 2 份快照才成立，同一份重複套用不多算，之後不再成立。通知實際跳出來要實機看，未驗 |
| B2-5 | pass | `test_abnormal_stop_notification_no_name`、`test_abnormal_stop_checked_on_launch` |
| A4-1 | pass | `testRFPrepNotificationNotices`；讀碼：標題與內文字面與 spec 相同 |
| A4-2 | pass | 同上 |
| A4-3 | pass | `testRFPrepNoticeParsing`、`testRFPrepNotificationNotices`；既有 `testMSPrepNotification` 沒改且通過 |
| A4-4 | pass | `test_autoprep_passes_notice` |

### 2.5 說明文件與共同

| 條 | 結果 | 證據 |
|---|---|---|
| D-1 | pass | `test_skill_finish_covers_recording`、`test_record_skill_finish_no_arg`；讀過 diff 原文 |
| D-2 | pass | `test_skill_alert_clears`；讀過 diff 原文 |
| D-3 | pass | `test_skill_sleep_window_order_and_blind_spot`；讀過 diff 原文 |
| D-4 | pass | `test_readme_sections`；讀過 README 的 diff |
| D-5 | pass | `test_docs_cli_block_matches_spec` |
| Z-1 | pass | `test_line_limit_menubar`；實際 997 行 |
| Z-2 | pass | V1 的 lint、V2、V3 都通過；本子計劃的 commit 對既有斷言只改 intent §5.2 第 3、4 項（第 4 節） |

## 3. 測試輔助的改動（`143049a`，總覽 spec §6 第 5 項）

這兩個檔不屬於本片，因派工單點名而核對。

- `ms_slow_ffmpeg.sh`：一行紀錄改成組好後一次寫出，欄位、順序與結束碼不變。V7 壞 0 輪。
- `test_r3_finalize_guard.py` 的 `procs_mentioning`：只改解碼方式（UTF-8，壞的位元組以替代字元取代），篩選條件與斷言沒變。

結論：沒有放寬檢查，沒有加重試。

## 4. 反作弊檢查

範圍：本子計劃 4 個 commit（`f6aaf03`、`449dc02`、`8d0c4ab`、`8816e89`）的 diff；之後沒有 commit 再改到本片的檔。

- 沒有新增 skip、expectedFailure，沒有刪除測試。
- 只改到 2 個既有測試檔；既有斷言的改動只有 intent §5.2 第 3、4 項，移出的狀態都另有「預期接手」的斷言。
- 被測的 Core 函式與 `bin/record.sh` 都是直接執行，沒有被 mock。
- 本片沒有新增壓制註解；`bin/_lint.sh`、`Tests/run.sh`、`.github/`、`.claude/teams/` 沒有變更。
- 新增的 `try?` 有兩處：`prepNotice` 是 spec A4-3 要求的「讀不到就照舊」，`Completion.swift` 那處是把既有的讀檔移成共用變數，都不是吞錯。
- 實作 commit（`8d0c4ab`、`8816e89`）沒有改測試檔。
- 證據都在這個 HEAD 產生。

沒有發現。

## 5. 對抗性抽查

- **邊界（V5）**：不帶參數的 `finish` 與 `status` 告警行，見 B2-1、B2-2、C3-8。
- **改壞測試（V5）**：在記憶體裡改壞原始碼或說明，對應的測試都轉紅。沒有改動 repo 的檔案。
- **執行期（V6）**：用暫存目錄跑真的 `MenuSnapshotReader`，見 C3-10、C3-11、B2-3、B2-4。

本片的程式沒有變更，所以沿用先前的腳本，沒有重寫。

## 6. 觀察（不影響結果）

1. 先前幾輪偶發失敗過的 `test_wav_published_before_video`、`test_run_ordered_aborts_higher`、`test_stop_same_run_skips_lock_check`，這次 V3 都通過。前兩支的原因（輔助檔的解碼錯誤）已修；最後一支沒有修正，也不在總覽 spec §6 的例外內，只憑這一次通過不能說不會再發生。
2. `MenuBarController` 的接線（C3-9、C3-13 到 C3-15）只有靜態檢查與讀碼；V6 只涵蓋讀取器與異常中止的判斷。
3. `Core/Appearance.swift` 的 `hudAlertExpandSeconds` 那一行註解前少了一個空格，只影響對齊。

## 7. 沒驗的部分

- 實機：A3-5、A3-6、A3-7、C3-5 與 C3-12 的畫面、B2-4 的實際通知。
- 全量測試這次只跑 1 次。
- 測試在實作前是否為紅燈，沒有重跑舊 commit。
- 派工單點名的 C-4.1.21（條文是否合理、會不會丟聲音或錯位）屬 capture 分片，本片沒有驗。
