"""recorder-fixes 跨子計劃的契約測試（specs/recorder-fixes/spec.md §4.2 的 4.2.1–4.2.6；4.2.7 由各子計劃的測試涵蓋）。

同一個字串、秒數或判定寫在兩個地方（Python 與 Swift、程式與文件、bash 與 Python）時，核對兩邊一致。
場次都在測試的暫存目錄合成；HOME、MH_RECORD_HOME 指到暫存目錄，不寫 ~/.meeting-harness/，也不執行真的安裝。
"""
import ast
import json
import os
import re
import unittest

from tests.record import test_ms_support as s
from tests.record import test_rf_pipeline_support as rf
from tests.record import test_static_rules as sr
from tests.record._helpers import Sandbox, dead_pid, tmpdir

CONTROL_SWIFT = sr.SOURCES / "Core" / "Control.swift"
DETECTORS_SWIFT = sr.SOURCES / "Core" / "Detectors.swift"
RECORD_SKILL = s.REPO / ".claude" / "skills" / "meeting-record" / "SKILL.md"
README = s.REPO / "README.md"
RUN_ID = "6F1C0000-0000-4000-8000-00000000F042"
INSTALL_COMMAND = "python3 bin/lib/_asr_env.py install"
TAKEOVER = "· 接手異常中止的場次："
MISSING = "✗ 少了場次目錄"


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def silence_alert_seconds(tc):
    """Core/Detectors.swift 的 silenceAlertSeconds。"""
    src = sr.strip_swift_comments(DETECTORS_SWIFT.read_text(encoding="utf-8"))
    found = re.findall(r"\blet\s+silenceAlertSeconds\s*:\s*Double\s*=\s*([0-9.]+)", src)
    tc.assertEqual(len(found), 1, "Core/Detectors.swift 應恰有一處 silenceAlertSeconds 的定義")
    return float(found[0])


def worker_eval(tc, home, expr, *args):
    """在子程序匯入 _asr_worker（名稱 w）求 expr 的值；args 是 expr 裡的 a。"""
    code = ("import json, sys\nsys.path.insert(0, sys.argv[1])\nimport _asr_worker as w\n"
            f"a = sys.argv[2:]\nprint(json.dumps({expr}))\n")
    r = s.run([s.PY, "-B", "-c", code, s.BIN / "lib", *args], s.base_env(home, HOME=home), timeout=60)
    tc.assertEqual(r.returncode, 0, s.out_of(r))
    return json.loads(r.stdout)


class NoticeContract(unittest.TestCase):
    """4.2.1：prep-notice 寫入的值與 Core/Control.swift 的 PrepNotice 相同，寫在 prep 底下、與 runId 同層。"""

    def written(self, base, name, *, system, diarize):
        """合成一場沒有人聲的場次，跑 prep-notice；回寫入後的 .pipeline-state.json。"""
        sess = base / name
        expect = ["transcribe", "diarize"] if diarize else ["transcribe"]
        write_json(sess / "錄音" / "transcript.segments.json",
                   {"text": "", "segments": [{"id": 0, "start": 0.0, "end": 2.0, "text": ""}]})
        if diarize:
            write_json(sess / "錄音" / "diarization.json", {"segments": [], "numSpeakers": 0})
        rf.write_levels(sess, system)
        write_json(sess / ".pipeline-state.json", {
            "prep": {"runId": RUN_ID, "startedAt": "2026-12-26T10:00:00+08:00", "expect": expect},
            "stages": {n: {"status": "done", "runId": RUN_ID} for n in expect}})
        r = s.run([s.PY, "-B", s.RECORD_LIB_PY, "prep-notice", sess, RUN_ID], s.base_env(base, HOME=base), timeout=60)
        self.assertEqual(r.returncode, 0, s.out_of(r))
        return s.pipeline_state(sess)

    def states(self):
        base = tmpdir(self)
        return [self.written(base, f"場次{i}-{diarize}", system=system, diarize=diarize)
                for i, system in enumerate(([-90.0] * 8, [-90.0] * 4 + [-20.0] * 4)) for diarize in (True, False)]

    def swift_values(self):
        src = sr.strip_swift_comments(CONTROL_SWIFT.read_text(encoding="utf-8"))
        m = re.search(r"\benum\s+PrepNotice\s*:\s*String\b[^{]*\{", src)
        self.assertIsNotNone(m, "Core/Control.swift 應有 enum PrepNotice: String")
        body = src[m.end():src.index("}", m.end())]
        values = []
        for line in re.findall(r"\bcase\s+([^\n;]+(?:,\s*\n[^\n;]+)*)", body):
            for name, raw in re.findall(r'(\w+)\s*(?:=\s*"([^"]*)")?\s*(?:,|$)', line.strip()):
                values.append(raw or name)
        return values

    # 兩邊的集合相同：實際寫入的值，以及 prep_notice() 可能回的每一個字串
    def test_values_match_swift(self):
        written = {st["prep"].get("notice") for st in self.states()}
        tree = ast.parse(s.RECORD_LIB_PY.read_text(encoding="utf-8"))
        funcs = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "prep_notice"]
        self.assertEqual(len(funcs), 1, "_record_lib.py 應有 prep_notice()")
        returned = {c.value for r in ast.walk(funcs[0]) if isinstance(r, ast.Return) and r.value is not None
                    for c in ast.walk(r.value) if isinstance(c, ast.Constant) and isinstance(c.value, str)}
        self.assertEqual(written, returned, "合成場次應涵蓋 prep_notice() 的每一個值")
        swift = self.swift_values()
        self.assertEqual(len(swift), len(set(swift)), "PrepNotice 不得有重複的值")
        self.assertEqual(set(swift), written, "PrepNotice 與 prep-notice 寫入的值應相同")

    # 位置：prep 底下、與 runId 同層（守門：第 5 層實作前就成立）
    def test_written_beside_run_id(self):
        for st in self.states():
            with self.subTest(notice=st["prep"].get("notice")):
                self.assertEqual(set(st["prep"]), {"runId", "startedAt", "expect", "notice"})
                self.assertEqual(st["prep"]["runId"], RUN_ID)
                self.assertNotIn("notice", st)
                for stage in st["stages"].values():
                    self.assertNotIn("notice", stage)


class SilenceContract(unittest.TestCase):
    """4.2.2：Sources/ 沒有留下 15 秒；開錄前提示的秒數等於 silenceAlertSeconds。"""

    # 含註解
    def test_no_15_seconds_in_sources(self):
        hits = []
        for p, src in sr.read_sources().items():
            for n, line in enumerate(src.splitlines(), 1):
                if re.search(r"(?<![\d.])15\s*秒|\bseconds:\s*15(?:\.0*)?(?![\d.])", line):
                    hits.append(f"{p.relative_to(sr.SOURCES).as_posix()}:{n}")
        self.assertEqual(hits, [], "Sources/ 不得再有「15 秒」或 seconds: 15")

    # 第 5、6 項的提示（守門：第 5 層實作前就成立）
    def test_preflight_hint_matches_constant(self):
        src = sr.strip_swift_comments(sr.PREFLIGHT_RUNNER_SWIFT.read_text(encoding="utf-8"))
        hints = [float(x) for x in re.findall(r"持續\s*(\d+)\s*秒沒有聲音", src)]
        self.assertEqual(hints, [silence_alert_seconds(self)] * 2,
                         "PreflightRunner.swift 系統聲音、麥克風兩項提示的秒數應等於 silenceAlertSeconds")


class TakeoverContract(unittest.TestCase):
    """4.2.4：phase＝recording 時，record.sh 的接手與 _asr_worker.recording_phase 對 pid 的判斷一致。"""

    def make(self, pid):
        sb = Sandbox(self)
        sess = s.record_session(sb.root, [dict(dur=2.0)])
        s.write_status(sb.home, phase="recording", pid=pid, session=str(sess), segments=1)
        return sb, sess

    def worker_phase(self, sb, sess):
        return worker_eval(self, sb.home, "w.recording_phase(a[0])[0]", sess)

    def finish(self, sb):
        return sb.meeting("record", "finish", timeout=300, PATH=s.py_path_env())

    # pid 已不在、段落待收尾：worker 回 gone，不帶參數的 finish 接手
    def test_dead_pid_taken_over(self):
        sb, sess = self.make(dead_pid())
        self.assertEqual(self.worker_phase(sb, sess), "gone")
        r = self.finish(sb)
        self.assertIn(f"{TAKEOVER}{sess}", r.stderr, f"finish 應接手 phase＝recording 而程序已不在的場次{s.out_of(r)}")
        self.assertEqual(r.returncode, 0, s.out_of(r))
        self.assertEqual((len(s.wavs(sess)), len(s.videos(sess))), (1, 1), "接手後應產出錄音與影片")

    # pid 還在：兩者都當成仍在錄製（守門：第 5 層實作前就成立）
    def test_live_pid_still_recording(self):
        sb, sess = self.make(os.getpid())
        self.assertEqual(self.worker_phase(sb, sess), "recording")
        self.assertFalse(worker_eval(self, sb.home, "w.is_stopped(w.recording_phase(a[0])[0])", sess))
        r = self.finish(sb)
        self.assertEqual(r.returncode, 2, s.out_of(r))
        self.assertIn(MISSING, r.stderr)
        self.assertNotIn(TAKEOVER, r.stderr)
        self.assertEqual((s.wavs(sess), s.videos(sess)), ([], []), "仍在錄製的場次不得收尾")
        self.assertIsNone(s.finalize_json(sess))


class DocsContract(unittest.TestCase):
    """4.2.3、4.2.5：文件寫的秒數與安裝指令和程式一致。"""

    def test_skill_seconds(self):
        expected = silence_alert_seconds(self)
        text = RECORD_SKILL.read_text(encoding="utf-8")
        for label, pattern in (("檢查表第 5 項", r"(?m)^\|\s*5\s*\|\s*系統聲音.*$"),
                               ("檢查表第 6 項", r"(?m)^\|\s*6\s*\|\s*麥克風.*$"),
                               ("錄製中會告警的情況", r"(?m)^.*錄製中會告警的情況.*$")):
            with self.subTest(place=label):
                rows = re.findall(pattern, text)
                self.assertEqual(len(rows), 1, f"SKILL.md 應恰有一行「{label}」")
                self.assertEqual({float(x) for x in re.findall(r"(\d+)\s*秒[^，。、；|]*聲", rows[0])}, {expected},
                                 f"「{label}」的無聲告警秒數應等於 silenceAlertSeconds")
        # 其他段落若也提到，同樣要相等
        everywhere = {float(x) for x in re.findall(r"(?:持續|連續)\s*(\d+)\s*秒[^，。、；|\n]*聲", text)}
        self.assertLessEqual(everywhere, {expected}, "SKILL.md 不得有其他的無聲告警秒數")

    def readme_commands(self):
        """README 程式碼區塊與行內程式碼中，提到 _asr_env.py 與 install 的指令（去掉行尾註解）。"""
        fenced, prose, inside = [], [], False
        for line in README.read_text(encoding="utf-8").splitlines():
            if re.match(r"\s*(?:```|~~~)", line):
                inside = not inside
            elif inside:
                fenced.append(re.sub(r"\s+#.*$", "", line).strip())
            else:
                prose.append(line)
        spans = [x.strip() for x in re.findall(r"`([^`\n]+)`", "\n".join(prose))]
        return [c for c in fenced + spans if "_asr_env.py" in c and re.search(r"\binstall\b", c)]

    def test_install_command(self):
        # 只問 --help：argparse 印完說明就結束，不會開始安裝；不認得的子指令回 2
        base = tmpdir(self)
        env = rf.clean_env(base, MH_ASR_VENV=base / "asr-venv")
        for sub, rc in (("install", 0), ("no-such-command", 2)):
            r = s.run([s.PY, "-B", rf.ASR_ENV_PY, sub, "--help"], env, timeout=60)
            self.assertEqual(r.returncode, rc, f"子指令 {sub}{s.out_of(r)}")
        self.assertFalse((base / "asr-venv").exists(), "--help 不得建立環境")
        commands = self.readme_commands()
        self.assertTrue(commands, f"README.md 應寫安裝指令 {INSTALL_COMMAND}")
        self.assertEqual(set(commands), {INSTALL_COMMAND}, "README.md 的安裝指令應逐字相同")


class SleepContract(unittest.TestCase):
    """4.2.6：睡眠多出的短段落與 sleepEvents 不影響增量轉錄與有聲區間（守門：第 5 層實作前就成立）。"""

    # 第 2 段因睡眠在 23.4 秒就結束；睡了 22 秒，醒來後開第 3 段
    SEGMENTS = [("seg-0001.mov", 0.017, 60.017), ("seg-0002.mov", 60.017, 83.417),
                ("seg-0003.mov", 105.6, 165.6), ("seg-0004.mov", 165.6, 190.1)]
    SLEEP = {"t": 105.5, "sleepSeconds": 22.0, "wallClock": "2026-12-26T10:01:45+08:00", "segmentStartedAt": 105.6}

    def make(self, base, name, *, sleep, pauses=(), last_open=False):
        sess = base / name
        tracks = s.tracks_of(sess)
        voiced = ((3.0, 20.0), (50.0, 80.0), (108.0, 140.0), (170.0, 185.0))
        levels = [-20.0 if any(a <= i * 0.5 < b for a, b in voiced) else -90.0 for i in range(381)]
        rows = [{"file": f, "startedAt": a, "finishedAt": b} for f, a, b in self.SEGMENTS]
        if last_open:
            rows[-1]["finishedAt"] = None
        write_json(tracks / "manifest.json", {
            "schemaVersion": 1, "segmentSeconds": 60, "segments": rows,
            "levels": {"windowSeconds": 0.5, "system": levels, "mic": [-90.0] * len(levels)}})
        meta = {"schemaVersion": 1, "pauseEvents": list(pauses)}
        if sleep:
            meta["sleepEvents"] = [self.SLEEP]
        write_json(tracks / "record.meta.json", meta)
        for f, _, _ in self.SEGMENTS:
            (tracks / f).touch()
        return sess

    def test_finished_segments_returns_all(self):
        base = tmpdir(self)
        self.assertLess(self.SEGMENTS[1][2] - self.SEGMENTS[1][1], 60.0, "前提：第 2 段不足 60 秒")
        for label, last_open, stopped in (("錄製中", False, False), ("已停止", False, True), ("最後一段沒收尾", True, True)):
            with self.subTest(case=label):
                sess = self.make(base, label, sleep=True, last_open=last_open)
                segs = worker_eval(self, base, f"w.finished_segments(a[0], {stopped})[0]", s.tracks_of(sess))
                want = [{"file": f, "startedAt": a, "finishedAt": b} for f, a, b in self.SEGMENTS]
                if last_open:
                    want[-1]["finishedAt"] = None
                self.assertEqual(segs, want)

    def test_clip_timestamps_unchanged(self):
        base = tmpdir(self)
        pauses = [{"kind": "pause", "t": 120.0}, {"kind": "resume", "t": 130.0}]
        for label, pev in (("沒有暫停", []), ("有暫停", pauses)):
            with self.subTest(case=label):
                got = [worker_eval(self, base, "w.rl.clip_timestamps(a[0])",
                                   self.make(base, f"{label}-{sleep}", sleep=sleep, pauses=pev) / "錄音")
                       for sleep in (True, False)]
                self.assertTrue(got[1], "前提：合成場次有有聲區間")
                self.assertEqual(got[0], got[1])


if __name__ == "__main__":
    unittest.main()
