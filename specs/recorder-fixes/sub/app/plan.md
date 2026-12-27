# plan：recorder-fixes／app

- 上游：`spec.md`、`design.md`。子任務 id 是短名，不是任務編號。共 3 個子任務，兩波。

## 1. 子任務

| id | kind | owns | depends_on | Story |
|---|---|---|---|---|
| `app-tests` | test | `tests/record/test_ms_record_finish.py`、`tests/record/test_rf_app_static.py`、`tests/record/test_rf_app_docs.py`、`tests/record/test_rf_app_status.py`、`tools/MeetingRecorder/Tests/MSCoreTests.swift` | 前置八項 | A3、A4、B2、C1、C3 |
| `app-menubar` | code | `tools/MeetingRecorder/Sources/Trigger/`、`tools/MeetingRecorder/Sources/Core/` 的 `Trigger.swift`、`Control.swift`、`Appearance.swift`、`Settings.swift`、`BackgroundFinalize.swift` | `app-tests`、`int-contract`、前置八項 | A3、A4、B2、C1、C3 |
| `app-cli-docs` | code | `bin/record.sh`、`README.md`、`.claude/skills/meeting-record/` | `app-tests`、`int-contract`、前置八項 | A4、B2、C1、C3 |

前置八項是 `pipeline-tests`、`pipeline-asr-env`、`pipeline-no-speech`、`pipeline-prep`、`capture-red`、`capture-core`、`capture-session`、`capture-preflight`。子任務清單的 `depends_on` 逐一列出，不用佔位。

- `app-menubar` 與 `app-cli-docs` 沒有相依，可以平行。
- 選單 app 的改動不再細拆：A3、C3、B2 都要改 `MenuBar.swift` 的 `refresh`，拆開會搶同一支檔。
- `Settings.swift` 預期不改，列入 owns 只是為了歸屬清楚。

## 2. 檔案與測試對應

| 檔案 | 改什麼 | 條件 |
|---|---|---|
| `Core/Appearance.swift` | `MenuBarIconKey`、`menuBarIconKey`、`appearanceRedrawMinInterval`、`hudAlertText` | A3-1 到 A3-4、C3-5 |
| `Core/Trigger.swift` | 改用 capture 的 `activeAlerts`；新增 `latestAlertMessage`（移入）、`RefreshGate` | C3-1 到 C3-4、C3-11、C3-13 |
| `Core/Control.swift` | `PrepNotice`、`prepNotice`、`prepNotification` 新參數、`abnormalStopSession` 條件、`AbnormalStopWatch` | A4-1 到 A4-3、B2-3、B2-4 |
| `Core/BackgroundFinalize.swift` | 告警則數用 `activeAlerts` | C3-3、C3-7 |
| `Trigger/MenuBarSnapshot.swift`（新） | `MenuSnapshot`、`MenuSnapshotReader` | C3-9、C3-10 |
| `Trigger/MenuBar.swift` | `refresh` 吃快照、`updateButton` 比對後才設圖、KVO 去抖、每份快照觀察異常中止、`refresh(then:)`、`performStop` 先套用現有快照、第一份快照之前不開錄 | A3-1、A3-4、C3-9、C3-10、C3-13 到 C3-15、B2-4、Z-1 |
| `Trigger/MenuBar+Notifications.swift` | 移入 `trackCompletion`；「開始錄製」改用 `refresh(then:)` | Z-1、C3-13 |
| `Trigger/MenuBar+HUD.swift`、`HUD.swift` | 用快照的設定；外框與文字用未解除的告警 | C3-5、C3-9 |
| `Trigger/MenuBar+Support.swift` | 無聲告警文字；移出 `latestAlertMessage` | C1-1 |
| `Trigger/Completion.swift` | 讀 `notice` 並交給通知（`-lc` 參數不動） | A4-4 |
| `Trigger/AbnormalStop.swift` | 判定抽成啟動與快照共用；`observe` | B2-4、B2-5 |
| `bin/record.sh` | `abnormal_stop_session` 的 phase、`status` 的告警行與註解 | B2-1、B2-2、C3-8 |
| `README.md`、`meeting-record/SKILL.md` | 說明 | C1-2、D-1 到 D-5 |

## 3. 共通完成條件

```
PY=/Library/Frameworks/Python.framework/Versions/3.12/bin/python3
bash bin/_lint.sh
/bin/bash tools/MeetingRecorder/Tests/run.sh
$PY -m unittest discover -s tests/record -t .
MH_RECORDER_DEST="$(mktemp -d)" bash tools/MeetingRecorder/build.sh   # 只編譯到暫存目錄，不安裝、不啟動
```

- Swift 測試只編譯 `Core/`，`Trigger/` 的型別錯誤要靠最後一行才抓得到。
- `app-tests` 合進整合分支後到 `app-menubar` 完成前，Swift 測試允許編譯失敗，但錯誤只能是缺少本計劃新增的名稱。
- `app-tests` 分兩個 commit：Python 的 `finish`、`status`、`docs` 一個，其餘一個。

## 4. PR 切法

- 修改既有檔預估 16 支（Swift 11、測試 2、`record.sh`、`README.md`、`SKILL.md`），超過上限 15。建議分兩個 PR：先 `app-cli-docs` 加它的測試，再 `app-menubar` 加其餘測試。

## 5. 實機驗收（主 session 在使用者同意後做）

併入總覽後以總覽 `plan.md` §5 的順序為準。

1. 重建安裝後量 A3-5、A3-6。
2. 切換深淺色、增加對比、減少透明度，看圖示（A3-7）；四個階段各開一次選單，與改版前比對（C3-12）。
3. 錄製中讓一路無聲滿 180 秒再恢復，看圖示、外框、告警文字、告警列（C3-1、C3-5）。
4. 用測試場次在錄製中結束錄製程序，選單保持開著，看通知並按「收尾」（B2-4）。
