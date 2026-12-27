# spec：recorder-fixes（總覽）

- 上游：`intent.md`（閘門 1 已核准）、`design.md`。狀態：閘門 2 已核准（使用者 2026-12-26，`01aef15`）。設計細節的 9 項決定見 §7.1；那是細節決定，不是 spec＋plan 的核准。
- 本檔只放跨子計劃的條件；各項細節在 [pipeline](sub/pipeline/spec.md)、[capture](sub/capture/spec.md)、[app](sub/app/spec.md)。
- 條號 `4.x.y` 是 merge gate 的需求格式（`tools/merge_gate_project/reqs_from_spec.py`），不是任務編號。它只讀本檔，所以 4.1 把三份子計劃的條件整份納入。
- Story 欄用 intent §1 的項目代號（A1–A5、B1–B2、C1–C4）。
- `int::` 指 `tests/record/test_rf_int_contract.py`。行號以 `5b7fd6e` 為準；`MR`、`MS` 同 intent。

## 1. 範圍

intent §2 的 G1–G11。不做的事見 intent §4「不做」。

## 2. 影響系統

| 系統 | 影響 | 生效時機 |
|---|---|---|
| 錄製程序、選單 app | B1、B2、C1–C4、A3、A4 的通知 | 重建並安裝 app 之後 |
| `bin/` 的前處理、doctor、`record.sh` | A1、A2、A4、A5、B2 的接手 | 主工作區更新之後 |
| `meeting local`（全離線流程） | 沒有人聲的場次（有 `prep.notice`）不產生本機總結，也不發佈；其他場次不變 | 主工作區更新之後 |
| 前處理期間的電源 | 防止閒置睡眠；用電池時較耗電，擋不住闔蓋 | 主工作區更新之後 |
| `manifest.json` 的 `gapStats` | 沒有聲音長度的段落，前後兩段不再相減；不限於睡過的場次，只在收尾或重新收尾時寫入 | 主工作區更新之後 |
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

各目標由哪些條文驗收：

| 目標 | Story | 本檔的條文 | 子計劃的條文 |
|---|---|---|---|
| G1 | A1 | 4.1.1、4.2.5、4.4.1 | pipeline P1、P5 |
| G2 | A2 | 4.1.1、4.3.1、4.4.1 | pipeline P2、P5.3 |
| G3 | A3 | 4.1.3、4.4.3、4.4.6 | app A3-1 到 A3-7 |
| G4 | A4 | 4.1.1、4.1.3、4.2.1、4.4.1 | pipeline P3；app A4-1 到 A4-4 |
| G5 | A5 | 4.1.1、4.2.4、4.2.6 | pipeline P4 |
| G6 | B1 | 4.1.2、4.2.6、4.4.2 | capture §4.1 |
| G7 | B2 | 4.1.2、4.1.3、4.2.4、4.4.5 | capture §4.2；app B2-1 到 B2-5 |
| G8 | C1 | 4.1.2、4.1.3、4.2.2、4.2.3、4.4.4 | capture §4.3；app C1-1、C1-2 |
| G9 | C2 | 4.1.2、4.4.8 | capture §4.4 |
| G10 | C3 | 4.1.2、4.1.3、4.2.7、4.4.4、4.4.7 | capture §4.5；app C3-1 到 C3-15 |
| G11 | C4 | 4.1.2、4.4.9 | capture §4.6 |
| 使用說明 | A1、A4、B1、B2、C1、C3、C4 | 4.1.3、4.2.3、4.2.5 | app D-1 到 D-5 |

### 4.1 子計劃

| 條 | 條件 | Story | 驗法 |
|---|---|---|---|
| 4.1.1 | `sub/pipeline/spec.md` §4 的全部條文應成立（P5.3、P5.4 見 4.4.1）。 | A1、A2、A4、A5 | 該檔各條的測試欄 |
| 4.1.2 | `sub/capture/spec.md` §4 的全部條文應成立（C-4.1.17 見 4.4.2）。 | B1、B2、C1、C2、C3、C4 | 同上 |
| 4.1.3 | `sub/app/spec.md` §1 的全部條文應成立（A3-5、A3-6 見 4.4.3；A3-7 見 4.4.6；C3-5、C3-12 要看畫面的部分見 4.4.4、4.4.7）。 | A3、A4、B2、C1、C3 | 同上 |

### 4.2 子計劃之間

| 條 | 條件 | Story | 驗法 |
|---|---|---|---|
| 4.2.1 | 當 `_record_lib.py prep-notice` 寫入 `notice` 時，值應恰為 `Core/Control.swift` 的 `PrepNotice` 列出的字串之一，兩邊的集合應相同，而且寫在 `prep` 底下、與 `runId` 同層。 | A4 | `int::NoticeContract` |
| 4.2.2 | `tools/MeetingRecorder/Sources/` 不得再有「15 秒」或 `seconds: 15`；`PreflightRunner.swift` 的提示秒數應等於 `silenceAlertSeconds` 的值。 | C1 | `int::SilenceContract` |
| 4.2.3 | `meeting-record/SKILL.md` 寫的無聲告警秒數應等於 `silenceAlertSeconds` 的值。 | C1 | `int::DocsContract.test_skill_seconds` |
| 4.2.4 | 當狀態檔的 phase 是 `recording`、記錄的 pid 已不在、段落待收尾時，不帶參數的 `meeting record finish` 應接手，而且 `_asr_worker.recording_phase` 應回 `gone`；pid 還在時，兩者都應當成仍在錄製。 | B2、A5 | `int::TakeoverContract` |
| 4.2.5 | `README.md` 寫的安裝指令應恰為 `python3 bin/lib/_asr_env.py install`，而且 `install` 是該程式認得的子指令。 | A1 | `int::DocsContract.test_install_command` |
| 4.2.6 | 當場次因睡眠多一段不足 60 秒的段落、`record.meta.json` 有 `sleepEvents` 時，`_asr_worker.finished_segments` 應回全部段落，`_record_lib.clip_timestamps` 的結果應與沒有 `sleepEvents` 時相同。 | B1、A5 | `int::SleepContract` |
| 4.2.7 | 當無聲告警填入 `clearedAt`、又沒有其他未解除的告警時，選單列、浮動視窗與 `meeting record status` 都應不再顯示告警。 | C3 | capture C-4.5.3、C-4.5.5；app C3-1、C3-5、C3-7、C3-8 |

### 4.3 整體

| 條 | 條件 | Story | 驗法 |
|---|---|---|---|
| 4.3.1 | `bash bin/_lint.sh` 應回 0；`bash bin/meeting.sh doctor` 的輸出應有以「✓ mlx-whisper」開頭的一行（doctor 永遠回 0，不看結束碼）。 | 全部；doctor 屬 A2 | 指令 |
| 4.3.2 | Python 全量測試、Swift 測試與建置到暫存目錄應全部通過，沒有允許的紅燈。 | 全部 | `plan.md` §3 的指令 |
| 4.3.3 | 與 `5b7fd6e` 相比，整個 epic 修改到的既有測試檔應恰為 `tests/record/` 的 `test_t7_fixes.py`、`test_static_rules.py`、`test_ms_record_finish.py`、`e2e_check.py` 與 `tools/MeetingRecorder/Tests/` 的 `main.swift`、`ControlTests.swift`、`R3SyncTests.swift`、`MSCoreTests.swift`；既有斷言的改動應只限 intent §5.2 的 7 項。 | B1、B2、C1 | `git diff --diff-filter=M --name-only 5b7fd6e -- tests tools/MeetingRecorder/Tests`，再逐段看 diff |
| 4.3.4 | `bin/` 頂層應維持 26 個檔；`MenuBar.swift` 與 `RecordingSession.swift` 應各不超過 1000 行；`bin/_record_finalize.py` 應沒有變更。 | 全部 | `_lint.sh` 的檔數、`test_ms_refactor.py`、`git diff` |
| 4.3.5 | 當準備 push 時，本 epic 改過的檔與 commit 訊息不得含名稱清單裡的任一名稱；也不得含場次路徑、視窗標題、人名。 | 全部 | 主 session 照 `plan.md` §3.2 帶 `--names-file` 執行 `scan_names.py`，應印「沒有」並回 0；回 1（有）或 2（清單讀不到）都不得 push。清單涵蓋不到的部分人工看 diff |

### 4.4 實機（主 session 在使用者同意後做）

| 條 | 條件 | Story | 驗法 |
|---|---|---|---|
| 4.4.1 | 安裝轉錄環境後，doctor 的 `mlx-whisper` 那一行在互動 shell 與 `zsh -lc` 都應是 ✓ 且文字相同；補跑缺逐字稿的 8 場後，每場應有逐字稿或 `notice`。 | A1、A2、A4 | pipeline P5.3、P5.4 |
| 4.4.2 | 當錄製中闔蓋約 20 秒再打開、再錄 3 分鐘以上時，應換新段、寫入 `sleepEvents`、收到一則通知；醒後新段與它的下一段，兩路聲音的結束時間與段長應各相差 < 0.5 秒，log 記錄的剩餘落後應 < 0.3 秒。`e2e_check.py` 的 `stop_tail` 在這一場是已知 FAIL，不列入判定。 | B1 | capture C-4.1.17（要實機） |
| 4.4.3 | 選單 app 在 600 秒內的累計 CPU，待機應不超過 6.0 秒，錄製中應不超過 30.0 秒。超過時先查原因；要放寬須再問使用者。 | A3 | app A3-5、A3-6 |
| 4.4.4 | 當錄製中一路聲音無聲滿 180 秒再恢復時，圖示、浮動視窗外框、告警文字應先出現告警、再一起解除。 | C1、C3 | app C3-1、C3-5（要看畫面） |
| 4.4.5 | 當選單 app 開著、測試場次的錄製程序中途消失時，應收到一則異常中止通知，按「收尾」後應產出成品。 | B2 | app B2-4 |
| 4.4.6 | 當使用者切換深淺色、增加對比或減少透明度時，選單列圖示應在 2 秒內反映；待機與錄製中各看一次。 | A3 | app A3-7（要看畫面）；不看畫面的部分由 A3-2 到 A3-4 自動檢查 |
| 4.4.7 | 在待機、錄製中、暫停、收尾中各打開一次選單時，項目、順序、文字與可用性應與改版前相同。 | C3 | app C3-12（要看畫面）；重建安裝前先在同樣的四個階段記下項目清單，逐項比對 |
| 4.4.8 | 當以藍牙耳機開錄、音訊擷取失敗時，log 應逐次記錄第幾次、domain、code 與裝置，之後重試成功就照常開錄，三次都失敗則回 4。若第一次就成功，照實記「沒有觸發重試」，不得記成重試已驗證。 | C2 | capture C-4.4.1 到 C-4.4.4 |
| 4.4.9 | 當一個 app 正在播放聲音時，它的視窗在 `windows`（文字與 `--json`）與選單「錄其他視窗」都應排在沒有聲音的前面，兩處順序相同；互動選單按 Enter 的預設仍應是第一個 ★。 | C4 | capture C-4.6.1、C-4.6.6 |

## 5. 既有條文的修訂

逐條 delta 在各子計劃：pipeline spec §3、capture spec §5、app spec §4.1。`meeting-record` 與 `meeting-speed` 的 spec 本文不改，以本 epic 的 delta 為準。

intent §4 的修訂表沒有列到、規劃時才發現的：

| 條文 | 改什麼 | 原因 |
|---|---|---|
| MR §3.8.5 | 視窗排序最前面加「正在播放聲音」 | C4 |
| MR §3.1、§3.11 | 告警加選用鍵 `clearedAt`；meta 加選用鍵 `sleepEvents` | C3(a)、B1 |
| MR §3.2、§3.11（MR:1002） | `gapStats.boundaries` 只算相鄰段落；沒有聲音長度的段落，不算它後面的空隙 | B1 |
| MR §4.38.3、§4.11.9、§4.41.4 | 重畫去抖、讀檔移到背景 | A3、C3(b) |
| MR §4.16.9 | `status` 只計未解除的告警 | Q2；使用者 2026-12-26 決定 |
| MS §4.16.2 | 執行中也偵測異常中止 | Q3；使用者 2026-12-26 決定 |
| MS §3.5、§3.9、§4.7.3、§4.8.3、§4.8.10、§4.11.1、§4.11.7，以及 `transcribe.sh` 的結束碼（MS:41） | `prep.notice`、轉錄環境、空白結果、等待 worker 的判準 | A1、A4、A5 |
| MS §3.10、§4.8.7 | 前處理完成通知多兩種內文 | Q4 |
| `meeting local` 的行為（沒有既有條文；`README.md:117,373`） | 沒有人聲的場次不總結、不發佈 | A4；使用者 2026-12-26 決定 |

## 6. 整合修訂與例外

| # | 例外 | 核准 |
|---|---|---|
| 1 | 修改 intent §5.2 列的 7 項既有測試與驗收工具（§4.3.3） | 使用者 2026-12-26 |
| 2 | 闔蓋測試那一場的 `stop_tail` 為已知 FAIL，不列入判定，也不修改這個判準（§4.4.2） | 使用者 2026-12-26 |
| 3 | 醒後聲音補正的條文修訂：capture C-4.1.6、C-4.1.7、C-4.1.21（capture spec §6） | 主 session 依使用者 2026-12-26 的全權授權代決 |
| 4 | §4.3.2 的全量測試：影片整場重編「每一段都要重新編碼」那一支在平行負載下偶爾失敗，`origin/main` 也一樣（各 160 次都是 5 次）。只有這一支失敗、而且單獨重跑通過時，仍算通過 | 同上；根因未查，列衍生工作 |
| 5 | 除 intent §5.2 的 7 項外，再改 2 個既有測試輔助檔，消除全量測試偶發的 `UnicodeDecodeError`：`ms_slow_ffmpeg.sh` 的一行紀錄改成一次寫完（並行時不再互插）；`test_r3_finalize_guard.py` 的 `procs_mentioning` 容許 `ps` 輸出裡別的程序的異常位元組。不動任何斷言、不加重試 | 主 session 依使用者 2026-12-26 的全權授權代決，使用者沒有逐條看過 |

`Tests/main.swift` 另加一列測試組登記，`MSCoreTests.swift` 另加新測試，都不改既有斷言，不算在 7 項內。

## 7. 疑慮

### 7.1 使用者已決定的設計細節（2026-12-26）

這些決定超出 intent 字面，或與既有條文衝突。spec＋plan 的閘門 2 已核准（使用者 2026-12-26，`01aef15`）。

| # | 決定 | 理由與代價 | 條文 |
|---|---|---|---|
| 1 | 正在播放聲音的視窗排最前，其次才是 ★ 與現有順序；按 Enter 的預設仍是第一個 ★ | 與 MR §3.8.5「★ 在最前」衝突。代價：背景播音樂的 app 會排在還沒出聲的會議視窗前面 | capture C-4.6.1 |
| 2 | 系統聲音整場是空的、但麥克風有人聲時，前處理完成後不警示 | 面對面會議不會誤報。代價：線上會議只錄到自己的聲音時，前處理的通知看不出來，只靠 180 秒告警 | pipeline P3.11 |
| 3 | 無聲告警後按暫停或麥克風靜音，不解除；聲音恢復才解除 | 代價：麥克風告警後按靜音，告警會留到取消靜音而且有聲音為止 | capture C-4.5.2 |
| 4 | 選單 app 執行中也偵測錄製程序消失並通知 | MS §4.16.2 只在啟動時檢查，app 一直開著就不會通知。代價：多修訂一條條文 | app B2-4 |
| 5 | `meeting record status` 只計未解除的告警 | 與選單一致；intent 的 G10 只講選單列與浮動視窗。代價：從 CLI 看不到已解除的告警次數，要查 `record.status.json` | app C3-8 |
| 6 | 闔蓋那一場的 `stop_tail` 為已知 FAIL，不改判準；既有測試與驗收工具的修改仍只有 7 項 | 睡眠的短少會超過它的 1 秒判準（`e2e_check.py:1300`）。代價：該場報告有一個要人工說明的 FAIL | 4.4.2 |
| 7 | CPU 上限：600 秒內累計，待機 6.0 秒、錄製中 30.0 秒 | 推算值，沒有實測。超過時先查原因，放寬須再問使用者 | app A3-5、A3-6 |
| 8 | worker 沒有進展時最多等 600 秒（心跳也停）與 1,800 秒（心跳還在）；前處理期間以 `caffeinate -i` 防止閒置睡眠 | 代價：worker 真的卡死時，整檔重轉晚 10 或 30 分鐘才開始；用電池時較耗電，擋不住闔蓋 | pipeline P4.5、P4.6、P4.9 |
| 9 | 沒有人聲的場次，`meeting local` 不產生總結、也不發佈 | 避免模型憑空寫紀錄。代價：人聲偵測漏聽時，那一場也沒有總結 | pipeline P3.13 |

### 7.2 已核准的決定之間，本 spec 的處理

| # | 衝突 | 處理 |
|---|---|---|
| 1 | C4 的起因是網頁 app 收不到聲音，但 C4 的做法救不了它 | 推論聲音由 Chrome 播放，所以往前排的是 Chrome 的視窗，網頁 app 的視窗不會往前。使用者沒有選「一起錄 Chrome」，照實寫明 |
| 2 | Q1、Q7 的 180 秒與 C4 想早點發現沒音源 | 不到 3 分鐘的錄音不會有無聲告警，只靠前處理的通知；關掉自動前處理時兩者都沒有 |
| 3 | Q2 只解除無聲告警，Q5 要通知睡眠 | 睡眠不記成告警，否則畫面會維持告警到整場結束，重現 C3 的問題 |
| 4 | 180 秒要有唯一來源，既有測試卻要求提示是字串原文 | 保留原文，由 §4.2.2 核對數字相等 |
| 5 | G10(b) 不在主執行緒讀檔，既有測試要求 `refresh` 含 `loadBackgroundJobs(` | 把呼叫寫在 `refresh` 內、但交給背景佇列執行的 closure 裡 |
| 6 | `refresh()` 改成背景讀檔後，呼叫完馬上讀 `model` 會讀到舊快照 | 逐一盤點 10 個呼叫處；要用結果的改寫成 `refresh(then:)`（app C3-13 到 C3-15） |
| 7 | A5 防止閒置睡眠，B1 決定不防止闔蓋睡眠 | 不衝突：只在前處理期間擋閒置睡眠，擋不住闔蓋 |

### 7.3 還沒有證實的部分

1. B1 醒後聲音錯開的成因沒有直接驗證；1.0 秒的補正門檻是假設，要靠 4.4.2 證明。
2. 6.0 與 30.0 秒的 CPU 上限、600 與 1,800 秒的等待上限，都沒有實測依據。
3. 2026-12-09 的中斷原因仍未知，本 epic 不宣稱已修。
4. 新轉錄環境只驗過匯入與一段短語音，長會議的品質要看補跑的 8 場。
5. 無聲告警遇到一格有聲就解除，偶發的雜音也會解除它，之後要再安靜 180 秒才會重新告警。
6. 醒後還沒錄到內容就停止時也發通知（capture C-4.1.19），是依 Q5 字面訂的，沒有單獨問過使用者。
7. 4.4.8 的藍牙失敗不一定造得出來；沒觸發時，G9 只有自動測試的證據。

### 7.4 合併流程

1. adapter 從 `origin/main` 讀本檔，所以本 epic 的文件要先合進 `main`。
2. adapter 不允許縮小需求。分批合併時，前面的 PR 必然有條目還沒成立，預期 gate 判 hold，要由使用者合併。
3. CI 只跑部分測試，不含 Swift 與增量轉錄，CI 綠不能當證據。
4. 名稱清單的預設位置（主工作區 `_tpm/runs/client-names.txt`）目前沒有檔案。建立它要使用者同意；沒有它就不能 push（4.3.5）。
