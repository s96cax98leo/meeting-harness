"""沒有人聲的分離、合併與輸出（recorder-fixes sub/pipeline spec §2.3、P3.1–P3.5；Story A4）。

跑真的 _diarize_pyannote.py、diarize.sh、_merge_speakers.py、_render.py；torch、numpy、pyannote.audio 是替身。
聲紋比對以 PATH 上的 python3 墊片攔下，不讀聲紋庫。素材只在暫存目錄。
"""
import json
import unittest

from tests.record import test_ms_support as s
from tests.record import test_rf_pipeline_support as rf

NO_SPEECH = "沒有偵測到人聲"
RUN_ID = "6F1C0000-0000-4000-8000-0000000D0001"
EMPTY_DIAR = {"segments": [], "segmentsOverlapped": [], "numSpeakers": 0, "meta": {"engine": "fake"}}
VOICE_DIAR = {"segments": [{"start": 0.0, "end": 4.0, "speaker": "SPEAKER_00"}], "numSpeakers": 1}


class NoSpeechCase(unittest.TestCase):
    def setUp(self):
        self.base = s.tmpdir(self)
        self.home = self.base / "home"
        self.home.mkdir()

    def env(self, path=None, **extra):
        return rf.clean_env(self.home, path or rf.tool_path(), MH_RECORD_HOME=self.home / "mh", HF_TOKEN="example",
                            MH_ASR_VENV=self.base / "沒有轉錄環境", **extra)

    def py(self, *argv, **extra):
        return s.run([s.PY, "-B", *argv], self.env(**extra), timeout=60)

    def write(self, rec, name, data):
        rec.mkdir(parents=True, exist_ok=True)
        (rec / name).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return rec / name

    def segments(self, rec, *texts):
        return self.write(rec, "transcript.segments.json", {
            "text": "".join(texts), "language": "zh",
            "segments": [{"id": i, "start": i * 2.0, "end": i * 2.0 + 2.0, "text": t} for i, t in enumerate(texts)]})

    def merge(self, rec, **extra):
        return self.py(s.MERGE_PY, rec / "transcript.segments.json", rec / "diarization.json",
                       rec / "transcript.speakers.md", rec / "speakers.map.json", **extra)


class TestDiarize(NoSpeechCase):
    # P3.1：pyannote 回傳空的結果（布林值為假）→ segments []、numSpeakers 0、回 0，不寫語者向量
    def test_pyannote_empty_result(self):
        sess = s.audio_session(self.base / "根")
        wav, stubs = s.wavs(sess)[0], rf.pyannote_stubs(self.base)
        for mode in ("voice", "empty", "empty-none", "annotation"):
            with self.subTest(pyannote=mode):
                out, emb = self.base / f"{mode}.json", self.base / f"{mode}.emb.json"
                r = self.py(s.PYANNOTE_PY, wav, out, PYTHONPATH=stubs, RF_PIPE=mode, MH_EMBEDDINGS_OUT=emb)
                self.assertEqual(r.returncode, 0, s.out_of(r))
                d = json.loads(out.read_text(encoding="utf-8"))
                if mode == "voice":      # 對照：有人聲時照舊
                    self.assertEqual([x["speaker"] for x in d["segments"]], ["SPEAKER_00"])
                    self.assertTrue(emb.is_file())
                    continue
                self.assertEqual(d["segments"], [])
                self.assertEqual(d["numSpeakers"], 0)
                self.assertFalse(emb.is_file() and emb.stat().st_size, "沒有人聲時不得寫語者向量")

    # P3.2：沒有人聲時 diarize.sh 回 0、不做聲紋比對；分離真的失敗時仍回 5
    def test_diarize_sh_empty(self):
        venv, stubs, log = self.base / "venv", rf.pyannote_stubs(self.base), self.base / "voiceprint.log"
        rf.write_exec(venv / "bin" / "python", f'#!/bin/bash\nexport PYTHONPATH="{stubs}"\nexec "{s.PY}" -B "$@"\n')
        shim = self.base / "shims"
        rf.write_exec(shim / "python3", '#!/bin/bash\nif [[ "${1:-}" == *_voiceprint.py ]]; then\n'
                                        f'  echo "$2" >> "{log}"; exit 0\nfi\nexec "{s.PY}" -B "$@"\n')
        for mode, rc, matched in (("voice", 0, 1), ("empty", 0, 0), ("error", 5, 0)):
            with self.subTest(pyannote=mode):
                log.unlink(missing_ok=True)
                sess = s.audio_session(self.base / mode)
                r = s.run(["bash", s.DIARIZE_SH, sess],
                          self.env(rf.tool_path(shim), MH_DIARIZE_VENV=venv, RF_PIPE=mode), timeout=120)
                self.assertEqual(r.returncode, rc, s.out_of(r))
                self.assertEqual(len(rf.log_lines(log)), matched, "聲紋比對只在有人聲時執行")
                out = sess / "錄音" / "diarization.json"
                self.assertEqual(out.is_file(), rc == 0)
                if mode == "empty":
                    self.assertEqual(json.loads(out.read_text(encoding="utf-8"))["segments"], [])


class TestMerge(NoSpeechCase):
    # P3.3：講者段是空陣列 → 回 0，文字都歸 SPEAKER_?，檔頭含「沒有偵測到人聲」
    def test_merge_empty(self):
        for label, texts in (("有文字", ("範例第一句", "範例第二句")), ("沒有文字", ("", " ")), ("沒有逐字段", ())):
            for min_sec in ("0", "20"):
                with self.subTest(case=label, MH_MIN_SPEAKER_SEC=min_sec):
                    rec = self.base / f"{label}-{min_sec}" / "錄音"
                    self.segments(rec, *texts)
                    self.write(rec, "diarization.json", EMPTY_DIAR)
                    r = self.merge(rec, MH_MIN_SPEAKER_SEC=min_sec)
                    self.assertEqual(r.returncode, 0, s.out_of(r))
                    md = (rec / "transcript.speakers.md").read_text(encoding="utf-8")
                    head, *blocks = md.split("\n**[")
                    self.assertIn(NO_SPEECH, head, "檔頭應註明")
                    self.assertEqual({b.split("]")[0] for b in blocks}, {"SPEAKER_?"} if label == "有文字" else set())
                    for t in texts:
                        self.assertIn(t, md)

    # P3.3：沒有逐字段但有講者段、diarization.json 沒有 segments 陣列 → 仍回 3（守門：實作前就成立）
    def test_merge_still_rejects(self):
        cases = {"沒有逐字段但有講者段": ((), VOICE_DIAR), "沒有 segments 鍵": (("範例",), {"numSpeakers": 0}),
                 "segments 是 null": (("範例",), {"segments": None}), "segments 是物件": (("範例",), {"segments": {}})}
        for label, (texts, diar) in cases.items():
            with self.subTest(case=label):
                rec = self.base / label / "錄音"
                self.segments(rec, *texts)
                self.write(rec, "diarization.json", diar)
                r = self.merge(rec)
                self.assertEqual(r.returncode, 3, s.out_of(r))
                self.assertFalse((rec / "transcript.speakers.md").exists())

    # P3.4：講者段是空陣列、品質檔列出可疑段落 → --annotate-speakers 在該段文字前加「（聽不清）」
    def test_annotate_empty_diarization(self):
        sess = self.base / "場次"
        rec = sess / "錄音"
        self.segments(rec, "範例第一句", "範例第二句")
        self.write(rec, "diarization.json", EMPTY_DIAR)
        self.write(rec, "transcript.quality.json", [{"start": 2.0, "end": 4.0, "reason": "範例"}])
        r = self.merge(rec)
        self.assertEqual(r.returncode, 0, s.out_of(r))
        for n in ("第一次", "重跑"):
            with self.subTest(run=n):
                r = self.py(s.RENDER_PY, sess, "--annotate-speakers")
                self.assertEqual(r.returncode, 0, s.out_of(r))
                md = (rec / "transcript.speakers.md").read_text(encoding="utf-8")
                self.assertIn("（聽不清）範例第二句", md)
                self.assertEqual(md.count("（聽不清）"), 1, "只標可疑的那一段，重跑不重複")

    # P3.5：逐字稿與講者段都是空的 → --vtt 回 0，產出不含字幕的合法 WebVTT（守門：實作前就成立）
    def test_vtt_empty(self):
        for label, texts in (("沒有段落", ()), ("段落都是空白", ("", " "))):
            with self.subTest(case=label):
                sess = self.base / label
                self.segments(sess / "錄音", *texts)
                self.write(sess / "錄音", "diarization.json", EMPTY_DIAR)
                r = self.py(s.RENDER_PY, sess, "--vtt")
                self.assertEqual(r.returncode, 0, s.out_of(r))
                vtt = (sess / "錄音" / "transcript.vtt").read_text(encoding="utf-8")
                self.assertEqual(vtt.splitlines()[0], "WEBVTT")
                self.assertNotIn("-->", vtt)


class TestRecordLib(NoSpeechCase):
    """spec §2.3 的兩個子指令（不在 §4 的測試清單；讓 pipeline-no-speech 不必等 pipeline-prep 就能驗介面）。"""

    def lib(self, *argv):
        return self.py(s.RECORD_LIB_PY, *argv)

    # 段落檔合法而且所有文字都是空白 → 0；其他（含缺檔、壞檔）→ 1；參數錯 → 2
    def test_transcript_empty_cli(self):
        for label, texts, rc in (("空字串", ("",), 0), ("只有空白", (" ", "\u3000\n"), 0), ("沒有段落", (), 0),
                                 ("有一段文字", ("", "範例"), 1)):
            with self.subTest(case=label):
                sess = self.base / label
                self.segments(sess / "錄音", *texts)
                r = self.lib("transcript-empty", sess)
                self.assertEqual(r.returncode, rc, s.out_of(r))
        with self.subTest(case="缺檔"):
            (self.base / "缺檔" / "錄音").mkdir(parents=True)
            self.assertEqual(self.lib("transcript-empty", self.base / "缺檔").returncode, 1)
        with self.subTest(case="壞檔"):
            rec = self.base / "壞檔" / "錄音"
            rec.mkdir(parents=True)
            (rec / "transcript.segments.json").write_text('{"segments": [', encoding="utf-8")
            self.assertEqual(self.lib("transcript-empty", self.base / "壞檔").returncode, 1)
        with self.subTest(case="參數錯"):
            self.assertEqual(self.lib("transcript-empty").returncode, 2)

    # 寫入 prep.notice 並印出；不動 runId、startedAt、expect；runId 不符或有 stage 失敗時不寫
    def test_prep_notice_cli(self):
        prep = {"runId": RUN_ID, "startedAt": "2026-12-26T10:00:00+08:00", "expect": ["transcribe", "diarize"]}

        def make(name, run_id=RUN_ID, diarize="done"):
            sess = self.base / name
            self.segments(sess / "錄音", "")
            self.write(sess / "錄音", "diarization.json", EMPTY_DIAR)
            rf.write_levels(sess, [-90.0] * 8)
            self.write(sess, ".pipeline-state.json", {"prep": prep, "stages": {
                "transcribe": {"status": "done", "runId": run_id}, "diarize": {"status": diarize, "runId": run_id}}})
            return sess

        sess = make("沒有人聲")
        r = self.lib("prep-notice", sess, RUN_ID)
        self.assertEqual(r.returncode, 0, s.out_of(r))
        self.assertEqual(r.stdout.strip(), "no_meeting_audio")
        self.assertEqual(s.pipeline_state(sess)["prep"], dict(prep, notice="no_meeting_audio"))
        for label, kw in (("分離失敗", dict(diarize="failed")), ("stage 是別次的", dict(run_id="別次"))):
            with self.subTest(case=label):
                sess = make(label, **kw)
                r = self.lib("prep-notice", sess, RUN_ID)
                self.assertEqual(r.returncode, 0, s.out_of(r))
                self.assertEqual(r.stdout.strip(), "")
                self.assertEqual(s.pipeline_state(sess)["prep"], prep)
        with self.subTest(case="參數錯"):
            self.assertEqual(self.lib("prep-notice", sess).returncode, 2)


if __name__ == "__main__":
    unittest.main()
