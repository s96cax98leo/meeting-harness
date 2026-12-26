# 驗證報告：recorder-fixes／pipeline 分片（sdlc-test，第 7 次驗證）

- 驗證對象：`feature/recorder-fixes` @ `b38912ece1f67ea33d76ca8aa81d13ee4bc12bd2`；開工與測試跑完後各查一次 HEAD，兩次相同。
- 依據：`sub/pipeline/spec.md` §4，共 50 條。
- 結論：**pass 48、fail 0、not_verifiable 2**（P5.3、P5.4，都要實機，由主 session 之後做）。
- **要注意**：P2.1 的驗收測試有一個缺口，分不出 doctor 有沒有沿用目前 shell 的 `PATH`。產品行為另外驗過，是對的，所以仍判 pass。詳見 §4。
- 第 6 次驗證的是同一個 HEAD；這次所有指令都重跑，沒有沿用舊結果。抽查與變異腳本是前幾次寫的，這次讀過內容後重跑。
- log 都在 `_tpm/runs/20261225-sdlc-recorder-fixes/test/logs/`，下表只寫檔名。Python 用 framework 的 3.12。
- 沒有安裝轉錄環境，沒有碰執行中的 app。

## 1. 機械檢查

| # | 指令 | 結果 | log |
|---|---|---|---|
| V1 | `bash bin/_lint.sh` | 回 0，26 個檔 | `verify-pipeline-7-lint.log` |
| V2 | `bash bin/meeting.sh doctor`（`MH_DIARIZE_VENV`、`MH_RECORD_HOME` 指到不存在的路徑） | 回 0；有「✓ mlx-whisper（系統 Python）」，下一行提示還沒有專用環境 | `verify-pipeline-7-doctor.log` |
| V3 | `python3 -m unittest -v` 跑 6 個 `test_rf_pipeline_*` 與 `test_ms_asr_robust` | 57 支全過，沒有 skip | `verify-pipeline-7-rf.log` |
| V4 | `python3 -m unittest discover -s tests/record -t .`，`MH_ASR_VENV` 指到不存在的路徑 | 650 支全過，沒有 skip | `verify-pipeline-7-full-novenv.log` |
| V5 | 同 V4，`MH_ASR_VENV` 指到可用的替身環境（開跑前確認 `source` 為 `venv`、`ready` 為 true） | 650 支全過，沒有 skip | `verify-pipeline-7-full-venv.log` |
| V6 | 對抗性抽查（§5） | 4 支全過 | `verify-pipeline-7-adv.log` |
| V7 | 變異測試（§4） | 回 1：對照 18 支全綠；18 種改壞有 17 種變紅，1 種沒有（P2.1） | `verify-pipeline-7-mutate.log` |
| V8 | P2.1 補充抽查（§4） | 2 支全過 | `verify-pipeline-7-adv-path.log` |

V2 因為 `MH_RECORD_HOME` 不存在，「增量轉錄」那條路徑不適用，只檢查了「自動前處理」；兩條都檢查的情況由 `doctor::` 測試以替身驗。
V4、V5 是 P5.1 本身要求才跑全量。

## 2. 逐條結果

測試名省略前綴 `tests/record/test_rf_pipeline_`；沒有另外註明的，證據都是 V3，而且讀過測試的斷言，與條文相符。標「V7」的，把對應的實作改壞後該測試會變紅。

| 條目 | 結果 | 證據 |
|---|---|---|
| P1.1 | pass | `env::test_resolve_venv` |
| P1.2 | pass | `env::test_wrapper_on_path_wins`；V7 |
| P1.3 | pass | `env::test_not_ready_falls_back` |
| P1.4 | pass | `env::test_ready_check_does_not_run_python` |
| P1.5 | pass | `worker::test_broken_user_site_worker`、`prep::test_broken_user_site_transcribe`；兩支都先確認不排除時會失敗；V7（transcribe 部分） |
| P1.6 | pass | `worker::test_run_reexec_into_venv`、`worker::test_stitch_no_reexec` |
| P1.7 | pass | `prep::test_transcribe_uses_venv_cli`；V7 |
| P1.8 | pass | `env::test_install_and_idempotent`（替身 `uv`） |
| P1.9 | pass | `env::test_install_failure_keeps_old`；V7 |
| P1.10 | pass | `env::test_install_refuses` |
| P1.11 | pass | `env::test_upgrade_keeps_old_dir` |
| P1.12 | pass | `env::test_lock_pinned` |
| P1.13 | pass | 4 個子任務的 `git diff --name-only <起點> <終點>`（§3）沒有 `bin/record.sh`、`tools/MeetingRecorder/`、既有測試；V1 為 26 個檔 |
| P2.1 | pass | `doctor::test_same_answer_any_shell`；V8 補驗 `PATH` 的部分（§4） |
| P2.2 | pass | `doctor::test_venv_ok` |
| P2.3 | pass | `doctor::test_system_ok_hint`；V2 的實際輸出也相符 |
| P2.4 | pass | `doctor::test_failure_names_path` |
| P2.5 | pass | `doctor::test_stale_hint` |
| P2.6 | pass | `doctor::test_cached_model_no_auth_warning`（替身 `curl` 沒有被呼叫） |
| P2.7 | pass | `doctor::test_auth_codes`；V7 |
| P2.8 | pass | `doctor::test_meeting_doctor` |
| P3.1 | pass | `nospeech::test_pyannote_empty_result`；V7 |
| P3.2 | pass | `nospeech::test_diarize_sh_empty` |
| P3.3 | pass | `nospeech::test_merge_empty`、`nospeech::test_merge_still_rejects`；V7 |
| P3.4 | pass | `nospeech::test_annotate_empty_diarization` |
| P3.5 | pass | `nospeech::test_vtt_empty` |
| P3.6 | pass | `prep::test_transcribe_blank_ok` |
| P3.7 | pass | 既有 `test_ms_asr_robust.py`（V3）；`prep::test_no_notice_cases` 的「轉錄失敗」場次也記為 failed |
| P3.8 | pass | `prep::test_notice_no_meeting_audio`；V6 另驗剛好 -60 與全是 null；V7 |
| P3.9 | pass | `prep::test_notice_no_speech`；V6 另驗 -59.99 與壞的 `manifest.json` |
| P3.10 | pass | `prep::test_blank_text_with_voice_fails`；V6 另驗重跑後仍是 failed；V7 |
| P3.11 | pass | `prep::test_no_notice_cases` |
| P3.12 | pass | `prep::test_banner_notice` |
| P3.13 | pass | `prep::test_local_skips_notice`；V7 |
| P3.14 | pass | `docs::test_skills_no_speech`；命中的是各檔「沒有人聲」標題底下那一段（`meeting-transcribe:68`、`meeting-speakers:27`、`meeting-summary:48`） |
| P3.15 | pass | `prep::test_notice_without_diarize`；V7 |
| P3.16 | pass | `prep::test_no_notice_without_diarize` |
| P4.1 | pass | `worker::test_timeout_retry_keeps_windows` |
| P4.2 | pass | `worker::test_timeout_exhausted`；V7 |
| P4.3 | pass | `worker::test_other_error_no_retry`；V7 |
| P4.4 | pass | `worker::test_wait_with_stale_heartbeat` |
| P4.5 | pass | `worker::test_wait_stalled`；V7 |
| P4.6 | pass | `worker::test_wait_no_new_window`（含 pid 已不在、錄製仍在進行）；V7 |
| P4.7 | pass | `worker::test_finish_race`；V7 |
| P4.8 | pass | `worker::test_reasons` |
| P4.9 | pass | `prep::test_caffeinate_once`、`prep::test_no_caffeinate`；V7 |
| P5.1 | pass | 沒有轉錄環境：V4 全過；有替身轉錄環境：V5 全過 |
| P5.2 | pass | V1；`env::test_py39_syntax` |
| P5.3 | not_verifiable | 未實測：要先實際安裝轉錄環境，本次不得安裝 |
| P5.4 | not_verifiable | 未實測：要補跑真的 8 場，本次不得碰任何場次 |

條文寫 P4.2、P4.5、P4.6 用「縮短間隔／縮短常數」，測試改用虛擬時鐘、保留真正的秒數。這比條文嚴格，不算不符。

## 3. 反作弊檢查

範圍：本子計劃 4 個子任務的 diff，加上它們的檔案到 HEAD 之間的變動。

- 起點與終點：`01aef15..11b29d8`、`9b55e60..70b1d7b`、`9b55e60..a9ff688`、`805d49d..41d0f36`（和合併 commit 的 parent 核對過）。
- 合併 `pipeline-prep`（`53f273c`）之後，本子計劃的產品檔與 `test_rf_pipeline_*` 都沒有再改；測試檔從紅燈 commit `11b29d8` 起就沒有改過。
- 沒有 skip、only、expectedFailure，沒有放寬斷言或檢查設定。
- 替身只換外部依賴（模型、`uv`、`curl`、pyannote、`caffeinate`）；受測的腳本都是真的執行。`local` 的總結與發佈腳本、OCR 腳本在暫存複本裡換成替身，`meeting.sh` 本身沒換。
- 新增的重試（`retry_step`）是條文 P4.1–P4.3 要求的，只重試逾時。
- `|| true` 有 3 處：`prep-notice` 寫不進時照常繼續（stderr 有警告）；`_asr_env.py cli` 回 3 後仍解析 JSON；退回 PATH 時找不到 CLI。都沒有把失敗報成成功。
- **發現**：新增的壓制註解 2 處，都在 `bin/lib/_asr_env.py`：E402（`sys.path` 設定後才匯入）與 BLE001（`doctor` 一律回 0，不得丟例外）。不影響判定，供審查者過目。
- 本子計劃沒有改任何既有測試。
- 派工單沒有附 `baseline-diffs.md`。

派工單點名的兩個測試輔助不屬於本子計劃，但 P5.1 的全量會用到，所以讀過 `b9d7ea1..HEAD` 的 diff，沒有看到放寬：

- `fakes/ms_slow_ffmpeg.sh`：紀錄的欄位與內容不變，只改成一次寫完一行；模擬失敗與結束碼的邏輯沒有動。
- `test_r3_finalize_guard.py` 的 `procs_mentioning`：只把無法解讀的位元組換成替代字元，過濾條件與斷言沒有動。
- 正式判定由整合分片負責。總 spec §6 第 5 項記的核准是「主 session 依全權授權代決，使用者沒有逐條看過」。

## 4. 變異測試與 P2.1 的測試缺口

`mutate_pipeline.py` 把 `bin/`、`tests/` 等檔複製到暫存目錄，每次改壞一處再跑對應的測試，不動 worktree。

18 種裡 17 種變紅。沒有變紅的是「doctor 沿用目前 shell 的 `PATH`」：

- 原因：`test_same_answer_any_shell` 的 `.zprofile` 一律把固定目錄放到 `PATH` 最前面，蓋掉了呼叫端的差異。
- 補驗（`adv_doctor_path.py`）：拿掉 `.zprofile`，呼叫端的 `PATH` 最前面多放一個可用的 Python 與包裝程式。產品的輸出逐字相同；換成改壞的版本時，同一個比對分得出來。
- 影響：現在的行為正確，但以後改壞這一點時，驗收測試不會發現。補測試列衍生工作。

## 5. 對抗性抽查

腳本：`adv_pipeline.py`。

1. prep 連跑兩次、第二次轉錄 SKIP：`notice` 正確重建，raw 逐位元組不變，有人聲那場仍是 `failed`。
2. 門檻邊界：-60.0 與全是 null 為 `no_meeting_audio`，-59.99 為 `no_speech`。
3. `manifest.json` 壞掉：視為沒有音量紀錄，`no_speech`。
4. 只有一段有文字：文字保留，依分離結果寫 `notice`。

本節與 §4 的腳本都在 `_tpm/runs/20261225-sdlc-recorder-fixes/test/pipeline-adv/`。

## 6. 沒有驗的

- P5.3、P5.4，以及真的 `uv` 安裝、真的模型、真的 pyannote：替身通過不等於實際環境可用。
- 變異測試只涵蓋上表標 V7 的條目，每條只改壞一種。
- 派工單點名的 C-4.1.21 屬於 capture 分片，這裡沒有驗。
