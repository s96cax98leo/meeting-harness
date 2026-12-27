# design：recorder-fixes（總覽）

- **系統設計判斷：功能層。** 只修改既有的本機程式，沒有新服務、跨機器呼叫或流量需求；新增的只有一個本機 Python 環境與幾個選用的狀態欄位。三個子計劃的判斷相同，所以不做系統層的容量粗估。
- 上游：`intent.md`（閘門 1 已核准）、`outline.md`。狀態：閘門 2 已核准（使用者 2026-12-26，`01aef15`）。
- 本檔只寫跨子計劃的部分，各項做法見子計劃：

| 子計劃 | 項 | 文件 |
|---|---|---|
| `pipeline` | A1、A2、A5、A4 的前處理端 | [design](sub/pipeline/design.md)、[spec](sub/pipeline/spec.md)、[plan](sub/pipeline/plan.md) |
| `capture` | B1、C2、C4、C1 的門檻、C3(a) 的資料、B2 的殘段 | [design](sub/capture/design.md)、[spec](sub/capture/spec.md)、[plan](sub/capture/plan.md) |
| `app` | A3、C3、C1 與 A4 的文字、B2 的接手、使用說明 | [design](sub/app/design.md)、[spec](sub/app/spec.md)、[plan](sub/app/plan.md) |

## 1. 整體流程

```
錄製程序（capture）
  ├─ manifest.json.segments ─────────> 增量轉錄 worker（pipeline）
  ├─ record.status.json warnings[].clearedAt ─> 選單、浮動視窗、CLI status（app）
  └─ 睡眠：換段、sleepEvents、自己發通知（不進 warnings）
停止錄製 ─> 收尾 ─> meeting.sh prep（pipeline）─> .pipeline-state.json prep.notice ─> 完成通知（app）
錄製程序消失 ─> 選單通知或 meeting record finish 接手（app）─> 收尾
```

## 2. 介面核對結果

| 介面 | 提供 → 使用 | 結果 |
|---|---|---|
| `silenceAlertSeconds: Double = 180` | `capture` → `app` | 一致 |
| `RecordWarning.clearedAt: Double?`、`activeAlerts(_:)` | `capture` → `app` | 名稱、參數、回傳型別一致。CLI 是另一種語言，在 `record.sh` 依同一規則重寫（app C3-8） |
| `prep.notice` | `pipeline` → `app` | 值一致。大綱原本漏寫「沒有人聲」這個前提，已修正 |
| 安裝指令 `python3 bin/lib/_asr_env.py install` | `pipeline` → `app` | 一致，README 引用同一字串 |
| `manifest.json.segments` | `capture` → `pipeline` | 意義不變；睡眠只是多一段較短的段落 |
| 錄製程序是否還在 | `app`、`pipeline` 各自判斷 | 原本有落差，已修正，見下 |

彙整時修正的落差：
1. **接手後的場次可能一直等。** 接手收尾不改共用狀態檔，phase 會停在 `recording`；而 pipeline P4.6 寫「錄製仍在進行時不得放棄等待」。若只看 phase，worker 卡住時這種場次的前處理會無限等下去。P4.6 已改為沿用 `recording_phase()`，pid 不在就算停止。
2. **「15 秒」的檢查跨了兩個平行子任務。** capture C-4.3.5 原本要求整個 `Sources/Capture/` 都沒有「15 秒」，但那些檔分屬 `capture-session` 與 `capture-preflight`，任一個先做完都過不了。已拆成兩支測試。
3. **暫停不是獨立的 phase。** app B2-2 把 `paused` 列為「回 2」，容易誤解成暫停中消失不接手。實際上暫停中的 phase 仍是 `recording`，會接手；已補說明。

審查後修正的落差（2026-12-26）：
1. **`refresh()` 變成非同步，呼叫端卻照同步使用。** 會議偵測通知的「開始錄製」呼叫 `refresh()` 後馬上讀 `model.canStart`，會讀到上一份快照。已盤點全部 10 個呼叫處，並加上 `refresh(then:)`（[快照 ADR](sub/app/adr/adr-app-snapshot.md)）。
2. **睡眠紀錄只涵蓋「因睡眠開新段」。** 改由 Core 的 `SleepLedger` 統一處理換段、別的原因開段與直接停止三種情況（capture design §2.1）。
3. **不做講者分離的場次沒有定義「沒有人聲」。** 改以「引擎成功但沒有文字」判斷（pipeline spec §2.2）。

另外核對過、沒有問題的一點：音訊檢查重試後，兩段檢查最久約 32 秒（每段 3 次、每次約 3.2 秒，加等待 6 秒；以讀碼估算），低於 CLI 等待開錄的 120 秒上限（`bin/record.sh:515`）。

## 3. 檔案所有權

- 三個子計劃的檔案沒有重疊，完整清單在 `plan.md` §1。
- 大綱列為可擁有、但規劃後確定不改的檔：`Sources/main.swift`（C4 的查詢與排序都在 `WindowSource.swift`）、`config.json`、`bin/setup-diarize.sh`、`bin/_record_finalize.py`、`bin/lib/_finalize_media.py`、`bin/lib/_finalize_sync.py`、`Capture/RecordingSession+AsrWorker.swift`。沒有子任務擁有它們；要改就先回報。

## 4. 取捨（ADR）

| ADR | 決定 | 放棄了什麼 |
|---|---|---|
| [轉錄環境](sub/pipeline/adr/adr-rf-asr-env.md) | 專用環境；還沒安裝時退回 `PYTHONNOUSERSITE` 隔離 | 要安裝一次、約 1.1 GB；套件更新要走 PR |
| [睡眠換段](sub/capture/adr/adr-rf-sleep-switch.md) | 比對兩個時鐘，換段並補正聲音時間戳 | 入睡當下的紀錄；擷取死掉時自動重開 |
| [開錄失敗](sub/capture/adr/adr-rf-failed-start.md) | 開錄成功後才收 sample | 成功回報前的零星 sample |
| [圖示重畫](sub/app/adr/adr-app-icon-redraw.md) | 內容沒變就不設圖，再加 0.5 秒去抖 | 連續切換外觀時最慢 1 秒才跟上 |
| [快照讀檔](sub/app/adr/adr-app-snapshot.md) | 背景讀成一份快照再套用；要用結果的呼叫端改用 `refresh(then:)` | 畫面比檔案晚一次讀檔的時間 |
