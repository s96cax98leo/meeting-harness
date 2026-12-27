# 驗證報告：recorder-fixes／app 分片（第 10 次驗證）

- 驗證對象：`feature/recorder-fixes` @ `7879422643efd8f95585388bd319c431a5b38c46`；開工與全部測試跑完後各查一次 HEAD，兩次相同。
- 依據：`sub/app/spec.md` §1，共 40 條。
- 結論：**pass 35、fail 0、not_verifiable 5**（A3-5、A3-6、A3-7、C3-5、C3-12，都要實機）。
- HEAD 與第 9 次驗證相同；所有指令仍全部重跑，沒有沿用上次的結果。
- log 都在 `_tpm/runs/20261225-sdlc-recorder-fixes/test/logs/`，下表只寫檔名。Python 用 framework 的 3.12。
- 沒有啟動或停止選單 app。

## 1. 機械檢查

| # | 指令 | 結果 | log |
|---|---|---|---|
| V1 | `bash bin/_lint.sh && bash bin/meeting.sh doctor`（`MH_DIARIZE_VENV`、`MH_RECORD_HOME` 指到不存在的路徑） | 回 0；lint 26 個檔；提醒還沒裝專用轉錄環境 | `verify-app-10-verify.log` |
| V2 | `bash tools/MeetingRecorder/Tests/run.sh` | 回 0；247 支，失敗 0 | `verify-app-10-swift.log` |
| V3 | `python3 -m unittest discover -v -s tests/record -t .`（Z-2 要求全量；有設 `MH_CLIENT_NAMES_FILE`），跑 1 次 | 回 0；651 支全過，沒有略過，1098 秒 | `verify-app-10-full.log` |
| V4 | `MH_RECORDER_DEST=<暫存目錄> bash tools/MeetingRecorder/build.sh` | 回 0；編譯 59 個檔 | `verify-app-10-build.log` |
| V5 | 邊界與改壞測試（既有腳本 `test/verify-app-2-probe/adv.py`，重跑） | 邊界 2 組全過；改壞 19 處都轉紅 | `verify-app-10-adv.log` |

## 2. 逐條結果

「測試」指 V2、V3 裡的同名測試，都通過（用腳本比對過 spec §1 寫到的 46 個測試名稱，在 log 內都是 ok）；「讀碼」指在本片 diff 核對過的實作。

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
| C3-9 | pass | `test_routine_paths_do_not_read_files`；讀碼：`refresh`、浮動視窗、圖示檢查、通知與 `enqueueAutoPrep` 都用快照 |
| C3-10 | pass | `test_snapshot_reader_off_main`；既有 `test_refresh_overlays_jobs` 通過；讀碼：讀檔在序列佇列的 `.async` 內，結果以 `DispatchQueue.main.async` 交回 |
| C3-11 | pass | `testRFRefreshGateCoalesces`、`testRFRefreshGateTokens` |
| C3-12 | not_verifiable | 自動部分通過：指定的 4 個 Swift 測試檔與 2 個靜態測試檔對 `origin/main` 無變更且通過；選單外觀要在實機看，未實測 |
| C3-13 | pass | `test_notification_start_waits_for_snapshot`、`test_no_model_read_after_refresh`、`testRFRefreshGateTokens`。按通知到開錄沒有端到端測試（spec §5 第 13 點） |
| C3-14 | pass | `test_stop_reapplies_snapshot`、`testRFAbnormalStopWatch`；讀碼：`performStop` 先套用現有快照再 `refresh()` |
| C3-15 | pass | `test_start_requires_first_snapshot`；讀碼 `startRecording`、`recordWindow` 與偵測的 `enabled` |

### 2.4 C1、B2、A4

| 條 | 結果 | 證據 |
|---|---|---|
| C1-1 | pass | `test_silence_text_uses_constant`；讀碼：兩句字面與 spec 相同，秒數取自 `silenceAlertSeconds`（`Detectors.swift:164`，180）；`Sources/` 搜尋不到「15 秒」 |
| C1-2 | pass | `test_skill_silence_seconds`；核對命中的行：`SKILL.md:121`（第 5 項）、`:122`（第 6 項）、`:230`（錄製中會告警的情況）都是 180 秒；全檔沒有「15 秒」 |
| B2-1 | pass | `test_no_arg_recording_phase_takeover`、`test_no_arg_uses_abnormal_session`；V5：暫停中消失也會接手 |
| B2-2 | pass | `test_no_arg_other_phase_exit2`、`test_no_arg_recording_live_pid_exit2`；V5：pid 不合法（6 種）、沒有段落、目錄不存在、已收尾都不接手 |
| B2-3 | pass | `testMSAbnormalStopNotWhenOtherPhase`、`testMSAbnormalStopDetected` |
| B2-4 | pass | `testRFAbnormalStopWatch`、`test_abnormal_stop_observed_in_refresh`；讀碼：`checkOnLaunch` 已通知的會記下。通知實際跳出來要實機看，未驗 |
| B2-5 | pass | `test_abnormal_stop_notification_no_name`、`test_abnormal_stop_checked_on_launch`；讀碼：標題與內文只有場次代號 |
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

## 3. 本輪重點：說明文件與洩漏檢查

這是讀 diff 與搜尋的結果，不取代安全審查。

- **SKILL.md**：`git diff origin/main...HEAD` 實際改到 4 份（record、speakers、summary、transcribe），派工單寫 3 份。4 份的檔頭（frontmatter）與 `origin/main` 相同，沒有新增權限設定；新增內容沒有對外傳送或要 agent 略過確認的指示。transcribe 新增安裝指令 `_asr_env.py install`，它的供應鏈屬 pipeline 分片與安全審查，本片沒有驗。
- **文件與程式相符**（只核對 meeting-record 的接手條件、180 秒與告警則數）：都對得到本片的程式。睡眠換段的說明只核對 D-3 的條文，程式屬 capture 分片。
- **通知**：本片新增或改過的通知只寫固定句、秒數與場次代號。
- **機敏值**：在 `bin/`、`tests/`、`tools/`、README 與 SKILL.md 的新增行搜尋使用者路徑、常見金鑰字樣、網址與電子郵件，只命中 2 行：模型授權頁的公開網址，以及測試用的假路徑 `/Users/example/…`。沒有比對實際的機敏值清單。

## 4. 反作弊檢查

範圍：本子計劃 4 個 commit（`f6aaf03`、`449dc02`、`8d0c4ab`、`8816e89`）的 diff；之後沒有非合併 commit 再改到本片的檔。

- 沒有新增 skip、expectedFailure，沒有刪除測試。
- 只改到 2 個既有測試檔；既有斷言的改動只有 intent §5.2 第 3、4 項，移出的狀態都另有「預期接手」的斷言。
- 被測的 Core 函式與 `bin/record.sh` 都是直接執行，沒有被 mock。
- 本片沒有新增壓制註解；`bin/_lint.sh`、`Tests/run.sh`、`.github/`、`.claude/teams/` 沒有變更。
- 新增的 `try?` 有兩處：`prepNotice` 是 spec A4-3 要求的「讀不到就照舊」，`Completion.swift` 那處是把既有的讀檔移成共用變數，都不是吞錯。
- 實作 commit（`8d0c4ab`、`8816e89`）沒有改測試檔。
- 判定用的證據都在這個 HEAD 產生。

沒有發現。

## 5. 對抗性抽查

- **邊界（V5）**：不帶參數的 `finish` 與 `status` 告警行，見 B2-1、B2-2、C3-8。
- **改壞測試（V5）**：在記憶體裡改壞原始碼或說明，對應的測試都轉紅。沒有改動 repo 的檔案。
- 這次沒有新增抽查項目。

## 6. 觀察（不影響結果）

1. `test_stop_same_run_skips_lock_check` 先前在高負載下偶發失敗過，這次通過；只跑一次，不能說不會再發生。
2. `MenuBarController` 的接線（C3-9、C3-13 到 C3-15）只有靜態檢查與讀碼。
3. `Core/Appearance.swift` 的 `hudAlertExpandSeconds` 那一行註解前少了一個空格，只影響對齊。

## 7. 沒驗的部分

- 實機：A3-5、A3-6、A3-7、C3-5 與 C3-12 的畫面、B2-4 的實際通知。
- 快照讀取器（`MenuSnapshotReader`）的執行期行為：這次沒有編譯抽查程式。
- 全量測試這次只跑 1 次。
- 測試在實作前是否為紅燈，沒有重跑舊 commit。
- 轉錄環境安裝的供應鏈、capture 的 spec §6 與睡眠 ADR 的更新，屬其他分片或安全審查。
