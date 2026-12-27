# design：recorder-fixes／app（選單 app、浮動視窗、接手收尾與使用說明）

- 上游：`../../intent.md`（閘門 1 已核准）、`../../outline.md`。縮寫、行號、項目代號同 intent；Swift 路徑省略 `tools/MeetingRecorder/Sources/`。
- 狀態：閘門 2 已核准（使用者 2026-12-26，`01aef15`）。`specs/_templates/` 不存在，格式沿用 `specs/meeting-speed/`。
- **系統設計判斷：功能層。** 理由：沒有新服務、新資料儲存或跨服務呼叫；只改既有選單程序怎麼讀檔、怎麼畫，以及一支 CLI 的判定條件。

## 1. 用例、限制與假設

- 用例：選單常駐數天不拖慢電腦；告警在聲音恢復後解除；錄製程序消失時，不必重開選單就能一鍵收尾；沒有會議聲音時看得到提示。
- 限制：`MenuBar.swift` 994／1000 行；既有測試只能改 intent §5.2 第 3、4 項；結束碼與子指令不變。
- 假設（沒有量過，標在 spec 的疑慮）：每秒一次更新在待機時約需 10 毫秒以內的 CPU。

## 2. 高階設計

```
每 1 秒／開選單／每 0.5 秒（選單展開）
   └─ refresh() ──> MenuSnapshotReader（背景序列佇列，一次只讀一份）
                         │ 狀態檔、pid、每場狀態檔、設定、偏好、預設值、異常中止判定
                         v
      refresh(snapshot)（主執行緒，不讀檔）
         ├─ updateButton：MenuBarIconKey 變了才設圖 <── 外觀 KVO（0.5 秒去抖）
         ├─ updateHUD：activeAlerts 決定外框與告警文字
         └─ abnormalStop.observe：連續兩份快照都成立才通知一次
```

## 3. 核心元件

### 3.1 重畫迴圈（A3）
見 `adr/adr-app-icon-redraw.md`。Core 新增：

```swift
struct MenuBarIconKey: Equatable        // 外觀、告警標記、實際畫出的計時、深淺色、對比、透明度
func menuBarIconKey(_ m: MenuBarModel, dark: Bool, increaseContrast: Bool, reduceTransparency: Bool,
                    showTimer: Bool) -> MenuBarIconKey
let appearanceRedrawMinInterval: Double = 0.5
```

- 待機時深淺色、對比、透明度固定為 false。計時沒畫出來時（`showTimer` 關、或該外觀不顯示計時）計時欄為空字串。

**CPU 上限（使用者 2026-12-26 決定採用的推算值）**

| 情境 | 10 分鐘內累計 CPU 上限 | 換算 |
|---|---|---|
| 待機，選單關著 | 6.0 秒 | 1% |
| 錄製中，浮動視窗顯示、選單關著 | 30.0 秒 | 5% |

- 量法：`ps -o time= -p <選單程序 pid>` 取兩次，間隔 600 秒，相減。用累計時間而不用 `%CPU`，因為後者是衰減平均，抓不準短暫尖峰。量測期間不開選單、不切外觀、電腦不睡眠。
- 依據：現況平均約 52%（intent §1.1）。上限是由「每秒一次、每次 10 毫秒／50 毫秒」推出來的**假設**。超過時先查原因，要放寬得請使用者核准。

### 3.2 快照讀取（C3(b)）
見 `adr/adr-app-snapshot.md`。`Trigger/MenuBarSnapshot.swift`：

- `struct MenuSnapshot`：`seq`（遞增序號）、`status`、`pidAlive`、`jobs`、`settings`、`prefs`、`hasHarness`、`defaultsRoot`、`abnormal`（異常中止的候選，nil＝沒有）。
- `final class MenuSnapshotReader`：背景序列佇列（`.userInitiated`；用更低的等級，轉錄時選單可能反應變慢），結果以 `DispatchQueue.main.async` 交回。
- Core 新增 `struct RefreshGate`：`mutating func request(token: Int? = nil) -> Bool`（true＝現在開始讀）、`mutating func finish() -> (tokens: [Int], again: Bool)`（這一輪可以執行的後續動作、要不要再讀一輪）。閒置時的要求算這一輪，讀取中的要求算下一輪。
- `refresh(then:)`：控制器把後續動作存成 token → closure，`finish()` 回傳哪些 token，就在快照套用之後執行哪些。10 個 `refresh()` 呼叫處逐一的做法見 ADR；要改的是通知的「開始錄製」、`performStop` 與第一份快照之前的 `startRecording`、`recordWindow`。
- 控制器保留最近一份快照；`updateButton`、`updateHUD`、`checkObscured`、`notify`、會議偵測的 `enabled` 都用它。
- 為了行數上限，`trackCompletion` 搬到 `MenuBar+Notifications.swift`。圖示遮擋檢查不能搬：`test_t7_fixes.py:61-68` 只看 `MenuBar.swift`。

### 3.3 告警解除（C3(a)）
- 所有顯示都改用 capture 的 `activeAlerts(_:)`：`Core/Trigger.swift:112`（告警中、暫停中標記、收尾中的則數）、`latestAlertMessage`（告警列、toolTip、VoiceOver；移到 Core 才測得到）、`HUD.swift:102`（外框）、`Core/BackgroundFinalize.swift:303`、`bin/record.sh:1132`（`status` 的告警行）。
- 浮動視窗的告警文字：Core 新增 `func hudAlertText(current: String?, warnings: [RecordWarning]) -> String?`。`current` 為 nil 時回 nil；沒有未解除的告警時回 nil；其餘回最新一則未解除告警的 40 字截斷。
- 新告警的判定 `newAlertWarnings` 不變：它只比 `t` 與 `kind`，填上 `clearedAt` 不會變成新告警；再次無聲是新的一筆，會再通知。讀到時就已解除的新告警，只發通知、不展開浮動視窗。

### 3.4 接手收尾（B2）
- `abnormalStopSession`（Core）與 `abnormal_stop_session`（`bin/record.sh:1202`）的 phase 條件由 `stopping` 放寬為 `stopping` 或 `recording`，其他條件不變。
- 現在只在選單啟動時檢查一次（`MenuBar.swift:169`）。選單通常一直開著，只放寬條件的話，錄到一半消失時仍不會有通知，G7 不成立。所以每份快照也檢查：連續兩份都成立才通知，同一 `runId` 在同一次執行只通知一次。
- 要兩份的理由：讀狀態檔與查程序之間有空檔，正常結束時可能剛好讀到舊狀態。
- Core 新增 `struct AbnormalStopWatch`：`mutating func observe(runId: String?, seq: Int) -> Bool`（同一個 `seq` 重複觀察不多算）、`mutating func markNotified(_ runId: String)`（啟動檢查已通知時用）。
- 段落是否待收尾要讀場次目錄，所以只在 phase 符合且程序已不在時才查，而且在背景佇列做。

### 3.5 通知文字（A4、C1）
- Core 新增 `enum PrepNotice: String { case noMeetingAudio = "no_meeting_audio", noSpeech = "no_speech" }` 與 `func prepNotice(pipelineState: Data?, runId: String) -> PrepNotice?`；`prepNotification` 加有預設值的參數 `notice: PrepNotice? = nil`，既有測試不受影響。字面見 spec A4-1、A4-2。
- 無聲告警的秒數取自 `silenceAlertSeconds`，不再寫死。

## 4. 擴展與取捨

- 快照每秒重讀全部檔案，沒有做差異讀取：檔案都很小，換取簡單。放棄的是待機時的零讀檔。
- 不改 `Core/Settings.swift`、浮動視窗的外觀，也不改自動展開 8 秒。
- 接手只看共用狀態檔：中斷之後若又開了下一場，狀態檔已換成新的一場，不帶參數就接不到，要帶場次參數。這是既有限制，本次不改。
