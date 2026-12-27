# ADR：選單例行更新不在主執行緒讀檔（C3(b)）

- 狀態：已採用（閘門 2，使用者 2026-12-26 核准）
- 日期：2026-12-26；同日依設計審查修正 `refresh()` 呼叫處的做法
- 範圍：`Trigger/MenuBar.swift`、`Trigger/MenuBarSnapshot.swift`（新）、`Trigger/MenuBar+HUD.swift`、`Trigger/MenuBar+Notifications.swift`、`Core/Trigger.swift`、`Core/Control.swift`

## 背景

- 每秒的 `refresh` 在主執行緒讀狀態檔、`record.pid`、每場狀態檔、`menubar.prefs.json`、`record.defaults.json`、`menubar.settings.json`（`Trigger/MenuBar.swift:249-272,312,318,338,385,941`；`MenuBar+HUD.swift:22`）。選單展開時另外每 0.5 秒讀一次（`:240-244`），會議偵測每 3 秒讀一次（`:200-203`），圖示遮擋檢查每 5 秒讀一次（`:885`）。
- 限制一：`tests/record/test_r3x_app_static.py:209-217` 要求名為 `refresh` 的函式本體同時含 `loadBackgroundJobs(`、`menuBarModel(`、`applyBackgroundFinalize(` 與 `startItem.isEnabled` 的指定式；不得改這支測試。它只看第一個同名函式，所以 `refresh` 不能拆成多個同名的。
- 限制二：`MenuBar.swift` 994 行，上限 1000。
- 限制三：顯示內容要與現在相同（intent G10(b)）。
- 限制四：現在的 `refresh()` 是同步的，回來時 `model` 已是最新。至少一個呼叫處靠這一點：會議偵測通知的「開始錄製」先呼叫 `refresh()`，下一行就讀 `model.canStart`（`MenuBar+Notifications.swift:69-70`）。

## 選項

| 選項 | 做法 | 放棄了什麼 |
|---|---|---|
| A. **背景讀成一份快照，再回主執行緒套用** | 一條序列佇列讀完所有檔，主執行緒只用快照 | 畫面比檔案晚一次讀檔的時間；`refresh()` 回來時畫面還沒更新 |
| B. 主執行緒快取，檔案修改時間變了才重讀 | 改動小 | 仍在主執行緒查檔案並讀檔；錄製中狀態檔一直變，等於沒改善，也不符 G10(b) 字面 |
| C. 用檔案系統事件通知，有變才讀 | 待機幾乎不讀檔 | 原子換檔後要重新掛監看，還要處理檔案不存在；「程序還在不在」沒有檔案事件，仍需輪詢 |

採 A 之後，需要最新結果的呼叫端有兩種做法：

| 選項 | 做法 | 放棄了什麼 |
|---|---|---|
| A1. **`refresh(then:)`**：讀完並套用後才執行後續動作 | 後續動作只看「要求之後才開始讀」的那份快照 | 動作晚一次讀檔的時間 |
| A2. 在主執行緒另外同步讀一份 | 改動小 | 背景可能還有一份較舊的快照稍後才套用，新舊倒序會讓舊告警被當成新告警 |

## 決定

採 **A**，需要結果的呼叫端採 **A1**。
1. `refresh(_ snapshot: MenuSnapshot? = nil, then: (() -> Void)? = nil)`，只有這一個函式。沒帶快照時請讀取器去讀，讀完在主執行緒帶快照再呼叫一次；帶快照時照現行邏輯更新畫面。本體不必重新縮排。
2. `loadBackgroundJobs(` 寫在交給讀取器的 closure 裡。它在 `refresh` 本體內（限制一成立），執行時在背景佇列。
3. 同時只讀一份：讀取中再有人要求，只記一次、讀完再讀一輪（Core 的 `RefreshGate`）。所以不會堆積，快照也不會倒序。
4. `then` 只在「要求之後才開始讀」的快照套用完才執行。要求時已經在讀的那一份不算，要等下一輪；對應關係由 `RefreshGate` 的 token 管，才能單元測試。
5. 每份快照有遞增的 `seq`。同一份快照可以重複套用；異常中止的「連續兩份」以 `seq` 計，重複套用不算第二份。

### `refresh()` 呼叫處盤點

以 `grep -rnE "refresh\b" Sources/Trigger` 找出，控制器的呼叫共 10 處；`HUD.swift:369` 的 `panel.refresh()` 是另一個函式，不受影響。

| 呼叫處 | 呼叫後有沒有馬上讀 `model`／`status` | 做法 |
|---|---|---|
| `MenuBar.swift:170`（`setup`） | 沒有。之後的偵測 closure 是日後才執行 | 不改。第一份快照到之前的保護見下 |
| `MenuBar.swift:172`（每秒計時器） | 沒有 | 不改 |
| `MenuBar.swift:221`（`menuWillOpen`） | 沒有；`startMeterTimer` 0.5 秒後才第一次觸發 | 不改。選單先顯示上一份快照，讀完更新 |
| `MenuBar.swift:745`（`performStop`） | 沒有，但靠它**立刻**顯示「收尾中」並讓 `canStop` 變 false（MR §4.11.7）；晚了，連按兩下會再送一次停止 | 設好 `stopRequestedRunId` 後，先以最近一份快照套用一次（不讀檔），再呼叫 `refresh()` |
| `MenuBar.swift:781`（`cancelFinalize`） | 沒有 | 不改 |
| `MenuBar.swift:844`（`cancelBackgroundFinalize`） | 沒有 | 不改 |
| `MenuBar+HUD.swift:12`（`showHUDForThisRun`） | 沒有；浮動視窗晚一次讀檔的時間才出現 | 不改 |
| `MenuBar+Notifications.swift:69`（通知的「開始錄製」） | **有**，下一行讀 `model.canStart` | 改成 `refresh(then:)`，在 closure 內判斷並開錄 |
| `MenuBar+SaveTo.swift:39`（`chooseRoot`） | 沒有；設定已先寫檔，之後才開始的那一輪一定讀得到 | 不改 |
| `MenuBar+SaveTo.swift:45`（`pickRootFolder`） | 沒有；同上 | 不改 |

第一份快照套用之前，`model` 是待機的初始值，不能拿來決定要不要開錄：
- `startRecording` 改成等第一份快照，再以 `refresh(then:)` 重新判斷 `canStart`；`recordWindow` 直接不動作。
- 會議偵測的 `enabled` 在沒有快照時回 false，不會誤問「錄這個會議？」。

## 後果

- 使用者主動操作（停止、取消收尾、暫停、開錄、開設定視窗）仍在按下時同步讀最新檔案來決定能不能做，不用快照；這些不是例行更新。
- 第一份快照到之前先畫待機圖示。
- 選單展開時的音量條改成每 0.5 秒呼叫 `refresh()`。
- MR §4.11.9「開選單時立即 refresh」的意思變成：立即去讀，讀完就更新。
- 以後新增的呼叫也不得在 `refresh()` 之後直接讀 `model` 或 `status`，由靜態測試守住（spec C3-13）。
