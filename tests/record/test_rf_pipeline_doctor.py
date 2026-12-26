"""doctor 回答「app 能不能轉錄」與講者分離的授權（recorder-fixes sub/pipeline spec P2.1–P2.8、design §3；Story A2）。

app 看到的環境由暫存 HOME 控制：.zprofile 決定自動前處理的 PATH，.meeting-harness/record.defaults.json 的 python3
決定增量轉錄的直譯器。每支 Python 的 mlx_whisper 都是替身；curl 是替身，不連線。
"""
import json
import unittest

from tests.record import test_ms_support as s
from tests.record import test_rf_pipeline_support as rf

TOKEN = "example-token-for-tests"
AUTH_WARNING = "尚未授權"
MODEL_DIR = "models--pyannote--speaker-diarization-community-1"
REVISION = "0123456789abcdef"

FAKE_CURL = '''#!/bin/bash
if [[ "$*" != *huggingface.co* ]]; then exit 7; fi
echo call >> "{log}"
code="$(cat "{code}")"
printf '%s' "$code"
if [[ "$code" == 000 ]]; then exit 6; fi
'''


class DoctorCase(unittest.TestCase):
    def setUp(self):
        self.base = s.tmpdir(self)
        self.home = self.base / "home"
        self.mh = self.home / ".meeting-harness"
        self.mh.mkdir(parents=True)
        self.n = 0

    def app(self, worker=rf.MODULE_OK, prep=rf.MODULE_OK):
        """設定 app 看到的兩條路徑：增量轉錄的 python3、自動前處理的登入 shell PATH。"""
        self.n += 1
        d = self.base / f"app{self.n}"
        wpy, ppy = rf.make_python(d / "worker", worker), rf.make_python(d / "prep", prep)
        rf.write_exec(ppy.parent / "mlx_whisper", rf.GENERAL_CLI.format(py=ppy))
        (self.mh / "record.defaults.json").write_text(json.dumps(
            {"python3": str(wpy), "harness": str(s.REPO)}), encoding="utf-8")
        (self.home / ".zprofile").write_text(f'export PATH="{ppy.parent}:$PATH"\n', encoding="utf-8")

    def env(self, path=rf.SYSTEM_PATH, **extra):
        return rf.clean_env(self.home, path, MH_RECORD_HOME=self.mh, **extra)

    def asr_doctor(self, py=s.PY, **kw):
        """_asr_env.py doctor 的非空白行；一律應回 0。"""
        rf.require_asr_env(self)
        r = s.run([py, "-B", rf.ASR_ENV_PY, "doctor"], self.env(**kw), timeout=300)
        self.assertEqual(r.returncode, 0, s.out_of(r))
        lines = [x for x in r.stdout.splitlines() if x.strip()]
        self.assertTrue(lines, f"doctor 應有輸出{s.out_of(r)}")
        return lines


class TestAsrDoctor(DoctorCase):
    # P2.1：PATH、PYTHONPATH、目前的 python3 不同，HOME 與 MH_RECORD_HOME 相同 → 輸出逐字相同
    def test_same_answer_any_shell(self):
        rf.require_asr_env(self)
        broken = self.base / "broken" / "mlx_whisper"
        broken.mkdir(parents=True)
        (broken / "__init__.py").write_text(rf.MODULE_BROKEN, encoding="utf-8")
        other = rf.make_python(self.base / "other", None)
        shells = {"PATH": dict(path=f"{other.parent}:{rf.SYSTEM_PATH}"), "PYTHONPATH": dict(PYTHONPATH=broken.parent),
                  "python3": dict(py=other)}
        for label, mark, prep in (("能轉錄", "✓", rf.MODULE_OK), ("不能轉錄", "✗", rf.MODULE_BROKEN)):
            self.app(prep=prep)
            want = self.asr_doctor()
            self.assertTrue(want[0].startswith(f"{mark} mlx-whisper"), want)
            for diff, kw in shells.items():
                with self.subTest(app=label, 不同的是=diff):
                    self.assertEqual(self.asr_doctor(**kw), want)

    # P2.2：轉錄環境可用且匯入成功 → 第一行「✓ mlx-whisper」並含環境路徑（系統 Python 壞掉也不影響）
    def test_venv_ok(self):
        self.app(worker=rf.MODULE_BROKEN, prep=rf.MODULE_BROKEN)
        venv = rf.make_venv(self.mh / "asr-venv")
        lines = self.asr_doctor()
        self.assertTrue(lines[0].startswith("✓ mlx-whisper"), lines)
        self.assertIn(str(venv), lines[0])
        self.assertNotIn("系統 Python", lines[0])
        self.assertNotIn("⚠", "\n".join(lines), "環境是最新的，不得提示升級")

    # P2.3：沒有轉錄環境、兩條路徑都能匯入 → ✓（系統 Python），第二行 ⚠ 與安裝指令
    def test_system_ok_hint(self):
        self.app()
        lines = self.asr_doctor()
        self.assertTrue(lines[0].startswith("✓ mlx-whisper（系統 Python）"), lines)
        self.assertGreaterEqual(len(lines), 2, lines)
        self.assertIn("⚠", lines[1])
        self.assertIn(rf.INSTALL_HINT, lines[1])

    # P2.4：任一條不能匯入 → ✗，並指出是增量轉錄還是自動前處理
    def test_failure_names_path(self):
        rf.require_asr_env(self)
        for bad, good in (("增量轉錄", "自動前處理"), ("自動前處理", "增量轉錄")):
            with self.subTest(不能匯入=bad):
                self.app(**{"worker" if bad == "增量轉錄" else "prep": rf.MODULE_BROKEN})
                lines = self.asr_doctor()
                self.assertTrue(lines[0].startswith("✗ mlx-whisper"), lines)
                self.assertIn(bad, lines[0])
                self.assertNotIn(good, lines[0])
                self.assertIn(rf.IMPORT_ERROR_TEXT, lines[0], "應附錯誤的最後一行（design §3）")
                self.assertIn(rf.INSTALL_HINT, "\n".join(lines[1:]))
        with self.subTest(不能匯入="轉錄環境看起來可用、但匯入失敗（ADR）"):
            self.app()
            rf.make_venv(self.mh / "asr-venv", rf.MODULE_BROKEN)
            lines = self.asr_doctor()
            self.assertTrue(lines[0].startswith("✗ mlx-whisper"), lines)

    # P2.5：標記與目前的 _asr_env.txt 不符 → 提示用 install 升級；第一行仍依能不能匯入決定
    def test_stale_hint(self):
        rf.require_asr_env(self)
        self.app()
        for mark, module in (("✓", rf.MODULE_OK), ("✗", rf.MODULE_BROKEN)):
            with self.subTest(第一行=mark):
                venv = self.mh / "asr-venv"
                if venv.is_symlink():
                    venv.unlink()
                self.n += 1
                venv.symlink_to(rf.make_venv(self.mh / f"asr-venv-{self.n:08d}", module, lock=rf.OLD_LOCK))
                lines = self.asr_doctor()
                self.assertTrue(lines[0].startswith(f"{mark} mlx-whisper"), lines)
                self.assertIn(rf.INSTALL_HINT, "\n".join(lines[1:]))
                if mark == "✓":
                    self.assertIn("升級", "\n".join(lines[1:]))


class TestMeetingDoctor(DoctorCase):
    def setUp(self):
        super().setUp()
        self.app()
        self.shims = self.base / "shims"
        self.curl_log, self.curl_code = self.base / "curl.log", self.base / "curl.code"
        rf.write_exec(self.shims / "curl", FAKE_CURL.format(log=self.curl_log, code=self.curl_code))
        self.set_code("401")
        # 目前 shell 的 python3 沒有 mlx_whisper：答案要來自 app 的環境，不是目前的 shell
        self.shell_py = rf.make_python(self.base / "shell", None)

    def set_code(self, code):
        self.curl_code.write_text(code, encoding="utf-8")
        self.curl_log.unlink(missing_ok=True)

    def cache(self, *, refs=True, config=True, blob=True):
        """模型快取（huggingface_hub 的目錄格式）；回傳前先清掉上一次的。"""
        hub = self.home / ".cache" / "huggingface" / "hub"
        self.n += 1
        d = hub / MODEL_DIR
        if d.exists():
            d.rename(hub / f"old-{self.n}")
        for sub in ("refs", "blobs", f"snapshots/{REVISION}/embedding"):
            (d / sub).mkdir(parents=True)
        snap = d / "snapshots" / REVISION
        if refs:
            (d / "refs" / "main").write_text(REVISION, encoding="utf-8")
        if config:
            (d / "blobs" / "aaa").write_text("範例: 1\n", encoding="utf-8")
            (snap / "config.yaml").symlink_to("../../blobs/aaa")
        if blob:
            (d / "blobs" / "bbb").write_bytes(b"\0")
        (snap / "embedding" / "pytorch_model.bin").symlink_to("../../../blobs/bbb")

    def doctor(self, **extra):
        env = self.env(rf.tool_path(self.shims, self.shell_py.parent), HF_TOKEN=TOKEN, MH_DIARIZE_VENV=s.FAKE_VENV,
                       MS_REAL_PYTHON=self.shell_py, **extra)
        r = s.run(["bash", s.MEETING_SH, "doctor"], env, timeout=300)
        self.assertEqual(r.returncode, 0, s.out_of(r))
        self.assertNotIn(TOKEN, r.stdout + r.stderr, "輸出不得含 token")
        return r.stdout

    # P2.6：有 token 且本機快取完整 → ✓「模型已在本機」，不查線上授權，不出現「尚未授權」
    def test_cached_model_no_auth_warning(self):
        self.cache()
        out = self.doctor()
        line = next((x for x in out.splitlines() if "模型已在本機" in x), "")
        self.assertIn("✓", line, out)
        self.assertNotIn(AUTH_WARNING, out)
        self.assertEqual(rf.log_lines(self.curl_log), [], "快取完整時不得查詢線上授權")

    # P2.7：快取不完整且線上回 401、403 或連不上 → 分別說明並附 HTTP 碼
    def test_auth_codes(self):
        says = {"401": "token 可能無效", "403": "條款尚未接受", "000": "無法連線"}
        broken = {"401": dict(blob=False), "403": dict(refs=False), "000": dict(config=False)}
        for code, want in says.items():
            with self.subTest(code=code, 快取缺=next(iter(broken[code]))):
                self.cache(**broken[code])
                self.set_code(code)
                out = self.doctor()
                self.assertTrue(rf.log_lines(self.curl_log), f"快取不完整時應查線上：{out}")
                line = next((x for x in out.splitlines() if want in x), "")
                self.assertTrue(line, f"應說明「{want}」：{out}")
                self.assertIn(code, line, "應附上 HTTP 碼")
                self.assertNotIn("模型已在本機", out)
                for other in set(says.values()) - {want}:
                    self.assertNotIn(other, out)

    # P2.8：meeting.sh doctor 一律回 0、不含 token；mlx-whisper 行來自 _asr_env.py doctor
    def test_meeting_doctor(self):
        rf.require_asr_env(self)
        for mark, module in (("✓", rf.MODULE_OK), ("✗", rf.MODULE_BROKEN)):
            with self.subTest(第一行=mark):
                self.app(worker=module)
                want = self.asr_doctor()
                self.assertTrue(want[0].startswith(f"{mark} mlx-whisper"), want)
                out = self.doctor().splitlines()
                for x in want:
                    self.assertIn(x, out)
                self.assertEqual([x for x in out if x[1:].startswith(" mlx-whisper")], want[:1], "只能有一行結論")


if __name__ == "__main__":
    unittest.main()
