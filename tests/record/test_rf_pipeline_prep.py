"""前處理：轉錄環境的 CLI、沒有人聲的結果、防閒置睡眠（recorder-fixes sub/pipeline spec §2.2、P1.5、P1.7、P3.6、
P3.8–P3.13、P3.15、P3.16、P4.9；Story A1、A4、A5）。

轉錄與分離都是替身，每場的結果由 錄音/ 裡的隱藏檔決定（test_rf_pipeline_support.set_mode），一次 prep 跑多種場次。
要換掉總結、發佈、OCR 或 config 的測試用暫存目錄裡的 bin/ 複本，不執行 repo 的發佈腳本。
"""
import json
import os
import subprocess
import unittest
from pathlib import Path

from tests.record import test_ms_support as s
from tests.record import test_rf_pipeline_support as rf

NO_SPEECH = "沒有偵測到人聲"
NO_AUDIO_LINE = "沒有錄到會議聲音，可能找不到音源"
LOCAL_SKIP = "沒有偵測到人聲，不產生總結"
BLANK = ("", "  ")
QUIET = [-60.0, None, -90.0, -75.5]      # 沒有任何一格大於 -60 dBFS（剛好 -60 不算）
LOUD = [-90.0, None, -59.9, -90.0]
DONE = {"transcribe": "done", "diarize": "done"}


class PrepCase(unittest.TestCase):
    def setUp(self):
        self.base = s.tmpdir(self)
        self.home = self.base / "home"
        self.home.mkdir()
        self.shims, self.caffeinate_log = rf.prep_shims(self.base)
        self.diarize_venv = rf.diarize_venv(self.base)
        self.root = self.base / "根"

    def env(self, path=None, **extra):
        over = dict(MH_RECORD_HOME=self.home / "mh", MH_ASR_VENV=self.base / "沒有轉錄環境",
                    MH_DIARIZE_VENV=self.diarize_venv, MH_ASR_MODEL="fake/Breeze-範例")
        over.update(extra)
        return rf.clean_env(self.home, path or rf.tool_path(self.shims), **over)

    def session(self, name, *, system=None, mic=None, root=None, **mode):
        """一場；system＝None 時沒有音量紀錄。mode 見 rf.set_mode。"""
        sess = s.audio_session(root or self.root, name=name)
        if system is not None:
            rf.write_levels(sess, system, mic)
        rf.set_mode(sess, **mode)
        return sess

    def meeting(self, *args, harness=None, path=None, **extra):
        script = harness / "bin" / "meeting.sh" if harness else s.MEETING_SH
        r = s.run(["bash", script, *args], self.env(path, **extra), timeout=300)
        self.assertEqual(r.returncode, 0, s.out_of(r))
        return r

    def prep(self, root=None, **kw):
        return self.meeting("prep", root or self.root, **kw)

    def result(self, sess):
        """(各 stage 的狀態, prep.notice；沒有這個鍵時為 "沒有")。"""
        st = s.pipeline_state(sess)
        self.assertIsInstance(st, dict, "應寫 .pipeline-state.json")
        return {k: v.get("status") for k, v in st.get("stages", {}).items()}, st.get("prep", {}).get("notice", "沒有")

    def banner(self, r):
        """結尾摘要的非空白行（「✅／⚠ 本機前處理完成」起）。"""
        lines = [x for x in r.stdout.splitlines() if x.strip()]
        start = next((i for i, x in enumerate(lines) if x.startswith(("✅", "⚠")) and "本機前處理完成" in x), None)
        self.assertIsNotNone(start, s.out_of(r))
        return lines[start:]


class TestTranscribe(PrepCase):
    def transcribe(self, sess, path=None, **extra):
        rec = sess / "錄音"
        return s.run(["bash", s.TRANSCRIBE_SH, s.wavs(sess)[0], rec / "transcript.raw.md", "zh"],
                     self.env(path, **extra), timeout=120)

    # P1.5：使用者 site-packages 有壞套件、又沒有轉錄環境 → 以 PYTHONNOUSERSITE=1 執行引擎並成功
    def test_broken_user_site_transcribe(self):
        userbase = rf.user_site_with_probe(self.base)
        for engine in ("mlx_whisper", "whisper"):
            with self.subTest(engine=engine):
                d, log = self.base / f"cli-{engine}", self.base / f"{engine}.log"
                cli = rf.engine_cli(d / engine, s.PY, engine, log, probe=True)
                if engine == "whisper":      # 最後一層退路：mlx-whisper 先失敗
                    rf.write_exec(d / "mlx_whisper", "#!/usr/bin/env bash\nexit 1\n")
                env = dict(path=rf.tool_path(d, self.shims), PYTHONUSERBASE=userbase)
                r = s.run([cli], self.env(**env), timeout=60)
                self.assertNotEqual(r.returncode, 0, "前提：不排除使用者 site-packages 時引擎應失敗")
                sess = s.audio_session(self.base / engine)
                r = self.transcribe(sess, **env)
                self.assertEqual(r.returncode, 0, s.out_of(r))
                self.assertEqual([x["noUserSite"] for x in rf.json_lines(log)], ["1"])
                self.assertIn("範例內容", (sess / "錄音" / "transcript.raw.md").read_text(encoding="utf-8"))

    # P1.7：轉錄環境可用、PATH 上是一般安裝的 mlx_whisper → 呼叫轉錄環境的 CLI，不傳 PYTHONPATH
    def test_transcribe_uses_venv_cli(self):
        log = self.base / "cli.log"
        venv = rf.make_venv(self.base / "asr-venv")
        rf.engine_cli(venv / "bin" / "mlx_whisper", venv / "bin" / "python3", "轉錄環境", log)
        general = self.base / "general"
        rf.engine_cli(general / "mlx_whisper", s.PY, "一般安裝", log)
        sess = s.audio_session(self.root)
        r = self.transcribe(sess, rf.tool_path(general, self.shims), MH_ASR_VENV=venv, PYTHONPATH=self.base / "別的套件")
        self.assertEqual(r.returncode, 0, s.out_of(r))
        calls = rf.json_lines(log)
        self.assertEqual([x["cli"] for x in calls], ["轉錄環境"])
        self.assertIsNone(calls[0]["pythonPath"], "不得把 PYTHONPATH 傳給轉錄環境的 CLI")

    # P3.6：引擎成功但所有段落文字都是空白 → 回 0、寫 raw（檔頭註明、引擎輸出原樣保留）與段落檔；增量拼接也相同
    def test_transcribe_blank_ok(self):
        stitched = self.base / "stitched.json"
        for label, texts in (("引擎", BLANK), ("增量拼接：空白段落", BLANK), ("增量拼接：沒有段落", ())):
            with self.subTest(case=label):
                sess = self.session("範例場次", root=self.base / label, texts=texts, asr_fail=label != "引擎")
                extra = {}
                if label != "引擎":
                    stitched.write_text(json.dumps({"text": "".join(texts), "language": "zh", "segments": [
                        {"id": i, "start": float(i), "end": i + 1.0, "text": t} for i, t in enumerate(texts)]}),
                        encoding="utf-8")
                    extra["MH_ASR_SEGMENTS_JSON"] = stitched
                r = self.transcribe(sess, **extra)
                self.assertEqual(r.returncode, 0, s.out_of(r))
                raw = (sess / "錄音" / "transcript.raw.md").read_text(encoding="utf-8")
                self.assertTrue(raw.startswith("# 逐字稿（原始，未經任何後處理）"), raw)
                self.assertIn(NO_SPEECH, "\n".join(x for x in raw.splitlines() if x.startswith(">")), "檔頭應註明")
                if label == "引擎":
                    self.assertTrue(raw.endswith("\n" + "\n".join(BLANK) + "\n"), f"引擎輸出應原樣保留：{raw!r}")
                segs = json.loads((sess / "錄音" / "transcript.segments.json").read_text(encoding="utf-8"))
                self.assertEqual([x["text"] for x in segs["segments"]], list(texts))


class TestNotice(PrepCase):
    # P3.8：沒有人聲、系統音量沒有任何一格大於 -60 dBFS → 都 done、notice＝no_meeting_audio
    def test_notice_no_meeting_audio(self):
        made = {name: self.session(name, system=QUIET, texts=texts, diar="empty")
                for name, texts in (("沒有文字", BLANK), ("有文字", ("雜訊誤認",)))}
        self.prep()
        for name, sess in made.items():
            with self.subTest(case=name):
                self.assertEqual(self.result(sess), (DONE, "no_meeting_audio"))
        with self.subTest(case="門檻固定，不受 MH_VAD_THRESHOLD_DB 影響（design §4.2）"):
            sess = self.session("門檻", root=self.base / "根2", system=QUIET, texts=BLANK, diar="empty")
            self.prep(self.base / "根2", MH_VAD_THRESHOLD_DB=-100)
            self.assertEqual(self.result(sess), (DONE, "no_meeting_audio"))

    # P3.9：沒有人聲、系統音量有一格大於 -60 dBFS 或沒有音量紀錄 → no_speech；有沒有文字都一樣
    def test_notice_no_speech(self):
        made = {}
        for level, system in (("有一格較大", LOUD), ("沒有音量紀錄", None), ("系統音量是空的", [])):
            for text, texts in (("沒有文字", BLANK), ("有文字", ("雜訊誤認",))):
                name = f"{level}-{text}"
                made[name] = self.session(name, system=system, texts=texts, diar="empty")
        self.prep()
        for name, sess in made.items():
            with self.subTest(case=name):
                self.assertEqual(self.result(sess), (DONE, "no_speech"))

    # P3.10：逐字稿沒有文字、但分離有人聲 → transcribe failed、沒有 notice（守門：實作前就成立）
    def test_blank_text_with_voice_fails(self):
        sess = self.session("範例場次", system=QUIET, texts=BLANK, diar="voice")
        r = self.prep()
        stages, notice = self.result(sess)
        self.assertEqual((stages["transcribe"], notice), ("failed", "沒有"), s.out_of(r))
        self.assertTrue(self.banner(r)[0].startswith("⚠"), "不得報成功")

    # P3.11：有人聲或任何 stage 失敗時沒有 notice；重跑後有人聲，上一次的 notice 消失
    def test_no_notice_cases(self):
        h = rf.harness_copy(self.base)
        rf.write_exec(h / "bin" / "ocr-slides.sh", "#!/usr/bin/env bash\nexit 1\n")
        voice = self.session("系統聲音為空、麥克風有人聲", system=QUIET, mic=[-20.0] * 8)
        diar_fail = self.session("分離失敗", system=QUIET, texts=BLANK, diar="fail")
        asr_fail = self.session("轉錄失敗", system=QUIET, diar="empty", asr_fail=True)
        ocr_fail = self.session("OCR 失敗", system=QUIET, texts=BLANK, diar="empty")
        (ocr_fail / "照片").mkdir()
        again = self.session("重跑", system=QUIET, texts=BLANK, diar="empty")
        self.prep(harness=h)
        with self.subTest(case="有人聲"):
            self.assertEqual(self.result(voice), (DONE, "沒有"))
        for sess, stage in ((diar_fail, "diarize"), (asr_fail, "transcribe"), (ocr_fail, "slide-ocr")):
            with self.subTest(case=sess.name):
                stages, notice = self.result(sess)
                self.assertEqual((stages[stage], notice), ("failed", "沒有"))
        with self.subTest(case="重跑後有人聲"):
            self.assertEqual(self.result(again), (DONE, "no_meeting_audio"))
            for n in ("transcript.raw.md", "transcript.md", "transcript.segments.json", "diarization.json"):
                (again / "錄音" / n).unlink(missing_ok=True)
            rf.set_mode(again)
            self.prep(harness=h)
            self.assertEqual(self.result(again), (DONE, "沒有"))

    # P3.12：有 notice 時結尾仍印 ✅，並逐場說明
    def test_banner_notice(self):
        self.session("場次甲", system=QUIET, texts=BLANK, diar="empty")
        self.session("場次乙", system=LOUD, texts=BLANK, diar="empty")
        self.session("場次丙", system=LOUD)
        lines = self.banner(self.prep())
        self.assertTrue(lines[0].startswith("✅"), lines)
        for name, want in (("場次甲", NO_AUDIO_LINE), ("場次乙", NO_SPEECH), ("場次丙", None)):
            with self.subTest(session=name):
                got = [x for x in lines[1:] if name in x]
                self.assertEqual(len(got), 1 if want else 0, lines)
                if want:
                    self.assertIn(want, got[0])

    # P3.15：不做分離、逐字稿沒有文字 → transcribe done、沒有 diarize，notice 依系統音量
    def test_notice_without_diarize(self):
        h = rf.harness_copy(self.base, diarize=False)
        cases = {"系統音量都小": (QUIET, "no_meeting_audio"), "有一格較大": (LOUD, "no_speech"),
                 "沒有音量紀錄": (None, "no_speech"), "留有舊的分離結果": (QUIET, "no_meeting_audio")}
        made = {name: self.session(name, system=system, texts=BLANK) for name, (system, _) in cases.items()}
        (made["留有舊的分離結果"] / "錄音" / "diarization.json").write_text(json.dumps(
            {"segments": [{"start": 0.0, "end": 4.0, "speaker": "SPEAKER_00"}], "numSpeakers": 1}), encoding="utf-8")
        self.prep(harness=h)
        for name, (_, want) in cases.items():
            with self.subTest(case=name):
                self.assertEqual(self.result(made[name]), ({"transcribe": "done"}, want))

    # P3.16：不做分離、逐字稿有文字 → 沒有 notice；引擎都失敗 → transcribe failed、沒有 notice（守門：實作前就成立）
    def test_no_notice_without_diarize(self):
        h = rf.harness_copy(self.base, diarize=False)
        text = self.session("有文字", system=QUIET)
        stale = self.session("有文字、留有空的舊分離結果", system=QUIET)
        (stale / "錄音" / "diarization.json").write_text('{"segments": [], "numSpeakers": 0}', encoding="utf-8")
        fail = self.session("引擎都失敗", system=QUIET, asr_fail=True)
        self.prep(harness=h)
        for sess, want in ((text, "done"), (stale, "done"), (fail, "failed")):
            with self.subTest(case=sess.name):
                self.assertEqual(self.result(sess), ({"transcribe": want}, "沒有"))


class TestLocal(PrepCase):
    # P3.13：有 notice 的場次不總結、不發佈、印一行說明；其他場次照常；結束碼不變
    def test_local_skips_notice(self):
        h = rf.harness_copy(self.base)
        summarized, published = self.base / "summarize.log", self.base / "publish.log"
        rf.write_exec(h / "bin" / "summarize-local.sh", f'#!/usr/bin/env bash\necho "$1" >> "{summarized}"\n')
        (h / "bin" / "publish.py").write_text(
            f"import sys\nopen({str(published)!r}, 'a', encoding='utf-8').write(sys.argv[1] + '\\n')\n",
            encoding="utf-8")
        # 沒有人聲的排在前面：跳過它之後要繼續處理下一場
        skipped = self.session("1-沒有人聲", system=QUIET, texts=BLANK, diar="empty")
        normal = self.session("2-有人聲", system=LOUD)
        r = self.meeting("local", self.root, harness=h)
        for label, log in (("總結", summarized), ("發佈", published)):
            with self.subTest(step=label):
                self.assertEqual([Path(x).name for x in rf.log_lines(log)], [normal.name], s.out_of(r))
        self.assertEqual(sum(LOCAL_SKIP in x for x in r.stdout.splitlines()), 1, s.out_of(r))
        self.assertEqual(self.result(skipped), (DONE, "no_meeting_audio"), "不得寫入 summarize、publish")
        self.assertFalse((skipped / "summary.md").exists())
        self.assertEqual(self.result(normal), (dict(DONE, summarize="done(local)", publish="done"), "沒有"))


class TestCaffeinate(PrepCase):
    # P4.9：prep 開始時以 -i -w <meeting.sh 的 pid> 啟動 caffeinate 一次，多場也只有一次
    def test_caffeinate_once(self):
        for name in ("場次甲", "場次乙"):
            self.session(name)
        p = subprocess.Popen(["bash", str(s.MEETING_SH), "prep", str(self.root)], env=self.env(),
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.addCleanup(s.kill_quietly, p)
        out, err = p.communicate(timeout=300)
        self.assertEqual(p.returncode, 0, f"\nstdout:{out}\nstderr:{err}")
        self.assertIn("（2 場）", out, "前提：處理兩場")
        self.assertEqual(rf.log_lines(self.caffeinate_log), [f"-i -w {p.pid}"])

    # P4.9：沒有 caffeinate 時 prep 行為不變（守門：實作前就成立）
    def test_no_caffeinate(self):
        # 系統目錄裡就有 caffeinate：用一個目錄連到其他所有系統指令，只少這一個
        farm = self.base / "system"
        farm.mkdir()
        for d in rf.SYSTEM_PATH.split(":"):
            for x in os.scandir(d):
                if x.name != "caffeinate" and not (farm / x.name).is_symlink():
                    (farm / x.name).symlink_to(x.path)
        (self.shims / "caffeinate").unlink()
        path = rf.tool_path(self.shims).replace(rf.SYSTEM_PATH, str(farm))
        r = s.run(["bash", "-c", "command -v caffeinate"], self.env(path), timeout=30)
        self.assertEqual(r.stdout.strip(), "", "前提：PATH 上沒有 caffeinate")
        sess = self.session("範例場次")
        r = self.prep(path=path)
        self.assertEqual(self.result(sess), (DONE, "沒有"))
        self.assertTrue(self.banner(r)[0].startswith("✅"))
        self.assertNotIn("caffeinate", r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
