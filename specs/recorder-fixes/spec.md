# spec：recorder-fixes（總覽）

- 上游：`intent.md`（閘門 1 已核准）、`design.md`。狀態：草稿，待閘門 2。
- 本檔只放跨子計劃的條件；各項細節在 [pipeline](sub/pipeline/spec.md)、[capture](sub/capture/spec.md)、[app](sub/app/spec.md)。
- 條號 `4.x.y` 是 merge gate 的需求格式（`tools/merge_gate_project/reqs_from_spec.py`），不是任務編號。它只讀本檔，所以 4.1 把三份子計劃的條件整份納入。
- `int::` 指 `tests/record/test_rf_int_contract.py`。行號以 `5b7fd6e` 為準；`MR`、`MS` 同 intent。

## 1. 範圍

intent §2 的 G1–G11。不做的事見 intent §4「不做」。

## 2. 影響系統

| 系統 | 影響 | 生效時機 |
|---|---|---|
| 錄製程序、選單 app | B1、B2、C1–C4、A3、A4 的通知 | 重建並安裝 app 之後 |
| `bin/` 的前處理、doctor、`record.sh` | A1、A2、A4、A5、B2 的接手 | 主工作區更新之後 |
| 轉錄環境 | 新增 `~/.meeting-harness/asr-venv` | 執行安裝指令之後；在那之前走隔離的退路，仍能轉錄 |
| 其他 Claude session | 子指令與結束碼集合不變；`finish` 多一種接手情況，`status` 不再計已解除的告警 | 主工作區更新之後 |

新舊混用時：舊 app 不認得 `prep.notice`，照舊顯示「前處理完成」；舊錄製程序不寫 `clearedAt`，告警照舊不解除。兩者都不會出錯。

## 3. 介面

| 介面 | 定義在 |
|---|---|
| `silenceAlertSeconds`、`clearedAt`、`activeAlerts(_:)`、`sleepEvents` | `sub/capture/spec.md` §3 |
| `prep.notice`、`_asr_env.py`、安裝指令 | `sub/pipeline/spec.md` §2 |
| `meeting record finish` 不帶參數的行為 | `sub/app/spec.md` §2 |

## 4. 驗收條件

### 4.1 子計劃

| 條 | 條件 | 驗法 |
|---|---|---|
| 4.1.1 | `sub/pipeline/spec.md` §4 的 P1.1–P5.2 應全部成立（P5.3、P5.4 見 4.4.1）。 | 該檔各條的測試欄 |
| 4.1.2 | `sub/capture/spec.md` §4 的 C-4.1.1–C-4.7.2 應全部成立（C-4.1.17 見 4.4.2）。 | 同上 |
| 4.1.3 | `sub/app/spec.md` §1 的 A3-1–Z-2 應全部成立（A3-5、A3-6 見 4.4.3）。 | 同上 |

### 4.2 子計劃之間

| 條 | 條件 | 驗法 |
|---|---|---|
| 4.2.1 | 當 `_record_lib.py prep-notice` 寫入 `notice` 時，值應恰為 `Core/Control.swift` 的 `PrepNotice` 列出的字串之一，兩邊的集合應相同，而且寫在 `prep` 底下、與 `runId` 同層。 | `int::NoticeContract` |
| 4.2.2 | `tools/MeetingRecorder/Sources/` 不得再有「15 秒」或 `seconds: 15`；`PreflightRunner.swift` 的提示秒數應等於 `silenceAlertSeconds` 的值。 | `int::SilenceContract` |
| 4.2.3 | `meeting-record/SKILL.md` 寫的無聲告警秒數應等於 `silenceAlertSeconds` 的值。 | `int::DocsContract.test_skill_seconds` |
| 4.2.4 | 當狀態檔的 phase 是 `recording`、記錄的 pid 已不在、段落待收尾時，不帶參數的 `meeting record finish` 應接手，而且 `_asr_worker.recording_phase` 應回 `gone`；pid 還在時，兩者都應當成仍在錄製。 | `int::TakeoverContract` |
| 4.2.5 | `README.md` 寫的安裝指令應恰為 `python3 bin/lib/_asr_env.py install`，而且 `install` 是該程式認得的子指令。 | `int::DocsContract.test_install_command` |
| 4.2.6 | 當場次因睡眠多一段不足 60 秒的段落、`record.meta.json` 有 `sleepEvents` 時，`_asr_worker.finished_segments` 應回全部段落，`_record_lib.clip_timestamps` 的結果應與沒有 `sleepEvents` 時相同。 | `int::SleepContract` |
| 4.2.7 | 當無聲告警填入 `clearedAt`、又沒有其他未解除的告警時，選單列、浮動視窗與 `meeting record status` 都應不再顯示告警。 | capture C-4.5.3、C-4.5.5；app C3-1、C3-5、C3-7、C3-8 |

### 4.3 整體

| 條 | 條件 | 驗法 |
|---|---|---|
| 4.3.1 | `bash bin/_lint.sh` 應回 0；`bash bin/meeting.sh doctor` 的輸出應有以「✓ mlx-whisper」開頭的一行（doctor 永遠回 0，不看結束碼）。 | 指令 |
| 4.3.2 | Python 全量測試、Swift 測試與建置到暫存目錄應全部通過，沒有允許的紅燈。 | `plan.md` §3 的指令 |
| 4.3.3 | 與 `5b7fd6e` 相比，修改到的既有測試檔應恰為 `tests/record/` 的 `test_t7_fixes.py`、`test_static_rules.py`、`test_ms_record_finish.py`、`e2e_check.py` 與 `tools/MeetingRecorder/Tests/` 的 `main.swift`、`ControlTests.swift`、`R3SyncTests.swift`、`MSCoreTests.swift`；既有斷言的改動應只限 intent §5.2 的 7 項。 | `git diff --diff-filter=M --name-only 5b7fd6e -- tests tools/MeetingRecorder/Tests`，再逐段看 diff |
| 4.3.4 | `bin/` 頂層應維持 26 個檔；`MenuBar.swift` 與 `RecordingSession.swift` 應各不超過 1000 行；`bin/_record_finalize.py` 應沒有變更。 | `_lint.sh` 的檔數、`test_ms_refactor.py`、`git diff` |
| 4.3.5 | 檔案與 commit 不得含場次路徑、客戶名稱、視窗標題、人名。 | 對變更的檔跑 `python3 tools/merge_gate_project/scan_names.py`，應回 0；其餘人工看 diff |

### 4.4 實機（主 session 在使用者同意後做）

| 條 | 條件 | 驗法 |
|---|---|---|
| 4.4.1 | 安裝轉錄環境後，doctor 的 `mlx-whisper` 那一行在互動 shell 與 `zsh -lc` 都應是 ✓ 且文字相同；補跑缺逐字稿的 8 場後，每場應有逐字稿或 `notice`。 | pipeline P5.3、P5.4 |
| 4.4.2 | 錄製中闔蓋約 20 秒再打開後，應換新段、寫入 `sleepEvents`、收到一則通知，新段的聲音與畫面對齊。 | capture C-4.1.17 |
| 4.4.3 | 選單 app 在 600 秒內的累計 CPU，待機應不超過 6.0 秒，錄製中應不超過 30.0 秒。 | app A3-5、A3-6 |
| 4.4.4 | 錄製中一路聲音無聲滿 180 秒再恢復時，圖示、浮動視窗外框、告警文字應先出現告警、再一起解除。 | app plan §5 第 3 步 |
| 4.4.5 | 選單 app 開著時，測試場次的錄製程序中途消失，應收到一則異常中止通知，按「收尾」後應產出成品。 | app plan §5 第 4 步 |

## 5. 既有條文的修訂

逐條 delta 在各子計劃：pipeline spec §3、capture spec §5、app spec §4.1。`meeting-record` 與 `meeting-speed` 的 spec 本文不改，以本 epic 的 delta 為準。

intent §4 的修訂表沒有列到、規劃時才發現的：

| 條文 | 改什麼 | 原因 |
|---|---|---|
| MR §3.8.5 | 視窗排序最前面加「正在播放聲音」 | C4 |
| MR §3.1、§3.11 | 告警加選用鍵 `clearedAt`；meta 加選用鍵 `sleepEvents` | C3(a)、B1 |
| MR §4.38.3、§4.11.9、§4.41.4 | 重畫去抖、讀檔移到背景 | A3、C3(b) |
| MR §4.16.9 | `status` 只計未解除的告警 | Q2 |
| MS §4.16.2 | 執行中也偵測異常中止 | Q3 |
| MS §3.5、§3.9、§4.7.3、§4.8.3、§4.8.10、§4.11.1、§4.11.7，以及 `transcribe.sh` 的結束碼（MS:41） | `prep.notice`、轉錄環境、空白結果、等待 worker 的判準 | A1、A4、A5 |
| MS §3.10、§4.8.7 | 前處理完成通知多兩種內文 | Q4 |

## 6. 整合修訂與例外

| # | 例外 | 核准 |
|---|---|---|
| 1 | 修改 intent §5.2 列的 7 項既有測試與驗收工具（§4.3.3） | 使用者 2026-12-26 |

`Tests/main.swift` 另加一列測試組登記，`MSCoreTests.swift` 另加新測試，都不改既有斷言，不算在 7 項內。

## 7. 疑慮

### 7.1 已核准的決定彼此或與既有條文的衝突

| # | 衝突 | 本 spec 的處理 |
|---|---|---|
| 1 | G11「有聲音的排前面」與 MR §3.8.5「★ 會議視窗在最前」 | 照 G11。背景播音樂的 app 會排在還沒出聲的會議視窗前面；互動選單按 Enter 的預設仍是第一個 ★。**閘門 2 確認** |
| 2 | C4 的起因是網頁 app 收不到聲音，但 C4 的做法救不了它 | 推論聲音由 Chrome 播放，所以往前排的是 Chrome 的視窗，網頁 app 的視窗不會往前。使用者沒有選「一起錄 Chrome」，照實寫明 |
| 3 | Q4「系統聲音整場是空的就警示」與「沒有人聲的錄音」這個前提 | 麥克風有人聲、系統聲音全空時**不警示**：這種場次會產出逐字稿，但只有自己的聲音。**閘門 2 確認** |
| 4 | Q1、Q7 的 180 秒與 C4 想早點發現沒音源 | 不到 3 分鐘的錄音不會有無聲告警，只靠前處理的通知；關掉自動前處理時兩者都沒有 |
| 5 | Q2 只解除無聲告警，Q5 要通知睡眠 | 睡眠不記成告警，否則畫面會維持告警到整場結束，重現 C3 的問題 |
| 6 | Q2「聲音恢復就解除」與按暫停、靜音 | 暫停與靜音不算恢復，告警會留著。**閘門 2 確認** |
| 7 | Q5 要做闔蓋測試，但驗收工具的 `stop_tail` 預期會判 FAIL | 睡眠造成的聲音短少會超過它的 1 秒判準（`e2e_check.py:1300`），而它不在已核准的 7 項內。預設不改，闔蓋那一場不以它為準。**閘門 2 確認** |
| 8 | Q3 要在程序消失時提示，MS §4.16.2 只在 app 啟動時檢查 | 加上執行中檢查，否則 app 一直開著時不會有通知。**閘門 2 確認** |
| 9 | 180 秒要有唯一來源，既有測試卻要求提示是字串原文 | 保留原文，由 §4.2.2 核對數字相等 |
| 10 | G10(b) 不在主執行緒讀檔，既有測試要求 `refresh` 含 `loadBackgroundJobs(` | 把呼叫寫在 `refresh` 內、但交給背景佇列執行的 closure 裡 |
| 11 | A5 防止閒置睡眠，B1 決定不防止闔蓋睡眠 | 不衝突：只在前處理期間擋閒置睡眠，擋不住闔蓋 |

### 7.2 還沒有證實的部分

1. B1 醒後聲音錯開的成因沒有直接驗證；1.0 秒的補正門檻是假設，要靠 4.4.2 證明。
2. 6.0 與 30.0 秒的 CPU 上限、10 與 30 分鐘的等待上限，都沒有實測依據。**閘門 2 確認**。
3. 2026-12-09 的中斷原因仍未知，本 epic 不宣稱已修。
4. 新轉錄環境只驗過匯入與一段短語音，長會議的品質要看補跑的 8 場。
5. 無聲告警遇到一格有聲就解除，偶發的雜音也會解除它，之後要再安靜 180 秒才會重新告警。

### 7.3 合併流程

1. adapter 從 `origin/main` 讀本檔，所以本 epic 的文件要先合進 `main`。
2. adapter 不允許縮小需求。分批合併時，前面的 PR 必然有條目還沒成立，預期 gate 判 hold，要由使用者合併。
3. CI 只跑部分測試，不含 Swift 與增量轉錄，CI 綠不能當證據。
