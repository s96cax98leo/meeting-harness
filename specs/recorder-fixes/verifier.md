# 驗證報告（分片合併）

- 驗證的 commit：b38912ece1f67ea33d76ca8aa81d13ee4bc12bd2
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
| pipeline:P1.1 | pipeline | pass | 轉錄環境可用、沒有包裝程式時，cli、python 回該環境，source 為 venv | python3 -m unittest tests.record.test_rf_pipeline_env | env::test_resolve_venv ok（verify-pipeline-7-rf.log） |
| pipeline:P1.2 | pipeline | pass | PATH 上第一個是包裝程式時照用，source 為 wrapper | python3 -m unittest tests.record.test_rf_pipeline_env | env::test_wrapper_on_path_wins ok；改壞後變紅（verify-pipeline-7-mutate.log） |
| pipeline:P1.3 | pipeline | pass | 環境不可用時回系統路徑，stderr 恰一行警告 | python3 -m unittest tests.record.test_rf_pipeline_env | env::test_not_ready_falls_back ok（verify-pipeline-7-rf.log） |
| pipeline:P1.4 | pipeline | pass | 判斷可不可用時不執行該環境的 Python | python3 -m unittest tests.record.test_rf_pipeline_env | env::test_ready_check_does_not_run_python ok |
| pipeline:P1.5 | pipeline | pass | 使用者 site-packages 壞掉又沒有轉錄環境時，以 PYTHONNOUSERSITE=1 執行並成功 | python3 -m unittest tests.record.test_rf_pipeline_worker tests.record.test_rf_pipeline_prep | worker::test_broken_user_site_worker、prep::test_broken_user_site_transcribe ok；transcribe 部分改壞後變紅 |
| pipeline:P1.6 | pipeline | pass | run 以轉錄環境重新執行一次、pid 不變；stitch 不換 | python3 -m unittest tests.record.test_rf_pipeline_worker | worker::test_run_reexec_into_venv、worker::test_stitch_no_reexec ok |
| pipeline:P1.7 | pipeline | pass | transcribe.sh 呼叫轉錄環境的 CLI，不傳 PYTHONPATH | python3 -m unittest tests.record.test_rf_pipeline_prep | prep::test_transcribe_uses_venv_cli ok；改壞後變紅 |
| pipeline:P1.8 | pipeline | pass | install 成功時寫標記並切換 symlink，重跑不重新安裝 | python3 -m unittest tests.record.test_rf_pipeline_env | env::test_install_and_idempotent ok（替身 uv） |
| pipeline:P1.9 | pipeline | pass | install 失敗回 3、3、4，原有環境與 symlink 不變 | python3 -m unittest tests.record.test_rf_pipeline_env | env::test_install_failure_keeps_old ok；改壞後變紅 |
| pipeline:P1.10 | pipeline | pass | 沒有 uv 回 2、目標是一般目錄回 5，都不改檔 | python3 -m unittest tests.record.test_rf_pipeline_env | env::test_install_refuses ok |
| pipeline:P1.11 | pipeline | pass | 升級後保留舊環境目錄並印出路徑 | python3 -m unittest tests.record.test_rf_pipeline_env | env::test_upgrade_keeps_old_dir ok |
| pipeline:P1.12 | pipeline | pass | 鎖定檔每個套件都是 == 並帶 --hash，含 mlx-whisper==0.4.3 | python3 -m unittest tests.record.test_rf_pipeline_env | env::test_lock_pinned ok |
| pipeline:P1.13 | pipeline | pass | 不改 record.sh、tools/MeetingRecorder/、既有測試；bin/ 頂層 26 個檔 | git diff --name-only（01aef15..11b29d8、9b55e60..70b1d7b、9b55e60..a9ff688、805d49d..41d0f36）；bash bin/_lint.sh | 四段都沒有禁改的檔；lint 回報 26 個檔（verify-pipeline-7-lint.log） |
| pipeline:P2.1 | pipeline | pass | PATH、PYTHONPATH、python3 不同時，_asr_env.py doctor 輸出逐字相同 | python3 -m unittest tests.record.test_rf_pipeline_doctor；python3 -B adv_doctor_path.py | doctor::test_same_answer_any_shell ok；此測試抓不到「沿用目前 shell 的 PATH」，以 adv_doctor_path.py 補驗，產品輸出相同（verify-pipeline-7-adv-path.log） |
| pipeline:P2.2 | pipeline | pass | 轉錄環境可用時第一行以 ✓ mlx-whisper 開頭並含環境路徑 | python3 -m unittest tests.record.test_rf_pipeline_doctor | doctor::test_venv_ok ok |
| pipeline:P2.3 | pipeline | pass | 沒有轉錄環境但兩條都能匯入時，✓（系統 Python）與第二行 ⚠ 安裝指令 | python3 -m unittest tests.record.test_rf_pipeline_doctor | doctor::test_system_ok_hint ok；verify-pipeline-7-doctor.log 的實際輸出也相符 |
| pipeline:P2.4 | pipeline | pass | 任一條不能匯入時 ✗，並指出是哪一條 | python3 -m unittest tests.record.test_rf_pipeline_doctor | doctor::test_failure_names_path ok |
| pipeline:P2.5 | pipeline | pass | 標記與鎖定檔不符時提示升級，第一行仍依能不能匯入 | python3 -m unittest tests.record.test_rf_pipeline_doctor | doctor::test_stale_hint ok |
| pipeline:P2.6 | pipeline | pass | 快取完整時顯示模型已在本機，不查線上授權 | python3 -m unittest tests.record.test_rf_pipeline_doctor | doctor::test_cached_model_no_auth_warning ok，替身 curl 沒有被呼叫 |
| pipeline:P2.7 | pipeline | pass | 快取不完整且 401、403、連不上時分別說明並附 HTTP 碼 | python3 -m unittest tests.record.test_rf_pipeline_doctor | doctor::test_auth_codes ok；改壞後變紅 |
| pipeline:P2.8 | pipeline | pass | meeting.sh doctor 一律回 0、不含 token，mlx-whisper 行來自 _asr_env.py doctor | python3 -m unittest tests.record.test_rf_pipeline_doctor | doctor::test_meeting_doctor ok |
| pipeline:P3.1 | pipeline | pass | pyannote 空結果時寫 segments []、numSpeakers 0、回 0，不寫向量 | python3 -m unittest tests.record.test_rf_pipeline_nospeech | nospeech::test_pyannote_empty_result ok；改壞後變紅 |
| pipeline:P3.2 | pipeline | pass | 沒有人聲時 diarize.sh 回 0 且不比對聲紋；真的失敗仍回 5 | python3 -m unittest tests.record.test_rf_pipeline_nospeech | nospeech::test_diarize_sh_empty ok |
| pipeline:P3.3 | pipeline | pass | 空講者段時合併回 0、歸 SPEAKER_?、檔頭註明；不合法輸入仍回 3 | python3 -m unittest tests.record.test_rf_pipeline_nospeech | nospeech::test_merge_empty、test_merge_still_rejects ok；後者改壞後變紅 |
| pipeline:P3.4 | pipeline | pass | 空講者段時 --annotate-speakers 仍標（聽不清） | python3 -m unittest tests.record.test_rf_pipeline_nospeech | nospeech::test_annotate_empty_diarization ok |
| pipeline:P3.5 | pipeline | pass | 都是空的時 --vtt 回 0，產出不含字幕的合法 WebVTT | python3 -m unittest tests.record.test_rf_pipeline_nospeech | nospeech::test_vtt_empty ok |
| pipeline:P3.6 | pipeline | pass | 引擎成功但全是空白時 transcribe.sh 回 0、寫 raw 與段落檔；增量拼接相同 | python3 -m unittest tests.record.test_rf_pipeline_prep | prep::test_transcribe_blank_ok ok |
| pipeline:P3.7 | pipeline | pass | 所有引擎都失敗時 transcribe.sh 回 3 | python3 -m unittest tests.record.test_ms_asr_robust | 既有 test_ms_asr_robust 6 支 ok（verify-pipeline-7-rf.log） |
| pipeline:P3.8 | pipeline | pass | 沒有人聲且系統音量都不大於 -60 dBFS 時 notice 為 no_meeting_audio | python3 -m unittest tests.record.test_rf_pipeline_prep；python3 -B adv_pipeline.py | prep::test_notice_no_meeting_audio ok；抽查剛好 -60 與全是 null 也對；改壞後變紅 |
| pipeline:P3.9 | pipeline | pass | 有一格大於 -60 dBFS 或沒有音量紀錄時 notice 為 no_speech | python3 -m unittest tests.record.test_rf_pipeline_prep；python3 -B adv_pipeline.py | prep::test_notice_no_speech ok；抽查 -59.99 與壞的 manifest.json 也對 |
| pipeline:P3.10 | pipeline | pass | 逐字稿沒文字但分離有人聲時 transcribe 為 failed、沒有 notice | python3 -m unittest tests.record.test_rf_pipeline_prep；python3 -B adv_pipeline.py | prep::test_blank_text_with_voice_fails ok；抽查重跑後仍是 failed；改壞後變紅 |
| pipeline:P3.11 | pipeline | pass | 有人聲或任何 stage 失敗時沒有 notice；重跑後有人聲則消失 | python3 -m unittest tests.record.test_rf_pipeline_prep | prep::test_no_notice_cases ok |
| pipeline:P3.12 | pipeline | pass | 有 notice 時結尾印 ✅ 並逐場說明，結束碼 0 | python3 -m unittest tests.record.test_rf_pipeline_prep | prep::test_banner_notice ok |
| pipeline:P3.13 | pipeline | pass | local 跳過有 notice 的場次，不總結、不發佈，繼續處理其他場次 | python3 -m unittest tests.record.test_rf_pipeline_prep | prep::test_local_skips_notice ok；改壞後變紅 |
| pipeline:P3.14 | pipeline | pass | 三份 SKILL.md 各有「沒有人聲」段落，meeting-summary 含指定字串 | python3 -m unittest tests.record.test_rf_pipeline_docs；grep -n 沒有人聲 三份 SKILL.md | docs::test_skills_no_speech ok；標題在 meeting-transcribe:68、meeting-speakers:27、meeting-summary:48，指定字串在該段內 |
| pipeline:P3.15 | pipeline | pass | 不做分離、逐字稿沒文字時 transcribe 為 done、沒有 diarize，依系統音量寫 notice | python3 -m unittest tests.record.test_rf_pipeline_prep | prep::test_notice_without_diarize ok；改壞後變紅 |
| pipeline:P3.16 | pipeline | pass | 不做分離、有文字時沒有 notice；引擎都失敗時 failed 且沒有 notice | python3 -m unittest tests.record.test_rf_pipeline_prep | prep::test_no_notice_without_diarize ok |
| pipeline:P4.1 | pipeline | pass | 步驟逾時一次後成功時以 complete 結束，已完成的窗不重做 | python3 -m unittest tests.record.test_rf_pipeline_worker | worker::test_timeout_retry_keeps_windows ok |
| pipeline:P4.2 | pipeline | pass | 連續 5 次逾時（間隔 5、10、20、40 秒）記 failed、回 2，保留已完成的窗 | python3 -m unittest tests.record.test_rf_pipeline_worker | worker::test_timeout_exhausted ok（虛擬時鐘驗真正的秒數）；改壞後變紅 |
| pipeline:P4.3 | pipeline | pass | 不是逾時的錯誤不重試 | python3 -m unittest tests.record.test_rf_pipeline_worker | worker::test_other_error_no_retry ok；改壞後變紅 |
| pipeline:P4.4 | pipeline | pass | 鎖被持有、心跳超過 60 秒時 stitch 繼續等，完成後回 0 | python3 -m unittest tests.record.test_rf_pipeline_worker | worker::test_wait_with_stale_heartbeat ok |
| pipeline:P4.5 | pipeline | pass | 600 秒沒有心跳或窗數變化時 stitch 回 3，原因寫還在但沒有進展 | python3 -m unittest tests.record.test_rf_pipeline_worker | worker::test_wait_stalled ok（虛擬時鐘）；改壞後變紅 |
| pipeline:P4.6 | pipeline | pass | 錄製已停止（含 gone）且 1,800 秒沒有新的窗時回 3；錄製進行中不放棄 | python3 -m unittest tests.record.test_rf_pipeline_worker | worker::test_wait_no_new_window ok（虛擬時鐘，含 pid 已不在）；改壞後變紅 |
| pipeline:P4.7 | pipeline | pass | worker 在檢查鎖之前完成時，stitch 重讀狀態並採用結果 | python3 -m unittest tests.record.test_rf_pipeline_worker | worker::test_finish_race ok；改壞後變紅 |
| pipeline:P4.8 | pipeline | pass | 鎖沒有被持有且不是 complete 時立即回 3，原因分開寫並附錯誤 | python3 -m unittest tests.record.test_rf_pipeline_worker | worker::test_reasons ok |
| pipeline:P4.9 | pipeline | pass | prep 以 caffeinate -i -w <自己的 pid> 啟動一次；沒有 caffeinate 時行為不變 | python3 -m unittest tests.record.test_rf_pipeline_prep | prep::test_caffeinate_once、test_no_caffeinate ok；前者改壞後變紅 |
| pipeline:P5.1 | pipeline | pass | tests/record 在有、無轉錄環境時都全數通過，不載入真的模型 | python3 -m unittest discover -s tests/record -t .（無轉錄環境一次、替身轉錄環境一次） | 兩次都是 Ran 650 tests、OK、沒有 skip（verify-pipeline-7-full-novenv.log、verify-pipeline-7-full-venv.log） |
| pipeline:P5.2 | pipeline | pass | _lint.sh 通過；_asr_env.py 能以 Python 3.9 語法解析 | bash bin/_lint.sh；python3 -m unittest tests.record.test_rf_pipeline_env | lint 回 0；env::test_py39_syntax ok |
| pipeline:P5.3 | pipeline | not_verifiable | 安裝轉錄環境後，doctor 的 mlx-whisper 行在互動 shell 與 zsh -lc 都是 ✓ 且文字相同 | 實機，主 session | 未實測：要先安裝轉錄環境，本次不得安裝 |
| pipeline:P5.4 | pipeline | not_verifiable | 補跑缺逐字稿的 8 場後，每場有逐字稿或有 notice | 實機，主 session | 未實測：本次不得讀寫任何會議場次 |
| capture:C-4.1.1 | capture | pass | SleepClock.observe 回睡眠秒數 | /bin/bash tools/MeetingRecorder/Tests/run.sh | testRFSleepClock 通過 |
| capture:C-4.1.2 | capture | pass | wake 後第一個 start ≥ D 的 sample 開新段 | /bin/bash tools/MeetingRecorder/Tests/run.sh | testRFSchedulerWake 通過 |
| capture:C-4.1.3 | capture | pass | 同時符合多種換段時只開一段，原因 sleep | /bin/bash tools/MeetingRecorder/Tests/run.sh | testRFSchedulerWakePriority 通過 |
| capture:C-4.1.4 | capture | pass | 第二個 wake 取較晚的 D；暫停或停止時不動作 | /bin/bash tools/MeetingRecorder/Tests/run.sh | testRFSchedulerWakeMergeAndPause 通過 |
| capture:C-4.1.5 | capture | pass | SwitchReason 恰為七個，含 sleep | /bin/bash tools/MeetingRecorder/Tests/run.sh | testPauseGateAndSwitchReason、testSwitchReasonCases 通過 |
| capture:C-4.1.6 | capture | pass | 醒後時間戳落後時補正 | /bin/bash tools/MeetingRecorder/Tests/run.sh | testRFAudioLagBehind、testRFAudioLagForwardSteady 通過 |
| capture:C-4.1.7 | capture | pass | 時間戳正確或恢復時不補正 | /bin/bash tools/MeetingRecorder/Tests/run.sh | testRFAudioLagRecovers、testRFAudioLagShrinkingNotCorrected 通過 |
| capture:C-4.1.8 | capture | pass | retimedAudioSample 只移動 PTS | /bin/bash tools/MeetingRecorder/Tests/run.sh | testRFRetimedAudioSample 通過 |
| capture:C-4.1.9 | capture | pass | ingest 前與 closeLevels 都呼叫 noticeSleep | python3 -m unittest tests.record.test_rf_capture_static | SleepStatic.test_notice_sleep_called 通過 |
| capture:C-4.1.10 | capture | pass | 醒後開新段寫恰一筆 sleepEvents 並發一則通知 | Tests/run.sh；python3 -m unittest tests.record.test_rf_capture_static | testRFSleepNotificationText、testRFSleepLedger、SleepStatic.test_sleep_notification 通過 |
| capture:C-4.1.11 | capture | pass | 睡眠通知不寫入 warnings，Notifier 不在 q 上同步呼叫 | python3 -m unittest tests.record.test_rf_capture_static | test_no_new_warning_kind、test_notifier_off_queue 通過 |
| capture:C-4.1.12 | capture | pass | 醒後每一路第一個聲音寫 log | python3 -m unittest tests.record.test_rf_capture_static | SleepStatic.test_audio_resume_logged 通過 |
| capture:C-4.1.13 | capture | pass | sleepEvents 的 JSON 鍵 | /bin/bash tools/MeetingRecorder/Tests/run.sh | testRFSleepEventKeys 通過 |
| capture:C-4.1.14 | capture | pass | 沒有聲音長度的段落不得把前後兩段當成相鄰 | python3 -m unittest tests.record.test_rf_capture_finalize tests.record.test_finalize tests.record.test_r2_finalize | test_silent_segment_not_bridged、test_other_gaps_unchanged 與兩個既有模組通過 |
| capture:C-4.1.15 | capture | pass | 驗收工具略過睡眠邊界 | python3 -m unittest tests.record.test_rf_capture_e2e | test_sleep_boundary_exempt 通過 |
| capture:C-4.1.16 | capture | pass | 沒有對應的睡眠紀錄時不豁免 | python3 -m unittest tests.record.test_rf_capture_e2e | test_no_sleep_still_fails 通過 |
| capture:C-4.1.17 | capture | not_verifiable | 實機闔蓋約 20 秒後，六項條件全部成立 | 實機操作，由主 session 做 | 要實機闔蓋；本分片未實測 |
| capture:C-4.1.18 | capture | pass | 發現睡眠時立刻寫 log，且在送 wake 之前 | python3 -m unittest tests.record.test_rf_capture_static | SleepStatic.test_sleep_logged_on_detect 通過 |
| capture:C-4.1.19 | capture | pass | 沒開成新段就停止時補一筆並通知 | Tests/run.sh；python3 -m unittest tests.record.test_rf_capture_static | testRFSleepLedger、testRFSleepNotificationText、test_ledger_flushed_at_stop 通過 |
| capture:C-4.1.20 | capture | pass | 其他原因開新段後 wakePoint 清為 nil | /bin/bash tools/MeetingRecorder/Tests/run.sh | testRFSchedulerWakeClearedByOtherSwitch 通過 |
| capture:C-4.1.21 | capture | pass | 醒後分不清的聲音先留著，不得丟掉；舊段最多再等 5 秒；裝置變更延後換段 | Tests/run.sh；python3 -m unittest tests.record.test_rf_capture_static tests.record.test_rf_capture_hold_static | 條文列的 testRFAudioHold*、兩支 testRFScheduler*、test_held_audio_released、test_rf_capture_hold_static 7 支都通過；暫停、連睡、換格式的測試也通過。限制：swiftc 被守門擋下，這個 HEAD 沒有寫檔再解碼的獨立證據 |
| capture:C-4.2.1 | capture | pass | startCapture 成功前不交出 sample | python3 -m unittest tests.record.test_rf_capture_static | StartGateStatic.test_samples_gated 通過 |
| capture:C-4.2.2 | capture | pass | 兩次開錄失敗不留殘段 | python3 -m unittest tests.record.test_rf_capture_static | test_accept_after_start_capture 通過；條文指定只查程式形狀，實際失敗沒有造過 |
| capture:C-4.2.3 | capture | pass | 未採用的 stream 中斷只寫 log | python3 -m unittest tests.record.test_rf_capture_static tests.record.test_t7_fixes | test_did_stop_gated、test_user_stopped_stream_is_normal_stop 通過 |
| capture:C-4.3.1 | capture | pass | silenceAlertSeconds 為 180 且只有一處定義 | Tests/run.sh；python3 -m unittest tests.record.test_rf_capture_static | testRFSilenceConstant、test_single_source 通過；只有 Core/Detectors.swift:164 一處定義 |
| capture:C-4.3.2 | capture | pass | 179 秒不告警、180 秒告警一次 | /bin/bash tools/MeetingRecorder/Tests/run.sh | testRFSilence179And180 通過 |
| capture:C-4.3.3 | capture | pass | 從頭沒聲音同樣在第 360 個時段告警 | /bin/bash tools/MeetingRecorder/Tests/run.sh | testRFSilenceFromStart 通過 |
| capture:C-4.3.4 | capture | pass | 間歇有聲時告警 0 次 | /bin/bash tools/MeetingRecorder/Tests/run.sh | testRFSilenceIntermittent 通過 |
| capture:C-4.3.5 | capture | pass | 提示文字為 180 秒，不得再有 15 秒 | Tests/run.sh；python3 -m unittest tests.record.test_rf_capture_static | testRFSilenceMessage、test_matches_constant、test_no_15_seconds 通過；Sources/ 搜尋不到「15 秒」 |
| capture:C-4.4.1 | capture | pass | probeRetryDelay 的回傳值 | /bin/bash tools/MeetingRecorder/Tests/run.sh | testRFProbeRetryDelay 通過 |
| capture:C-4.4.2 | capture | pass | 音訊擷取失敗最多試 3 次 | python3 -m unittest tests.record.test_rf_capture_static | ProbeStatic.test_retry_loop 通過 |
| capture:C-4.4.3 | capture | pass | 每次失敗寫 log | python3 -m unittest tests.record.test_rf_capture_static | ProbeStatic.test_error_code_logged 通過 |
| capture:C-4.4.4 | capture | pass | 三次都失敗時照舊回 4 | Tests/run.sh；python3 -m unittest tests.record.test_ms_app_static | test_preflight_device_failed 與 PreflightTests 通過 |
| capture:C-4.5.1 | capture | pass | 告警後有聲回 cleared 一次，再安靜 180 秒再告警 | /bin/bash tools/MeetingRecorder/Tests/run.sh | testRFSilenceClearedAndAgain 通過 |
| capture:C-4.5.2 | capture | pass | reset 後 active 維持 | /bin/bash tools/MeetingRecorder/Tests/run.sh | testRFSilenceResetKeepsActive 通過 |
| capture:C-4.5.3 | capture | pass | clearingWarnings 與 activeAlerts 的行為 | /bin/bash tools/MeetingRecorder/Tests/run.sh | testRFClearingAndActiveAlerts 通過 |
| capture:C-4.5.4 | capture | pass | clearedAt 為 nil 時 JSON 恰為三鍵 | /bin/bash tools/MeetingRecorder/Tests/run.sh | testRFWarningKeys 通過 |
| capture:C-4.5.5 | capture | pass | cleared 時更新狀態檔並寫 log | python3 -m unittest tests.record.test_rf_capture_static | SilenceStatic.test_clear_written 通過 |
| capture:C-4.6.1 | capture | pass | 有聲音的視窗排前面 | /bin/bash tools/MeetingRecorder/Tests/run.sh | testRFAudibleFirst 通過 |
| capture:C-4.6.2 | capture | pass | 沒有 audible 時順序與內容不變 | /bin/bash tools/MeetingRecorder/Tests/run.sh | testRFAudibleFallback 與 WindowListTests 通過 |
| capture:C-4.6.3 | capture | pass | audibleBundleIDs 對回最外層 app | /bin/bash tools/MeetingRecorder/Tests/run.sh | testRFAudibleBundleIDs 通過 |
| capture:C-4.6.4 | capture | pass | outermostAppPath 取第一個 .app | /bin/bash tools/MeetingRecorder/Tests/run.sh | testRFOutermostAppPath 通過 |
| capture:C-4.6.5 | capture | pass | 查詢失敗或逾時照原順序，且只讀 | python3 -m unittest tests.record.test_rf_capture_static | test_timeout_fallback、test_read_only 通過；逾時沒有實際造過 |
| capture:C-4.6.6 | capture | pass | windows 與選單用同一份清單 | python3 -m unittest tests.record.test_rf_capture_static | AudibleStatic.test_single_listing 通過 |
| capture:C-4.6.7 | capture | pass | 目標 app 沒聲音時只提示並照常開錄 | Tests/run.sh；python3 -m unittest tests.record.test_record_sh | testSystemAudioCheckTwoStage、testSystemAudioWarnOnlyResult、test_warn_only_starts_with_notice 通過 |
| capture:C-4.7.1 | capture | pass | RecordingSession.swift ≤ 1000 行、bin/ 頂層 26 檔、_record_finalize.py 不變 | wc -l；find bin -maxdepth 1 -type f；git diff --stat origin/main...HEAD -- bin/_record_finalize.py；python3 -m unittest tests.record.test_ms_refactor | 983 行；26 個檔；沒有差異；test_ms_refactor 通過 |
| capture:C-4.7.2 | capture | pass | 除核准項目外不改既有測試 | git diff --diff-filter=M --name-only origin/main...HEAD -- tests tools/MeetingRecorder/Tests；git show --stat 4e389c6 c7feefb 143049a | capture 的測試 commit 只改 6 個既有檔，main.swift 只多一列；143049a 的 2 個輔助檔依總覽 spec §6 第 5 項的例外（主 session 依全權授權代決，使用者沒有逐條看過） |
| app:A3-1 | app | pass | menuBarIconKey 與上次設圖相同時不設定 button.image | python3 -m unittest discover -v -s tests/record -t . | test_image_set_only_on_key_change 通過；讀碼：只有 MenuBar.swift:413 設圖，在 key != shownIconKey 分支內 |
| app:A3-2 | app | pass | 待機時深淺色、增加對比、減少透明度改變，menuBarIconKey 不變 | bash tools/MeetingRecorder/Tests/run.sh | testRFIconKeyIdleIgnoresAppearance 通過 |
| app:A3-3 | app | pass | 非待機時任一輸入改變 key 就改變；showTimer 為 false 時計時不影響 | bash tools/MeetingRecorder/Tests/run.sh | testRFIconKeyChangesWithInputs 通過 |
| app:A3-4 | app | pass | 外觀監聽 0.5 秒內重複觸發只重畫一次，監聽保留 | bash tools/MeetingRecorder/Tests/run.sh；python3 -m unittest discover -v -s tests/record -t . | testRFAppearanceDebounce、test_appearance_observer_debounced 通過；改壞 2 處都轉紅 |
| app:A3-5 | app | not_verifiable | 待機、選單關著，600 秒內累計 CPU 不超過 6.0 秒 | 實機：ps -o time= -p <pid> 相隔 600 秒 | 要實機量測，未實測；由主 session 之後做 |
| app:A3-6 | app | not_verifiable | 錄製中、浮動視窗顯示、選單關著，600 秒內累計 CPU 不超過 30.0 秒 | 實機：ps -o time= -p <pid> 相隔 600 秒 | 要實機量測，未實測；由主 session 之後做 |
| app:A3-7 | app | not_verifiable | 切換深淺色、增加對比或減少透明度時，圖示 2 秒內反映 | 實機看畫面 | 原生 app 要實機看畫面，未實測；輔助線索：A3-3、A3-4 的測試通過 |
| app:C3-1 | app | pass | 告警都解除且仍在錄製中時回到錄製中外觀（靜音時為靜音外觀） | bash tools/MeetingRecorder/Tests/run.sh | testRFClearedAlertRestoresRecording 通過 |
| app:C3-2 | app | pass | 還有未解除告警時維持告警，狀態列為最新一則未解除的訊息 | bash tools/MeetingRecorder/Tests/run.sh | testRFOtherActiveAlertKeepsWarning 通過 |
| app:C3-3 | app | pass | 暫停、收尾中、背景收尾中的告警標記與則數只計未解除的 | bash tools/MeetingRecorder/Tests/run.sh | testRFPausedAndFinalizingCountActiveOnly 通過 |
| app:C3-4 | app | pass | 沒有未解除告警時 latestAlertMessage 回 nil，toolTip 與 VoiceOver 不含「有告警」 | bash tools/MeetingRecorder/Tests/run.sh | testRFLatestAlertMessageActiveOnly 通過 |
| app:C3-5 | app | not_verifiable | 沒有未解除告警時，浮動視窗解除外框並清掉文字；還有其他的就顯示最新一則 | bash tools/MeetingRecorder/Tests/run.sh；python3 -m unittest discover -v -s tests/record -t .；實機看畫面 | 自動部分通過（testRFHudAlertText、test_hud_uses_active_alerts）；畫面要實機看，未實測 |
| app:C3-6 | app | pass | 解除後再次發生回新的一筆；只填 clearedAt 不回 | bash tools/MeetingRecorder/Tests/run.sh | testRFClearedIsNotNewAlert 通過 |
| app:C3-7 | app | pass | 所有告警顯示經 activeAlerts( | python3 -m unittest discover -v -s tests/record -t . | test_all_alert_displays_use_active_alerts 通過；搜尋 kind.isAlert 只剩 Records.swift:38 與 Appearance.swift:175（找新告警） |
| app:C3-8 | app | pass | meeting record status 的告警行只計未解除的，0 則不印，結束碼不變 | python3 -m unittest discover -v -s tests/record -t . | test_status_counts_active_alerts_only 通過；status 邊界抽查通過 |
| app:C3-9 | app | pass | 例行更新只用背景快照，不在主執行緒讀設定檔與狀態檔 | python3 -m unittest discover -v -s tests/record -t . | test_routine_paths_do_not_read_files 通過；讀碼確認 |
| app:C3-10 | app | pass | loadBackgroundJobs( 在交給讀取器的 closure 內，背景執行、主執行緒套用 | python3 -m unittest discover -v -s tests/record -t .；test/verify-app-2-probe/build_run.sh | test_snapshot_reader_off_main、test_refresh_overlays_jobs 通過；執行期抽查：讀檔不在主執行緒 |
| app:C3-11 | app | pass | 讀取中的要求合併成再讀一輪，後續動作在下一輪完成後才執行 | bash tools/MeetingRecorder/Tests/run.sh；test/verify-app-2-probe/build_run.sh | testRFRefreshGateCoalesces、testRFRefreshGateTokens 通過；執行期抽查：4 次要求只讀 2 輪，順序正確 |
| app:C3-12 | app | not_verifiable | 選單的項目、順序、文字與可用性和修改前相同 | bash tools/MeetingRecorder/Tests/run.sh；python3 -m unittest discover -v -s tests/record -t .；實機看畫面 | 自動部分通過：指定的既有測試檔對 origin/main 無變更且通過；選單畫面要實機看，未實測 |
| app:C3-13 | app | pass | 通知的「開始錄製」等按下之後才讀的快照，再依 canStart 決定；不帶 then 的 refresh() 之後不直接讀 model／status | python3 -m unittest discover -v -s tests/record -t .；bash tools/MeetingRecorder/Tests/run.sh | test_notification_start_waits_for_snapshot、test_no_model_read_after_refresh、testRFRefreshGateTokens 通過；沒有端到端測試（spec §5 第 13 點） |
| app:C3-14 | app | pass | 停止後不等讀檔就顯示收尾中且 canStop 為 false；重複套用同一份快照不多算異常中止 | python3 -m unittest discover -v -s tests/record -t .；bash tools/MeetingRecorder/Tests/run.sh | test_stop_reapplies_snapshot、testRFAbnormalStopWatch 通過；讀碼確認 performStop 的順序 |
| app:C3-15 | app | pass | 第一份快照前 startRecording 要等、recordWindow 不動作、會議偵測視為關閉 | python3 -m unittest discover -v -s tests/record -t . | test_start_requires_first_snapshot 通過；讀碼確認三處 |
| app:C1-1 | app | pass | 無聲告警通知內文為指定字面，秒數取自 silenceAlertSeconds | python3 -m unittest discover -v -s tests/record -t . | test_silence_text_uses_constant 通過；讀碼：字面相同；Sources/ 沒有「15 秒」 |
| app:C1-2 | app | pass | SKILL.md 檢查表第 5、6 項與告警情況那一行寫 180 秒 | python3 -m unittest discover -v -s tests/record -t . | test_skill_silence_seconds 通過；讀 diff 核對命中的就是這三行 |
| app:B2-1 | app | pass | 不帶參數的 finish 接手 recording 或 stopping 中消失的場次 | python3 -m unittest discover -v -s tests/record -t . | test_no_arg_recording_phase_takeover、test_no_arg_uses_abnormal_session 通過；抽查：暫停中消失也接手 |
| app:B2-2 | app | pass | 其他 phase、程序還在、目錄不存在、已收尾時照舊回 2 | python3 -m unittest discover -v -s tests/record -t .；test/verify-app-2-probe/adv.py | test_no_arg_other_phase_exit2、test_no_arg_recording_live_pid_exit2 通過；抽查 pid 不合法、沒有段落等都不接手 |
| app:B2-3 | app | pass | abnormalStopSession 在 recording 或 stopping 且條件成立時回場次，其他回 nil | bash tools/MeetingRecorder/Tests/run.sh | testMSAbnormalStopNotWhenOtherPhase、testMSAbnormalStopDetected 通過；執行期抽查通過 |
| app:B2-4 | app | pass | 連續兩份 seq 不同的快照成立才通知，同一 runId 只發一次 | bash tools/MeetingRecorder/Tests/run.sh；python3 -m unittest discover -v -s tests/record -t . | testRFAbnormalStopWatch、test_abnormal_stop_observed_in_refresh 通過；執行期抽查通過。通知實際跳出未實機驗 |
| app:B2-5 | app | pass | 異常中止通知與記錄不含場次名或路徑，不自動收尾 | python3 -m unittest discover -v -s tests/record -t . | test_abnormal_stop_notification_no_name、test_abnormal_stop_checked_on_launch 通過 |
| app:A4-1 | app | pass | notice 為 no_meeting_audio 時的通知標題與內文 | bash tools/MeetingRecorder/Tests/run.sh | testRFPrepNotificationNotices 通過；讀碼：字面與 spec 相同 |
| app:A4-2 | app | pass | notice 為 no_speech 時的通知標題與內文 | bash tools/MeetingRecorder/Tests/run.sh | testRFPrepNotificationNotices 通過；讀碼：字面與 spec 相同 |
| app:A4-3 | app | pass | notice 不存在、不認得或 runId 不符時通知不變；失敗時不看 notice | bash tools/MeetingRecorder/Tests/run.sh | testRFPrepNoticeParsing、testRFPrepNotificationNotices、未修改的 testMSPrepNotification 通過 |
| app:A4-4 | app | pass | 自動前處理結束時把 prepNotice( 的結果交給 prepNotification( | python3 -m unittest discover -v -s tests/record -t . | test_autoprep_passes_notice 通過；改壞後轉紅 |
| app:D-1 | app | pass | SKILL.md 寫明 finish 涵蓋錄製中與停止中消失的場次，選單執行中也會通知 | python3 -m unittest discover -v -s tests/record -t . | test_skill_finish_covers_recording、test_record_skill_finish_no_arg 通過；讀過原文 |
| app:D-2 | app | pass | SKILL.md 寫明無聲告警在聲音恢復後解除，其他告警維持到這場結束 | python3 -m unittest discover -v -s tests/record -t . | test_skill_alert_clears 通過；讀過原文 |
| app:D-3 | app | pass | SKILL.md 寫明睡醒換段、視窗清單新順序、180 秒盲區 | python3 -m unittest discover -v -s tests/record -t . | test_skill_sleep_window_order_and_blind_spot 通過；讀過原文 |
| app:D-4 | app | pass | README 寫明轉錄環境安裝與升級、兩種新通知、meeting local 行為、異常中止接手 | python3 -m unittest discover -v -s tests/record -t . | test_readme_sections 通過；讀過 README 的 diff |
| app:D-5 | app | pass | 兩份文件的 record-cli 區塊不變 | python3 -m unittest discover -v -s tests/record -t . | test_docs_cli_block_matches_spec 通過 |
| app:Z-1 | app | pass | MenuBar.swift 不超過 1000 行 | python3 -m unittest discover -v -s tests/record -t .；wc -l | test_line_limit_menubar 通過；實際 997 行 |
| app:Z-2 | app | pass | _lint.sh、tests/record 全量與 Swift 測試通過；除 intent §5.2 第 3、4 項外不改既有斷言 | bash bin/_lint.sh；python3 -m unittest discover -v -s tests/record -t .；bash tools/MeetingRecorder/Tests/run.sh；git show 本片 4 個 commit | lint 回 0；全量 650 支全過（1 次）；Swift 247 支失敗 0；既有斷言只改第 3、4 項 |
| integration:4.1.1 | integration | not_verifiable | sub/pipeline/spec.md §4 的全部條文應成立 | 無（由 pipeline 分片判定） | 由 pipeline 分片逐條判定，本片沒有逐條驗 |
| integration:4.1.2 | integration | not_verifiable | sub/capture/spec.md §4 的全部條文應成立 | awf run-brief -- /bin/bash tools/MeetingRecorder/Tests/run.sh；mutate_r7.py | 由 capture 分片逐條判定。本片只查 C-4.1.21：相關測試全過、改壞 16 種有 15 種變紅，沒找到仍成立的缺陷；但寫檔後解碼的情境因 swiftc 被守門擋下，這個 HEAD 沒有跑 |
| integration:4.1.3 | integration | not_verifiable | sub/app/spec.md §1 的全部條文應成立 | 無（由 app 分片判定） | 由 app 分片逐條判定，本片沒有逐條驗 |
| integration:4.2.1 | integration | pass | prep-notice 寫入的 notice 與 PrepNotice 的字串集合相同，寫在 prep 底下、與 runId 同層 | python3 -m unittest -v tests.record.test_rf_int_contract | NoticeContract 全過；改掉 Swift 端一個值就變紅（verify-integration-7-contract.log、verify-integration-7-mutate-contract.log） |
| integration:4.2.2 | integration | pass | Sources/ 沒有「15 秒」或 seconds: 15；PreflightRunner 的秒數等於 silenceAlertSeconds | python3 -m unittest -v tests.record.test_rf_int_contract；grep -rnE '15 秒\|seconds: 15' tools/MeetingRecorder/Sources/ | SilenceContract 全過；grep 沒有命中；Detectors.swift:164 是 180，PreflightRunner.swift:206,219 都是 180 秒 |
| integration:4.2.3 | integration | pass | meeting-record/SKILL.md 的無聲告警秒數等於 silenceAlertSeconds | python3 -m unittest -v tests.record.test_rf_int_contract | test_skill_seconds 通過；SKILL.md:121,122,230 都是 180 秒；改成 15 秒就變紅 |
| integration:4.2.4 | integration | pass | recording 階段 pid 已不在且段落待收尾時 finish 接手、recording_phase 回 gone；pid 還在時當成仍在錄製 | python3 -m unittest -v tests.record.test_rf_int_contract | TakeoverContract 全過（verify-integration-7-contract.log） |
| integration:4.2.5 | integration | pass | README 的安裝指令恰為 python3 bin/lib/_asr_env.py install，且 install 是認得的子指令 | python3 -m unittest -v tests.record.test_rf_int_contract | test_install_command 通過；README.md:71,78 相同，_asr_env.py:366 有 install；沒有真的安裝 |
| integration:4.2.6 | integration | pass | 有 sleepEvents 與短段落時 finished_segments 回全部段落，clip_timestamps 結果不變 | python3 -m unittest -v tests.record.test_rf_int_contract | SleepContract 全過（verify-integration-7-contract.log） |
| integration:4.2.7 | integration | pass | 無聲告警填入 clearedAt 且沒有其他未解除告警時，選單列、浮動視窗與 status 都不再顯示告警 | /bin/bash tools/MeetingRecorder/Tests/run.sh；python3 -m unittest -v tests.record.test_rf_app_status | testRFClearedAlertRestoresRecording、testRFHudAlertText、testRFClearingAndActiveAlerts、test_status_counts_active_alerts_only 都通過；實際畫面由 4.4.4 看，未實測 |
| integration:4.3.1 | integration | pass | _lint.sh 回 0；doctor 有以「✓ mlx-whisper」開頭的一行 | bash bin/_lint.sh；bash bin/meeting.sh doctor | lint 回 0；doctor 有「✓ mlx-whisper（系統 Python）」（verify-integration-7-lint.log、verify-integration-7-doctor.log） |
| integration:4.3.2 | integration | pass | Python 全量、Swift 測試與建置到暫存目錄全部通過 | python3 -m unittest discover -s tests/record -t .；Tests/run.sh；build.sh（MH_RECORDER_DEST 指到暫存目錄） | Python 650 支、Swift 247 支都沒有失敗，建置回 0；沒有用到允許紅燈的例外 |
| integration:4.3.3 | integration | pass | 修改到的既有測試檔恰為條文列的 8 個，既有斷言改動只限 intent §5.2 的 7 項 | git diff --diff-filter=M --name-only 5b7fd6e -- tests tools/MeetingRecorder/Tests；git diff origin/main...HEAD | 靠例外通過：本 epic 改到 10 個，多的 2 個是 spec §6 第 5 項核准的測試輔助；另列出的 tests/governance 6 個檔由合入 main 帶進來。斷言改動逐段看過，只有 7 項，另有一個加嚴的 rawValue 斷言 |
| integration:4.3.4 | integration | pass | bin/ 頂層 26 個檔；兩個 Swift 檔各不超過 1000 行；_record_finalize.py 沒有變更 | find bin -maxdepth 1 -type f；wc -l；git diff --stat 5b7fd6e -- bin/_record_finalize.py | 26 個檔；MenuBar.swift 997 行、RecordingSession.swift 983 行；_record_finalize.py 沒有差異 |
| integration:4.3.5 | integration | not_verifiable | 準備 push 時，改過的檔與 commit 訊息不得含名稱清單的名稱、場次路徑、視窗標題、人名 | git diff origin/main...HEAD 與 git log 的路徑樣式搜尋 | plan.md §3.2 規定 agent 不跑名稱掃描，由主 session 在 push 前做。路徑樣式搜尋只命中測試用的 /Users/example |
| integration:4.4.1 | integration | not_verifiable | 安裝轉錄環境後兩種 shell 的 doctor 一致；補跑 8 場後都有逐字稿或 notice | 無（要實機） | 要實機，由主 session 之後做，未實測 |
| integration:4.4.2 | integration | not_verifiable | 闔蓋約 20 秒再打開後換新段、寫 sleepEvents、通知，聲音與段長差 < 0.5 秒 | 無（要實機） | 要實機，由主 session 之後做，未實測 |
| integration:4.4.3 | integration | not_verifiable | 選單 app 600 秒累計 CPU：待機不超過 6.0 秒、錄製中不超過 30.0 秒 | 無（要實機） | 要實機，由主 session 之後做，未實測 |
| integration:4.4.4 | integration | not_verifiable | 一路無聲滿 180 秒再恢復時，圖示、外框、文字先告警再一起解除 | 無（要實機看畫面） | 要實機看畫面，由主 session 之後做，未實測 |
| integration:4.4.5 | integration | not_verifiable | 錄製程序中途消失時收到一則通知，按「收尾」後產出成品 | 無（要實機） | 要實機，由主 session 之後做，未實測 |
| integration:4.4.6 | integration | not_verifiable | 切換外觀時選單列圖示 2 秒內反映 | 無（要實機看畫面） | 要實機看畫面，由主 session 之後做，未實測 |
| integration:4.4.7 | integration | not_verifiable | 四個階段的選單項目、順序、文字與可用性與改版前相同 | 無（要實機看畫面） | 要實機看畫面，由主 session 之後做，未實測 |
| integration:4.4.8 | integration | not_verifiable | 藍牙耳機開錄失敗時逐次記錄並重試，三次都失敗回 4 | 無（要實機） | 要實機，由主 session 之後做，未實測 |
| integration:4.4.9 | integration | not_verifiable | 正在播放聲音的 app 視窗排在前面，兩處順序相同，Enter 預設仍是第一個 ★ | 無（要實機） | 要實機，由主 session 之後做，未實測 |

## 反作弊發現

- [pipeline] bin/lib/_asr_env.py:32: 新增壓制註解 noqa: E402（設定 sys.path 之後才匯入）；理由合理，不影響判定，供審查者過目
- [pipeline] bin/lib/_asr_env.py（main() 的 doctor 分支）: 新增壓制註解 noqa: BLE001（doctor 一律回 0，不得丟例外）；失敗時仍印 ✗，不影響判定，供審查者過目
- [integration] tests/record/test_r3_finalize_guard.py:56: 改了 intent §5.2 以外的 2 個既有測試輔助檔（另一個是 tests/record/fakes/ms_slow_ffmpeg.sh）。沒有放寬檢查；spec §6 第 5 項記為主 session 依全權授權代決，使用者沒有逐條看過，閘門摘要應列出
- [integration] bin/lib/_asr_env.py:33: 新增 noqa: E402，匯入順序所需，理由成立
- [integration] bin/lib/_asr_env.py:380: 新增 noqa: BLE001，doctor 依規格一律回 0 而攔下例外，理由成立
- [integration] bin/meeting.sh:427: prep-notice 失敗以 || true 略過，只剩 stderr；符合「prep 失敗仍回 0」的既有契約，供參考

## 反作弊檢查（clean）

- [pipeline] 檢查了 skip、only、expectedFailure、斷言放寬、測試刪除與檢查設定；test_rf_pipeline_* 從紅燈 commit 11b29d8 起沒有改過，本子計劃沒有改既有測試
- [pipeline] 檢查了替身：只換外部依賴與暫存複本裡的總結、發佈、OCR 腳本，受測腳本是真的執行
- [pipeline] 檢查了重試與吞錯：retry_step 是 P4.1–P4.3 要求的、只重試逾時；3 處 || true 都沒有把失敗報成成功
- [pipeline] 讀了 ms_slow_ffmpeg.sh 與 test_r3_finalize_guard.py 的 diff：沒有放寬斷言或過濾條件；總 spec §6 第 5 項有紀錄，核准是主 session 依全權授權代決
- [pipeline] 所有證據都在目前 HEAD b38912e 重跑；開工與測試後各查一次 HEAD，兩次相同
- [capture] 檢查了 skip、only、壓制註解、刪除測試檔、lint／型別／覆蓋率設定；capture 範圍沒有新增
- [capture] 檢查了 b9d7ea1 之後的測試差異：RFCaptureTests.swift 只新增測試與改一行註解；兩個測試輔助檔沒有放寬檢查
- [capture] 檢查了 e2e_check.py：放寬限於核准的第 7 項，沒有睡眠紀錄時判準不變
- [capture] 檢查了被測物與錯誤處理：Swift 測試用正式 Core 程式；格式轉換失敗會計數並寫 log
- [capture] 檢查了證據的 commit：開工與測試跑完後都是 b38912e
- [app] 檢查了本片 diff 的 skip、expectedFailure、刪除測試、壓制註解：沒有新增
- [app] 檢查了既有斷言：本片只改 intent §5.2 第 3、4 項，移出的狀態另有預期接手的斷言
- [app] 檢查了 mock、吞錯與 retry：被測函式與 bin/record.sh 直接執行；新增的 2 處 try? 是 spec 要求或既有讀檔搬移
- [app] 檢查了 bin/_lint.sh、Tests/run.sh、.github/、.claude/teams/：沒有變更
- [app] 檢查了 143049a 的 2 個測試輔助檔：只改寫入方式與解碼方式，沒有放寬檢查或加重試
- [app] 檢查了證據的 commit：全部在 HEAD b38912e 重跑
- [integration] skip、only、刪除測試：沒有新增 skip，沒有刪除或改名的檔
- [integration] 既有斷言：逐段看過，改動只有 intent §5.2 的 7 項，另有一個加嚴的 rawValue 斷言
- [integration] 設定放寬：_lint.sh、.github、.claude/teams、tests/governance 沒有差異
- [integration] ea4e061 之後的測試只有新增，沒有刪改任何一行；測試沒有加重試
- [integration] 證據都在目前 HEAD b38912e 重跑；較早的 e2e log 沒有拿來當證據

---
由工具依 workflow 回傳的合併結果產生，未重新判定。
