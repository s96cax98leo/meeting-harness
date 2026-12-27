# design：capture（錄製程序、開錄前檢查與視窗排序）

- 上游：`../../intent.md`、`../../outline.md`。取捨另見 `adr/adr-rf-sleep-switch.md`、`adr/adr-rf-failed-start.md`。
- Swift 路徑省略 `tools/MeetingRecorder/Sources/`；`MR`＝`specs/meeting-record/spec.md`；行號以 `5b7fd6e` 為準。

## 1. 系統設計（功能層）

**判斷：功能層。** 沒有新服務、新資料儲存、跨機器呼叫或流量需求，全部在本機一個錄製程序內，所以不做系統層的容量規劃。

### 1.1 用例、限制與假設

- 用例：錄製中闔蓋再打開（B1）；開錄失敗（B2）；長時間沒聲音與恢復（C1、C3a）；藍牙裝置短暫開不起來（C2）；選視窗（C4）。
- 限制：
  - `RecordingSession.swift` 913／1000 行、`_record_finalize.py` 1276／1300 行，新程式放別的檔。
  - 部署目標 macOS 15.0（`build.sh:28`）。
  - `WindowListRow` 恰 15 個鍵（`WindowListTests.swift:299`），不能加欄位。
  - `PreflightRunner.swift` 的提示秒數必須是字串原文，不能用插值（`test_static_rules.py:276-279`）。
- 數字：

| 數字 | 出處 |
|---|---|
| 無聲門檻 180 秒 | 使用者決定 Q1、Q7 |
| 睡眠判定：兩個時鐘的差變大 ≥ 0.5 秒 | 假設：醒著時差值不變，0.5 秒只為避開讀取誤差 |
| 聲音時間戳落後 > 1.0 秒才補正 | 假設：平時送達只晚幾十毫秒（`RecordingSession+Monitor.swift:42`）；兩軌實際少了約 11 與 16 秒 |
| 音訊檢查最多試 3 次，間隔 2 秒、4 秒 | 2 秒沿用正式開錄的重試間隔（`RecordingSession.swift:36`）；4 秒是假設。已知的一例是 33 秒內手動再按就成功，不保證 6 秒內一定恢復 |
| 查「誰在播放」最多等 1 秒 | 假設：本機實測 41 個音訊程序共 0.09 秒 |

### 1.2 高階流程

```
SCStream ─sample─> [是採用中的 stream？] ─> q ─> [睡過嗎？] ─> [聲音時間戳補正] ─> SegmentScheduler ─> SegmentWriter
                     B2：不是就略過              B1：換段＋紀錄＋通知
0.5 秒計時器 ─> [睡過嗎？] ─> 音量時段 ─> SilenceAlarm ─> 告警／解除 ─> record.status.json ─> 選單 app
開錄前檢查 ─> 音訊擷取，失敗就重試（C2）
視窗清單 ─> Core Audio 查誰在播放（C4）─> buildWindowRows 排序 ─> windows、選單、互動選單
```

### 1.3 核心元件

判斷放 `Core/`（可單元測試），系統呼叫放 `Capture/`。

| 元件 | 位置 | 做什麼 |
|---|---|---|
| `SleepClock`、`SleepLedger`、`AudioLagCorrector`、`retimedAudioSample`、`sleepNotificationText` | `Core/SleepWatch.swift`（新） | 睡了多久、哪些睡眠還沒記錄、聲音時間戳要補幾秒、改時間戳、通知文字 |
| `RecordingSession+Sleep.swift`（新） | `Capture/` | 讀兩個時鐘、送事件給排程器、寫 `sleepEvents` 與 log、發通知 |
| `SegmentScheduler` 的 `.wake(at:)` | `Core/` | 記住 D，下一個 `start ≥ D` 的 sample 以 `.sleep` 開新段 |
| `SilenceAlarm` | `Core/Detectors.swift` | 包住 `SilenceDetector`，回傳「告警」或「解除」 |
| `activeAlerts`、`clearingWarnings` | `Core/Records.swift` | 哪些告警還沒解除、把某一類標成已解除 |
| `probeRetryDelay` | `Core/Preflight.swift` | 第 n 次失敗後等幾秒，或不再試 |
| `audibleBundleIDs`、`outermostAppPath` | `Core/AudibleApps.swift`（新）＋`Capture/AudioProcesses.swift`（新） | 查正在播放的程序、對回所屬 app |

### 1.4 取捨

| 取捨 | 選了 | 放棄了 |
|---|---|---|
| 睡眠偵測與對齊 | 兩個時鐘比對＋換段＋時間戳補正（ADR） | 入睡當下的紀錄；擷取死掉時自動重開 |
| 開錄失敗的殘段 | 開錄成功後才收 sample（ADR） | 成功回報前的零星 sample |
| 無聲告警何時解除 | 只有聲音恢復才解除 | 按暫停或靜音時立刻清掉告警 |
| 音訊檢查重試 | 固定 3 次 | 一直等到裝置好；最後仍失敗時，結果比現在晚 6 秒以上才出現 |
| 誰在播放 | 以 app 為單位 | 分辨同一個 Chrome 的哪個視窗有聲音 |

## 2. 各項做法

### 2.1 B1 睡眠後換段

1. `q` 上處理每個 sample 之前、以及每 0.5 秒的 `closeLevels`，各呼叫一次 `noticeSleep()`：以 `SleepClock` 比對兩個時鐘，差變大 ≥ 0.5 秒就是睡過，得到睡眠秒數與當下的錄製時鐘 D。
2. 立刻寫 log，記進 `SleepLedger`，再送 `.wake(at: D)` 給排程器。
3. 排程器遇到 `start ≥ D` 的 sample 時開新段，原因 `.sleep`，邊界＝該 sample 的起點；優先於格式變更、輸出裝置變更與定期換段，但排在寫檔失敗與繼續錄製之後（這兩種本來就要開新段）。任何原因開的新段只要邊界 ≥ D，就清掉 `wakePoint`，不會再多換一段。還沒開段又再睡一次時，D 取較晚的，秒數累加，只換一次段。
4. `startNewSegment` 每次開段都呼叫 `SleepLedger.take(segmentStartedAt:)`；有回傳就寫一筆 `sleepEvents` 並發通知。所以因別的原因（例如寫檔失敗）開的段也會記錄與通知，而且只有一次。
5. 每一路聲音醒後的第一個 sample，若「送達時刻 − 結束時間戳」> 1.0 秒，之後都補上這個差（扣掉睡前平時的延遲）。補正後若變成超前 0.5 秒以上，代表時間戳自己恢復了，補正歸零。
6. 暫停中睡眠：只寫 log。那段本來就不錄，繼續時會開新段，不另記錄、不通知。停止中睡眠也只寫 log。
7. 醒後沒有開成新段就停止：`drainWriters` 呼叫 `SleepLedger.takeAtStop()`，補一筆 `segmentStartedAt` 為 null 的 `sleepEvents`，**也發通知**，內文改為「醒來後到停止前也沒有新的內容」。理由：使用者決定（Q5）是少了一段就通知，沒有限定要換段成功。捨棄錄製時不補、不通知。

通知由錄製程序自己發，不寫進 `warnings`，所以不會讓選單列一直維持告警。`Notifier.post` 最多會等 3 秒，不能在 `q` 上呼叫。

### 2.2 收尾與驗收工具

- `gapStats` 照原公式算，睡眠造成的空隙照實寫進去，不扣除。
- 要修一處：某段完全沒有聲音時，`write_manifest` 目前會跳過它，把前後兩段當成相鄰，空隙多算一整段。B1 的「到段尾沒聲音」會走到這裡。改成只算相鄰段落，沒有聲音長度的那段不算它後面的空隙，與 `e2e_check.py` 的 `c_gap` 一致。這會改變 `boundaries` 的筆數與 `max`、`total`，而且不限於睡過的場次，所以列為 MR §3.2、§3.11 的 delta（spec §5）。
- 修正在 `bin/lib/_finalize_state.py`；`_record_finalize.py` 不改。

### 2.3 C1、C3(a) 無聲告警與解除

- `silenceAlertSeconds = 180` 是唯一來源。
- 現行程式把時段的「結束」時刻餵給偵測器，所以要多等 0.5 秒才觸發。`SilenceAlarm` 改以時段數計算：第 360 個 0.5 秒時段（剛好 180 秒）觸發，第 358 個（179 秒）不觸發。
- 告警後遇到第一個 ≥ -60 dBFS 的時段就解除：同類、還沒解除的那筆 `RecordWarning` 填入 `clearedAt`。
- 暫停、繼續、麥克風靜音、取消靜音：都不算聲音恢復，不解除，但安靜秒數重新計算。告警還沒解除時，不再加一筆新的。
- 「從開錄起就沒有聲音」不必另外處理：沒有聲音的時段記為 -∞，照樣計入。
- `PreflightRunner.swift` 的兩處提示維持字串原文「180 秒」，由測試核對它與 `silenceAlertSeconds` 相等。

### 2.4 C2 音訊檢查重試

- 重試放在兩段檢查共用的 `ProbeMeter.capture`。每次失敗都寫一行 log：第幾次、domain、code、輸入與輸出裝置。
- 使用者拒絕螢幕錄製權限（`SCStreamError.userDeclined`）時不重試，再試也不會變。
- 三次都失敗時，照舊是第 5 項失敗、結束碼 4、訊息字面不變。

### 2.5 C4 有聲音的 app 排前面

- 以 Core Audio 的 `kAudioHardwarePropertyProcessObjectList` 列出音訊程序，取 `kAudioProcessPropertyIsRunningOutput` 為 1 的。只讀、不錄音。
- 對回 app 的方法：由 pid 取執行檔路徑，找最外層的 `.app`，讀它的 bundle ID；同時保留 Core Audio 自己回報的 bundle ID。2026-12-26 本機實測：Chrome 播放中的程序回報 `com.google.Chrome.helper`，最外層 app 是 `com.google.Chrome`。
- 排序：**有聲音 → ★ → 前景 → 面積 → windowID**。後四項是現有順序。
- 查不到、逾時 1 秒或沒有任何程序在播放：完全照現有順序。
- `windows`、選單的「錄其他視窗」、`meeting record` 的互動選單讀的是同一份輸出，順序一致。互動選單按 Enter 的預設仍是第一個 ★ 列；`quick-start` 只看 ★ 的數量，不受影響。
- 首次引導的試錄在沒有 ★ 時取第一個看得到的視窗（`Trigger/Onboarding.swift:551`），以後會優先取到有聲音的，可以接受。
