# spec：pipeline（前處理、增量轉錄與 doctor）

- 上游：`../../intent.md`（已核准）；做法見 `design.md` 與 `adr/adr-rf-asr-env.md`。縮寫同 intent（`MR`、`MS`）。
- 條文編號 P1–P5 只在本子計劃內引用，不是任務編號。
- 測試檔省略前綴 `tests/record/test_rf_pipeline_`，例如 `env::test_x` 指 `test_rf_pipeline_env.py` 的 `test_x`。

## 1. 影響系統

| 檔案 | 改什麼 | Story | 子任務 |
|---|---|---|---|
| `bin/lib/_asr_env.py`、`bin/lib/_asr_env.txt`（新） | 解析規則、安裝、doctor 查詢；版本鎖定 | A1、A2 | `pipeline-asr-env` |
| `bin/lib/_asr_worker.py` | 換到轉錄環境；逾時重試；等待判準 | A1、A5 | `pipeline-asr-env` |
| `bin/_diarize_pyannote.py`、`bin/diarize.sh`、`bin/_merge_speakers.py`、`bin/_render.py` | 接受沒有人聲的結果 | A4 | `pipeline-no-speech` |
| `bin/lib/_record_lib.py` | 判斷逐字稿是否空白、判斷並寫入 `prep.notice` | A4 | `pipeline-no-speech` |
| `bin/transcribe.sh` | 用解析出的 CLI；空白結果算成功 | A1、A4 | `pipeline-prep` |
| `bin/meeting.sh` | doctor、prep 的沒有人聲處理、防閒置睡眠 | A2、A4、A5 | `pipeline-prep` |
| `meeting-transcribe`、`meeting-speakers`、`meeting-summary` 的 `SKILL.md` | 說明新環境與沒有人聲的結果 | A1、A4 | `pipeline-prep` |

不改：`record.sh`、`_record_finalize.py`、`config.json`、`setup-diarize.sh`、所有 Swift 檔、所有既有測試與替身。

## 2. 介面

### 2.1 `bin/lib/_asr_env.py`

| 子指令 | 輸出與結束碼 |
|---|---|
| `cli [--json]` | 整檔轉錄要用的 `mlx_whisper` 路徑；0 找到、3 都沒有 |
| `python [--json]` | worker 要用的 Python 路徑；0 |
| `install` | 安裝或升級；0 完成或已是最新、2 沒有 `uv`、3 建立或安裝失敗、4 匯入驗證失敗、5 目標是既有的一般目錄（不動它） |
| `doctor` | design §3 表格的一到兩行；一律 0 |

- `--json` 輸出 `{"path": …, "source": "wrapper"|"venv"|"system"|null, "venv": <路徑>, "ready": <bool>, "stale": <bool>}`。
- 環境變數 `MH_ASR_VENV`：轉錄環境路徑，預設 `~/.meeting-harness/asr-venv`。
- 完成標記 `<環境>/mh-asr-env.json`：`{"lock": <_asr_env.txt 的 sha256>, "python": <版本>, "installedAt": <ISO 時間>}`。

### 2.2 `.pipeline-state.json`（給 `app`）

`prep` 新增選用鍵 `notice`：

| 值 | 意義 | stage |
|---|---|---|
| `no_meeting_audio` | 沒有人聲，而且系統聲音整場是空的 | 都是 `done` |
| `no_speech` | 沒有人聲，其他情況 | 都是 `done` |
| 沒有這個鍵 | 現況 | 現況 |

「沒有人聲」的判定：

- **這場做講者分離**（`prep.expect` 含 `diarize`）：分離成功，而且 `diarization.json` 的 `segments` 是空陣列。逐字稿有沒有文字都一樣。
- **這場不做講者分離**：引擎成功、段落檔合法，而且所有文字都是空白（`transcript-empty` 回 0）。有任何文字就不算，因為沒有分離結果可以對照。

只在這次 `runId` 的 `expect` 全部 `done` 時才寫；任何 stage 失敗時一定沒有這個鍵。

### 2.3 `bin/lib/_record_lib.py`

- `transcript-empty <場次>`：段落檔合法而且所有文字都是空白時回 0；其他（含缺檔、壞檔）回 1；參數錯 2。
- `prep-notice <場次> <runId>`：判斷並寫入 `prep.notice`，stdout 印寫入的值（沒有就不印）；成功或不需要寫回 0、寫不進回 1、參數錯 2。

### 2.4 給 README 的指令（給 `app`）

第一次安裝與升級相同：`python3 bin/lib/_asr_env.py install`（需要 `uv`：`brew install uv`；約 1.1 GB）。確認結果：`bash bin/meeting.sh doctor`。

## 3. 對既有條文的修訂（delta）

| 條文 | 現行 | 改為 |
|---|---|---|
| MS §3.5 | `prep` 有 `runId`、`startedAt`、`expect` | 加選用鍵 `notice`（§2.2） |
| MS §3.9、§4.11.1 | worker 由 `record.defaults.json` 的 `python3` 執行 | 啟動方式不變；`run` 開始時改以轉錄環境重新執行自己。`stitch` 不換 |
| MS §4.7.3 | 保留 `mlx_whisper` CLI 接縫 | 保留；PATH 最前面是包裝程式時照用，否則用轉錄環境的 CLI |
| `transcribe.sh` 的結束碼（MS:41） | 空白結果回 3 或 4 | 引擎成功但沒有文字時回 0；全部引擎失敗仍回 3 |
| MS §4.8.3 | `diarize.sh` 失敗記 `failed` | 不變；沒有人聲不再算失敗 |
| MS §4.8.10 | 全部成功印 ✅ | 不變；有 `notice` 的場次在 ✅ 之後各加一行說明 |
| MS §4.11.7 | worker 還活著且 60 秒內有心跳時先等 | 持有 `worker.lock` 就等，放棄條件見 P4.5、P4.6。「不完整就整檔重轉」不變 |
| `meeting local`（沒有既有條文；`bin/meeting.sh:447-454`、`README.md:117,373`） | 除了已有 `summary.md` 的場次，都做本機總結，成功後發佈 | 有 `prep.notice` 的場次也跳過，不總結、不發佈（使用者 2026-12-26 決定）。結束碼不變 |

MR §4.28.4（ffprobe 30 秒）、MR §6 第 108 條（`zsh -lc`）、MS §4.1.4（頂層 26 個檔）不變。

## 4. 驗收條件

### P1 轉錄環境（A1）

| # | 條件 | 測試 |
|---|---|---|
| P1.1 | 當轉錄環境可用、PATH 上沒有包裝程式時，`cli` 應回該環境的 `bin/mlx_whisper`、`python` 應回該環境的 `bin/python`，`source` 都是 `venv`。 | `env::test_resolve_venv` |
| P1.2 | 當 PATH 上第一個 `mlx_whisper` 的前兩行沒有寫死 Python 直譯器的絕對路徑時，`cli` 應回它，`source` 是 `wrapper`，即使轉錄環境可用。 | `env::test_wrapper_on_path_wins` |
| P1.3 | 當環境不存在、缺標記或 `bin/python` 不可執行時，解析應回系統的路徑（`source` 為 `system`），stderr 印恰一行含 `_asr_env.py install` 的警告。 | `env::test_not_ready_falls_back` |
| P1.4 | 判斷環境可不可用時，系統不得執行該環境的 Python。 | `env::test_ready_check_does_not_run_python` |
| P1.5 | 當使用者 site-packages 有會讓 `mlx_whisper` 匯入失敗的套件、又沒有轉錄環境時，worker 與 `transcribe.sh` 應以 `PYTHONNOUSERSITE=1` 執行引擎並成功。 | `worker::test_broken_user_site_worker`、`prep::test_broken_user_site_transcribe` |
| P1.6 | 當轉錄環境可用時，`_asr_worker.py run` 應以該環境的 Python 執行，pid 不變，而且只重新執行一次；`stitch` 不得換環境。 | `worker::test_run_reexec_into_venv`、`worker::test_stitch_no_reexec` |
| P1.7 | 當轉錄環境可用、PATH 上是一般安裝的 `mlx_whisper` 時，`transcribe.sh` 應呼叫轉錄環境的 CLI，且不得把 `PYTHONPATH` 傳給它。 | `prep::test_transcribe_uses_venv_cli` |
| P1.8 | 當執行 `install` 且全部步驟成功時，系統應寫標記並以原子方式切換 symlink；再跑一次應回 0 且不重新安裝。 | `env::test_install_and_idempotent`（替身 `uv`） |
| P1.9 | 若 `install` 的建立、安裝或匯入驗證失敗，則系統應分別回 3、3、4，原有的環境與 symlink 不變。 | `env::test_install_failure_keeps_old` |
| P1.10 | 若沒有 `uv`，則 `install` 應回 2；若目標路徑是一般目錄，則應回 5。兩者都不得改動任何檔案。 | `env::test_install_refuses` |
| P1.11 | 當升級完成時，系統應保留舊環境目錄並印出它的路徑。 | `env::test_upgrade_keeps_old_dir` |
| P1.12 | `_asr_env.txt` 的每個套件應為精確版本（`==`）並帶 `--hash`，且包含 `mlx-whisper==0.4.3`。 | `env::test_lock_pinned` |
| P1.13 | 本子計劃的 commit 不得改動 `bin/record.sh`、`tools/MeetingRecorder/` 與既有測試；`bin/` 頂層維持 26 個檔。 | `git diff --name-only <起點> <終點>`，起點與終點照總覽 `plan.md` §3.1；`bash bin/_lint.sh` |

### P2 doctor（A2）

| # | 條件 | 測試 |
|---|---|---|
| P2.1 | 當 PATH、`PYTHONPATH`、目前的 `python3` 不同，但 `HOME` 與 `MH_RECORD_HOME` 相同時，`_asr_env.py doctor` 的輸出應逐字相同。 | `doctor::test_same_answer_any_shell` |
| P2.2 | 當轉錄環境可用且匯入成功時，第一行應以 `✓ mlx-whisper` 開頭並含環境路徑。 | `doctor::test_venv_ok` |
| P2.3 | 當沒有轉錄環境、兩條路徑都能匯入時，第一行應以 `✓ mlx-whisper（系統 Python）` 開頭，第二行應含 `⚠` 與安裝指令。 | `doctor::test_system_ok_hint` |
| P2.4 | 若 worker 或自動前處理任一條不能匯入，則第一行應以 `✗ mlx-whisper` 開頭，並指出是「增量轉錄」還是「自動前處理」。 | `doctor::test_failure_names_path` |
| P2.5 | 當環境的標記與目前的 `_asr_env.txt` 不符時，doctor 應提示用 `install` 升級，第一行仍依能不能匯入決定。 | `doctor::test_stale_hint` |
| P2.6 | 當有 token 且本機快取完整時，doctor 應顯示 `✓` 與「模型已在本機」，不得查詢線上授權，不得出現「尚未授權」。 | `doctor::test_cached_model_no_auth_warning` |
| P2.7 | 當快取不完整且線上回 401、403 或連不上時，doctor 應分別說明 token 可能無效、條款尚未接受、無法連線，並附上 HTTP 碼。 | `doctor::test_auth_codes` |
| P2.8 | 不論結果如何，`meeting.sh doctor` 應回 0，且輸出不得含 token 的值。`meeting.sh doctor` 的 `mlx-whisper` 行應來自 `_asr_env.py doctor`。 | `doctor::test_meeting_doctor` |

### P3 沒有人聲（A4）

| # | 條件 | 測試 |
|---|---|---|
| P3.1 | 當 pyannote 回傳空的結果（布林值為假）時，`_diarize_pyannote.py` 應寫 `segments: []`、`numSpeakers: 0` 的 `diarization.json` 並回 0，不寫語者向量。 | `nospeech::test_pyannote_empty_result` |
| P3.2 | 當分離結果沒有人聲時，`diarize.sh` 應回 0 且不執行聲紋比對；分離真的失敗時仍回 5。 | `nospeech::test_diarize_sh_empty` |
| P3.3 | 當講者段是空陣列時，`_merge_speakers.py` 應回 0，把所有文字歸 `SPEAKER_?`，檔頭含「沒有偵測到人聲」。沒有逐字段但有講者段時仍回 3；`diarization.json` 沒有 `segments` 陣列時應回 3。 | `nospeech::test_merge_empty`、`nospeech::test_merge_still_rejects` |
| P3.4 | 當講者段是空陣列且品質檔列出可疑段落時，`--annotate-speakers` 應在該段文字前加「（聽不清）」。 | `nospeech::test_annotate_empty_diarization` |
| P3.5 | 當逐字稿與講者段都是空的時，`_render.py --vtt` 應回 0，產出不含字幕的合法 WebVTT。 | `nospeech::test_vtt_empty` |
| P3.6 | 當引擎成功但所有段落文字都是空白時，`transcribe.sh` 應回 0、寫出 raw（檔頭含「沒有偵測到人聲」，引擎輸出原樣保留）與段落檔。增量拼接的空白結果也相同。 | `prep::test_transcribe_blank_ok` |
| P3.7 | 若所有引擎都失敗，則 `transcribe.sh` 應照舊回 3。 | 既有 `test_ms_asr_robust.py` |
| P3.8 | 當分離沒有人聲、有系統音量紀錄且沒有任何一格大於 -60 dBFS 時，prep 應使兩個 stage 都為 `done`，`prep.notice` 為 `no_meeting_audio`。 | `prep::test_notice_no_meeting_audio` |
| P3.9 | 當分離沒有人聲、系統音量有任一格大於 -60 dBFS，或沒有音量紀錄時，`prep.notice` 應為 `no_speech`。逐字稿有沒有文字都一樣。 | `prep::test_notice_no_speech` |
| P3.10 | 若逐字稿沒有文字、但分離有人聲，則 `transcribe` 應為 `failed`，且沒有 `notice`。 | `prep::test_blank_text_with_voice_fails` |
| P3.11 | 當有人聲（包含系統聲音為空、麥克風有人聲）或任何 stage 失敗時，不得有 `notice`；重跑後有人聲時，上一次的 `notice` 應消失。 | `prep::test_no_notice_cases` |
| P3.12 | 當這次 prep 有 `notice` 時，結尾應印 ✅，並逐場印「沒有錄到會議聲音，可能找不到音源」或「沒有偵測到人聲」；結束碼為 0。 | `prep::test_banner_notice` |
| P3.13 | 當場次有 `notice` 時，`meeting.sh local` 不得對它執行本機總結，也不得執行發佈，應印一行「沒有偵測到人聲，不產生總結」並繼續處理其他場次；`stages` 不得有這次寫入的 `summarize`、`publish`，結束碼與現在相同。 | `prep::test_local_skips_notice` |
| P3.14 | `meeting-transcribe`、`meeting-speakers`、`meeting-summary` 的 `SKILL.md` 應各有「沒有人聲」段落；`meeting-summary` 的該段應含 `no_meeting_audio`、`no_speech` 與「不得編造」。 | `docs::test_skills_no_speech` |
| P3.15 | 當這場不做講者分離、引擎成功但逐字稿沒有文字時，prep 應使 `transcribe` 為 `done`、`stages` 沒有這次寫入的 `diarize`，並寫 `notice`：系統音量紀錄有資料而且沒有任何一格大於 -60 dBFS 時為 `no_meeting_audio`，其他情況（含沒有音量紀錄）為 `no_speech`。 | `prep::test_notice_without_diarize` |
| P3.16 | 當這場不做講者分離、逐字稿有文字時，不得有 `notice`；若所有引擎都失敗，則 `transcribe` 應為 `failed`，也不得有 `notice`。 | `prep::test_no_notice_without_diarize` |

### P4 增量轉錄（A5）

| # | 條件 | 測試 |
|---|---|---|
| P4.1 | 當某個 ffprobe 或 ffmpeg 步驟逾時一次、之後成功時，worker 應以 `complete` 結束，已完成的窗不重做。 | `worker::test_timeout_retry_keeps_windows` |
| P4.2 | 若同一步驟連續 5 次逾時（間隔 5、10、20、40 秒），則 worker 應記 `failed`、回 2，已完成的 `w-*.json` 保留在原處。 | `worker::test_timeout_exhausted`（縮短間隔） |
| P4.3 | 若錯誤不是逾時，則 worker 不得重試。 | `worker::test_other_error_no_retry` |
| P4.4 | 當 `worker.lock` 被持有、心跳已超過 60 秒時，`stitch` 應繼續等；worker 完成後應回 0。 | `worker::test_wait_with_stale_heartbeat` |
| P4.5 | 若鎖被持有，但等待端的單調時鐘連續 600 秒看不到心跳或窗數變化，則 `stitch` 應回 3，原因寫「還在但沒有進展」。 | `worker::test_wait_stalled`（縮短常數） |
| P4.6 | 若錄製已停止、心跳正常，但 1,800 秒沒有新的窗，則 `stitch` 應回 3；錄製仍在進行時不得因此放棄。「已停止」沿用 `recording_phase()`：phase 仍是 `recording` 但錄製程序的 pid 已不在（`gone`）也算停止，否則接手收尾的場次會一直等。 | `worker::test_wait_no_new_window`（縮短常數） |
| P4.7 | 當第一次讀到 `running`、而 worker 在檢查鎖之前完成時，`stitch` 應重讀狀態並採用結果。 | `worker::test_finish_race` |
| P4.8 | 若鎖沒有被持有且狀態不是 `complete`，則 `stitch` 應立即回 3，原因分別寫「worker 已不在」或「worker 回報失敗」並附 `state.json` 的錯誤。 | `worker::test_reasons` |
| P4.9 | 當 prep 開始且系統有 `caffeinate` 時，`meeting.sh` 應以 `-i -w <自己的 pid>` 啟動它一次，處理多場也只有一次；沒有 `caffeinate` 時 prep 行為不變。 | `prep::test_caffeinate_once`、`prep::test_no_caffeinate` |

### P5 整體

| # | 條件 | 測試 |
|---|---|---|
| P5.1 | 既有的 `tests/record` 在有、無轉錄環境的機器上都應全數通過，且不載入真的模型。 | `$PY -m unittest discover -s tests/record -t .`，另以 `MH_ASR_VENV` 指向可用的替身環境再跑一次 |
| P5.2 | `bash bin/_lint.sh` 應通過；`bin/lib/_asr_env.py` 應能以 Python 3.9 語法解析。 | 指令；`env::test_py39_syntax` |
| P5.3 | 安裝轉錄環境後，doctor 的 `mlx-whisper` 那一行在互動 shell 與 `zsh -lc` 都是 ✓ 且文字相同。 | 實機，主 session |
| P5.4 | 補跑缺逐字稿的 8 場後，每場應有逐字稿，或有 `notice`。 | 實機，主 session |

## 5. 疑慮

1. **系統聲音為空、但麥克風有人聲時不提示。** 使用者的答覆限定在「沒有人聲的錄音」，這裡照字面寫。實際紀錄中 3 場系統聲音為空，就有 1 場成功產出分離結果，屬於這種；線上會議會因此只留下自己的聲音，前處理完成時沒有提示。180 秒的無聲告警仍會出現。改成也提示的話，面對面開會每次都會收到。使用者 2026-12-26 決定不警示。
2. **大綱對 `no_meeting_audio` 的說明比較寬**（「系統聲音整場是空的」），沒寫出「沒有人聲」這個前提。彙整時已依 §2.2 修正大綱。
3. **分離漏聽**：很小聲的人聲可能被報成「沒有偵測到人聲」。逐字稿文字仍保留，不會遺失。
4. **心跳停頓的原因仍未知。** P4.4 讓判斷不再依賴它，但沒有消除它。
5. **A5 不保證變快**：2026-12-01 那場的講者分離花了 3,039 秒，不在本項範圍。
6. **worker 真的死掉仍會整檔重轉**（當機、重開機）。這是既有決定，沒有改。
7. **長會議品質沒有驗過**：新環境的套件版本與目前不同，只驗證過匯入與一段短語音。補跑 8 場時要看實際結果。
8. **`PYTHONPATH`**：worker 重新執行時保留它，既有測試靠它換替身。使用者若在登入環境全域設定 `PYTHONPATH`，worker 仍可能受影響；整檔轉錄已排除。
9. **doctor 的 OCR 那一行有同樣的盲點**（查目前 shell 的 `python3`，`bin/meeting.sh:129`）。intent 的 A2 只涵蓋轉錄引擎，本次不改，列為衍生工作。
10. **CI 綠不能當證據**：CI 只跑部分測試（intent §2 共同驗收）。
11. **`meeting local` 跳過沒有人聲的場次，超出 intent 字面**（intent 只要求總結「要能讀」這種結果）。使用者 2026-12-26 同意，並已知道代價：人聲偵測漏聽時，那一場也沒有總結、不會發佈。補救方式是聽過之後自己執行 `meeting summarize-local <場次>`，它不看 `notice`，也不發佈。
12. **不做分離、逐字稿又沒有文字時，分不出是真的沒人說話，還是引擎漏轉。** 沒有分離結果可以對照，所以報 `done` 加 `notice`，不報失敗。六種會議型態預設都做分離，只有 `config.json` 關掉分離時才會遇到。

## 6. 整合修訂與例外

- 既有測試修改：無。intent §5.2 的 7 項都不屬於本子計劃。
- 與大綱的差異：子任務 4 個（大綱預估 3 個），因為 profile 要求測試先行，測試獨立成一個；範圍內的 `config.json`、`bin/setup-diarize.sh`、`RecordingSession+AsrWorker.swift` 用不到，不改。
- 使用者 2026-12-26 已決定的設計細節（spec＋plan 的閘門 2 已核准（使用者 2026-12-26，`01aef15`））：§5 第 1、11 點；P4.5、P4.6 的 600 與 1,800 秒；前處理期間以 `caffeinate -i` 防閒置睡眠（代價：用電池時較耗電，擋不住闔蓋）。
