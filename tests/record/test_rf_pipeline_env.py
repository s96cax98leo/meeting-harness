"""轉錄環境的解析、安裝與鎖定檔（recorder-fixes sub/pipeline spec §2.1、P1.1–P1.4、P1.8–P1.12、P5.2；Story A1）。

uv、轉錄環境、PATH 上的 mlx_whisper 都是暫存目錄裡的替身；不下載套件、不碰 ~/.meeting-harness/。
"""
import ast
import datetime
import hashlib
import json
import os
import re
import sys
import unittest
from pathlib import Path

from tests.record import test_ms_support as s
from tests.record import test_rf_pipeline_support as rf

WRAPPERS = {
    "env bash": "#!/usr/bin/env bash\nexit 0\n",
    "env python3": "#!/usr/bin/env python3\nimport sys\nsys.exit(0)\n",
    "bash 絕對路徑": "#!/bin/bash\n# 範例包裝程式\nexit 0\n",
}
# 路徑太長時 pip 改寫成兩行：第二行才寫死直譯器
TWO_LINE_CLI = "#!/bin/sh\n'''exec' \"{py}\" \"$0\" \"$@\"\n' '''\nimport sys\nsys.exit(0)\n"

# uv 的替身：行為由同目錄的 uv.mode 決定（ok｜venv｜pip｜import），每次呼叫的參數記在 uv.log
FAKE_UV = '''#!{py}
import json, os, pathlib, sys
here = pathlib.Path({here!r})
argv = sys.argv[1:]
mode = (here / "uv.mode").read_text().strip()
with open(here / "uv.log", "a", encoding="utf-8") as f:
    f.write(json.dumps(argv, ensure_ascii=False) + "\\n")
VALUED = {{"--python", "-p", "--prompt", "--python-preference", "--cache-dir", "--color", "--directory", "--link-mode"}}
if "venv" in argv:
    if mode == "venv":
        print("error: 範例建立失敗", file=sys.stderr)
        sys.exit(2)
    rest, skip = [], False
    for a in argv[argv.index("venv") + 1:]:
        if skip:
            skip = False
        elif a in VALUED:
            skip = True
        elif not a.startswith("-"):
            rest.append(a)
    d = pathlib.Path(rest[-1] if rest else ".venv")
    if d.is_dir() and any(d.iterdir()) and not {{"--clear", "--allow-existing"}} & set(argv):
        print("error: A virtual environment already exists", file=sys.stderr)
        sys.exit(2)
    (d / "bin").mkdir(parents=True, exist_ok=True)
    (d / "pyvenv.cfg").write_text("home = {base_dir}\\ninclude-system-site-packages = false\\nversion = {ver}\\n")
    for n in ("python", "python3"):
        if not (d / "bin" / n).is_symlink():
            (d / "bin" / n).symlink_to({base!r})
    sys.exit(0)
if "pip" in argv:
    if mode == "pip":
        print("error: 範例安裝失敗", file=sys.stderr)
        sys.exit(1)
    t = None
    for i, a in enumerate(argv):
        if a in ("--python", "-p", "--prefix") and i + 1 < len(argv):
            t = argv[i + 1]
        elif a.startswith("--python=") or a.startswith("--prefix="):
            t = a.split("=", 1)[1]
    t = pathlib.Path(t or os.environ.get("VIRTUAL_ENV") or ".venv")
    d = t.parent.parent if t.name.startswith("python") else t
    pkg = d / "lib" / "python{short}" / "site-packages" / "mlx_whisper"
    pkg.mkdir(parents=True, exist_ok=True)
    body = "raise RuntimeError('範例匯入錯誤')\\n" if mode == "import" else (
        "with open(" + repr(str(here / "import.log")) + ", 'a') as f:\\n    f.write('import\\\\n')\\n")
    (pkg / "__init__.py").write_text(body, encoding="utf-8")
    cli = d / "bin" / "mlx_whisper"
    cli.write_text("#!" + str(d / "bin" / "python") + "\\nimport mlx_whisper\\n", encoding="utf-8")
    cli.chmod(0o755)
    sys.exit(0)
sys.exit(0)
'''


class EnvCase(unittest.TestCase):
    def setUp(self):
        rf.require_asr_env(self)
        self.base = s.tmpdir(self)
        self.home = self.base / "home"
        self.mh = self.home / ".meeting-harness"
        self.mh.mkdir(parents=True)
        self.venv = self.mh / "asr-venv"
        self.bin = self.base / "bin"
        self.bin.mkdir()

    def call(self, *args, venv=None, path=None):
        env = rf.clean_env(self.home, path or f"{self.bin}:{rf.SYSTEM_PATH}", MH_ASR_VENV=venv or self.venv,
                           MH_RECORD_HOME=self.mh)
        return s.run([s.PY, rf.ASR_ENV_PY, *args], env, timeout=120)

    def resolve(self, cmd, **kw):
        """回 (純文字輸出的路徑, --json 的內容)。"""
        r = self.call(cmd, **kw)
        self.assertEqual(r.returncode, 0, s.out_of(r))
        j = self.call(cmd, "--json", **kw)
        self.assertEqual(j.returncode, 0, s.out_of(j))
        d = json.loads(j.stdout)
        self.assertEqual(d["path"], r.stdout.strip(), "--json 的 path 應與純文字輸出相同")
        return r.stdout.strip(), d

    def assertSamePath(self, got, want, msg=None):
        """目錄部分以 realpath 比對（/var 與 /private/var），檔名逐字比對（bin/python 是 symlink，不能整條解開）。"""
        got, want = Path(got), Path(want)
        self.assertEqual((os.path.realpath(got.parent), got.name), (os.path.realpath(want.parent), want.name), msg)


class TestResolve(EnvCase):
    # P1.1：轉錄環境可用、PATH 上沒有包裝程式 → cli、python 都回該環境，source＝venv
    def test_resolve_venv(self):
        rf.make_venv(self.venv)
        general = {"PATH 上沒有 mlx_whisper": None, "一般安裝": rf.GENERAL_CLI.format(py=s.PY),
                   "一般安裝（兩行寫法）": TWO_LINE_CLI.format(py=s.PY)}
        for label, text in general.items():
            with self.subTest(case=label):
                if text is not None:
                    rf.write_exec(self.bin / "mlx_whisper", text)
                for cmd, name in (("cli", "mlx_whisper"), ("python", "python")):
                    path, d = self.resolve(cmd)
                    self.assertSamePath(path, self.venv / "bin" / name)
                    self.assertEqual(d["source"], "venv")
                    self.assertIs(d["ready"], True)
                    self.assertIs(d["stale"], False)
                    self.assertSamePath(d["venv"], self.venv)

    # P1.2：PATH 上第一個 mlx_whisper 是包裝程式 → cli 回它，source＝wrapper，即使轉錄環境可用
    def test_wrapper_on_path_wins(self):
        rf.make_venv(self.venv)
        for label, text in WRAPPERS.items():
            with self.subTest(case=label):
                w = rf.write_exec(self.bin / "mlx_whisper", text)
                path, d = self.resolve("cli")
                self.assertSamePath(path, w)
                self.assertEqual(d["source"], "wrapper")
        with self.subTest(case="第一個是一般安裝、第二個才是包裝程式 → 不算"):
            rf.write_exec(self.bin / "mlx_whisper", rf.GENERAL_CLI.format(py=s.PY))
            second = self.base / "bin2"
            rf.write_exec(second / "mlx_whisper", WRAPPERS["env bash"])
            path, d = self.resolve("cli", path=f"{self.bin}:{second}:{rf.SYSTEM_PATH}")
            self.assertSamePath(path, self.venv / "bin" / "mlx_whisper")
            self.assertEqual(d["source"], "venv")

    # P1.3：環境不存在、缺標記、bin/python 不可執行（ADR：bin/mlx_whisper 也要可執行）→ 系統路徑、stderr 恰一行警告
    def test_not_ready_falls_back(self):
        general = rf.write_exec(self.bin / "mlx_whisper", rf.GENERAL_CLI.format(py=s.PY))
        no_marker = rf.make_venv(self.base / "缺標記", marker=False)
        no_python = rf.make_venv(self.base / "python-不可執行")
        (no_python / "bin" / "python").unlink()
        (no_python / "bin" / "python").write_text("", encoding="utf-8")
        (no_python / "bin" / "python").chmod(0o644)
        no_cli = rf.make_venv(self.base / "cli-不可執行")
        (no_cli / "bin" / "mlx_whisper").chmod(0o644)
        for venv in (self.base / "不存在", no_marker, no_python, no_cli):
            for cmd in ("cli", "python"):
                with self.subTest(case=venv.name, cmd=cmd):
                    path, d = self.resolve(cmd, venv=venv)
                    if cmd == "cli":
                        self.assertSamePath(path, general)
                    else:
                        self.assertEqual(os.path.realpath(path), os.path.realpath(s.PY), "應是目前的 Python")
                    self.assertEqual(d["source"], "system")
                    self.assertIs(d["ready"], False)
                    r = self.call(cmd, venv=venv)
                    warn = [x for x in r.stderr.splitlines() if x.strip()]
                    self.assertEqual(len(warn), 1, f"stderr 應恰一行{s.out_of(r)}")
                    self.assertIn(rf.INSTALL_HINT, warn[0])
        with self.subTest(case="轉錄環境與 PATH 都沒有 → cli 回 3"):
            general.unlink()
            r = self.call("cli", venv=self.base / "不存在")
            self.assertEqual(r.returncode, 3, s.out_of(r))

    # P1.4：判斷可不可用時不得執行該環境的 Python
    def test_ready_check_does_not_run_python(self):
        log = self.base / "python.log"
        rf.make_venv(self.venv, log=log)
        for cmd in ("cli", "python"):
            _, d = self.resolve(cmd)
            self.assertEqual(d["source"], "venv")
        self.assertEqual(rf.log_lines(log), [], "解析時不得執行轉錄環境的 Python")


class TestInstall(EnvCase):
    def setUp(self):
        super().setUp()
        self.assertTrue(rf.ASR_ENV_TXT.is_file(), "bin/lib/_asr_env.txt 不存在（pipeline-asr-env 負責）")

    def fake_uv(self, mode="ok"):
        rf.write_exec(self.bin / "uv", FAKE_UV.format(
            py=s.PY, here=str(self.bin), base=str(rf.BASE_PYTHON), base_dir=str(Path(rf.BASE_PYTHON).parent),
            ver=".".join(map(str, sys.version_info[:3])), short=".".join(map(str, sys.version_info[:2]))))
        self.set_mode(mode)

    def set_mode(self, mode):
        (self.bin / "uv.mode").write_text(mode, encoding="utf-8")

    def uv_calls(self):
        return rf.json_lines(self.bin / "uv.log")

    def old_env(self):
        """已安裝的舊環境：asr-venv → asr-venv-00000000（標記的雜湊與目前的鎖定檔不同）。"""
        old = rf.make_venv(self.mh / "asr-venv-00000000", lock=rf.OLD_LOCK)
        self.venv.symlink_to(old)
        return old

    # P1.8：全部成功 → 寫標記、切換 symlink；再跑一次回 0 且不重新安裝
    def test_install_and_idempotent(self):
        self.fake_uv()
        r = self.call("install")
        self.assertEqual(r.returncode, 0, s.out_of(r))
        self.assertTrue(self.venv.is_symlink(), "asr-venv 應是 symlink")
        real = Path(os.path.realpath(self.venv))
        lock = hashlib.sha256(rf.ASR_ENV_TXT.read_bytes()).hexdigest()
        self.assertEqual(real.name, f"asr-venv-{lock[:8]}")
        mark = json.loads((self.venv / "mh-asr-env.json").read_text(encoding="utf-8"))
        self.assertEqual(mark["lock"], lock)
        self.assertRegex(str(mark["python"]), r"^3\.\d+")
        datetime.datetime.fromisoformat(mark["installedAt"].replace("Z", "+00:00"))
        self.assertTrue(rf.log_lines(self.bin / "import.log"), "應實際匯入一次 mlx_whisper 驗證")
        calls = self.uv_calls()
        venv_calls = [c for c in calls if "venv" in c]
        self.assertEqual(len(venv_calls), 1, calls)
        self.assertIn("--managed-python", venv_calls[0])
        self.assertTrue(any("3.12" in a for a in venv_calls[0]), venv_calls[0])
        self.assertTrue(any(a.endswith("_asr_env.txt") for c in calls if "pip" in c for a in c),
                        f"應依鎖定檔安裝：{calls}")
        self.assertEqual(self.resolve("cli")[1]["source"], "venv", "安裝後應解析到轉錄環境")

        before = rf.tree_snapshot(self.mh)
        r = self.call("install")
        self.assertEqual(r.returncode, 0, s.out_of(r))
        self.assertEqual(self.uv_calls(), calls, "已是最新時不得重新安裝")
        self.assertEqual({k: v for k, v in rf.tree_snapshot(self.mh).items() if "__pycache__" not in k},
                         {k: v for k, v in before.items() if "__pycache__" not in k})

    # P1.9：建立、安裝、匯入驗證失敗 → 3、3、4；原有的環境與 symlink 不變，之後可重跑
    def test_install_failure_keeps_old(self):
        old = self.old_env()
        before, link = rf.tree_snapshot(old), os.readlink(self.venv)
        self.fake_uv()
        for mode, rc in (("venv", 3), ("pip", 3), ("import", 4)):
            with self.subTest(mode=mode):
                self.set_mode(mode)
                r = self.call("install")
                self.assertEqual(r.returncode, rc, s.out_of(r))
                self.assertTrue(self.venv.is_symlink())
                self.assertEqual(os.readlink(self.venv), link, "symlink 不得改變")
                self.assertEqual(rf.tree_snapshot(old), before, "原有的環境不得改變")
        with self.subTest(case="修好後重跑"):
            self.set_mode("ok")
            r = self.call("install")
            self.assertEqual(r.returncode, 0, s.out_of(r))
            self.assertNotEqual(os.path.realpath(self.venv), os.path.realpath(old))

    # P1.10：沒有 uv → 2；目標是一般目錄 → 5；都不得改動任何檔案
    def test_install_refuses(self):
        with self.subTest(case="沒有 uv"):
            self.old_env()
            before = rf.tree_snapshot(self.mh)
            r = self.call("install")
            self.assertEqual(r.returncode, 2, s.out_of(r))
            self.assertEqual(rf.tree_snapshot(self.mh), before)
        with self.subTest(case="目標是一般目錄"):
            self.fake_uv()
            target = self.base / "一般目錄"
            target.mkdir()
            (target / "使用者的檔案.txt").write_text("範例\n", encoding="utf-8")
            before = rf.tree_snapshot(self.base)
            r = self.call("install", venv=target)
            self.assertEqual(r.returncode, 5, s.out_of(r))
            after = {k: v for k, v in rf.tree_snapshot(self.base).items() if k != "bin/uv.log"}
            self.assertEqual(after, before)
            self.assertEqual([c for c in self.uv_calls() if "venv" in c or "pip" in c], [], "不得建立或安裝")

    # P1.11：升級完成 → 保留舊環境目錄並印出它的路徑
    def test_upgrade_keeps_old_dir(self):
        old = self.old_env()
        before = rf.tree_snapshot(old)
        self.fake_uv()
        r = self.call("install")
        self.assertEqual(r.returncode, 0, s.out_of(r))
        self.assertNotEqual(os.path.realpath(self.venv), os.path.realpath(old), "symlink 應指向新環境")
        self.assertEqual(rf.tree_snapshot(old), before, "舊環境目錄應保留")
        self.assertIn(str(old), r.stdout + r.stderr, "應印出舊環境的路徑")


class TestLockAndSyntax(unittest.TestCase):
    # P1.12：每個套件是精確版本並帶 --hash，且包含 mlx-whisper==0.4.3
    def test_lock_pinned(self):
        self.assertTrue(rf.ASR_ENV_TXT.is_file(), "bin/lib/_asr_env.txt 不存在（pipeline-asr-env 負責）")
        text = re.sub(r"\\\n", " ", rf.ASR_ENV_TXT.read_text(encoding="utf-8"))
        reqs = [re.sub(r"\s+#.*$", "", ln).strip() for ln in text.splitlines()]
        reqs = [x for x in reqs if x and not x.startswith("#")]
        self.assertTrue(reqs, "鎖定檔沒有任何套件")
        for x in reqs:
            with self.subTest(req=x[:60]):
                self.assertRegex(x, r"^[A-Za-z0-9][A-Za-z0-9._-]*(\[[^\]]+\])?==[^\s;*]+(\s*;[^\\]*?)?"
                                    r"(\s+--hash=sha256:[0-9a-f]{64})+$")
        self.assertIn("mlx-whisper==0.4.3", [x.split()[0] for x in reqs])

    # P5.2：_asr_env.py 能以 Python 3.9 語法解析
    def test_py39_syntax(self):
        rf.require_asr_env(self)
        ast.parse(rf.ASR_ENV_PY.read_text(encoding="utf-8"), feature_version=(3, 9))


if __name__ == "__main__":
    unittest.main()
