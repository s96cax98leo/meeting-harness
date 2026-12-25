# 大綱：recorder-fixes（Design 段的子計劃切分）

- 依據：`intent.md`（閘門 1 已核准）與 run 目錄的 `gate1-decisions.md`、`research-code-contracts.md`。縮寫、行號、項目代號（A1–A5、B1–B2、C1–C4）同 intent；Swift 路徑省略 `tools/MeetingRecorder/Sources/`。
- 結論：**拆成 3 個子計劃，預估共 10 個子任務**。彙整後實際是 12 個：`pipeline` 的測試獨立成一個，另加跨子計劃的 `int-contract`；以 `plan.md` 為準。
- 本檔是規劃起點。之後的使用者決定（2026-12-26）見 `spec.md` §7.1：§4 第 1 點採「有聲音優先」，第 10 點採「不解除」。`Sources/main.swift` 規劃後確定不改，沒有子任務擁有它。
- 理由：超過 8 個子任務的門檻；而且前處理（bash／Python）、錄製程序（Capture）、選單 app（Trigger）三塊可以做到檔案不重疊。C4 只動 2–3 個檔，不另立子計劃。

## 1. 子計劃

| id | 負責 | 預估子任務 | 依賴 |
|---|---|---|---|
| `pipeline` | A1、A2、A5；A4 的前處理端 | 3 | 無 |
| `capture` | B1、C2、C4；C1 的門檻與偵測；C3(a) 的「告警已解除」資料；B2 的開錄失敗殘段 | 4 | 無 |
| `app` | A3、C3；C1 的選單文字；B2 的接手收尾；A4 的通知文字；使用說明 | 3 | `pipeline`、`capture` |

`pipeline` 與 `capture` 可以同時做；`app` 等兩者的介面進整合分支後再做。

### 1.1 pipeline
- 負責：
  - A1：寫 ADR，至少比較「轉錄專用 Python 環境」與 `PYTHONNOUSERSITE` 隔離。worker、prep、doctor 用同一套解析方式；寫明既有安裝怎麼升級、環境不存在時的行為。
  - A2：doctor 改查實際會用的直譯器；授權查詢失敗時先看本機模型快取。
  - A4：分離與轉錄遇到「沒有人聲」不算失敗，把結果寫進 `.pipeline-state.json`；下游的合併講者、render 要能讀空結果。
  - A5：單步逾時不作廢已完成的窗、worker 還活著時不誤判；評估前處理期間防止閒置睡眠。
- 不負責：通知文字（`app`）；`_record_finalize.py`（`capture`）；講者分離為什麼變慢。

### 1.2 capture
- 負責：
  - B1：監聽睡眠與喚醒、醒後換新段、寫紀錄、發通知。做法要對「醒後聲音往前接」與「醒後到段尾沒聲音」都成立。
  - B2：開錄失敗不留下看似正常的殘段。
  - C1：180 秒門檻與錄製端、開錄前檢查的文字。
  - C2：開錄前音訊檢查失敗時重試，並記錄錯誤代碼。
  - C4：偵測正在播放聲音的 app，調整視窗排序。
  - intent §5.2 第 1、2、5、6、7 項測試修改。
- 不負責：選單列與浮動視窗怎麼呈現告警；防止闔蓋睡眠。

### 1.3 app
- 負責：
  - A3：切斷重畫迴圈，訂 CPU 上限與量法。
  - C3：(a) 告警解除後的選單列、浮動視窗、告警列、暫停中標記；(b) 例行更新不在主執行緒讀檔。
  - C1：`MenuBar+Support.swift:68-69` 的文字。
  - B2：不帶參數的 `finish` 與異常中止通知涵蓋「錄製中」消失的場次。
  - A4：兩種通知的文字。
  - `README.md` 與 `meeting-record/SKILL.md`（包含另外兩個子計劃需要的說明）。
  - intent §5.2 第 3、4 項測試修改。
- 不負責：修改狀態檔欄位的定義。

## 2. 檔案所有權

沒列到的檔案預設不動；要動先回報。

| 子計劃 | 檔案 |
|---|---|
| `pipeline` | `bin/meeting.sh`、`bin/transcribe.sh`、`bin/diarize.sh`、`bin/setup-diarize.sh`、`bin/_diarize_pyannote.py`、`bin/_merge_speakers.py`、`bin/_render.py`、`bin/lib/_asr_worker.py`、`bin/lib/_record_lib.py`、`bin/lib/` 新增的 `_asr_env*`、`config.json`、`Capture/RecordingSession+AsrWorker.swift`、`.claude/skills/` 的 `meeting-transcribe`、`meeting-speakers`、`meeting-summary`、新測試 `tests/record/test_rf_pipeline_*.py` |
| `capture` | `Capture/` 其餘檔案（含新增）、`Core/` 的 `Records`、`Detectors`、`Segments`、`SegmentScheduler`、`Preflight`、`WindowList`（及新增檔）、`main.swift`、`bin/_record_finalize.py`、`bin/lib/_finalize_*.py`、`tests/record/` 的 `e2e_check.py`、`test_t7_fixes.py`、`test_static_rules.py`、`tools/MeetingRecorder/Tests/` 的 `main.swift`、`ControlTests.swift`、`R3SyncTests.swift` 與新增的 `RF*Tests.swift`、新測試 `tests/record/test_rf_capture_*.py` |
| `app` | `Trigger/` 全部（含新增）、`Core/` 的 `Trigger`、`Control`、`Appearance`、`Settings`、`BackgroundFinalize`、`bin/record.sh`、`README.md`、`.claude/skills/meeting-record/`、`tests/record/test_ms_record_finish.py`、`tools/MeetingRecorder/Tests/MSCoreTests.swift`、新測試 `tests/record/test_rf_app_*.py` |

- `Tests/main.swift` 是登記測試組的共用檔，歸 `capture`。`app` 的新 Swift 測試加在 `MSCoreTests.swift` 既有的測試組，不必動 `main.swift`。
- `spec.md`、`design.md`、`plan.md`、`progress.md` 由彙整者寫；各子計劃只寫 `sub/<id>/`。

## 3. 介面

名稱在這裡先定，三個子計劃才能同時規劃；要改就在彙整時提出。

| 提供 → 使用 | 介面 |
|---|---|
| `capture` → `app` | `Core/Detectors.swift` 的 `silenceAlertSeconds: Double = 180`，是門檻與文字秒數的唯一來源 |
| `capture` → `app` | `RecordWarning` 新增選用欄位 `clearedAt: Double?`（錄製時鐘秒數；nil 時省略鍵）。只有 `silence_system`、`silence_mic` 會填；再次無聲是新的一筆 |
| `capture` → `app` | `Core/Records.swift` 的 `activeAlerts(_:)`：告警類而且 `clearedAt` 為 nil。所有告警顯示都用它判斷 |
| `capture` → `app` | 睡眠通知由錄製程序自己發，**不得**新增告警類的 `WarningKind`（原因見 §4 第 2 點） |
| `capture` → `pipeline` | 睡眠後的新段仍寫進 `manifest.json.segments`，欄位意義不變；worker 不必認得換段原因 |
| `pipeline` → `app` | `.pipeline-state.json` 的 `prep` 新增選用欄位 `notice`：`no_meeting_audio`（沒有人聲，而且系統聲音整場是空的）或 `no_speech`（沒有人聲的其他情況）。兩者的 stage 都是 `done`；沒有這個鍵＝現況 |
| `pipeline` → `app` | 轉錄環境的安裝與升級指令，供 README 引用 |

`record.defaults.json` 的 `python3` 意義不變，收尾仍用它；A1 的解析方式不得要求修改 `record.sh`。

## 4. 疑慮（各子計劃要處理，彙整時寫進 spec）

1. **C4 與 ★ 的先後**：G11 字面是「有聲音的排在沒聲音的前面」，現行 MR §3.8.5（MR:547）則是 ★ 在最前。照字面做，背景播音樂的 app 會排在還沒出聲的會議視窗前面。建議照字面：有聲音優先，其次才是現有順序；按 Enter 的預設仍是第一個 ★ 列。閘門 2 請使用者確認。MR §3.8.5 不在 intent §4 的修訂表，要補 delta。
2. **睡眠通知與告警解除**：選單列只要有告警類的紀錄就顯示告警，而本次只有無聲告警會解除。睡眠若記成告警類，畫面會維持告警到整場結束，等於重現 C3 的問題。
3. **C4 分不出是哪個 Chrome 視窗**：判斷單位是 app，Chrome 有聲音時它的視窗會一起往前。本機實測，Chrome 的音訊程序名稱是 `com.google.Chrome.helper`，要對回 `com.google.Chrome`；網頁 app 若由 Chrome 本體播放，它的視窗不會往前，與實際收音範圍一致。播放中的狀態尚未實測。
4. **C4 不能新增 JSON 欄位**：`WindowListTests.swift:299` 釘住 `WindowListRow` 恰為 15 個鍵，所以只能改順序，選單上看不出是因為有聲音才往前。
5. **A1 與既有測試的替身**：既有測試靠 `PATH` 與 `PYTHONPATH` 換上假的 `mlx_whisper`（`_media.py:708-723`、`test_ms_incremental_asr.py:73`）。若解析時固定優先用專用環境，裝好之後這些測試會改跑真的模型。ADR 要交代怎麼避免，不得靠修改這些測試。
6. **A1 的安裝腳本位置**：`bin/` 頂層要維持 26 個檔，新腳本只能放 `bin/lib/` 或併入 `setup-diarize.sh`；而 `_lint.sh` 只檢查頂層，`bin/lib/*.sh` 要另外補檢查。
7. **B1 與 A5 對睡眠的處理不同**：B1 已決定不防止闔蓋睡眠；A5 評估的只是前處理期間的閒置睡眠，而且擋不住闔蓋。所以 A5 的「worker 還在不在」不能只看心跳時間。
8. **B2 殘段不能直接刪**：刪資料要使用者同意。改名或移到旁邊，並確認收尾與接手都不會把它當成正常段落。
9. **180 秒的盲區**：不到 3 分鐘的錄音不會有無聲告警，只能靠前處理的 `no_meeting_audio` 提示；關閉自動前處理時，兩者都沒有。這是 Q1、Q7 的直接結果，照實寫。
10. **告警解除的邊界**：無聲告警期間按暫停或麥克風靜音，算不算解除，intent 沒有寫。`capture` 要訂明並列入閘門 2。
11. **intent §4 修訂表沒列到的條文**：A4 會動到 MS §3.10、§4.8.6 的通知與結果，C4 會動到 MR §3.8.5；A1、A5 可能動到 MS §4.11。各子計劃要逐條寫 delta。

## 5. 共同限制

- 既有測試只能改 intent §5.2 的 7 項；需要改其他的，列為 blocking 問題。
- 行數上限：`MenuBar.swift` 994／1000、`RecordingSession.swift` 913／1000、`_record_finalize.py` 1276／1300；新程式放別的檔。
- `refresh` 本體仍要含 `loadBackgroundJobs(`，`Completion.swift` 的 `-lc` 參數寫法也有測試釘住（`test_t7_fixes.py:74`）。
- PR 上限是修改既有檔 300 行或 15 檔；建議依 `pipeline`、`capture`、`app` 的順序分開合併。
- 闔蓋測試、補跑 8 場、重建安裝，由主 session 在使用者同意後做。
