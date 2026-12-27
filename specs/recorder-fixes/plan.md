# plan：recorder-fixes（總覽）

- 上游：`spec.md`、`design.md`。各子任務的細部要點在 `sub/<id>/plan.md`。子任務 id 是短名，不是任務編號。
- 共 12 個子任務：三個子計劃 11 個，另加跨子計劃的 `int-contract`。
- 路徑縮寫：`Core/`、`Capture/`、`Trigger/` 在 `tools/MeetingRecorder/Sources/` 底下。

## 1. 子任務

子計劃的順序：`pipeline` 與 `capture` 同時做，`app` 等兩者都合併後再做。

| 層 | id | kind | 依賴 | 擁有的檔案 |
|---|---|---|---|---|
| 1 | `pipeline-tests` | test | — | `tests/record/test_rf_pipeline_*.py` |
| 1 | `capture-red` | test | — | `tests/record/` 的 `test_rf_capture_static.py`、`test_rf_capture_e2e.py`、`test_rf_capture_finalize.py`、`test_t7_fixes.py`、`test_static_rules.py`、`e2e_check.py`；`tools/MeetingRecorder/Tests/` 的 `RFCaptureTests.swift`、`main.swift`、`ControlTests.swift`、`R3SyncTests.swift` |
| 2 | `pipeline-asr-env` | code | `pipeline-tests` | `bin/lib/` 的 `_asr_env.py`、`_asr_env.txt`、`_asr_worker.py` |
| 2 | `pipeline-no-speech` | code | `pipeline-tests` | `bin/` 的 `_diarize_pyannote.py`、`diarize.sh`、`_merge_speakers.py`、`_render.py`；`bin/lib/_record_lib.py` |
| 2 | `capture-core` | code | `capture-red` | `Core/` 的 `Detectors`、`Records`、`Segments`、`SegmentScheduler`、`Preflight`、`WindowList`、`SleepWatch`、`AudibleApps`；`Capture/RecordingSession+Segments.swift` |
| 3 | `pipeline-prep` | code | `pipeline-asr-env`、`pipeline-no-speech` | `bin/meeting.sh`、`bin/transcribe.sh`；`.claude/skills/` 的 `meeting-transcribe`、`meeting-speakers`、`meeting-summary` |
| 3 | `capture-session` | code | `capture-core` | `Capture/` 的 `RecordingSession.swift` 與它的 `+Monitor`、`+Stop`、`+Sleep`；`bin/lib/_finalize_state.py` |
| 3 | `capture-preflight` | code | `capture-core` | `Capture/` 的 `PreflightRunner`、`WindowSource`、`AudioProcesses` |
| 4 | `app-tests` | test | 第 1–3 層 | `tests/record/` 的 `test_ms_record_finish.py`、`test_rf_app_static.py`、`test_rf_app_docs.py`、`test_rf_app_status.py`；`tools/MeetingRecorder/Tests/MSCoreTests.swift` |
| 4 | `int-contract` | test | 第 1–3 層 | `tests/record/test_rf_int_contract.py` |
| 5 | `app-menubar` | code | 第 1–4 層 | `Trigger/`；`Core/` 的 `Trigger`、`Control`、`Appearance`、`Settings`、`BackgroundFinalize` |
| 5 | `app-cli-docs` | code | 第 1–4 層 | `bin/record.sh`、`README.md`、`.claude/skills/meeting-record/` |

- 同一層的子任務檔案不重疊，可以平行；`pipeline` 與 `capture` 互不相依，不必等對方的同一層。
- 「第 1–3 層」「第 1–4 層」在子任務清單的 `depends_on` 一律展開成實際的子任務 id。
- `Sources/main.swift` 沒有子任務擁有，也不得修改：它只分派子指令，視窗清單的查詢與排序都在 `Capture/WindowSource.swift` 的 `WindowListing`。
- 多一個 `int-contract` 的理由：兩種語言、三個子計劃各寫一份的字串與判定，任何一個子計劃的測試都看不到另一邊。

## 2. `int-contract` 的要點

- 測試類別照 `spec.md` §4.2：`NoticeContract`、`SilenceContract`、`TakeoverContract`、`DocsContract`、`SleepContract`。
- 第 5 層開始前的紅燈：`NoticeContract`、`SilenceContract` 由 `app-menubar` 轉綠；`TakeoverContract`、`DocsContract` 由 `app-cli-docs` 轉綠。`SleepContract` 是守門測試，一開始就該是綠的。
- 只用暫存目錄的合成場次與替身，不寫 `~/.meeting-harness/`。

## 3. 要跑的指令

### 3.1 每層合併後

```
PY=/Library/Frameworks/Python.framework/Versions/3.12/bin/python3
export TMPDIR="$(mktemp -d)" LC_ALL=en_US.UTF-8
bash bin/_lint.sh && bash bin/meeting.sh doctor
$PY -m unittest discover -s tests/record -t .
/bin/bash tools/MeetingRecorder/Tests/run.sh
MH_RECORDER_DEST="$(mktemp -d)" bash tools/MeetingRecorder/build.sh
```

不在表內的失敗一律停下處理，不得進下一層：

| 合併後 | 允許仍紅的 Python 測試 | Swift 測試 |
|---|---|---|
| 第 1 層 | `test_rf_pipeline_*`、`test_rf_capture_static`、`test_rf_capture_finalize`，以及 `test_t7_fixes`、`test_static_rules` 中檢查「180 秒」的兩支 | 編譯失敗，只因缺 capture spec §3 的名稱 |
| 第 2 層 | 由 `pipeline-prep` 轉綠的 `test_rf_pipeline_*`（pipeline plan §4），以及第 1 層列出的 capture 各項 | 全綠 |
| 第 3 層 | 無 | 全綠 |
| 第 4 層 | `test_rf_app_*`、`test_rf_int_contract`、`test_ms_record_finish` 中 `recording` 接手的測試 | 編譯失敗，只因缺 app design §3 的名稱 |
| 第 5 層 | 無 | 全綠 |

- 第 3 層合併後，另以 `MH_ASR_VENV` 指向可用的替身環境再跑一次 Python 全量測試（pipeline P5.1）。
- `doctor` 永遠回 0，要看有沒有「✓ mlx-whisper」那一行（第 3 層起）。

「本子計劃的 commit」（pipeline P1.13、capture C-4.7.2、app Z-2）的量法：合併前對每個子任務分支執行下列指令，該子計劃各分支結果的聯集就是核對對象。

```
BASE_SHA="$(git merge-base feature/recorder-fixes feature/recorder-fixes--<子任務 id>)"
git diff --name-only "$BASE_SHA" feature/recorder-fixes--<子任務 id>
```

主 session 把每個起點與終點的 sha 記進 build 段的紀錄，合併後才能重查。整個 epic 的核對用 `5b7fd6e` 當起點（spec 4.3.3）。

### 3.2 每次 push 前的名稱掃描（主 session，spec 4.3.5）

1. 清單：主工作區的 `_tpm/runs/client-names.txt`，只存在本機、已被 `.gitignore` 排除。目前沒有這個檔。由主 session 在使用者同意後建立一次（做法同 `specs/auto-merge/runbook.md` 第 3 步第 4 點）；不讀出、不印出內容，也不把任何名稱寫進 repo 或 commit。
2. 掃描檔案與 commit 訊息：

```
NAMES="<主工作區>/_tpm/runs/client-names.txt"
MSG="$(mktemp)"; git log --format=%B origin/main..HEAD > "$MSG"
git diff -z --name-only --diff-filter=d origin/main...HEAD | xargs -0 python3 tools/merge_gate_project/scan_names.py --names-file "$NAMES"
python3 tools/merge_gate_project/scan_names.py --names-file "$NAMES" "$MSG"
```

3. 兩次都印「沒有」並回 0 才能進到「請使用者同意 push」；其他結果都停下，只回報有沒有，不印命中內容。
4. agent 不跑這一步；清單在 run 目錄底下，守門規則會擋。

## 4. PR 切法（建議）

修改既有檔的上限是 300 行或 15 檔；`capture` 約 19 檔、`app` 約 16 檔，都要再拆。依序合併：

| 順序 | 內容 | 說明 |
|---|---|---|
| 1 | 本 epic 的文件 | merge gate 要從 `main` 讀 spec |
| 2 | `pipeline` 全部 | 約 11 檔；不必重建 app 就能修好 A1 |
| 3 | `capture-core`，加 `capture-red` 的第一個 commit | 約 11 檔 |
| 4 | `capture-session`、`capture-preflight`，加 `capture-red` 的第二個 commit | 約 8 檔 |
| 5 | `app-cli-docs`，加 `app-tests` 的第一個 commit | 約 4 檔 |
| 6 | `app-menubar`、`int-contract`，加 `app-tests` 的其餘 commit | 約 12 檔 |

行數要等實作後才知道，超過 300 行時再與使用者商量。每次推送與開 PR 都要先做 §3.2，並取得使用者當下同意。

## 5. 合併後的實機步驟（主 session，每一步都要使用者當下同意）

1. 安裝轉錄環境、在兩種 shell 跑 doctor、補跑 8 場（spec 4.4.1）。
2. 重建安裝前，先在待機、錄製中、暫停、收尾中各記下一次選單的項目、順序與文字，當作 4.4.7 的比對基準。
3. 重建並安裝 app，量待機與錄製中的 CPU（4.4.3）。量測期間不切換外觀、不開選單。
4. 切換深淺色、增加對比、減少透明度，待機與錄製中各看一次圖示（4.4.6）；四個階段各開一次選單，與第 2 步比對（4.4.7）。
5. 讓一個 app 播放聲音，看 `windows` 與選單「錄其他視窗」的順序，以及按 Enter 的預設（4.4.9）。
6. 以藍牙耳機開錄一次，看重試與錯誤代碼的 log（4.4.8）。
7. 錄一場測試：闔蓋一次，打開後再錄 3 分鐘以上；再讓一路無聲滿 180 秒後恢復（4.4.2、4.4.4）。
8. 另錄一場測試，中途結束錄製程序，看通知並收尾（4.4.5）。
