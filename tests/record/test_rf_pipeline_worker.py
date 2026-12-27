"""增量轉錄 worker 與 stitch（recorder-fixes sub/pipeline spec P1.5、P1.6、P4.1–P4.8；Story A1、A5）。

長等待（5／10／20／40、600、1,800 秒）用虛擬時鐘驗 spec 的秒數，不縮短常數：DRIVER 在子程序裡以檔案路徑載入
_asr_worker.py，把該模組的 time 換成「sleep 立即返回、單調時鐘照加」。所以實作的重試與等待要經該模組的 time.sleep 與
time.monotonic；換環境的重新執行只放在 __main__（plan §2），以路徑載入時不會發生。
模型一律是 fakes/pymod/mlx_whisper；HOME、MH_RECORD_HOME、MH_ASR_VENV 都在暫存目錄。
"""
import json
import os
import subprocess
import unittest

from tests.record import test_ms_support as s
from tests.record import test_rf_pipeline_support as rf
from tests.record.test_ms_incremental_asr import SEG, WorkerCase

STALLED = "還在但沒有進展"
VIRTUAL_LIMIT = 6000

DRIVER = r'''
import datetime, importlib.util, json, os, sys, types

cfg = json.load(open(sys.argv[1], encoding="utf-8"))
sys.path.insert(0, os.path.dirname(cfg["worker"]))
spec = importlib.util.spec_from_file_location("_asr_worker_under_test", cfg["worker"])
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

report = {"elapsed": 0.0, "attempts": []}
events = [tuple(e) for e in cfg.get("events", [])]
beat = cfg.get("beat")
born = datetime.datetime.now().astimezone()
now, next_beat = 0.0, beat


def finish(rc):
    report["elapsed"] = now
    with open(cfg["report"], "w", encoding="utf-8") as f:
        json.dump(report, f)
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(rc)


def patch_state(fields):
    with open(cfg["state"], encoding="utf-8") as f:
        st = json.load(f)
    st.update(fields)
    with open(cfg["state"] + ".tmp", "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False)
    os.replace(cfg["state"] + ".tmp", cfg["state"])


def sleep(seconds):
    global now, next_beat
    now += max(float(seconds), 0.001)
    while events and events[0][0] <= now:
        patch_state(events.pop(0)[1])
    if beat and now >= next_beat:
        next_beat = now + beat
        patch_state({"heartbeat": (born + datetime.timedelta(seconds=now)).isoformat(timespec="seconds")})
    if now > cfg["limit"]:
        print("虛擬時鐘到上限仍沒有結束", file=sys.stderr)
        finish(97)


def clone(module, **over):
    d = {k: getattr(module, k) for k in dir(module) if not k.startswith("__")}
    d.update(over)
    return types.SimpleNamespace(**d)


mod.time = clone(mod.time, sleep=sleep, monotonic=lambda: now, monotonic_ns=lambda: int(now * 1e9),
                 perf_counter=lambda: now)

if cfg.get("race"):          # 第一次查鎖之前，worker 剛好完成
    real_flock, raced = mod.fcntl.flock, []

    def flock(fd, op):
        if not raced:
            raced.append(1)
            patch_state(cfg["race"])
        return real_flock(fd, op)

    mod.fcntl = clone(mod.fcntl, flock=flock)

if cfg.get("fail"):          # 指定的工具處理 seg-0002.mov 的前 N 次逾時（或啟動就出錯）
    fin = mod.finalize_mod()
    sp = fin.subprocess

    def popen(cmd, **kw):
        hit = os.path.basename(str(cmd[0])).startswith(cfg["fail"]["tool"]) and \
            any(str(a).endswith("seg-0002.mov") for a in cmd)
        if not hit or len(report["attempts"]) >= cfg["fail"]["times"]:
            return sp.Popen(cmd, **kw)
        report["attempts"].append(now)
        if cfg["fail"]["kind"] != "timeout":
            raise OSError("範例錯誤（不是逾時）")
        p = sp.Popen(["sleep", "60"], **kw)
        real, first = p.communicate, [True]

        def communicate(input=None, timeout=None):
            if first:
                first.clear()
                raise sp.TimeoutExpired(cmd, timeout)
            return real(input, timeout)

        p.communicate = communicate
        return p

    fin.subprocess = clone(sp, Popen=popen)

finish(mod.main(cfg["argv"]))
'''

# 第一次處理 seg-0002.mov 時睡過頭，之後交給真的 ffprobe
SLOW_ONCE = '''#!/bin/bash
if [[ "$*" == *seg-0002.mov* ]]; then
  echo call >> "{log}"
  if [[ ! -e "{mark}" ]]; then touch "{mark}"; exec sleep 60; fi
fi
exec "{real}" "$@"
'''


class PipelineWorkerCase(WorkerCase):
    def setUp(self):
        super().setUp()
        self.user_home = self.base / "使用者"
        self.user_home.mkdir()

    def env(self, **extra):
        over = dict(MH_RECORD_HOME=self.home, MH_ASR_VENV=self.base / "沒有轉錄環境", PYTHONPATH=s.PYMOD_DIR,
                    FAKE_PYMOD_LOG=self.pylog)
        over.update(extra)
        return rf.clean_env(self.user_home, rf.tool_path(), **over)

    def state_path(self, sess):
        return s.tracks_of(sess) / "asr" / "state.json"

    def set_state(self, sess, **fields):
        p = self.state_path(sess)
        st = json.loads(p.read_text(encoding="utf-8"))
        st.update(fields)
        tmp = p.with_name("state.json.test")
        tmp.write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, p)

    def hold_lock(self, sess):
        lock = s.HeldLock(s.tracks_of(sess) / "asr" / "worker.lock").acquire()
        self.addCleanup(lock.release)
        return lock

    def drive(self, sess, *argv, limit=VIRTUAL_LIMIT, **cfg):
        """在虛擬時鐘下執行 _asr_worker.py 的子指令；回 (結果, 報告)。"""
        d = self.base / "driver"
        d.mkdir(exist_ok=True)
        (d / "driver.py").write_text(DRIVER, encoding="utf-8")
        report = d / "report.json"
        report.unlink(missing_ok=True)
        cfg.update(worker=str(s.ASR_WORKER_PY), state=str(self.state_path(sess)), report=str(report), limit=limit,
                   argv=[str(a) for a in argv])
        (d / "cfg.json").write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
        r = s.run([s.PY, "-B", d / "driver.py", d / "cfg.json"], self.env(), timeout=180)
        self.assertTrue(report.is_file(), f"前提：driver 應寫出報告{s.out_of(r)}")
        return r, json.loads(report.read_text(encoding="utf-8"))

    def drive_stitch(self, sess, **cfg):
        return self.drive(sess, "stitch", sess, self.base / "stitched.json", **cfg)

    def pymod(self, event):
        return [e for e in rf.json_lines(self.pylog) if e["event"] == event]


class TestAsrEnvironment(PipelineWorkerCase):
    # P1.5：使用者 site-packages 有讓 mlx_whisper 匯入失敗的套件、又沒有轉錄環境 → 以 PYTHONNOUSERSITE=1 執行並成功
    def test_broken_user_site_worker(self):
        userbase = rf.user_site_with_probe(self.base)
        pkg = self.base / "pymod-probe" / "mlx_whisper"
        pkg.mkdir(parents=True)
        (pkg / "__init__.py").write_text(
            rf.PROBE_USER_SITE + (s.PYMOD_DIR / "mlx_whisper" / "__init__.py").read_text(encoding="utf-8")
            + '\n_log({"event": "site", "noUserSite": os.environ.get("PYTHONNOUSERSITE")})\n', encoding="utf-8")
        env = self.env(PYTHONPATH=pkg.parent, PYTHONUSERBASE=userbase)
        r = s.run([s.PY, "-c", "import mlx_whisper"], env, timeout=60)
        self.assertNotEqual(r.returncode, 0, "前提：不排除使用者 site-packages 時匯入應失敗")
        sess = self.session(2)
        self.status(sess, "done")
        r = s.run([s.PY, s.ASR_WORKER_PY, "run", sess], env, timeout=120)
        self.assertEqual(r.returncode, 0, f"worker 應排除使用者 site-packages{s.out_of(r)}")
        self.assertEqual((self.state(sess) or {}).get("status"), "complete")
        self.assertEqual([e["noUserSite"] for e in self.pymod("site")], ["1"])

    # P1.6：轉錄環境可用 → run 以該環境的 Python 執行、pid 不變、只重新執行一次
    def test_run_reexec_into_venv(self):
        log = self.base / "venv-python.log"
        venv = rf.make_venv(self.base / "asr-venv", log=log)
        sess = self.session(2)
        self.status(sess, "done")
        p = subprocess.Popen([s.PY, str(s.ASR_WORKER_PY), "run", str(sess)], env=self.env(MH_ASR_VENV=venv),
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.procs.append(p)
        ended = s.wait_until(lambda: p.poll() is not None or len(rf.log_lines(log)) > 5, timeout=120)
        self.assertTrue(ended, "worker 應結束")
        runs = rf.log_lines(log)
        self.assertEqual(len(runs), 1, f"應以轉錄環境的 Python 重新執行恰一次：{runs[:3]}")
        out, err = p.communicate(timeout=120)
        self.assertEqual(p.returncode, 0, f"\nstdout:{out}\nstderr:{err}")
        pid, args = runs[0].split(" ", 1)
        self.assertEqual(int(pid), p.pid, "pid 不得改變（錄製器靠它管理 worker）")
        self.assertIn("_asr_worker.py run", args)
        self.assertEqual({e["pid"] for e in self.pymod("transcribe")}, {p.pid})
        self.assertEqual((self.state(sess) or {}).get("status"), "complete")

    # P1.6：stitch 不換環境（守門：實作前就成立）
    def test_stitch_no_reexec(self):
        sess = self.completed(2)
        log = self.base / "venv-python.log"
        venv = rf.make_venv(self.base / "asr-venv", log=log)
        r = s.run([s.PY, s.ASR_WORKER_PY, "stitch", sess, self.base / "stitched.json"], self.env(MH_ASR_VENV=venv),
                  timeout=60)
        self.assertEqual(r.returncode, 0, s.out_of(r))
        self.assertEqual(rf.log_lines(log), [], "stitch 不得以轉錄環境的 Python 執行")


class TestStepTimeout(PipelineWorkerCase):
    def assertCompleteWithoutRedo(self, sess):
        self.assertEqual((self.state(sess) or {}).get("status"), "complete", self.state(sess))
        win = self.windows(sess)
        self.assertEqual(len(win), 2, win)
        self.assertAlmostEqual(win[-1]["end"], 2 * SEG, delta=0.05)
        self.assertEqual(len(self.pymod("transcribe")), 2, "已完成的窗不得重做")

    # P4.1：ffprobe 或 ffmpeg 逾時一次、之後成功 → complete，已完成的窗不重做
    def test_timeout_retry_keeps_windows(self):
        with self.subTest(case="ffprobe 真的睡過頭（實際等一次 5 秒）"):
            sess = self.session(2)
            self.status(sess, "done")
            calls = self.base / "ffprobe.calls"
            probe = rf.write_exec(self.base / "slow-ffprobe", SLOW_ONCE.format(
                log=calls, mark=self.base / "slept", real=s.REAL_FFPROBE))
            r = s.run([s.PY, s.ASR_WORKER_PY, "run", sess],
                      self.env(MH_FFPROBE=probe, MH_FINALIZE_STEP_TIMEOUT=4), timeout=120)
            self.assertEqual(r.returncode, 0, f"逾時一次應重試{s.out_of(r)}")
            self.assertGreaterEqual(len(rf.log_lines(calls)), 2)
            self.assertCompleteWithoutRedo(sess)
        for tool in ("ffprobe", "ffmpeg"):
            with self.subTest(case=f"{tool}（虛擬時鐘）"):
                self.pylog.unlink(missing_ok=True)
                sess = self.session(2, sub=f"根-{tool}")
                self.status(sess, "done")
                r, rep = self.drive(sess, "run", sess, fail={"tool": tool, "kind": "timeout", "times": 1})
                self.assertEqual(len(rep["attempts"]), 1, f"前提：{tool} 應逾時一次{s.out_of(r)}")
                self.assertEqual(r.returncode, 0, f"逾時一次應重試{s.out_of(r)}")
                self.assertCompleteWithoutRedo(sess)

    # P4.2：同一步驟連續 5 次逾時（間隔 5、10、20、40 秒）→ failed、回 2，已完成的窗保留
    def test_timeout_exhausted(self):
        sess = self.session(2)
        self.status(sess, "done")
        r, rep = self.drive(sess, "run", sess, fail={"tool": "ffprobe", "kind": "timeout", "times": 99})
        t = rep["attempts"]
        self.assertEqual(len(t), 5, f"應總共試 5 次：{t}{s.out_of(r)}")
        for got, want in zip([b - a for a, b in zip(t, t[1:])], (5, 10, 20, 40)):
            self.assertAlmostEqual(got, want, delta=1.0, msg=f"重試間隔應是 5、10、20、40 秒：{t}")
        self.assertEqual(r.returncode, 2, s.out_of(r))
        st = self.state(sess)
        self.assertEqual(st.get("status"), "failed", st)
        self.assertIn("逾時", str(st.get("error")))
        self.assertTrue((s.tracks_of(sess) / "asr" / "w-0001.json").is_file(), "已完成的窗應保留在原處")

    # P4.3：不是逾時的錯誤不重試（守門：實作前就成立）
    def test_other_error_no_retry(self):
        sess = self.session(2)
        self.status(sess, "done")
        r, rep = self.drive(sess, "run", sess, fail={"tool": "ffprobe", "kind": "other", "times": 99})
        self.assertEqual(len(rep["attempts"]), 1, f"不是逾時就不得重試{s.out_of(r)}")
        self.assertEqual(r.returncode, 2, s.out_of(r))
        self.assertEqual((self.state(sess) or {}).get("status"), "failed")


class TestStitchWait(PipelineWorkerCase):
    # P4.4：鎖被持有、心跳超過 60 秒 → 繼續等；worker 完成後回 0
    def test_wait_with_stale_heartbeat(self):
        sess = self.completed(2)
        self.set_state(sess, status="running", heartbeat="2026-10-21T00:00:00+08:00")
        lock = self.hold_lock(sess)
        out = self.base / "stitched.json"
        p = subprocess.Popen([s.PY, str(s.ASR_WORKER_PY), "stitch", str(sess), str(out)], env=self.env(),
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.procs.append(p)
        self.assertFalse(s.wait_until(lambda: p.poll() is not None, timeout=3.0),
                         "worker.lock 還被持有時，心跳過舊也應繼續等")
        self.set_state(sess, status="complete")
        lock.release()
        o, e = p.communicate(timeout=60)
        self.assertEqual(p.returncode, 0, f"\nstdout:{o}\nstderr:{e}")
        self.assertTrue(out.is_file())

    # P4.5：鎖被持有，但等待端的單調時鐘連續 600 秒看不到心跳或窗數變化 → 回 3
    def test_wait_stalled(self):
        sess = self.completed(2)
        self.hold_lock(sess)
        win = self.windows(sess)
        fresh = "2026-12-26T10:00:00+08:00"
        cases = {"一直沒有變化": ([], 600),
                 "500 秒時心跳有變": ([[500, {"heartbeat": "2026-12-26T10:08:20+08:00"}]], 1100),
                 "500 秒時多一窗": ([[500, {"windows": win}]], 1100)}
        for label, (events, want) in cases.items():
            with self.subTest(case=label):
                self.set_state(sess, status="running", heartbeat=fresh, windows=win[:1])
                r, rep = self.drive_stitch(sess, events=events)
                self.assertEqual(r.returncode, 3, s.out_of(r))
                self.assertIn(STALLED, r.stderr)
                self.assertGreaterEqual(rep["elapsed"], want - 1)
                self.assertLess(rep["elapsed"], want + 60)

    # P4.6：錄製已停止、心跳正常，但 1,800 秒沒有新的窗 → 回 3；錄製仍在進行時不放棄；pid 不在視為已停止
    def test_wait_no_new_window(self):
        sess = self.completed(2)
        self.hold_lock(sess)
        win = self.windows(sess)
        gone = subprocess.Popen(["true"])
        gone.wait()
        cases = {"已停止（done）": (dict(phase="done"), [], 1800),
                 "phase 仍是 recording、pid 已不在": (dict(phase="recording", pid=gone.pid), [], 1800),
                 "已停止、1,500 秒時多一窗": (dict(phase="done"), [[1500, {"windows": win}]], 3300)}
        for label, (status, events, want) in cases.items():
            with self.subTest(case=label):
                self.status(sess, **status)
                self.set_state(sess, status="running", windows=win[:1])
                r, rep = self.drive_stitch(sess, events=events, beat=10)
                self.assertEqual(r.returncode, 3, s.out_of(r))
                self.assertIn("還在", r.stderr, "原因應說明 worker 還在，不是已不在")
                self.assertGreaterEqual(rep["elapsed"], want - 1)
                self.assertLess(rep["elapsed"], want + 60)
        with self.subTest(case="錄製仍在進行 → 等到完成"):
            self.status(sess, "recording")
            self.set_state(sess, status="running", windows=win[:1])
            r, rep = self.drive_stitch(sess, events=[[4000, {"status": "complete", "windows": win}]], beat=10)
            self.assertEqual(r.returncode, 0, s.out_of(r))
            self.assertGreaterEqual(rep["elapsed"], 4000)

    # P4.7：第一次讀到 running、worker 在檢查鎖之前完成 → 重讀狀態並採用結果
    def test_finish_race(self):
        sess = self.completed(2)
        self.set_state(sess, status="running")
        r, _ = self.drive_stitch(sess, race={"status": "complete"})
        self.assertEqual(self.state(sess)["status"], "complete", "前提：替身應在查鎖前寫入 complete")
        self.assertEqual(r.returncode, 0, f"查完鎖應重讀 state.json{s.out_of(r)}")
        self.assertTrue((self.base / "stitched.json").is_file())

    # P4.8：鎖沒有被持有且不是 complete → 立即回 3，原因分開寫
    def test_reasons(self):
        sess = self.completed(2)
        cases = {"running": (dict(status="running"), ["worker 已不在"]),
                 "failed": (dict(status="failed", error="StepTimeout: 範例逾時"), ["worker 回報失敗", "範例逾時"])}
        for label, (fields, wants) in cases.items():
            with self.subTest(status=label):
                self.set_state(sess, **fields)
                r, rep = self.drive_stitch(sess)
                self.assertEqual(r.returncode, 3, s.out_of(r))
                self.assertLess(rep["elapsed"], 5, "應立即回，不等待")
                for w in wants:
                    self.assertIn(w, r.stderr)


if __name__ == "__main__":
    unittest.main()
