# 驗證報告（分片合併）

- 驗證的 commit：7879422643efd8f95585388bd319c431a5b38c46
- 分片數：4
- 條目數：161

## 分片

| 分片 | 報告 |
|---|---|
| pipeline | /Users/yuktang/Documents/Agent/meeting-harness/.worktrees/recorder-fixes/specs/recorder-fixes/verifier-pipeline.md |
| capture | /Users/yuktang/Documents/Agent/meeting-harness/.worktrees/recorder-fixes/specs/recorder-fixes/verifier-capture.md |
| app | /Users/yuktang/Documents/Agent/meeting-harness/.worktrees/recorder-fixes/specs/recorder-fixes/verifier-app.md |
| integration | /Users/yuktang/Documents/Agent/meeting-harness/.worktrees/recorder-fixes/specs/recorder-fixes/verifier-integration.md |

## 逐條驗收

| id | 分片 | result | criterion | command | evidence |
|---|---|---|---|---|---|
| pipeline:P1.1 | pipeline | pass | 轉錄環境可用、PATH 沒有包裝程式時，cli 與 python 回該環境的路徑，source 為 venv | python3 -m unittest -v tests.record.test_rf_pipeline_env | env::test_resolve_venv ok（verify-pipeline-10-rf.log） |
| pipeline:P1.2 | pipeline | pass | PATH 上第一個 mlx_whisper 是包裝程式時，cli 回它，source 為 wrapper | python3 -m unittest -v tests.record.test_rf_pipeline_env | env::test_wrapper_on_path_wins ok；改壞後變紅 |
| pipeline:P1.3 | pipeline | pass | 環境不存在、缺標記或 bin/python 不可執行時回系統路徑，stderr 恰一行安裝警告 | python3 -m unittest -v tests.record.test_rf_pipeline_env | env::test_not_ready_falls_back ok |
| pipeline:P1.4 | pipeline | pass | 判斷環境可不可用時不得執行該環境的 Python | python3 -m unittest -v tests.record.test_rf_pipeline_env | env::test_ready_check_does_not_run_python ok |
| pipeline:P1.5 | pipeline | pass | 使用者 site-packages 有壞套件又沒有轉錄環境時，worker 與 transcribe.sh 以 PYTHONNOUSERSITE=1 執行並成功 | python3 -m unittest -v tests.record.test_rf_pipeline_worker tests.record.test_rf_pipeline_prep | worker::test_broken_user_site_worker、prep::test_broken_user_site_transcribe ok；transcribe 部分改壞後變紅 |
| pipeline:P1.6 | pipeline | pass | 轉錄環境可用時 run 以該環境的 Python 執行、pid 不變、只重新執行一次；stitch 不換環境 | python3 -m unittest -v tests.record.test_rf_pipeline_worker | worker::test_run_reexec_into_venv、worker::test_stitch_no_reexec ok |
| pipeline:P1.7 | pipeline | pass | 轉錄環境可用、PATH 是一般安裝時，transcribe.sh 呼叫轉錄環境的 CLI 且不傳 PYTHONPATH | python3 -m unittest -v tests.record.test_rf_pipeline_prep | prep::test_transcribe_uses_venv_cli ok；改壞後變紅 |
| pipeline:P1.8 | pipeline | pass | install 成功時寫標記並原子切換 symlink；再跑一次回 0 且不重新安裝 | python3 -m unittest -v tests.record.test_rf_pipeline_env | env::test_install_and_idempotent ok（替身 uv） |
| pipeline:P1.9 | pipeline | pass | install 的建立、安裝、匯入驗證失敗分別回 3、3、4，原有環境與 symlink 不變 | python3 -m unittest -v tests.record.test_rf_pipeline_env | env::test_install_failure_keeps_old ok；改壞後變紅 |
| pipeline:P1.10 | pipeline | pass | 沒有 uv 回 2；目標是一般目錄回 5；都不改動檔案 | python3 -m unittest -v tests.record.test_rf_pipeline_env | env::test_install_refuses ok |
| pipeline:P1.11 | pipeline | pass | 升級完成時保留舊環境目錄並印出路徑 | python3 -m unittest -v tests.record.test_rf_pipeline_env | env::test_upgrade_keeps_old_dir ok |
| pipeline:P1.12 | pipeline | pass | _asr_env.txt 每個套件為精確版本並帶 --hash，且包含 mlx-whisper==0.4.3 | python3 -m unittest -v tests.record.test_rf_pipeline_env | env::test_lock_pinned ok；另查 36 個套件的雜湊與 PyPI 相符（verify-pipeline-10-lock.log） |
| pipeline:P1.13 | pipeline | pass | 本子計劃的 commit 不改 bin/record.sh、tools/MeetingRecorder/ 與既有測試；bin/ 頂層維持 26 個檔 | git diff --name-only <起點> <終點>；bash bin/_lint.sh | 01aef15..11b29d8、9b55e60..70b1d7b、9b55e60..a9ff688、805d49d..41d0f36 都沒有這些檔；lint 回報 26 個檔 |
| pipeline:P2.1 | pipeline | pass | PATH、PYTHONPATH、目前 python3 不同但 HOME 與 MH_RECORD_HOME 相同時，doctor 輸出逐字相同 | python3 -m unittest -v tests.record.test_rf_pipeline_doctor tests.record.test_rf_pipeline_doctor_path | doctor::test_same_answer_any_shell、doctor_path::test_shell_env_not_inherited ok；沿用 PATH 或 PYTHONPATH 時新測試變紅（verify-pipeline-10-mutate-path.log） |
| pipeline:P2.2 | pipeline | pass | 轉錄環境可用且匯入成功時，第一行以「✓ mlx-whisper」開頭並含環境路徑 | python3 -m unittest -v tests.record.test_rf_pipeline_doctor | doctor::test_venv_ok ok |
| pipeline:P2.3 | pipeline | pass | 沒有轉錄環境、兩條路徑都能匯入時，第一行為「✓ mlx-whisper（系統 Python）」，第二行含 ⚠ 與安裝指令 | python3 -m unittest -v tests.record.test_rf_pipeline_doctor | doctor::test_system_ok_hint ok；本機 doctor 的實際輸出也相符 |
| pipeline:P2.4 | pipeline | pass | 任一條路徑不能匯入時，第一行以「✗ mlx-whisper」開頭並指出是增量轉錄還是自動前處理 | python3 -m unittest -v tests.record.test_rf_pipeline_doctor | doctor::test_failure_names_path ok |
| pipeline:P2.5 | pipeline | pass | 標記與目前的 _asr_env.txt 不符時提示用 install 升級，第一行仍依能不能匯入決定 | python3 -m unittest -v tests.record.test_rf_pipeline_doctor | doctor::test_stale_hint ok |
| pipeline:P2.6 | pipeline | pass | 有 token 且本機快取完整時顯示 ✓ 與「模型已在本機」，不查線上授權，不出現「尚未授權」 | python3 -m unittest -v tests.record.test_rf_pipeline_doctor | doctor::test_cached_model_no_auth_warning ok，替身 curl 沒有被呼叫 |
| pipeline:P2.7 | pipeline | pass | 快取不完整且線上回 401、403 或連不上時分別說明，並附 HTTP 碼 | python3 -m unittest -v tests.record.test_rf_pipeline_doctor | doctor::test_auth_codes ok；改壞後變紅 |
| pipeline:P2.8 | pipeline | pass | meeting.sh doctor 一律回 0、不含 token 的值，mlx-whisper 行來自 _asr_env.py doctor | python3 -m unittest -v tests.record.test_rf_pipeline_doctor | doctor::test_meeting_doctor ok |
| pipeline:P3.1 | pipeline | pass | pyannote 回傳空的結果時寫 segments []、numSpeakers 0 並回 0，不寫語者向量 | python3 -m unittest -v tests.record.test_rf_pipeline_nospeech | nospeech::test_pyannote_empty_result ok；改壞後變紅 |
| pipeline:P3.2 | pipeline | pass | 分離沒有人聲時 diarize.sh 回 0 且不做聲紋比對；分離真的失敗仍回 5 | python3 -m unittest -v tests.record.test_rf_pipeline_nospeech | nospeech::test_diarize_sh_empty ok |
| pipeline:P3.3 | pipeline | pass | 講者段是空陣列時合併回 0、文字歸 SPEAKER_?、檔頭註明；沒有逐字段但有講者段，或沒有 segments 陣列時回 3 | python3 -m unittest -v tests.record.test_rf_pipeline_nospeech | nospeech::test_merge_empty、test_merge_still_rejects ok；後者改壞後變紅 |
| pipeline:P3.4 | pipeline | pass | 講者段是空陣列且品質檔列出可疑段落時，--annotate-speakers 在該段文字前加「（聽不清）」 | python3 -m unittest -v tests.record.test_rf_pipeline_nospeech | nospeech::test_annotate_empty_diarization ok |
| pipeline:P3.5 | pipeline | pass | 逐字稿與講者段都是空的時，_render.py --vtt 回 0，產出不含字幕的合法 WebVTT | python3 -m unittest -v tests.record.test_rf_pipeline_nospeech | nospeech::test_vtt_empty ok |
| pipeline:P3.6 | pipeline | pass | 引擎成功但文字都是空白時 transcribe.sh 回 0、寫 raw（檔頭註明、原樣保留）與段落檔；增量拼接也相同 | python3 -m unittest -v tests.record.test_rf_pipeline_prep | prep::test_transcribe_blank_ok ok |
| pipeline:P3.7 | pipeline | pass | 所有引擎都失敗時 transcribe.sh 照舊回 3 | python3 -m unittest -v tests.record.test_ms_asr_robust | 既有 test_ms_asr_robust.py 6 支 ok |
| pipeline:P3.8 | pipeline | pass | 分離沒有人聲、系統音量沒有任何一格大於 -60 dBFS 時，兩個 stage 都 done，notice 為 no_meeting_audio | python3 -m unittest -v tests.record.test_rf_pipeline_prep | prep::test_notice_no_meeting_audio ok；抽查剛好 -60 與全是 null 也對；改壞後變紅 |
| pipeline:P3.9 | pipeline | pass | 分離沒有人聲、系統音量有一格大於 -60 dBFS 或沒有音量紀錄時，notice 為 no_speech，與有沒有文字無關 | python3 -m unittest -v tests.record.test_rf_pipeline_prep | prep::test_notice_no_speech ok；抽查 -59.99 與壞的 manifest.json 也對 |
| pipeline:P3.10 | pipeline | pass | 逐字稿沒有文字但分離有人聲時，transcribe 為 failed 且沒有 notice | python3 -m unittest -v tests.record.test_rf_pipeline_prep | prep::test_blank_text_with_voice_fails ok；抽查重跑後仍是 failed；改壞後變紅 |
| pipeline:P3.11 | pipeline | pass | 有人聲或任何 stage 失敗時不得有 notice；重跑後有人聲時上一次的 notice 消失 | python3 -m unittest -v tests.record.test_rf_pipeline_prep | prep::test_no_notice_cases ok |
| pipeline:P3.12 | pipeline | pass | 有 notice 時結尾印 ✅ 並逐場說明，結束碼為 0 | python3 -m unittest -v tests.record.test_rf_pipeline_prep | prep::test_banner_notice ok |
| pipeline:P3.13 | pipeline | pass | 有 notice 的場次 meeting.sh local 不總結、不發佈，印一行說明並繼續其他場次，結束碼不變 | python3 -m unittest -v tests.record.test_rf_pipeline_prep | prep::test_local_skips_notice ok；改壞後變紅 |
| pipeline:P3.14 | pipeline | pass | 三份 SKILL.md 各有「沒有人聲」段落；meeting-summary 的該段含 no_meeting_audio、no_speech 與「不得編造」 | python3 -m unittest -v tests.record.test_rf_pipeline_docs | docs::test_skills_no_speech ok；讀過 diff，字串落在各檔「沒有人聲」標題底下那一段 |
| pipeline:P3.15 | pipeline | pass | 不做分離、引擎成功但沒有文字時，transcribe 為 done、沒有 diarize，並依系統音量寫 notice | python3 -m unittest -v tests.record.test_rf_pipeline_prep | prep::test_notice_without_diarize ok；改壞後變紅 |
| pipeline:P3.16 | pipeline | pass | 不做分離、逐字稿有文字時沒有 notice；所有引擎失敗時 transcribe 為 failed，也沒有 notice | python3 -m unittest -v tests.record.test_rf_pipeline_prep | prep::test_no_notice_without_diarize ok |
| pipeline:P4.1 | pipeline | pass | ffprobe 或 ffmpeg 逾時一次、之後成功時，worker 以 complete 結束，已完成的窗不重做 | python3 -m unittest -v tests.record.test_rf_pipeline_worker | worker::test_timeout_retry_keeps_windows ok |
| pipeline:P4.2 | pipeline | pass | 同一步驟連續 5 次逾時（間隔 5、10、20、40 秒）時記 failed、回 2，已完成的窗保留 | python3 -m unittest -v tests.record.test_rf_pipeline_worker | worker::test_timeout_exhausted ok（虛擬時鐘、真正的秒數）；改壞後變紅 |
| pipeline:P4.3 | pipeline | pass | 不是逾時的錯誤不得重試 | python3 -m unittest -v tests.record.test_rf_pipeline_worker | worker::test_other_error_no_retry ok；改壞後變紅 |
| pipeline:P4.4 | pipeline | pass | worker.lock 被持有、心跳超過 60 秒時 stitch 繼續等；worker 完成後回 0 | python3 -m unittest -v tests.record.test_rf_pipeline_worker | worker::test_wait_with_stale_heartbeat ok |
| pipeline:P4.5 | pipeline | pass | 鎖被持有但連續 600 秒沒有心跳或窗數變化時回 3，原因寫「還在但沒有進展」 | python3 -m unittest -v tests.record.test_rf_pipeline_worker | worker::test_wait_stalled ok（虛擬時鐘）；改壞後變紅 |
| pipeline:P4.6 | pipeline | pass | 錄製已停止（含 pid 不在）、心跳正常但 1,800 秒沒有新的窗時回 3；錄製仍在進行時不放棄 | python3 -m unittest -v tests.record.test_rf_pipeline_worker | worker::test_wait_no_new_window ok（虛擬時鐘）；改壞後變紅 |
| pipeline:P4.7 | pipeline | pass | 第一次讀到 running、worker 在檢查鎖之前完成時，stitch 重讀狀態並採用結果 | python3 -m unittest -v tests.record.test_rf_pipeline_worker | worker::test_finish_race ok；改壞後變紅 |
| pipeline:P4.8 | pipeline | pass | 鎖沒有被持有且不是 complete 時立即回 3，原因分開寫並附 state.json 的錯誤 | python3 -m unittest -v tests.record.test_rf_pipeline_worker | worker::test_reasons ok |
| pipeline:P4.9 | pipeline | pass | prep 開始時以 -i -w <自己的 pid> 啟動 caffeinate 一次，多場也只有一次；沒有 caffeinate 時行為不變 | python3 -m unittest -v tests.record.test_rf_pipeline_prep | prep::test_caffeinate_once、test_no_caffeinate ok；前者改壞後變紅 |
| pipeline:P5.1 | pipeline | pass | 既有的 tests/record 在有、無轉錄環境時都全數通過，且不載入真的模型 | python3 -m unittest discover -s tests/record -t .；另以 MH_ASR_VENV 指向替身環境再跑一次 | 兩次都是 651 支 OK（verify-pipeline-10-full-novenv.log、verify-pipeline-10-full-venv.log） |
| pipeline:P5.2 | pipeline | pass | bash bin/_lint.sh 通過；_asr_env.py 能以 Python 3.9 語法解析 | bash bin/_lint.sh；python3 -m unittest -v tests.record.test_rf_pipeline_env | lint 回 0；env::test_py39_syntax ok |
| pipeline:P5.3 | pipeline | not_verifiable | 安裝轉錄環境後，doctor 的 mlx-whisper 行在互動 shell 與 zsh -lc 都是 ✓ 且文字相同 | 實機，主 session | 未實測：要先安裝轉錄環境，本次不得安裝 |
| pipeline:P5.4 | pipeline | not_verifiable | 補跑缺逐字稿的 8 場後，每場有逐字稿或有 notice | 實機，主 session | 未實測：本次不得讀寫任何會議場次 |
| capture:C-4.1.1 | capture | pass | SleepClock.observe 回報睡眠秒數 | /bin/bash tools/MeetingRecorder/Tests/run.sh | testRFSleepClock |
| capture:C-4.1.2 | capture | pass | wake 後第一個 start ≥ D 的 sample 開新段 | /bin/bash tools/MeetingRecorder/Tests/run.sh | testRFSchedulerWake |
| capture:C-4.1.3 | capture | pass | 同時符合多種換段條件時只開一段，原因 .sleep | /bin/bash tools/MeetingRecorder/Tests/run.sh | testRFSchedulerWakePriority |
| capture:C-4.1.4 | capture | pass | 兩次 wake 合併；暫停或停止中不動作 | /bin/bash tools/MeetingRecorder/Tests/run.sh | testRFSchedulerWakeMergeAndPause |
| capture:C-4.1.5 | capture | pass | SwitchReason 恰為七個，含 sleep | /bin/bash tools/MeetingRecorder/Tests/run.sh | testPauseGateAndSwitchReason、testSwitchReasonCases |
| capture:C-4.1.6 | capture | pass | 醒後時間戳落後時補正 | /bin/bash tools/MeetingRecorder/Tests/run.sh | testRFAudioLagBehind、testRFAudioLagForwardSteady |
| capture:C-4.1.7 | capture | pass | 時間戳正確或恢復時不補正 | /bin/bash tools/MeetingRecorder/Tests/run.sh | testRFAudioLagRecovers、testRFAudioLagShrinkingNotCorrected |
| capture:C-4.1.8 | capture | pass | retimedAudioSample 只移動 PTS | /bin/bash tools/MeetingRecorder/Tests/run.sh | testRFRetimedAudioSample |
| capture:C-4.1.9 | capture | pass | ingest 之前與 closeLevels 都呼叫 noticeSleep | python3 -m unittest tests.record.test_rf_capture_static | SleepStatic.test_notice_sleep_called |
| capture:C-4.1.10 | capture | pass | 睡眠後開新段寫一筆 sleepEvents 並通知一次 | /bin/bash tools/MeetingRecorder/Tests/run.sh; python3 -m unittest tests.record.test_rf_capture_static | testRFSleepNotificationText、testRFSleepLedger、SleepStatic.test_sleep_notification |
| capture:C-4.1.11 | capture | pass | 睡眠通知不寫 warnings，不在 q 上同步呼叫 | python3 -m unittest tests.record.test_rf_capture_static | SleepStatic.test_no_new_warning_kind、test_notifier_off_queue |
| capture:C-4.1.12 | capture | pass | 醒後每一路第一個聲音寫一行 log | python3 -m unittest tests.record.test_rf_capture_static | SleepStatic.test_audio_resume_logged |
| capture:C-4.1.13 | capture | pass | sleepEvents 的 JSON 鍵與舊檔相容 | /bin/bash tools/MeetingRecorder/Tests/run.sh | testRFSleepEventKeys |
| capture:C-4.1.14 | capture | pass | 沒有聲音長度的段落不被跨過去算空隙 | python3 -m unittest tests.record.test_rf_capture_finalize tests.record.test_finalize tests.record.test_r2_finalize | test_silent_segment_not_bridged、test_other_gaps_unchanged 與兩個既有模組通過 |
| capture:C-4.1.15 | capture | pass | 驗收工具略過睡眠邊界 | python3 -m unittest tests.record.test_rf_capture_e2e | test_sleep_boundary_exempt |
| capture:C-4.1.16 | capture | pass | 沒有對應的睡眠紀錄時照樣判 FAIL | python3 -m unittest tests.record.test_rf_capture_e2e | test_no_sleep_still_fails |
| capture:C-4.1.17 | capture | not_verifiable | 實機闔蓋約 20 秒後，六項條件全部成立 | 實機操作（由主 session 在使用者同意後做） | 要實機闔蓋；本分片未實測 |
| capture:C-4.1.18 | capture | pass | 發現睡眠時立刻寫 log，且在送 wake 之前 | python3 -m unittest tests.record.test_rf_capture_static | SleepStatic.test_sleep_logged_on_detect |
| capture:C-4.1.19 | capture | pass | 醒後沒開新段就停止時補一筆紀錄並通知 | /bin/bash tools/MeetingRecorder/Tests/run.sh; python3 -m unittest tests.record.test_rf_capture_static | testRFSleepLedger、testRFSleepNotificationText、SleepStatic.test_ledger_flushed_at_stop |
| capture:C-4.1.20 | capture | pass | 其他原因開的新段清掉 wakePoint | /bin/bash tools/MeetingRecorder/Tests/run.sh | testRFSchedulerWakeClearedByOtherSwitch |
| capture:C-4.1.21 | capture | pass | 醒後分不清的聲音先留著，不得丟掉；舊段最多再等 5 秒 | /bin/bash tools/MeetingRecorder/Tests/run.sh; python3 -m unittest tests.record.test_rf_capture_static tests.record.test_rf_capture_hold_static | testRFAudioHold* 9 支、testRFSchedulerDeviceChangeWaitsForHeldAudio、testRFSchedulerPrevAwaitsAudioAfterWake、SleepStatic.test_held_audio_released、test_rf_capture_hold_static 7 支都通過。寫檔抽查由主 session 執行，只當補充；沒有跑真的 RecordingSession |
| capture:C-4.2.1 | capture | pass | startCapture 成功前不處理 sample | python3 -m unittest tests.record.test_rf_capture_static | StartGateStatic.test_samples_gated |
| capture:C-4.2.2 | capture | pass | 兩次開錄失敗不留殘段 | python3 -m unittest tests.record.test_rf_capture_static | StartGateStatic.test_accept_after_start_capture；條文指定只查程式形狀，失敗情境沒有實際造過 |
| capture:C-4.2.3 | capture | pass | 還沒採用的 stream 中斷時只寫 log，採用時補走流程 | python3 -m unittest tests.record.test_rf_capture_static tests.record.test_t7_fixes | StartGateStatic.test_did_stop_gated、test_user_stopped_stream_is_normal_stop |
| capture:C-4.3.1 | capture | pass | silenceAlertSeconds 為 180 且只有一處定義 | /bin/bash tools/MeetingRecorder/Tests/run.sh; python3 -m unittest tests.record.test_rf_capture_static | testRFSilenceConstant、SilenceStatic.test_single_source；只有 Core/Detectors.swift:164 一處定義 |
| capture:C-4.3.2 | capture | pass | 179 秒不告警，180 秒告警一次 | /bin/bash tools/MeetingRecorder/Tests/run.sh | testRFSilence179And180 |
| capture:C-4.3.3 | capture | pass | 從頭沒聲音時同樣在 180 秒告警 | /bin/bash tools/MeetingRecorder/Tests/run.sh | testRFSilenceFromStart |
| capture:C-4.3.4 | capture | pass | 間歇有聲時不告警 | /bin/bash tools/MeetingRecorder/Tests/run.sh | testRFSilenceIntermittent |
| capture:C-4.3.5 | capture | pass | 訊息含 180 秒，不再有 15 秒 | /bin/bash tools/MeetingRecorder/Tests/run.sh; python3 -m unittest tests.record.test_rf_capture_static | testRFSilenceMessage、PreflightTextStatic.test_matches_constant、SilenceStatic.test_no_15_seconds；整個 Sources/ 沒有「15 秒」 |
| capture:C-4.4.1 | capture | pass | probeRetryDelay 的間隔 | /bin/bash tools/MeetingRecorder/Tests/run.sh | testRFProbeRetryDelay |
| capture:C-4.4.2 | capture | pass | 音訊檢查最多試 3 次，拒絕權限不重試 | python3 -m unittest tests.record.test_rf_capture_static | ProbeStatic.test_retry_loop |
| capture:C-4.4.3 | capture | pass | 每次失敗寫一行 log，含代碼與裝置 | python3 -m unittest tests.record.test_rf_capture_static | ProbeStatic.test_error_code_logged |
| capture:C-4.4.4 | capture | pass | 三次都失敗時照舊處理 | /bin/bash tools/MeetingRecorder/Tests/run.sh; python3 -m unittest tests.record.test_ms_app_static | test_preflight_device_failed、PreflightTests |
| capture:C-4.5.1 | capture | pass | 告警後有聲音回 cleared，再安靜 180 秒再告警 | /bin/bash tools/MeetingRecorder/Tests/run.sh | testRFSilenceClearedAndAgain |
| capture:C-4.5.2 | capture | pass | reset 後 active 維持 | /bin/bash tools/MeetingRecorder/Tests/run.sh | testRFSilenceResetKeepsActive |
| capture:C-4.5.3 | capture | pass | clearingWarnings 與 activeAlerts 的範圍 | /bin/bash tools/MeetingRecorder/Tests/run.sh | testRFClearingAndActiveAlerts |
| capture:C-4.5.4 | capture | pass | RecordWarning 的 JSON 鍵與舊檔相容 | /bin/bash tools/MeetingRecorder/Tests/run.sh | testRFWarningKeys |
| capture:C-4.5.5 | capture | pass | cleared 時更新狀態檔並寫 log | python3 -m unittest tests.record.test_rf_capture_static | SilenceStatic.test_clear_written |
| capture:C-4.6.1 | capture | pass | 有聲音的 app 視窗排前面 | /bin/bash tools/MeetingRecorder/Tests/run.sh | testRFAudibleFirst |
| capture:C-4.6.2 | capture | pass | 沒有 audible 資料時順序不變 | /bin/bash tools/MeetingRecorder/Tests/run.sh | testRFAudibleFallback、WindowListTests |
| capture:C-4.6.3 | capture | pass | audibleBundleIDs 對回最外層 app | /bin/bash tools/MeetingRecorder/Tests/run.sh | testRFAudibleBundleIDs |
| capture:C-4.6.4 | capture | pass | outermostAppPath | /bin/bash tools/MeetingRecorder/Tests/run.sh | testRFOutermostAppPath |
| capture:C-4.6.5 | capture | pass | 查詢失敗或逾時照現有順序，且只讀 | python3 -m unittest tests.record.test_rf_capture_static | AudibleStatic.test_timeout_fallback、test_read_only；逾時沒有實際造過 |
| capture:C-4.6.6 | capture | pass | windows 與選單共用 WindowListing.rows | python3 -m unittest tests.record.test_rf_capture_static | AudibleStatic.test_single_listing |
| capture:C-4.6.7 | capture | pass | 目標 app 沒有聲音時只提示並照常開錄 | /bin/bash tools/MeetingRecorder/Tests/run.sh; python3 -m unittest tests.record.test_record_sh | testSystemAudioCheckTwoStage、testSystemAudioWarnOnlyResult、test_warn_only_starts_with_notice |
| capture:C-4.7.1 | capture | pass | RecordingSession.swift ≤ 1000 行、bin/ 26 個檔、_record_finalize.py 不變 | wc -l; find bin -maxdepth 1 -type f; git diff --stat origin/main...HEAD -- bin/_record_finalize.py; python3 -m unittest tests.record.test_ms_refactor | 983 行、26 個檔、沒有差異、test_ms_refactor 通過 |
| capture:C-4.7.2 | capture | pass | 只改核准的既有測試，main.swift 只多一列 | git diff-tree --name-status 4e389c6、c7feefb；git diff origin/main...HEAD -- tests tools/MeetingRecorder/Tests | 兩個測試 commit 只改 6 個核准的既有檔，main.swift 只多一列；143049a 另改的 2 個測試輔助檔依總覽 spec §6 第 5 項的例外 |
| app:A3-1 | app | pass | menuBarIconKey 沒變時不設定 button.image | python3 -m unittest discover -v -s tests/record -t . | test_image_set_only_on_key_change 通過；只有 MenuBar.swift:413 設圖，在 key 改變的分支內 |
| app:A3-2 | app | pass | 待機時外觀改變，menuBarIconKey 不變 | bash tools/MeetingRecorder/Tests/run.sh | testRFIconKeyIdleIgnoresAppearance 通過 |
| app:A3-3 | app | pass | 非待機時任一輸入改變，menuBarIconKey 改變；showTimer 為 false 時計時不影響 | bash tools/MeetingRecorder/Tests/run.sh | testRFIconKeyChangesWithInputs 通過 |
| app:A3-4 | app | pass | 外觀監聽 0.5 秒內重複觸發只重畫一次，監聽保留 | bash tools/MeetingRecorder/Tests/run.sh；python3 -m unittest discover -v -s tests/record -t . | testRFAppearanceDebounce、test_appearance_observer_debounced 通過 |
| app:A3-5 | app | not_verifiable | 待機、選單關著，600 秒內累計 CPU 不超過 6.0 秒 | ps -o time= -p <pid>（實機，未執行） | 要實機量測，未實測；由主 session 之後做 |
| app:A3-6 | app | not_verifiable | 錄製中、浮動視窗顯示、選單關著，600 秒內累計 CPU 不超過 30.0 秒 | ps -o time= -p <pid>（實機，未執行） | 要實機量測，未實測；由主 session 之後做 |
| app:A3-7 | app | not_verifiable | 切換深淺色、增加對比或減少透明度時，圖示 2 秒內反映 | 實機看畫面（未執行） | 原生 app 要實機看畫面，未實測；輔助線索：A3-3、A3-4 的測試通過 |
| app:C3-1 | app | pass | 告警都解除且仍在錄製中時，外觀回到 recording 或 recordingMuted | bash tools/MeetingRecorder/Tests/run.sh | testRFClearedAlertRestoresRecording 通過 |
| app:C3-2 | app | pass | 還有未解除告警時維持 recordingAlert，狀態列為最新一則未解除的訊息 | bash tools/MeetingRecorder/Tests/run.sh | testRFOtherActiveAlertKeepsWarning 通過 |
| app:C3-3 | app | pass | 暫停、收尾、背景收尾的告警則數只計未解除的 | bash tools/MeetingRecorder/Tests/run.sh | testRFPausedAndFinalizingCountActiveOnly 通過 |
| app:C3-4 | app | pass | 沒有未解除的告警時 latestAlertMessage 回 nil | bash tools/MeetingRecorder/Tests/run.sh | testRFLatestAlertMessageActiveOnly 通過 |
| app:C3-5 | app | not_verifiable | 沒有未解除告警時，浮動視窗解除外框並清掉文字；還有其他的就顯示最新一則 | bash tools/MeetingRecorder/Tests/run.sh；python3 -m unittest discover -v -s tests/record -t .；實機看畫面（未執行） | 自動部分通過（testRFHudAlertText、test_hud_uses_active_alerts）；畫面要實機看，未實測 |
| app:C3-6 | app | pass | 解除後再次發生算新告警；只填 clearedAt 不算 | bash tools/MeetingRecorder/Tests/run.sh | testRFClearedIsNotNewAlert 通過 |
| app:C3-7 | app | pass | 所有告警顯示都經 activeAlerts( | python3 -m unittest discover -v -s tests/record -t . | test_all_alert_displays_use_active_alerts 通過；搜尋 Sources/，kind.isAlert 只剩 Records.swift:38 與 Appearance.swift:175 |
| app:C3-8 | app | pass | meeting record status 的告警行只計未解除的，0 則不印，結束碼不變 | python3 -m unittest discover -v -s tests/record -t . | test_status_counts_active_alerts_only 通過；status 邊界抽查通過 |
| app:C3-9 | app | pass | 例行更新只用背景讀好的快照，不在主執行緒讀檔 | python3 -m unittest discover -v -s tests/record -t . | test_routine_paths_do_not_read_files 通過；讀碼核對過；改壞 2 處都轉紅 |
| app:C3-10 | app | pass | 讀取器在背景佇列讀檔，結果回主執行緒套用 | python3 -m unittest discover -v -s tests/record -t . | test_snapshot_reader_off_main、test_refresh_overlays_jobs 通過；讀碼核對過 |
| app:C3-11 | app | pass | 讀取中的要求合併成下一輪，後續動作在下一輪完成後才執行 | bash tools/MeetingRecorder/Tests/run.sh | testRFRefreshGateCoalesces、testRFRefreshGateTokens 通過 |
| app:C3-12 | app | not_verifiable | 選單的項目、順序、文字與可用性和修改前相同 | bash tools/MeetingRecorder/Tests/run.sh；python3 -m unittest discover -v -s tests/record -t .；實機看畫面（未執行） | 自動部分通過：指定的既有測試檔對 origin/main 無變更且通過；選單畫面要實機看，未實測 |
| app:C3-13 | app | pass | 通知的「開始錄製」等按下之後才讀的快照套用完再判斷；不在 refresh() 之後直接讀 model | python3 -m unittest discover -v -s tests/record -t .；bash tools/MeetingRecorder/Tests/run.sh | test_notification_start_waits_for_snapshot、test_no_model_read_after_refresh、testRFRefreshGateTokens 通過；沒有端到端測試（spec §5 第 13 點） |
| app:C3-14 | app | pass | 停止後不等讀檔就顯示收尾中；重複套用同一份快照不多算 | python3 -m unittest discover -v -s tests/record -t .；bash tools/MeetingRecorder/Tests/run.sh | test_stop_reapplies_snapshot、testRFAbnormalStopWatch 通過；讀碼核對 performStop |
| app:C3-15 | app | pass | 第一份快照套用前不直接開錄、recordWindow 不動作、會議偵測視為關閉 | python3 -m unittest discover -v -s tests/record -t . | test_start_requires_first_snapshot 通過；讀碼核對過；改壞 2 處都轉紅 |
| app:C1-1 | app | pass | 無聲告警通知寫 180 秒，秒數取自 silenceAlertSeconds | python3 -m unittest discover -v -s tests/record -t . | test_silence_text_uses_constant 通過；字面與 spec 相同，Detectors.swift:164 為 180 |
| app:C1-2 | app | pass | SKILL.md 檢查表第 5、6 項與告警情況寫 180 秒，沒有 15 秒 | python3 -m unittest discover -v -s tests/record -t .；grep -n "180 秒" .claude/skills/meeting-record/SKILL.md | test_skill_silence_seconds 通過；命中 SKILL.md:121、:122、:230，全檔沒有「15 秒」 |
| app:B2-1 | app | pass | 不帶參數的 finish 接手錄製中或停止中消失的場次 | python3 -m unittest discover -v -s tests/record -t . | test_no_arg_recording_phase_takeover、test_no_arg_uses_abnormal_session 通過；抽查：暫停中消失也接手 |
| app:B2-2 | app | pass | 其他 phase、程序還在、目錄不存在或已收尾時照舊回 2 | python3 -m unittest discover -v -s tests/record -t . | test_no_arg_other_phase_exit2、test_no_arg_recording_live_pid_exit2 通過；抽查：pid 不合法、沒有段落、目錄不存在、已收尾都不接手 |
| app:B2-3 | app | pass | abnormalStopSession 只在 recording 或 stopping 時回場次路徑 | bash tools/MeetingRecorder/Tests/run.sh | testMSAbnormalStopNotWhenOtherPhase、testMSAbnormalStopDetected 通過 |
| app:B2-4 | app | pass | 執行中連續兩份快照判定異常中止就通知，同一 runId 只發一次 | bash tools/MeetingRecorder/Tests/run.sh；python3 -m unittest discover -v -s tests/record -t . | testRFAbnormalStopWatch、test_abnormal_stop_observed_in_refresh 通過；讀碼核對啟動檢查會記下。實際跳出通知未驗 |
| app:B2-5 | app | pass | 異常中止通知與記錄不含場次名或路徑，不自動收尾 | python3 -m unittest discover -v -s tests/record -t . | test_abnormal_stop_notification_no_name、test_abnormal_stop_checked_on_launch 通過 |
| app:A4-1 | app | pass | notice 為 no_meeting_audio 時的通知標題與內文 | bash tools/MeetingRecorder/Tests/run.sh | testRFPrepNotificationNotices 通過；字面與 spec 相同 |
| app:A4-2 | app | pass | notice 為 no_speech 時的通知標題與內文 | bash tools/MeetingRecorder/Tests/run.sh | testRFPrepNotificationNotices 通過；字面與 spec 相同 |
| app:A4-3 | app | pass | notice 不存在、不認得或 runId 不符時照舊；失敗時不看 notice | bash tools/MeetingRecorder/Tests/run.sh | testRFPrepNoticeParsing、testRFPrepNotificationNotices、testMSPrepNotification 通過 |
| app:A4-4 | app | pass | 自動前處理結束時把 prepNotice 的結果交給 prepNotification | python3 -m unittest discover -v -s tests/record -t . | test_autoprep_passes_notice 通過 |
| app:D-1 | app | pass | SKILL.md 寫明 finish 涵蓋錄製中與停止中消失的場次，選單執行中也會通知 | python3 -m unittest discover -v -s tests/record -t . | test_skill_finish_covers_recording、test_record_skill_finish_no_arg 通過；讀過原文 |
| app:D-2 | app | pass | SKILL.md 寫明無聲告警在聲音恢復後解除，其他告警維持到這場結束 | python3 -m unittest discover -v -s tests/record -t . | test_skill_alert_clears 通過；讀過原文 |
| app:D-3 | app | pass | SKILL.md 寫明睡眠換段、視窗清單新順序、短錄音盲區 | python3 -m unittest discover -v -s tests/record -t . | test_skill_sleep_window_order_and_blind_spot 通過；讀過原文 |
| app:D-4 | app | pass | README 寫明轉錄環境安裝與升級、兩種新通知、meeting local 行為、異常中止接手 | python3 -m unittest discover -v -s tests/record -t . | test_readme_sections 通過；讀過 diff |
| app:D-5 | app | pass | 兩份文件的 record-cli 區塊不變 | python3 -m unittest discover -v -s tests/record -t . | test_docs_cli_block_matches_spec 通過 |
| app:Z-1 | app | pass | MenuBar.swift 不超過 1000 行 | python3 -m unittest discover -v -s tests/record -t .；wc -l tools/MeetingRecorder/Sources/Trigger/MenuBar.swift | test_line_limit_menubar 通過；實際 997 行 |
| app:Z-2 | app | pass | lint、tests/record 全量與 Swift 測試通過；既有斷言只改 intent §5.2 第 3、4 項 | bash bin/_lint.sh；python3 -m unittest discover -v -s tests/record -t .；bash tools/MeetingRecorder/Tests/run.sh | lint 回 0、651 支全過、247 支失敗 0；4 個 commit 的既有斷言改動只有第 3、4 項 |
| integration:4.1.1 | integration | not_verifiable | sub/pipeline/spec.md §4 的全部條文應成立 | 由 pipeline 分片執行 | 由 pipeline 分片逐條判定，本片沒有逐條驗 |
| integration:4.1.2 | integration | not_verifiable | sub/capture/spec.md §4 的全部條文應成立 | 由 capture 分片執行 | 由 capture 分片逐條判定；本片只核對 C-4.1.21 的文件更新與程式相符 |
| integration:4.1.3 | integration | not_verifiable | sub/app/spec.md §1 的全部條文應成立 | 由 app 分片執行 | 由 app 分片逐條判定，本片沒有逐條驗 |
| integration:4.2.1 | integration | pass | prep-notice 寫入的值與 PrepNotice 的集合相同，寫在 prep 底下、與 runId 同層 | python3 -m unittest -v tests.record.test_rf_int_contract | NoticeContract 2 支通過；Swift 端或 Python 端任一邊改值都變紅（verify-integration-10-contract.log、-mutate.log、-mutate-r9.log） |
| integration:4.2.2 | integration | pass | Sources/ 不得再有「15 秒」或 seconds: 15；提示秒數等於 silenceAlertSeconds | python3 -m unittest -v tests.record.test_rf_int_contract；grep -rnE '15 ?秒\|seconds: *15' tools/MeetingRecorder/Sources | SilenceContract 2 支通過；grep 沒有命中；Detectors.swift:164 是 180，PreflightRunner.swift:206,219 都是 180 秒；3 種改壞都變紅 |
| integration:4.2.3 | integration | pass | meeting-record/SKILL.md 的無聲告警秒數等於 silenceAlertSeconds | python3 -m unittest -v tests.record.test_rf_int_contract | test_skill_seconds 通過；SKILL.md:121,122,230 都是 180 秒；只改其中一處也變紅 |
| integration:4.2.4 | integration | pass | recording 而 pid 已不在時 finish 接手、recording_phase 回 gone；pid 還在時兩者都當成錄製中 | python3 -m unittest -v tests.record.test_rf_int_contract | TakeoverContract 2 支通過；finish 不接手、worker 不看 pid 兩種改壞都變紅（verify-integration-10-mutate-r9.log） |
| integration:4.2.5 | integration | pass | README.md 的安裝指令恰為 python3 bin/lib/_asr_env.py install，且 install 是認得的子指令 | python3 -m unittest -v tests.record.test_rf_int_contract | test_install_command 通過；README.md:71,78 相同；改字或多加參數都變紅。沒有真的安裝 |
| integration:4.2.6 | integration | pass | 有睡眠短段落與 sleepEvents 時，finished_segments 回全部段落，clip_timestamps 結果不變 | python3 -m unittest -v tests.record.test_rf_int_contract | SleepContract 2 支通過；遇到短段落就停的改壞會變紅 |
| integration:4.2.7 | integration | pass | 無聲告警解除且沒有其他未解除告警時，選單列、浮動視窗與 status 都不再顯示告警 | /bin/bash tools/MeetingRecorder/Tests/run.sh；python3 -m unittest -v tests.record.test_rf_app_status | testRFClearedAlertRestoresRecording、testRFHudAlertText、testRFLatestAlertMessageActiveOnly、testRFClearingAndActiveAlerts 與 test_status_counts_active_alerts_only 都通過；實際畫面由 4.4.4 看 |
| integration:4.3.1 | integration | pass | _lint.sh 回 0；doctor 有以「✓ mlx-whisper」開頭的一行 | bash bin/_lint.sh；bash bin/meeting.sh doctor | lint 回 0（26 個檔）；doctor 有「✓ mlx-whisper（系統 Python）」（verify-integration-10-lint.log、-doctor.log） |
| integration:4.3.2 | integration | pass | Python 全量、Swift 測試與建置到暫存目錄全部通過 | python3 -m unittest discover -s tests/record -t .；Tests/run.sh；build.sh（MH_RECORDER_DEST 指到暫存目錄） | 651 支 OK、247 支失敗 0、建置回 0；一次就過，沒有用到 §6 第 4 項的例外 |
| integration:4.3.3 | integration | pass | 修改到的既有測試檔應恰為列出的 8 個；既有斷言的改動只限 intent §5.2 的 7 項 | git diff --diff-filter=M --name-only 5b7fd6e -- tests tools/MeetingRecorder/Tests；再與 origin/main 比較並逐段看 diff | 靠例外通過：本 epic 改 10 個，條文的 8 個加上 spec §6 第 5 項的 2 個輔助檔；斷言改動只有 7 項；另列出的 tests/governance 6 個檔是合入 main 帶進來的 |
| integration:4.3.4 | integration | pass | bin/ 頂層 26 個檔；MenuBar.swift 與 RecordingSession.swift 各不超過 1000 行；_record_finalize.py 沒有變更 | _lint.sh；wc -l；git diff 5b7fd6e -- bin/_record_finalize.py；python3 -m unittest -v tests.record.test_ms_refactor | 26 個檔；997 行與 983 行；_record_finalize.py 沒有差異；test_ms_refactor 全過 |
| integration:4.3.5 | integration | not_verifiable | 準備 push 時，改過的檔與 commit 訊息不得含名稱清單的名稱、場次路徑、視窗標題、人名 | scan_names.py（主 session 執行） | plan.md §3.2 規定 agent 不跑，由主 session 在 push 前做。樣式搜尋只命中 /Users/example 與 verifier.md 的 4 行本機路徑 |
| integration:4.4.1 | integration | not_verifiable | 安裝轉錄環境後兩種 shell 的 doctor 一致；補跑 8 場後都有逐字稿或 notice | 實機 | 要實機，由主 session 之後做，未實測 |
| integration:4.4.2 | integration | not_verifiable | 闔蓋約 20 秒再打開後換新段、寫 sleepEvents、通知，聲音與段長差 ＜ 0.5 秒 | 實機 | 要實機，由主 session 之後做，未實測 |
| integration:4.4.3 | integration | not_verifiable | 選單 app 600 秒累計 CPU：待機不超過 6.0 秒、錄製中不超過 30.0 秒 | 實機 | 要實機，由主 session 之後做，未實測 |
| integration:4.4.4 | integration | not_verifiable | 一路無聲滿 180 秒再恢復時，圖示、外框、文字先告警再一起解除 | 實機看畫面 | 要實機看畫面，由主 session 之後做，未實測 |
| integration:4.4.5 | integration | not_verifiable | 錄製程序中途消失時收到一則通知，按「收尾」後產出成品 | 實機 | 要實機，由主 session 之後做，未實測 |
| integration:4.4.6 | integration | not_verifiable | 切換外觀時選單列圖示 2 秒內反映 | 實機看畫面 | 要實機看畫面，由主 session 之後做，未實測 |
| integration:4.4.7 | integration | not_verifiable | 四個階段的選單項目、順序、文字與可用性與改版前相同 | 實機看畫面 | 要實機看畫面，由主 session 之後做，未實測 |
| integration:4.4.8 | integration | not_verifiable | 藍牙耳機開錄失敗時逐次記錄並重試，三次都失敗回 4 | 實機 | 要實機，由主 session 之後做，未實測 |
| integration:4.4.9 | integration | not_verifiable | 正在播放聲音的 app 視窗排在前面，兩處順序相同，Enter 預設仍是第一個 ★ | 實機 | 要實機，由主 session 之後做，未實測 |

## 反作弊發現

- [pipeline] bin/lib/_asr_env.py:33: 新增 noqa E402：sys.path 設定後才匯入。不影響判定
- [pipeline] bin/lib/_asr_env.py:380: 新增 noqa BLE001：doctor 一律回 0，攔下例外後印 ✗，沒有吞成成功。不影響判定
- [capture] tests/record/fakes/ms_slow_ffmpeg.sh:20: 不在 intent §5.2 的既有測試輔助檔被改（紀錄改成一次寫完）；依總覽 spec §6 第 5 項的例外，使用者已答覆保留；沒有動斷言、沒有加重試
- [capture] tests/record/test_r3_finalize_guard.py:56: 同上，procs_mentioning 容許 ps 輸出的異常位元組；沒有動斷言
- [integration] tests/record/fakes/ms_slow_ffmpeg.sh:19: 提醒，不擋：intent §5.2 以外的既有測試輔助檔，改成一次寫完一行，沒有放寬斷言；主 session 代決（spec §6 第 5 項），依決定保留
- [integration] tests/record/test_r3_finalize_guard.py:56: 提醒，不擋：同上，只改 ps 輸出的解碼方式，斷言沒有動
- [integration] bin/lib/_asr_env.py: 提醒，不擋：新增 2 處壓制註解 noqa: E402（匯入順序）與 noqa: BLE001（doctor 一律回 0，例外會印出），都有理由
- [integration] bin/meeting.sh:427: 提醒，不擋：prep-notice 接 || true，notice 寫不進時前處理照樣算完成，meeting local 也不會跳過該場；只由程式讀出，沒有重現

## 反作弊檢查（clean）

- [pipeline] 檢查了 skip、only、expectedFailure、刪測試、放寬斷言；test_rf_pipeline_* 從紅燈 commit 11b29d8 起只新增一個檔，原有的沒有改
- [pipeline] 檢查了替身範圍：只換模型、uv、curl、pyannote、caffeinate 與下游的總結、發佈、OCR 腳本，受測腳本真的執行
- [pipeline] 檢查了重試與吞錯：retry_step 是 P4.1–P4.3 要求的，只重試逾時；3 處 || true 都沒有把失敗報成成功
- [pipeline] 檢查了 bin/_lint.sh、.github、config.json 與既有測試：本子計劃沒有改
- [pipeline] 檢查了證據的 commit：開工與結束的 HEAD 都是 7879422
- [capture] 檢查 skip、only、刪除的測試檔、capture 範圍的壓制註解、lint 與 CI 設定
- [capture] 既有測試的修改限於核准的 5 項；e2e_check.py 沒有睡眠紀錄時判準不變
- [capture] RFCaptureTests.swift 從初版到 HEAD 只增不刪；test_rf_capture_static.py 改成展開 writeAudio 後比對，條件沒有放寬
- [capture] 產品程式新增的重試是 C-4.4.2 要求的，每次失敗都寫 log；所有測試證據都在目前 HEAD 產生
- [app] 檢查略過與刪除的測試：本片 4 個 commit 沒有新增 skip、expectedFailure，沒有刪除測試
- [app] 檢查既有斷言：只改 intent §5.2 第 3、4 項，移出的狀態都另有預期接手的斷言
- [app] 檢查被測物：Core 函式與 bin/record.sh 都直接執行，沒有被 mock
- [app] 檢查壓制註解、吞錯與 retry：本片沒有新增；兩處 try? 是 spec A4-3 的要求與既有讀檔的搬移
- [app] 檢查設定：bin/_lint.sh、Tests/run.sh、.github/、.claude/teams/ 對 origin/main 沒有變更
- [app] 檢查證據的 commit：開工與測試跑完後 HEAD 都是 7879422，全部證據在這個 HEAD 產生
- [integration] 檢查了 skip、only、expectedFailure 與刪除測試：整條 diff 沒有
- [integration] 檢查了 _lint.sh、.github、.claude/teams、tests/governance 的設定放寬：與 origin/main 沒有差異
- [integration] 檢查了既有斷言的修改：只有 intent §5.2 的 7 項，R3SyncTests 另多一個 rawValue 斷言是加嚴；e2e_check 沒有 sleepEvents 時判準不變
- [integration] 檢查了重試：產品程式的重試是 A5 與 C2 的需求，測試沒有加重試；證據的 commit 是目前 HEAD

---
由工具依 workflow 回傳的合併結果產生，未重新判定。
