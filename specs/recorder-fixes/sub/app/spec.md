# spec：recorder-fixes／app

- 上游：`../../intent.md`、`../../outline.md`、`design.md`、`adr/`。狀態：閘門 2 已核准（使用者 2026-12-26，`01aef15`）。
- Story 用 intent 的項目代號（A3、A4、B2、C1、C3）。條號 `A3-1` 等只在本檔內引用，**不是任務編號**。
- 測試欄：`swift:` 指 `tools/MeetingRecorder/Tests/MSCoreTests.swift`；`static:` 指 `tests/record/test_rf_app_static.py`；`finish:` 指 `tests/record/test_ms_record_finish.py`；`docs:` 指 `tests/record/test_rf_app_docs.py`；`status:` 指 `tests/record/test_rf_app_status.py`。

## 1. 驗收條件

### 1.1 A3：選單 app 的 CPU（G3）

| 條 | 條件 | 測試 |
|---|---|---|
| A3-1 | 當 `menuBarIconKey` 與上次設圖時相同時，系統應不設定 `button.image`。 | `static:test_image_set_only_on_key_change`（`Trigger/` 只有一處 `button.image =`，位在 `updateButton`，且之前有 `menuBarIconKey(` 的比對） |
| A3-2 | 在待機期間，深淺色、增加對比、減少透明度改變時，`menuBarIconKey` 應不變（template 圖由系統上色）。 | `swift:testRFIconKeyIdleIgnoresAppearance` |
| A3-3 | 在非待機期間，當深淺色、增加對比、減少透明度、外觀、告警標記或畫出的計時任一改變時，`menuBarIconKey` 應改變；`showTimer` 為 false 時，計時改變不應使它改變。 | `swift:testRFIconKeyChangesWithInputs` |
| A3-4 | 當外觀監聽在 `appearanceRedrawMinInterval`（0.5 秒）內重複觸發時，系統應只重畫一次；外觀監聽應保留。 | `swift:testRFAppearanceDebounce`；`static:test_appearance_observer_debounced`（保留 `observe(\.effectiveAppearance`，其 closure 經過去抖） |
| A3-5 | 在待機、選單關著的期間，選單程序 600 秒內累計 CPU 應不超過 6.0 秒。 | 實機：`ps -o time= -p <pid>` 相隔 600 秒取兩次相減。超過時先查原因，放寬須再問使用者 |
| A3-6 | 在錄製中、浮動視窗顯示、選單關著的期間，選單程序 600 秒內累計 CPU 應不超過 30.0 秒。 | 實機：同上 |
| A3-7 | 當使用者切換深淺色、增加對比或減少透明度時，選單列圖示應在 2 秒內反映。 | A3-3、A3-4；另**要實機看畫面**（總覽 4.4.6） |

### 1.2 C3(a)：告警解除（G10(a)）

| 條 | 條件 | 測試 |
|---|---|---|
| C3-1 | 當所有告警都已解除（`clearedAt` 非 nil）且仍在錄製中時，`menuBarModel` 的 `appearance` 應為 `.recording`（麥克風靜音時 `.recordingMuted`），`state` 應為 `.recording`。 | `swift:testRFClearedAlertRestoresRecording` |
| C3-2 | 在還有任一則未解除告警的期間，`appearance` 應維持 `.recordingAlert`，`statusLine` 應為最新一則**未解除**告警的訊息。 | `swift:testRFOtherActiveAlertKeepsWarning` |
| C3-3 | 在暫停期間，`alertBadge` 與「（告警 N 則）」應只計未解除的告警；收尾中與背景收尾中的則數亦同。 | `swift:testRFPausedAndFinalizingCountActiveOnly` |
| C3-4 | 當沒有未解除的告警時，`latestAlertMessage` 應回 nil，使告警列隱藏、toolTip 與 VoiceOver 不含「有告警」。 | `swift:testRFLatestAlertMessageActiveOnly` |
| C3-5 | 當沒有未解除的告警時，浮動視窗應解除告警外框並清掉告警文字；還有其他未解除告警時，文字應為其中最新一則（40 字截斷）。 | `swift:testRFHudAlertText`；`static:test_hud_uses_active_alerts`；另**要實機看畫面** |
| C3-6 | 當同一種無聲告警解除後再次發生時，`newAlertWarnings` 應回新的一筆；只填上 `clearedAt` 時應不回任何一筆。 | `swift:testRFClearedIsNotNewAlert` |
| C3-7 | 所有告警顯示應經 `activeAlerts(`：`Trigger/`、`Core/Trigger.swift`、`Core/BackgroundFinalize.swift` 不得再有 `warnings.filter { $0.kind.isAlert }` 或 `warnings.contains { $0.kind.isAlert }`。 | `static:test_all_alert_displays_use_active_alerts` |
| C3-8 | 當執行 `meeting record status` 而錄製中時，`⚠ 告警 N 次` 應只計 `clearedAt` 不存在或為 null 的告警，N 為 0 時不印該行；結束碼不變。 | `status:test_status_counts_active_alerts_only` |

### 1.3 C3(b)：例行更新不在主執行緒讀檔（G10(b)）

| 條 | 條件 | 測試 |
|---|---|---|
| C3-9 | 當例行更新執行時（每秒 refresh、選單展開時的 0.5 秒更新、會議偵測的開關、5 秒的圖示遮擋檢查、告警通知），系統應只使用背景讀好的快照，不在主執行緒讀設定檔與狀態檔。 | `static:test_routine_paths_do_not_read_files`（`refresh`、`updateButton`、`updateHUD`、`checkObscured`、`startMeterTimer`、`notify`、`enqueueAutoPrep` 本體不含 `readStatus(`、`readPid(`、`loadMenuBarSettings(`、`RecordDefaults.load(`、`prefsStore.current`、`effectiveRoot(`、`startReady(`、`lastSessionPath(`；`MeetingDetector(` 的 `enabled` closure 不含 `loadMenuBarSettings(`） |
| C3-10 | `refresh` 應把 `loadBackgroundJobs(` 放在交給讀取器的 closure 內，讀取器應在背景佇列執行它，結果應回主執行緒套用。 | `static:test_snapshot_reader_off_main`（`MenuBarSnapshot.swift` 有 `DispatchQueue(label:`、讀檔在其 `.async` 內、交回用 `DispatchQueue.main.async`）；既有 `test_r3x_app_static.py::test_refresh_overlays_jobs` 不改且通過 |
| C3-11 | 若前一次讀取還沒完成又收到更新要求，則系統應不另開讀取，只在完成後再讀一輪；重複要求多次也只再讀一輪。讀取中收到的要求所帶的後續動作，應在下一輪完成後才執行，不得在目前這一輪完成時執行。 | `swift:testRFRefreshGateCoalesces`、`swift:testRFRefreshGateTokens` |
| C3-12 | 選單的項目、順序、文字與可用性應與修改前相同。 | 既有 `TriggerTests`、`MenuBarR2Tests`、`R3MenuBarTests`、`R3xBackgroundTests`、`test_r3_app_static.py`、`test_r3x_app_static.py` 不改且通過；另**要實機看畫面**（總覽 4.4.7） |
| C3-13 | 當使用者按會議偵測通知的「開始錄製」時，系統應等「按下之後才開始讀」的快照套用完，再依 `model.canStart` 決定是否開錄；已在錄製中就不開錄。`Trigger/` 內除 `setup` 外，任何函式或 closure 都不得在不帶 `then` 的 `refresh()` 之後直接讀 `model` 或 `status`。 | `static:test_notification_start_waits_for_snapshot`（`MenuBar+Notifications.swift` 的 `canStart` 與 `startRecording(` 都在 `refresh(then:` 的 closure 內）、`static:test_no_model_read_after_refresh`；`swift:testRFRefreshGateTokens` |
| C3-14 | 當停止訊號送出後，系統應不等讀檔就把同一場顯示為收尾中，並使 `canStop` 為 false；重複套用同一份快照時，異常中止的觀察不得多算一次。 | `static:test_stop_reapplies_snapshot`（`performStop` 在設定 `stopRequestedRunId` 之後，先以現有快照呼叫 `refresh`，再呼叫 `refresh()`）；`swift:testRFAbnormalStopWatch` |
| C3-15 | 若第一份快照還沒套用，則 `startRecording` 不得直接開錄，應等第一份快照後再依 `canStart` 判斷；`recordWindow` 應不動作；會議偵測應視為關閉。 | `static:test_start_requires_first_snapshot` |

### 1.4 C1：無聲告警的文字（G8）

| 條 | 條件 | 測試 |
|---|---|---|
| C1-1 | 當發出無聲告警通知時，內文應為「系統聲音已連續 180 秒幾乎沒有聲音：檢查會議 app 的輸出與音量」或「麥克風已連續 180 秒幾乎沒有聲音：檢查麥克風是否被拔掉或靜音」，秒數取自 `silenceAlertSeconds`。 | `static:test_silence_text_uses_constant`（`alertNotificationBody` 本體含 `silenceAlertSeconds`；`Trigger/` 的字串不含「15 秒」） |
| C1-2 | `meeting-record/SKILL.md` 檢查表第 5、6 項的列與「錄製中會告警的情況」那一行應寫 180 秒，不得再寫「15 秒」。 | `docs:test_skill_silence_seconds` |

### 1.5 B2：接手收尾（G7）

| 條 | 條件 | 測試 |
|---|---|---|
| B2-1 | 當 `meeting record finish` 不帶參數，且 `record.status.json` 的 phase 為 `recording` 或 `stopping`、`pid` 為正整數且程序已不在、`session` 為存在的目錄、段落待收尾時，系統應在 stderr 印「· 接手異常中止的場次：<路徑>」並照 `finish <場次>` 執行，結束碼照現行 {0,2,3,5}。 | `finish:test_no_arg_recording_phase_takeover`；既有 `test_no_arg_uses_abnormal_session` |
| B2-2 | 若 phase 為 `finalizing`、`done`、`failed` 或 `paused`，或程序還在、目錄不存在、已收尾，則系統應照舊印「✗ 少了場次目錄…」並回 2。 | `finish:test_no_arg_other_phase_exit2`（只移出 `recording`）、`finish:test_no_arg_recording_live_pid_exit2`；其餘既有測試不改。`paused` 不是實際會出現的 phase：暫停中的 phase 仍是 `recording`（另有 `paused: true`），所以暫停中程序消失會照 B2-1 接手 |
| B2-3 | 當 phase 為 `.recording` 或 `.stopping` 且其他條件都成立時，`abnormalStopSession` 應回場次路徑；其他 phase 應回 nil。 | `swift:testMSAbnormalStopNotWhenOtherPhase`（只移出 `.recording` 並改為預期回場次）、`swift:testMSAbnormalStopDetected` |
| B2-4 | 當選單 app 執行中，連續兩份 `seq` 不同的快照都判定同一 `runId` 異常中止時，系統應發一則「上次錄製異常中止」通知並附「收尾」動作；同一次執行對同一 `runId` 只發一次，啟動檢查已發過的也不再發。 | `swift:testRFAbnormalStopWatch`；`static:test_abnormal_stop_observed_in_refresh` |
| B2-5 | 異常中止通知與記錄不得含場次名或路徑，也不得自動執行收尾。 | 既有 `test_ms_app_static.py::TriggerStatic::test_abnormal_stop_notification_no_name`、`::test_abnormal_stop_checked_on_launch` |

### 1.6 A4：沒有會議聲音與沒有人聲（G4）

| 條 | 條件 | 測試 |
|---|---|---|
| A4-1 | 當前處理完成且 `prep.notice` 為 `no_meeting_audio` 時，通知標題應為「前處理完成，但沒有會議聲音」，內文應為「<場次代號>：沒有錄到會議聲音，可能找不到音源」。 | `swift:testRFPrepNotificationNotices` |
| A4-2 | 當前處理完成且 `prep.notice` 為 `no_speech` 時，通知標題應為「前處理完成」，內文應為「<場次代號>：沒有偵測到人聲」。 | 同上 |
| A4-3 | 若 `prep.notice` 不存在、值不認得、或 `prep.runId` 不是這一次，則通知應與現在相同；若前處理失敗或結束碼不是 0，則應照舊發失敗通知，不看 `notice`。 | `swift:testRFPrepNoticeParsing`、`swift:testRFPrepNotificationNotices`；既有 `testMSPrepNotification` 不改 |
| A4-4 | 當自動前處理結束時，系統應把 `prepNotice(` 的結果交給 `prepNotification(`。 | `static:test_autoprep_passes_notice` |

### 1.7 使用說明

| 條 | 條件 | 測試 |
|---|---|---|
| D-1 | `meeting-record/SKILL.md`〈5. 收尾與救援〉應寫明不帶參數的 `finish` 涵蓋錄製中與停止中消失的場次，以及選單執行中也會通知。 | `docs:test_skill_finish_covers_recording`；既有 `test_ms_docs.py::test_record_skill_finish_no_arg` |
| D-2 | `meeting-record/SKILL.md`〈8. 快捷鍵與 menu bar〉的浮動視窗段應寫明無聲告警在聲音恢復後解除，其他告警維持到這場結束；不得再寫「標籤外框改成告警色直到這場結束」。 | `docs:test_skill_alert_clears` |
| D-3 | `meeting-record/SKILL.md` 應寫明：睡醒後換新段並通知、睡眠期間沒有聲音；視窗清單的新順序；不到 180 秒的錄音不會有無聲告警。 | `docs:test_skill_sleep_window_order_and_blind_spot` |
| D-4 | `README.md` 應寫明轉錄環境的安裝與升級指令、前處理的兩種新通知、`meeting local` 對沒有人聲的場次不產生總結也不發佈，並更新「異常中止接手」那一條。 | `docs:test_readme_sections` |
| D-5 | 兩份文件的 `record-cli` 區塊應不變。 | 既有 `test_docs.py::test_docs_cli_block_matches_spec` |

### 1.8 共同

| 條 | 條件 | 測試 |
|---|---|---|
| Z-1 | `MenuBar.swift` 應不超過 1000 行。 | 既有 `test_ms_refactor.py::test_line_limit_menubar` |
| Z-2 | `bash bin/_lint.sh`、`tests/record` 全量與 Swift 測試應通過；本子計劃的 commit 除 intent §5.2 第 3、4 項外，不得修改既有測試的斷言（`MSCoreTests.swift` 可以加新測試）。第 1、2、5、6、7 項由 `capture` 修改，不在本條範圍；整個 epic 由總覽 4.3.3 核對。 | 指令見 `plan.md` §3；`git diff --diff-filter=M <起點> <終點> -- tests tools/MeetingRecorder/Tests`，起點與終點照總覽 `plan.md` §3.1 |

## 2. 介面

| 介面 | 方向 | 內容 |
|---|---|---|
| `silenceAlertSeconds: Double` | 使用（capture） | 門檻與文字秒數的唯一來源 |
| `RecordWarning.clearedAt: Double?` | 使用（capture） | nil＝未解除 |
| `activeAlerts(_ warnings: [RecordWarning]) -> [RecordWarning]` | 使用（capture） | 參數與回傳型別已與 `../capture/spec.md` §3.1 核對，相同 |
| `prep.notice` | 使用（pipeline） | `no_meeting_audio`、`no_speech`，或沒有這個鍵 |
| `meeting record finish` | 提供 | 寫法與結束碼集合不變；只有 B2-1 的 `recording` 由回 2 改為接手 |

## 3. 影響系統

| 系統 | 影響 | 生效時機 |
|---|---|---|
| 選單 app、浮動視窗 | A3、B2、C1、C3、A4 的顯示與通知 | 重建並安裝後 |
| `bin/record.sh` | `finish` 不帶參數、`status` 的告警行 | 主工作區更新後 |
| 其他 Claude session | `status` 告警行的則數變少；`finish` 多一種接手情況 | 同上 |
| `meeting-record` skill、`README.md` | 說明更新 | 主工作區更新後（skill 是連回主工作區的 symlink） |

## 4. 整合修訂與例外

### 4.1 既有條文的修訂（delta）

| 條文 | 現在 | 改為 | 依據 |
|---|---|---|---|
| MR §3.4.1 M7（MR:457） | 有告警類 | 有**未解除**的告警類；訊息取最新一則未解除的 | Q2 |
| MR §3.4.1 M6a、M6b（MR:1186） | N＝告警數 | N＝未解除的告警數 | Q2 |
| MR §4.38.1（MR:1778） | M6b 有告警類時 `alertBadge` true | 有未解除的告警類時 | Q2 |
| MR §4.40.7（MR:1806） | 外框維持到本場結束 | 維持到所有告警都解除或本場結束；告警文字一起清掉 | Q2、Q8 |
| MR §4.41.3（MR:1815） | 告警列＝有告警類 | 有未解除的告警類 | Q2 |
| MR §4.38.7（MR:1784） | 範例「15 秒」 | 「180 秒」（函式不變，測試的範例字串不必改） | Q1 |
| MR D14（MR:922） | 告警態停到下次開錄 | 不變；加註「錄製中的無聲告警另依 M7」 | intent §1.3 |
| MR §4.38.3（條文沒寫時限；「立即重畫」是 `MenuBar.swift:109` 的註解） | 外觀改變立即重畫 | 0.5 秒內合併，最慢下一次每秒更新時反映 | A3 |
| MR §4.11.9、§4.41.4 | 開選單立即 refresh；每 0.5 秒重讀狀態檔 | 時機不變，讀檔改在背景，讀完才更新 | C3(b) |
| MR §4.16.9 所述的 `status` 輸出 | 告警行計所有告警 | 只計未解除的 | Q2；intent 沒有列到，見疑慮 3 |
| MS §3.10（MS:201）、§4.16.1（MS:403） | `phase == .stopping` | `.stopping` 或 `.recording` | Q3 |
| MS §4.16.2（MS:404） | 選單啟動時檢查 | 啟動時與執行中都檢查；執行中要連續兩份快照成立，每個 `runId` 一次 | Q3；G7 |
| MS §4.16.3（MS:405） | `phase == "stopping"` | `"stopping"` 或 `"recording"` | Q3 |
| MS §3.10、§4.8.7 的前處理通知字面 | 完成時內文只有場次代號 | 有 `notice` 時照 A4-1、A4-2 | Q4 |

### 4.2 既有測試的修改（使用者 2026-12-26 已核准）
- intent §5.2 第 3 項：`test_ms_record_finish.py::test_no_arg_other_phase_exit2` 只移出 `recording`，改為預期接手。
- intent §5.2 第 4 項：`MSCoreTests.swift::testMSAbnormalStopNotWhenOtherPhase` 只移出 `.recording`，改為預期回場次。
- 沒有發現需要修改的其他既有測試。這是讀碼與搜尋的結果，**沒有實跑**。

## 5. 疑慮

1. **CPU 上限是假設**：6.0 秒與 30.0 秒沒有量測依據。使用者 2026-12-26 同意先用這兩個推算值；第一次實機量測若超過，先查原因，放寬須再問使用者。
2. **執行中也偵測異常中止，超出現行條文「啟動時」**：不做的話，選單一直開著時不會有通知，G7 等於只成立一半。使用者 2026-12-26 決定要做。
3. **`meeting record status` 的告警行**：大綱寫「所有告警顯示都用 `activeAlerts` 判斷」，intent §4 的修訂表沒列到 CLI。本檔照大綱做；代價是錄製中從 CLI 看不到已解除的告警次數，仍可從 `record.status.json` 查。使用者 2026-12-26 同意。
4. **接手收尾後選單仍顯示「需要處理」**：收尾程序不改共用狀態檔，所以圖示與 `status` 的回 5 會留到下次開錄。這是既有行為，也符合 D14，本次不改。
5. **接手收尾不會觸發自動前處理**：自動前處理只看狀態檔的完成狀態。要逐字稿得自己跑 `meeting prep`，說明文件要寫。這也是既有行為。
6. **180 秒的盲區**：不到 3 分鐘的錄音沒有無聲告警，只靠 `no_meeting_audio` 的通知；關掉自動前處理時兩者都沒有（大綱 §4 第 9 點）。
7. **G10(b) 與既有測試字面相反**：測試要求 `refresh` 本體含 `loadBackgroundJobs(`，G10(b) 要求不在主執行緒讀檔。以 closure 交給背景佇列執行，兩者都成立。
8. **暫停或麥克風靜音不算解除**（使用者 2026-12-26 決定）：本子計劃只看 `clearedAt`，不必另外處理；D-2 的說明要寫明。
9. **視窗清單順序已定案**（使用者 2026-12-26 決定）：有聲音的最前，其次才是 ★ 與現有順序，按 Enter 的預設仍是第一個 ★。選單照輸出順序顯示，D-3 照此寫。
10. **事件發生時的讀寫仍在主執行緒**：錄製完成或排入前處理時各寫一次 `menubar.prefs.json`，前處理結束時讀一次該場狀態。一場各一次，不是例行更新，不在 G10(b) 內。
11. **設定改變最慢約 1 秒後生效**：通知分級與會議偵測開關原本每次現讀，現在用最近一份快照。
12. **重畫迴圈的確切型態未能確認**：外觀是重複回報同值還是來回跳，目前證據分不出來；ADR 的做法兩種都有上限，要由 A3-5 實測證明。
13. **`refresh()` 變成非同步**：10 個呼叫處的盤點與做法見快照 ADR。Swift 測試只編譯 `Core/`，所以通知那一處只有靜態檢查加 `RefreshGate` 的單元測試，沒有端到端的自動測試。
