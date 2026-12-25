# ADR：選單例行更新不在主執行緒讀檔（C3(b)）

- 狀態：提議，待閘門 2 核准
- 日期：2026-12-26
- 範圍：`Trigger/MenuBar.swift`、`Trigger/MenuBarSnapshot.swift`（新）、`Trigger/MenuBar+HUD.swift`、`Core/Trigger.swift`

## 背景

- 每秒的 `refresh` 在主執行緒讀狀態檔、`record.pid`、每場狀態檔、`menubar.prefs.json`、`record.defaults.json`、`menubar.settings.json`（`Trigger/MenuBar.swift:249-272,312,318,338,385,941`；`MenuBar+HUD.swift:22`）。選單展開時另外每 0.5 秒讀一次（`:240-244`），會議偵測每 3 秒讀一次（`:200-203`），圖示遮擋檢查每 5 秒讀一次（`:885`）。
- 限制一：`tests/record/test_r3x_app_static.py:209-217` 要求名為 `refresh` 的函式本體同時含 `loadBackgroundJobs(`、`menuBarModel(`、`applyBackgroundFinalize(` 與 `startItem.isEnabled` 的指定式；不得改這支測試。
- 限制二：`MenuBar.swift` 994 行，上限 1000。
- 限制三：顯示內容要與現在相同（intent G10(b)）。

## 選項

| 選項 | 做法 | 放棄了什麼 |
|---|---|---|
| A. **背景讀成一份快照，再回主執行緒套用** | 一條序列佇列讀完所有檔，主執行緒只用快照 | 畫面比檔案晚一次讀檔的時間；`refresh()` 回來時畫面還沒更新 |
| B. 主執行緒快取，檔案修改時間變了才重讀 | 改動小 | 仍在主執行緒查檔案並讀檔；錄製中狀態檔一直變，等於沒改善，也不符 G10(b) 字面 |
| C. 用檔案系統事件通知，有變才讀 | 待機幾乎不讀檔 | 原子換檔後要重新掛監看，還要處理檔案不存在；「程序還在不在」沒有檔案事件，仍需輪詢 |

## 決定

採 **A**。
1. `refresh(_ snapshot: MenuSnapshot? = nil)`：沒帶快照時請讀取器去讀，讀完在主執行緒帶快照再呼叫一次；帶快照時照現行邏輯更新畫面。既有的 `refresh()` 呼叫都不用改，本體也不必重新縮排。
2. `loadBackgroundJobs(` 寫在交給讀取器的 closure 裡。它在 `refresh` 本體內（限制一成立），執行時在背景佇列。
3. 同時只讀一份：讀取中再有人要求，只記一次、讀完再讀一輪（Core 的 `RefreshGate`）。所以不會堆積，快照也不會倒序；倒序會讓舊告警被當成新告警而重複通知。

## 後果

- 使用者主動操作（停止、取消收尾、暫停、開錄、開設定視窗）仍在按下時同步讀最新檔案，不用快照；這些不是例行更新。
- 第一份快照到之前先畫待機圖示。
- 選單展開時的音量條改成每 0.5 秒呼叫 `refresh()`。
- MR §4.11.9「開選單時立即 refresh」的意思變成：立即去讀，讀完就更新。
