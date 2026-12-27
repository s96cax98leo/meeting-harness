# spec：capture（錄製程序、開錄前檢查與視窗排序）

- 上游：`../../intent.md`（閘門 1 已核准）、`../../outline.md`、`design.md`、`adr/`。狀態：閘門 2 已核准（使用者 2026-12-26，`01aef15`）；之後的修訂見 §6。
- Swift 路徑省略 `tools/MeetingRecorder/Sources/`；`MR`＝`specs/meeting-record/spec.md`，`MS`＝`specs/meeting-speed/spec.md`；行號以 `5b7fd6e` 為準。
- 條號加前綴 `C-`，避免與另外兩個子計劃撞號。B1、B2、C1–C4 是 intent 的引用代號，不是任務編號。
- 測試欄：`swift:` 指 `tools/MeetingRecorder/Tests/RFCaptureTests.swift` 的函式；`static`、`e2e`、`finalize` 指 `tests/record/test_rf_capture_static.py`、`test_rf_capture_e2e.py`、`test_rf_capture_finalize.py`。

## 1. 範圍

- 做：B1、B2 的開錄失敗殘段、C1 的門檻與錄製端文字、C2、C3(a) 的「已解除」資料、C4。
- 不做：選單列與浮動視窗的呈現、`finish` 接手（`app`）；防止闔蓋睡眠；修補舊場次；分辨同一個 Chrome 的哪個視窗有聲音。

## 2. 影響系統

| 系統 | 影響 |
|---|---|
| 錄製程序 | 睡眠換段、無聲告警 180 秒與解除、開錄成功後才收 sample |
| 開錄前檢查 | 音訊擷取最多試 3 次；最後仍失敗時晚 6 秒以上才回報 |
| `windows` 與所有視窗清單 | 只有順序會變；鍵、文字、結束碼不變 |
| 收尾 | `gapStats` 遇到沒有聲音的段落時不再多算 |
| `app` 子計劃 | 使用 §3.1、§3.2 的介面 |
| `pipeline` 子計劃 | 睡眠後多一段，`manifest.json.segments` 的欄位意義不變 |

## 3. 介面

### 3.1 給 `app` 的 Swift 介面（名稱照大綱 §3）

```swift
// Core/Detectors.swift
let silenceAlertSeconds: Double = 180
enum SilenceTransition: Equatable { case none, alert, cleared }
struct SilenceAlarm {                         // 每個 0.5 秒時段餵一次
    private(set) var active: Bool             // 已告警、還沒解除
    init(thresholdDBFS: Double, seconds: Double, windowSeconds: Double)
    mutating func feed(dbfs: Double) -> SilenceTransition
    mutating func reset()                     // 只重算安靜秒數，active 不變
}
func silenceAlertMessage(source: AudioSource) -> String   // 秒數取自 silenceAlertSeconds

// Core/Records.swift
struct RecordWarning { let t; let kind; let message; var clearedAt: Double? = nil }   // nil 時省略鍵
func activeAlerts(_ warnings: [RecordWarning]) -> [RecordWarning]                      // 告警類且 clearedAt 為 nil，順序不變
func clearingWarnings(_ warnings: [RecordWarning], kind: WarningKind, at t: Double) -> [RecordWarning]
```

### 3.2 檔案欄位

- `record.status.json` 的 `warnings[]`：多一個選用鍵 `clearedAt`（錄製時鐘秒數）。只有 `silence_system`、`silence_mic` 會有。
- `record.meta.json`：多一個選用鍵 `sleepEvents`，沒睡過就沒有這個鍵。每筆恰有 4 個鍵：

| 鍵 | 意義 |
|---|---|
| `t` | 發現睡眠那一刻的錄製時鐘 D（秒，小數 3 位） |
| `sleepSeconds` | 睡了幾秒（小數 1 位；換段前睡多次就累加） |
| `wallClock` | 發現時的牆鐘時間（ISO 8601） |
| `segmentStartedAt` | 醒後新段的 `startedAt`（不論換段原因）；到停止都沒有開新段就寫 null |

### 3.3 其他 Core 名稱

```swift
// Core/SleepWatch.swift
let sleepMinSeconds: Double = 0.5
let audioLagThresholdSeconds: Double = 1.0
struct SleepClock { mutating func observe(host: Double, continuous: Double) -> Double? }   // 回睡眠秒數；沒睡回 nil
struct AudioLagCorrector {
    mutating func wake(at d: Double)
    mutating func offset(_ s: AudioSource, end: Double, arrival: Double) -> Double         // 要加到時間戳的秒數
}
let audioHoldMaxSeconds: Double = 2.0
struct AudioHold<Item> { wake(at:)、feed(…) -> [Ready]、release(_:)、expired(_:now:) }       // 還分不清的聲音先留著（C-4.1.21）
func retimedAudioSample(_ sb: CMSampleBuffer, by seconds: Double) -> CMSampleBuffer?
func sleepNotificationText(seconds: Double, resumed: Bool) -> (title: String, body: String)   // resumed：醒後有開新段
struct SleepLedger {                              // 還沒寫進 sleepEvents 的睡眠；多次睡眠合併成一筆
    mutating func add(at d: Double, seconds: Double, wallClock: String)                    // d、wallClock 取最後一次，秒數累加
    mutating func take(segmentStartedAt: Double) -> SleepEvent?                            // 段起點 ≥ d 才回，回了就清空
    mutating func takeAtStop() -> SleepEvent?                                              // segmentStartedAt 為 nil，回了就清空
}
struct SleepEvent: Codable, Equatable { t, sleepSeconds, wallClock, segmentStartedAt: Double? }   // 放 Core/Records.swift

// Core/Segments.swift：SwitchReason 在最後加 case sleep
// Core/SegmentScheduler.swift：SchedulerEvent 加 case wake(at: Double)；加 private(set) var wakePoint: Double?
// Core/Preflight.swift
func probeRetryDelay(afterFailure n: Int) -> Double?     // 1 → 2、2 → 4、其他 → nil
// Core/AudibleApps.swift
struct AudioProcessInfo: Equatable { var bundleID: String?; var executablePath: String?; var runningOutput: Bool }
func outermostAppPath(_ executablePath: String) -> String?
func audibleBundleIDs(_ processes: [AudioProcessInfo], bundleIDOfApp: (String) -> String?) -> Set<String>
// Core/WindowList.swift：buildWindowRows 最後加參數 audible: Set<String> = []
```

## 4. 驗收條件

### 4.1 B1 睡眠後換段

| 條號 | 驗收（EARS） | 測試 |
|---|---|---|
| C-4.1.1 | 當兩個時鐘的差比上一次大 ≥ 0.5 秒時，`SleepClock.observe` 應回增加的秒數（例：差由 0 變 22.0 → 回 22.0）；第一次呼叫、差不變或只增加 0.4 秒時應回 nil。 | `swift:testRFSleepClock` |
| C-4.1.2 | 當排程器收到 `.wake(at: D)` 後，第一個 `start ≥ D` 的 sample 應開新段，原因 `.sleep`、邊界＝該 sample 的 `start`（還有先留著的聲音時，提早到最早那個的起點，但不早於 D；C-4.1.21）；`start < D` 的 sample 應照舊寫進目前段、不換段。 | `swift:testRFSchedulerWake` |
| C-4.1.3 | 若 `.wake` 後的第一個 sample 同時符合定期換段或格式變更，系統應只開一段，原因 `.sleep`；下一個定期邊界應為新段起點 ＋ 60 秒。 | `swift:testRFSchedulerWakePriority` |
| C-4.1.4 | 當換段前又收到第二個 `.wake` 時，應以較晚的 D 為準且只換一次段；暫停中、等待繼續或已停止時收到 `.wake`，應不產生動作、`wakePoint` 維持 nil。 | `swift:testRFSchedulerWakeMergeAndPause` |
| C-4.1.5 | `SwitchReason.allCases` 應恰為 `[.first, .periodic, .formatChange, .writerFailure, .resume, .outputDeviceChange, .sleep]`，`.sleep` 的 rawValue 為 `sleep`。 | `ControlTests`、`R3SyncTests`（intent §5.2 第 5、6 項） |
| C-4.1.6 | 醒後聲音時間戳落後時（睡前延遲 0.05 秒；醒後 arrival − end＝11.05 秒），`offset` 應回 11.0（±0.01）並持續套用：原始時間戳比上一個早時，從第一個起就補；接著睡前往前走時，單看一個分不清是落後還是壅塞，應在落後穩定 0.3 秒後補，確認前回原本的值（這些聲音的寫檔見 C-4.1.21）。落後 0.8 秒時應回 0；沒有睡過時一律回 0。系統聲音與麥克風應各自計算。 | `swift:testRFAudioLagBehind`、`swift:testRFAudioLagForwardSteady` |
| C-4.1.7 | 醒後聲音晚到但時間戳正確時（情況 a），`offset` 應回 0；壅塞而時間戳正確時，以平時 1.5 倍速以上送完的應回 0，更慢的不保證（§6）；已補正 11.0 秒之後，時間戳自己恢復（補正後超前 ≥ 0.5 秒）時，`offset` 應回到 0。 | `swift:testRFAudioLagRecovers`、`swift:testRFAudioLagShrinkingNotCorrected` |
| C-4.1.8 | `retimedAudioSample(sb, by: 11)` 的 PTS 應晚 11 秒，frame 數、每個 sample 的 duration、格式與資料內容應相同。 | `swift:testRFRetimedAudioSample` |
| C-4.1.9 | 錄製實例應在 sample 進 `ingest` 之前與 `closeLevels` 中都呼叫 `noticeSleep(`；`noticeSleep` 應同時使用 `mach_continuous_time` 與 `mach_absolute_time`。 | `static::SleepStatic.test_notice_sleep_called` |
| C-4.1.10 | 當睡眠後開了新段、且段起點 ≥ D 時，不論換段原因（`.sleep`、`.writerFailure`、`.resume` 等），錄製實例應寫恰一筆 `sleepEvents` 並發恰一則通知。通知文字應為 `sleepNotificationText(seconds:resumed: true)`：標題「錄音中間少了一段」，內文「電腦睡眠約 22 秒，這段時間沒有錄到；醒來後已換新段繼續錄。」；不得含場次名、視窗標題、路徑。 | `swift:testRFSleepNotificationText`、`swift:testRFSleepLedger`；`static::SleepStatic.test_sleep_notification`（`startNewSegment` 對每一種原因都呼叫 `take(segmentStartedAt:`） |
| C-4.1.11 | 睡眠通知不得寫入 `warnings`；`WarningKind` 應維持 8 個 case。`Notifier.post(` 不得在 `q` 上同步呼叫。 | `static::SleepStatic.test_no_new_warning_kind`、`::test_notifier_off_queue` |
| C-4.1.12 | 醒後每一路第一個聲音到達時，系統應寫一行 log，含是哪一路、醒後幾秒到、時間戳落後幾秒、有沒有補正、補正後剩餘落後幾秒（小數 3 位）。 | `static::SleepStatic.test_audio_resume_logged` |
| C-4.1.13 | `sleepEvents` 為 nil 時 `RecordMeta` 的 JSON 不得有該鍵；有值時每筆恰有 §3.2 的 4 個鍵，`segmentStartedAt` 為 nil 時寫 null；沒有該鍵的舊檔應解得回來。 | `swift:testRFSleepEventKeys` |
| C-4.1.14 | 當某段完全沒有聲音長度時，收尾寫出的 `gapStats.boundaries` 應只含相鄰段落的空隙，不得把它前後兩段當成相鄰；其他場次的 `gapStats` 應與修改前相同。 | `finalize::test_silent_segment_not_bridged`、`::test_other_gaps_unchanged`；既有 `test_finalize.py`、`test_r2_finalize.py` |
| C-4.1.15 | 有 `sleepEvents` 且 `segmentStartedAt` 與第 i+1 段的 `startedAt` 相差 < 0.5 秒時：`segment_cadence` 應略過該邊界；`gap` 的 0.5 秒判準應略過該邊界，以及該睡眠段落之後的那個邊界，並在說明寫出略過幾個。`gapStats.max` 仍以全部邊界核對。 | `e2e::test_sleep_boundary_exempt` |
| C-4.1.16 | 沒有 `sleepEvents`、`segmentStartedAt` 差 ≥ 0.5 秒、或 `segmentStartedAt` 為 null（C-4.1.19，醒後沒有新段）時，該筆紀錄不豁免任何邊界（其他筆照 C-4.1.15）：同樣的空隙與間隔應判 FAIL。 | `e2e::test_no_sleep_still_fails` |
| C-4.1.17 | 當錄製中闔蓋約 20 秒再打開、期間兩路都有聲音、再錄 3 分鐘以上時，下列各項應全部成立（要實機；由主 session 在使用者同意後做）：(1) log 有睡眠秒數與兩路聲音的恢復紀錄，兩路的剩餘落後都 < 0.3 秒；(2) `sleepEvents` 有 1 筆，`segmentStartedAt` 等於醒後新段的 `startedAt`；(3) 收到 1 則通知；(4) 對醒後新段與它的下一段，系統聲音、麥克風**各自**的結束時間（該檔該音軌最後一個封包的 `pts_time + duration_time`）與段長（`startedAt_{i+1} − startedAt_i`）相差 < 0.5 秒；(5) 新段開始後 10 秒起，播放時聽看不出錯開；(6) `e2e_check.py` 的 `gap`、`segment_cadence` 為 PASS。只有 (6) 通過不算通過，因為 C-4.1.15 豁免了睡眠段落之後的邊界。`stop_tail` 是已知 FAIL，不列入判定。 | (1)(2) 讀 log 與 `record.meta.json`；(4) 以 `ffprobe -show_entries packet=stream_index,pts_time,duration_time` 只讀時間戳；(3)(5) 人工 |
| C-4.1.18 | 當 `noticeSleep` 發現睡眠時，不論在錄製中、暫停中或停止中，系統應立刻寫一行含「電腦睡眠約 N 秒」與發現時刻 D 的 log，而且寫在送 `.wake` 給排程器之前。暫停中與停止中只寫 log：不寫 `sleepEvents`、不通知。 | `static::SleepStatic.test_sleep_logged_on_detect` |
| C-4.1.19 | 當醒後沒有開成任何新段就停止時，錄製實例應補恰一筆 `segmentStartedAt` 為 null 的 `sleepEvents`，並發恰一則通知：標題同 C-4.1.10，內文「電腦睡眠約 22 秒，這段時間沒有錄到；醒來後到停止前也沒有新的內容。」。捨棄這次錄製時不補、不通知。 | `swift:testRFSleepLedger`、`swift:testRFSleepNotificationText`；`static::SleepStatic.test_ledger_flushed_at_stop`（`drainWriters` 呼叫 `takeAtStop(`） |
| C-4.1.20 | 當 `.wake` 之後的新段因 `.writerFailure` 或 `.resume` 開啟、且邊界 ≥ D 時，原因應維持原本的那一種，`wakePoint` 應清為 nil，不得再因同一次睡眠多換一段。 | `swift:testRFSchedulerWakeClearedByOtherSwitch` |
| C-4.1.21 | 醒後還分不清是落後還是壅塞、而且補正後起點 ≥ D（會進新段）的聲音，應先留著不寫：確認落後就連同確認後的補正值依序寫出，確認時間戳正確，或聲音一直有來、留滿 2 秒仍未確認，就照原本的時間戳寫出。新段第一個聲音與真正時刻相差應 < 0.3 秒（落後 3、11、16 秒，且等了同樣秒數才有聲音）。起點早於 D 的聲音應立刻寫。暫停、停止、又睡著之前，以及不再有聲音滿 2 秒時，留著的都應寫出，不得丟掉；這時還沒確認，最後 0.1 秒落後沒有變小就照落後補正，還在變小就照原本的時間戳。睡醒換段後，在兩路聲音都送到新段之前，舊段應再等，最多 5 秒，早於新段起點而晚到的聲音寫進舊段。還有留著或在等的聲音時，輸出裝置變更應等它們寫完（或等滿）才換段。 | `swift:testRFAudioHold*`、`swift:testRFSchedulerDeviceChangeWaitsForHeldAudio`、`swift:testRFSchedulerPrevAwaitsAudioAfterWake`；`static::SleepStatic.test_held_audio_released`、`test_rf_capture_hold_static` |

### 4.2 B2 開錄失敗不留殘段

| 條號 | 驗收（EARS） | 測試 |
|---|---|---|
| C-4.2.1 | 在 `startCapture()` 成功之前，錄製實例不得把 sample 交給 `onScreen`、`onAudio`、`ingest`；成功之後只處理被採用的那一條 stream。 | `static::StartGateStatic.test_samples_gated` |
| C-4.2.2 | 若兩次 `startCapture()` 都失敗，`tracks/` 不得有 `seg-*.mov`，`manifest.json` 的 `segments` 應為 `[]`，結束碼應為 5。（自動檢查只看程式形狀；實際失敗要實機才造得出來） | `static::StartGateStatic.test_accept_after_start_capture` |
| C-4.2.3 | 當還沒被採用的 stream 回報中斷時，系統應只寫 log、不進停止流程；若它就是隨後被採用的那一條，採用時應補走原本的中斷流程。 | `static::StartGateStatic.test_did_stop_gated`；既有 `test_t7_fixes.py::T7Fixes.test_user_stopped_stream_is_normal_stop` |

### 4.3 C1 180 秒門檻

| 條號 | 驗收（EARS） | 測試 |
|---|---|---|
| C-4.3.1 | `silenceAlertSeconds` 應為 180，且 `Sources/` 只有一處定義；錄製實例的兩個 `SilenceAlarm` 應使用它，`Sources/Capture/` 不得再有 `seconds: 15` 的無聲偵測器。 | `swift:testRFSilenceConstant`；`static::SilenceStatic.test_single_source` |
| C-4.3.2 | 以正式門檻逐段餵 0.5 秒時段：連續 358 個安靜時段（179 秒）應不告警；第 360 個（180 秒）應告警一次；之後繼續安靜不再告警。 | `swift:testRFSilence179And180` |
| C-4.3.3 | 從第 1 個時段起就是 -∞（從頭沒收到聲音）時，應同樣在第 360 個時段告警，不得更早。 | `swift:testRFSilenceFromStart` |
| C-4.3.4 | 重播一串「安靜 100 秒、有聲 0.5 秒」重複 20 次的資料，應告警 0 次。 | `swift:testRFSilenceIntermittent` |
| C-4.3.5 | `silenceAlertMessage` 應含「連續 180 秒」；`PreflightRunner.swift` 第 5、6 項提示應含字串原文「180 秒」，其數字應等於 `silenceAlertSeconds`。`PreflightRunner.swift` 與 `RecordingSession*.swift` 不得再有「15 秒」；兩者的擁有者不同，所以分成兩支測試，整個 `Sources/` 由總覽 4.2.2 檢查。 | `swift:testRFSilenceMessage`；`static::PreflightTextStatic.test_matches_constant`（只看 `PreflightRunner.swift`）；`static::SilenceStatic.test_no_15_seconds`（只看 `RecordingSession*.swift`）；intent §5.2 第 1、2 項 |

### 4.4 C2 音訊檢查重試

| 條號 | 驗收（EARS） | 測試 |
|---|---|---|
| C-4.4.1 | `probeRetryDelay(afterFailure:)` 應：1 → 2.0、2 → 4.0、3 → nil、0 → nil。 | `swift:testRFProbeRetryDelay` |
| C-4.4.2 | 當開錄前的音訊擷取失敗時，系統應依 `probeRetryDelay` 等待、重建 stream 再試，最多 3 次；使用者拒絕權限的錯誤應不重試。 | `static::ProbeStatic.test_retry_loop` |
| C-4.4.3 | 每次失敗應寫一行 log，含第幾次、domain、code、輸入與輸出裝置名稱。 | `static::ProbeStatic.test_error_code_logged` |
| C-4.4.4 | 若三次都失敗，應照舊：第 5 項用 `audioDeviceFailedMessage(…)`、結束碼 4，第 6、12 項記「略過（音訊裝置無法啟動）」。 | 既有 `test_ms_app_static.py::CaptureStatic.test_preflight_device_failed`、`PreflightTests` |

### 4.5 C3(a) 告警解除資料

| 條號 | 驗收（EARS） | 測試 |
|---|---|---|
| C-4.5.1 | 告警後遇到第一個 ≥ -60 dBFS 的時段時，`SilenceAlarm.feed` 應回 `.cleared` 一次；再連續安靜滿 180 秒應再回 `.alert`。沒有告警過時不得回 `.cleared`。 | `swift:testRFSilenceClearedAndAgain` |
| C-4.5.2 | 告警後呼叫 `reset()`，`active` 應維持 true；之後再安靜 180 秒不得再回 `.alert`；之後遇到有聲時段應回 `.cleared`。沒有告警時呼叫 `reset()`，安靜秒數應從 0 重算。 | `swift:testRFSilenceResetKeepsActive` |
| C-4.5.3 | `clearingWarnings` 應只填同一個 `kind`、`clearedAt` 為 nil 的項目，已填的不改；`activeAlerts` 應只回告警類而且沒解除的項目，順序不變。 | `swift:testRFClearingAndActiveAlerts` |
| C-4.5.4 | `clearedAt` 為 nil 時 `RecordWarning` 的 JSON 應恰為 `t`、`kind`、`message` 三鍵；沒有 `clearedAt` 的舊檔應解得回來。 | `swift:testRFWarningKeys` |
| C-4.5.5 | 當 `SilenceAlarm` 回 `.cleared` 時，錄製實例應以 `clearingWarnings` 更新狀態檔並寫一行 log；其他種類的告警不得填 `clearedAt`。 | `static::SilenceStatic.test_clear_written` |

### 4.6 C4 有聲音的排前面

| 條號 | 驗收（EARS） | 測試 |
|---|---|---|
| C-4.6.1 | `buildWindowRows` 給了 `audible` 時，`bundleID` 在其中的列應排在不在其中的列前面；兩組內部各依 ★ → 前景 → 面積 → windowID 排。 | `swift:testRFAudibleFirst` |
| C-4.6.2 | 沒給 `audible`、給空集合或全部視窗都在其中時，順序應與修改前相同；列的內容與 15 個鍵不變。 | `swift:testRFAudibleFallback`；既有 `WindowListTests` |
| C-4.6.3 | `audibleBundleIDs` 應只算 `runningOutput` 為 true 的程序，並回「回報的 bundle ID」與「最外層 app 的 bundle ID」。例：Chrome 的 helper 在播放 → 含 `com.google.Chrome`，不含任何 `com.google.Chrome.app.` 開頭的 ID。 | `swift:testRFAudibleBundleIDs` |
| C-4.6.4 | `outermostAppPath` 應回路徑中第一個 `.app` 為止的部分；沒有 `.app` 時回 nil。 | `swift:testRFOutermostAppPath` |
| C-4.6.5 | 若查詢失敗或超過 1 秒，視窗清單應照現有順序輸出，結束碼不變。查詢不得寫入任何音訊屬性，也不得影響錄製收音範圍。 | `static::AudibleStatic.test_timeout_fallback`、`::test_read_only` |
| C-4.6.6 | `windows`（文字與 `--json`）與選單應使用同一份 `WindowListing.rows`。 | `static::AudibleStatic.test_single_listing` |
| C-4.6.7 | 當目標 app 沒有聲音、而系統聲音擷取權限正常時，系統應只提示（第 5 項為 warn、code 0）並照常開錄，不得擋下；加上重試（C-4.4.2）之後仍應如此。 | 既有且不改：`PreflightTests.swift::testSystemAudioCheckTwoStage`、`::testSystemAudioWarnOnlyResult`，`test_record_sh.py::test_warn_only_starts_with_notice`；依據 MR §4.2.5、§4.2.6（MR:609-610） |

### 4.7 共同

| 條號 | 驗收（EARS） | 測試 |
|---|---|---|
| C-4.7.1 | `RecordingSession.swift` 應 ≤ 1000 行；`bin/` 頂層檔數應維持 26；`_record_finalize.py` 應不變。 | 既有 `test_ms_refactor.py`；`git diff --stat` |
| C-4.7.2 | 本子計劃的 commit 除 intent §5.2 第 1、2、5、6、7 項外，不得修改任何既有測試或驗收工具；`Tests/main.swift` 只多一列測試組登記。第 3、4 項由 `app` 修改，不在本條範圍；整個 epic 由總覽 4.3.3 核對。 | `git diff --diff-filter=M --name-only <起點> <終點> -- tests tools/MeetingRecorder/Tests`，起點與終點照總覽 `plan.md` §3.1 |

## 5. 要修訂的既有條文（delta）

| 條文 | 修訂 |
|---|---|
| MR §3.8.5（MR:547） | 排序最前面加「所屬 app 正在播放聲音」；預設仍是第一個 ★ 列。**不在 intent §4 的修訂表** |
| MR §4.2.5、§4.2.6、§6 第 102 條（MR:609、610、1355） | 「15 秒」改「180 秒」；另加音訊擷取最多試 3 次 |
| MR §4.4.3 (a)、(c)（MR:635） | 加上睡眠：換段不受 60 秒約束，空隙依 C-4.1.15 判 |
| MR §4.5.1（MR:648） | 15 秒改 180 秒；聲音恢復時填 `clearedAt` |
| MR §4.36.9（MR:1757） | 六個改七個 |
| MR §3.11 | `record.meta.json` 加選用鍵 `sleepEvents` |
| MR §3.2、§3.11（MR:1002）的 `gapStats` | 現行實作先濾掉沒有聲音長度的段落，再把剩下的兩兩相減（`_finalize_state.py:276-283`）。改為只算原本相鄰的段落：第 k 段的 `audioDuration` 為 null 時，不產生 k→k+1 的 `boundaries`，所以筆數可能少於「段數 − 1」；`max`、`total` 由剩下的算，`wallClock`、`pausedTotal` 不變。**不限於睡過的場次**，任何有這種段落的場次在收尾或重新收尾時都適用；已存在的 `manifest.json` 不回頭改 |
| MR §3.1（`warnings[]`） | 加選用鍵 `clearedAt` |
| MR:837、874、931 | 提到 15 秒的敘述加註「recorder-fixes 改為 180 秒」 |

`§3.4.1`、`§4.38.1`、`§4.38.7`、`§4.40.7` 的呈現修訂由 `app` 寫。

## 6. 整合修訂與例外

- 已核准的既有測試修改（使用者 2026-12-26，intent §5.2）：第 1、2、5、6、7 項由本子計劃的 `capture-red` 執行。
- 第 5、6 項：`allCases` 的預期加 `.sleep`，並把「恰為六個」的說明改成七個。
- 2026-12-26 修訂 C-4.1.6、C-4.1.7，新增 C-4.1.21：驗證時發現「從第一個聲音起就補」與「壅塞時不補」對接著往前走的時間戳互相衝突。改成先留著、確認後再寫。由主 session 依使用者的全權授權決定，使用者沒有逐條看過。
- 2026-12-26 再次修訂 C-4.1.21，並補 C-4.1.2 的邊界說明：第二輪驗證發現，一路只來一下就停時，照原本的時間戳寫會落在新段起點之前，後面的聲音跟著被剪掉；留著時又因輸出裝置變更換段，舊段會提早收尾。`testRFAudioHoldReleasedUndecided` 原本要求補 0 秒，隨條文改成照落後補正。由主 session 依全權授權決定，使用者沒有逐條看過。
- 2026-12-26 第三次修訂 C-4.1.21：第三輪驗證發現，醒後畫面先開新段、時間戳正確的聲音晚 1 秒以上才到時，舊段已收尾，段首聲音會少掉；另補「落後先變小再持平就中斷」的判斷。核准方式同上。
- 已知例外：只留到極少數聲音（約 0.1 秒以內）時看不出落後有沒有變小，可能誤補這一小段；聲音晚到超過 5 秒時，早於新段起點的部分仍會少掉。
- 2026-12-27 補正 C-4.1.21 的實作（條文不變）：等聲音時按暫停、或某一路聲音格式變更而換段，舊段都會繼續等，晚到的聲音照起點分到各段；格式與該段不同的聲音先轉成該段的格式再寫，不會變調。原本「格式變更時另一路可能少掉約 2 秒」的例外因此取消。寫檔再解碼的抽查沒有再看到少聲音；抽查是照接線重寫的，沒有跑真的錄製。
- 已知例外：醒後聲音晚到 2 秒以上、而另一路同時沒有聲音時，那段聲音在影音檔裡，但音量時段已先記成空的，逐字稿可能少幾秒。交付審查讀程式與計算得出，沒有實機重現；`origin/main` 就有 0.3 秒定案的規則。
- 已知例外：醒後新段只收到一個畫面、還沒有聲音就停止或暫停時，該段會被捨棄，但 `sleepEvents` 與通知仍寫已換新段。不影響錄音內容；讀程式得出，沒有重現。
- 已知例外：聲音格式轉換失敗時照原樣寫入並記 log，該處可能變調。
- 已知例外：醒後壅塞以平時 1.5 倍速以下送完時可能誤補（ADR adr-rf-sleep-switch〈後果〉的已知限制）。

## 7. 疑慮

1. **B1 的真正成因沒有驗證。** 三種情況見 ADR。做法對三種都設計了，但只有實機闔蓋能證明；補正門檻 1.0 秒是假設值。
2. **C4 與 ★ 的先後，現有文字互相衝突。** G11 寫「有聲音的排在沒聲音的前面」，MR §3.8.5 寫 ★ 在最前。本檔照 G11；代價是背景播音樂的 app 會排在還沒出聲的會議視窗前面。使用者 2026-12-26 決定照此做，按 Enter 的預設仍是第一個 ★。
3. **「正在播放」不等於「聽得到聲音」。** Core Audio 回報的是輸出有沒有在運作；開著輸出但靜音的 app 也可能算在內。
4. **C4 救不了那 3 場的情況。** 網頁 app 的聲音若由 Chrome 播放，往前排的是 Chrome 的視窗，不是網頁 app 的視窗。Safari 的聲音由系統元件播放，對不回 Safari，也不會往前。
5. **180 秒的唯一來源與既有測試衝突。** 大綱要求秒數只來自 `silenceAlertSeconds`，但 `test_static_rules.py:276` 要求提示是字串原文。處理方式：保留原文，加測試核對兩者相等。
6. **暫停或靜音時告警不解除**，是本檔訂的，intent 沒寫。結果是麥克風告警後按靜音，告警會一直留著，直到取消靜音且有聲音。使用者 2026-12-26 決定照此做。
7. **闔蓋那一場的 `stop_tail` 會判 FAIL。** 它比較總長與聲音長度，差 1 秒就不過（`e2e_check.py:1300`）；睡眠必然短少。它不在已核准的 7 項內，所以不改，闔蓋場次只列出、不作為判準。使用者 2026-12-26 決定列為已知 FAIL。
8. **不到 3 分鐘的錄音不會有無聲告警**，這是 Q1、Q7 的直接結果。
9. **開錄前的第二段檢查（測試音）若擷取開不起來，會被說成權限問題**（`PreflightRunner.swift:187-194,317`）。重試會減少發生，但誤報本身這次不修，列衍生工作。
10. **醒後如果系統一直不送聲音，不會自動重開擷取**，要等 180 秒無聲告警。
11. **沒開成新段就停止時也通知**（C-4.1.19），是依 Q5「通知使用者中間少了一段」的字面訂的，沒有單獨問過使用者。不通知的話，這種場次只有 log 看得到。
12. **C-4.1.17 的 0.3 秒與 0.5 秒**：0.3 秒是睡眠 ADR 重訂門檻的界線，0.5 秒沿用 MR §4.4.3 的空隙判準。剩餘落後落在 0.3 到 1.0 秒之間時判不通過，回頭重訂補正門檻。
