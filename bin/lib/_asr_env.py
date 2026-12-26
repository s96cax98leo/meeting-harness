#!/usr/bin/env python3
"""_asr_env.py — 轉錄用哪一個 Python 環境：解析、安裝、doctor（recorder-fixes sub/pipeline spec §2.1；ADR adr-rf-asr-env.md）。

解析規則只有這一份，worker（_asr_worker.py run）、transcribe.sh、meeting.sh doctor 都問這裡。

- cli [--json]：整檔轉錄要用的 mlx_whisper。PATH 上第一個是包裝程式（開頭兩行沒有寫死 Python 直譯器的絕對路徑）
  → 照用；否則轉錄環境可用 → 該環境的 bin/mlx_whisper；否則 PATH 上的（呼叫端要加 PYTHONNOUSERSITE=1）。
  結束碼：0 找到、3 都沒有。
- python [--json]：worker 要用的 Python。轉錄環境可用 → 該環境的 bin/python；否則目前的 Python。結束碼 0。
- install：以 uv 依 _asr_env.txt 安裝或升級，可重跑。結束碼：0 完成或已是最新、2 沒有 uv、3 建立或安裝失敗、
  4 匯入驗證失敗、5 目標是既有的一般目錄或檔案（不動它）。
- doctor：重建 app 的環境，回答 app 能不能轉錄；一律回 0。
- probe-cli：內部用，doctor 在登入 shell 裡呼叫。

「可用」只看檔案（bin/python、bin/mlx_whisper 可執行，且有完成標記 mh-asr-env.json），不執行該環境的 Python。
環境變數 MH_ASR_VENV：轉錄環境路徑，預設 ~/.meeting-harness/asr-venv（symlink，指向 asr-venv-<鎖定檔雜湊前 8 碼>）。
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys

LIB_DIR = os.path.dirname(os.path.abspath(__file__))
HARNESS = os.path.dirname(os.path.dirname(LIB_DIR))
if LIB_DIR not in sys.path:
    sys.path.insert(0, LIB_DIR)
from _record_lib import load_json, record_home, write_json_atomic  # noqa: E402

LOCK_FILE = os.path.join(LIB_DIR, "_asr_env.txt")
MARKER = "mh-asr-env.json"
PYTHON_VERSION = "3.12"
INSTALL_CMD = "python3 bin/lib/_asr_env.py install"
VERIFY_TIMEOUT = 300.0   # install：匯入驗證（第一次匯入要編譯快取，比較久）
DOCTOR_TIMEOUT = 60.0    # doctor：每條路徑最多等這麼久
APP_PATH = "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"   # 錄製器起 worker 與前處理時的 PATH
APP_KEEP = ("HOME", "USER", "LOGNAME", "TMPDIR", "LANG", "MH_RECORD_HOME")
ZSH = "/bin/zsh"
# 絕對路徑的最後一節是 python／python3.12／Python／pypy3…（「/usr/bin/env python3」前面沒有斜線，不算）
HARDCODED_PYTHON = re.compile(r"/(?:python|pypy)[0-9.]*[a-z]?(?=[\"'\s]|$)", re.I)


# ── 解析 ──────────────────────────────────────────────────────────────────────

def default_venv():
    return os.path.expanduser("~/.meeting-harness/asr-venv")


def venv_path():
    return os.path.abspath(os.environ.get("MH_ASR_VENV") or default_venv())


def lock_hash():
    """_asr_env.txt 的 sha256；讀不到回 None。"""
    try:
        with open(LOCK_FILE, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()
    except OSError:
        return None


def executable(path):
    return os.path.isfile(path) and os.access(path, os.X_OK)


def venv_state(venv):
    """回 (ready, stale)。只看檔案，不執行該環境的 Python。"""
    mark = load_json(os.path.join(venv, MARKER), None)
    ready = (isinstance(mark, dict) and executable(os.path.join(venv, "bin", "python"))
             and executable(os.path.join(venv, "bin", "mlx_whisper")))
    return ready, ready and mark.get("lock") != lock_hash()


def is_wrapper(path):
    """開頭兩行沒有寫死 Python 直譯器的絕對路徑＝使用者自己放的包裝程式（pip、uv 裝的都會寫死）。"""
    try:
        with open(path, "rb") as f:
            head = f.read(4096)
    except OSError:
        return False
    lines = head.decode("utf-8", "replace").splitlines()[:2]
    return bool(lines) and lines[0].startswith("#!") and not any(HARDCODED_PYTHON.search(x) for x in lines)


def _info(path, source, venv, ready, stale):
    return {"path": path, "source": source, "venv": venv, "ready": ready, "stale": stale}


def resolve_cli(venv=None):
    venv = venv or venv_path()
    ready, stale = venv_state(venv)
    found = shutil.which("mlx_whisper")
    found = os.path.abspath(found) if found else None
    if found and is_wrapper(found):
        return _info(found, "wrapper", venv, ready, stale)
    if ready:
        return _info(os.path.join(venv, "bin", "mlx_whisper"), "venv", venv, ready, stale)
    return _info(found, "system" if found else None, venv, ready, stale)


def resolve_python(venv=None):
    venv = venv or venv_path()
    ready, stale = venv_state(venv)
    if ready:
        return _info(os.path.join(venv, "bin", "python"), "venv", venv, ready, stale)
    return _info(sys.executable, "system", venv, ready, stale)


def warn_not_ready(info):
    print(f"⚠ 沒有可用的轉錄環境（{info['venv']}），改用系統的 Python 套件；安裝：{INSTALL_CMD}",
          file=sys.stderr, flush=True)


def cmd_resolve(info, as_json):
    if info["source"] in ("system", None):
        warn_not_ready(info)
    if as_json:
        print(json.dumps(info, ensure_ascii=False))
    elif info["path"]:
        print(info["path"])
    return 0 if info["path"] else 3


# ── 子程序 ────────────────────────────────────────────────────────────────────

def without_python_vars(env):
    return {k: v for k, v in env.items() if k not in ("PYTHONPATH", "PYTHONHOME")}


def run_limited(cmd, env, timeout, cwd=None):
    """執行並收集輸出；回 (結束碼, stdout, stderr)。逾時結束整個 process group；啟動不了或逾時的結束碼是 None。"""
    try:
        p = subprocess.Popen(cmd, env=env, cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, start_new_session=True)
    except OSError as e:
        return None, "", f"無法執行 {cmd[0]}：{e.strerror or e}"
    try:
        out, err = p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            p.kill()
        p.communicate()
        return None, "", f"超過 {timeout:g} 秒沒有結束"
    return p.returncode, out.decode("utf-8", "replace"), err.decode("utf-8", "replace")


def last_line(text, default):
    lines = [x.strip() for x in text.splitlines() if x.strip()]
    return lines[-1][:300] if lines else default


def error_of(rc, out, err):
    return last_line(err, last_line(out, f"結束碼 {rc}"))


# ── install ───────────────────────────────────────────────────────────────────

def say(msg):
    print(f"[asr-env] {msg}", flush=True)


def complain(msg):
    print(f"[asr-env] ✗ {msg}", file=sys.stderr, flush=True)


def verify_import(venv):
    """實際匯入一次 mlx_whisper；回 (Python 版本或 None, 錯誤)。"""
    rc, out, err = run_limited(
        [os.path.join(venv, "bin", "python"), "-c",
         "import platform, mlx_whisper; print(platform.python_version())"],
        without_python_vars(os.environ), VERIFY_TIMEOUT)
    return (last_line(out, ""), None) if rc == 0 else (None, error_of(rc, out, err))


def claim_dir(base):
    """建立並回傳還沒有人用的目錄：base、base-2、base-3…（既有的一律不動，可能正被使用或是上次中斷留下的）。"""
    n = 1
    while True:
        d = base if n == 1 else f"{base}-{n}"
        try:
            os.mkdir(d)
            return d
        except FileExistsError:
            n += 1


def switch_link(link, target):
    """以原子方式把 symlink 指向 target。"""
    tmp = f"{link}.{os.getpid()}.tmp"
    os.symlink(target, tmp)
    try:
        os.replace(tmp, link)
    except BaseException:
        os.remove(tmp)
        raise


def build(uv, venv, lock):
    """在 venv（剛建好的空目錄）安裝並驗證，成功才寫標記；回結束碼。"""
    py = os.path.join(venv, "bin", "python")
    env = without_python_vars(os.environ)
    env.pop("VIRTUAL_ENV", None)
    for what, cmd in (("建立環境", [uv, "venv", "--managed-python", "--python", PYTHON_VERSION, venv]),
                      ("安裝套件", [uv, "pip", "install", "--python", py, "--require-hashes", "-r", LOCK_FILE])):
        say(f"{what}…")
        try:
            rc = subprocess.run(cmd, env=env, stdin=subprocess.DEVNULL).returncode
        except OSError as e:
            rc = e
        if rc != 0:
            complain(f"{what}失敗（{rc}）")
            return 3
    say("匯入驗證…")
    version, error = verify_import(venv)
    if error is not None:
        complain(f"匯入 mlx_whisper 失敗：{error}")
        return 4
    write_json_atomic(os.path.join(venv, MARKER), {
        "lock": lock, "python": version,
        "installedAt": datetime.datetime.now().astimezone().isoformat(timespec="seconds")})
    return 0


def install():
    link = venv_path()
    if os.path.lexists(link) and not os.path.islink(link):
        complain(f"{link} 已經存在而且不是這支程式建立的 symlink，不動它；請先自行移走或改設 MH_ASR_VENV")
        return 5
    lock = lock_hash()
    if lock is None:
        complain(f"讀不到鎖定檔：{LOCK_FILE}")
        return 3
    ready, stale = venv_state(link)
    if ready and not stale:
        error = verify_import(link)[1]
        if error is None:
            say(f"已是最新：{link}")
            return 0
        say(f"現有環境匯入失敗，重新安裝：{error}")
    uv = shutil.which("uv")
    if not uv:
        complain("需要 uv：請先 brew install uv")
        return 2
    old = os.path.join(os.path.dirname(link), os.readlink(link)) if os.path.islink(link) else None
    new = None
    try:
        os.makedirs(os.path.dirname(link), exist_ok=True)
        new = claim_dir(f"{link}-{lock[:8]}")
        say(f"新環境：{new}（約 1.1 GB）")
        rc = build(uv, new, lock)
        if rc == 0:
            switch_link(link, new)
    except OSError as e:
        complain(f"安裝失敗：{e}")
        rc = 3
    except BaseException:   # Ctrl-C 等：清掉這次建立的半成品再結束
        if new:
            shutil.rmtree(new, ignore_errors=True)
        raise
    if rc != 0:
        if new:
            shutil.rmtree(new, ignore_errors=True)   # 只刪這次建立的目錄
        complain("沒有切換，原有的環境不變")
        return rc
    say(f"✓ 完成：{link} → {new}")
    if old and os.path.isdir(old):
        say(f"舊環境保留在 {old}，確定不用後可自行刪除")
    return 0


# ── doctor ────────────────────────────────────────────────────────────────────

def probe_cli():
    """在 transcribe.sh 會看到的環境裡執行一次 CLI 的 -h（會實際匯入 mlx_whisper）；最後一行印 JSON。
    不另設時限：doctor 逾時會結束整個 process group。"""
    info = resolve_cli()
    if not info["path"]:
        error = "PATH 上找不到 mlx_whisper"
    else:
        env = dict(os.environ)
        if info["source"] != "wrapper":
            env = without_python_vars(env)
            env["PYTHONNOUSERSITE"] = "1"
        try:
            r = subprocess.run([info["path"], "-h"], env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE)
            error = None if r.returncode == 0 else error_of(
                r.returncode, r.stdout.decode("utf-8", "replace"), r.stderr.decode("utf-8", "replace"))
        except OSError as e:
            error = f"無法執行 {info['path']}：{e.strerror or e}"
    print("\n" + json.dumps(dict(info, error=error), ensure_ascii=False))
    return 0


def app_env():
    env = {k: os.environ[k] for k in APP_KEEP if os.environ.get(k)}
    env["PATH"] = APP_PATH
    return env


def check_worker(venv, ready):
    """增量轉錄那條：回錯誤或 None。還沒有 harness 設定時錄製器不會起 worker，這條不適用（回 None）。"""
    defaults = load_json(os.path.join(record_home(), "record.defaults.json"), None)
    if not isinstance(defaults, dict) or not defaults.get("harness"):
        return None
    env = app_env()
    if ready:
        py = os.path.join(venv, "bin", "python")
    else:
        py = str(defaults.get("python3") or "/usr/bin/python3")
        env["PYTHONNOUSERSITE"] = "1"
    # app 由 launchd 啟動，工作目錄是 /（pyenv 的 shim 會依工作目錄選版本）
    rc, out, err = run_limited([py, "-c", "import mlx_whisper"], env, DOCTOR_TIMEOUT, cwd="/")
    return None if rc == 0 else error_of(rc, out, err)


def check_prep():
    """自動前處理那條（登入 shell → meeting.sh prep → transcribe.sh）：回 (解析結果, 錯誤或 None)。"""
    rc, out, err = run_limited([ZSH, "-lc", 'exec python3 "$0" probe-cli', os.path.abspath(__file__)], app_env(),
                               DOCTOR_TIMEOUT, cwd=HARNESS)
    if rc == 0:
        try:
            info = json.loads(out.strip().splitlines()[-1])   # .zprofile 可能先印別的東西，只看最後一行
            return info, info["error"]
        except (ValueError, KeyError, TypeError, IndexError):
            pass
    return {}, error_of(rc, out, err)


def doctor():
    venv = default_venv()   # app 的環境沒有 MH_ASR_VENV
    ready, stale = venv_state(venv)
    worker_error = check_worker(venv, ready)
    info, prep_error = check_prep()
    bad = [n for n, e in (("增量轉錄", worker_error), ("自動前處理", prep_error)) if e]
    if bad:
        print(f"✗ mlx-whisper（{'、'.join(bad)}不能用：{worker_error or prep_error}）")
        print(f"  → {'升級' if stale else '安裝或重裝'}轉錄環境：{INSTALL_CMD}（需要 uv：brew install uv）")
    else:
        where = f"轉錄環境 {venv}" if ready else "系統 Python"
        extra = f"；自動前處理用 PATH 上的包裝程式 {info.get('path')}" if info.get("source") == "wrapper" else ""
        print(f"✓ mlx-whisper（{where}）{extra}")
        if stale:
            print(f"  ⚠ 轉錄環境的版本較舊，升級：{INSTALL_CMD}")
        elif not ready:
            print(f"  ⚠ 還沒有專用的轉錄環境，全域套件變動可能讓轉錄失敗；安裝：{INSTALL_CMD}")
    if os.environ.get("MH_ASR_VENV"):
        print("  ◦ 目前的 shell 設了 MH_ASR_VENV，app 不一定看得到；以上是 app 的情況")


# ── CLI ───────────────────────────────────────────────────────────────────────

def main(argv=None):
    ap = argparse.ArgumentParser(prog="_asr_env.py", description="轉錄用的 Python 環境：解析、安裝、doctor")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, text in (("cli", "印出整檔轉錄要用的 mlx_whisper（0 找到、3 都沒有）"),
                       ("python", "印出增量轉錄 worker 要用的 Python")):
        sub.add_parser(name, help=text).add_argument("--json", action="store_true", help="以 JSON 輸出")
    sub.add_parser("install", help="安裝或升級轉錄環境（0 完成、2 沒有 uv、3 安裝失敗、4 匯入失敗、5 目標不是 symlink）")
    sub.add_parser("doctor", help="app 能不能轉錄（一律回 0）")
    sub.add_parser("probe-cli", help="內部用")
    a = ap.parse_args(argv)
    if a.cmd == "cli":
        return cmd_resolve(resolve_cli(), a.json)
    if a.cmd == "python":
        return cmd_resolve(resolve_python(), a.json)
    if a.cmd == "install":
        return install()
    if a.cmd == "probe-cli":
        return probe_cli()
    try:
        doctor()
    except Exception as e:  # noqa: BLE001 — doctor 一律回 0，不得丟例外
        print(f"✗ mlx-whisper（檢查失敗：{type(e).__name__}: {e}）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
