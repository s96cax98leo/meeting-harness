"""recorder-fixes 的 pipeline 子計劃測試共用的輔助（本檔沒有測試；檔名只為落在 pipeline-tests 的檔案歸屬內）。

所有替身都在測試的暫存目錄產生：假的轉錄環境、uv、mlx_whisper、pyannote、curl、caffeinate。
不寫 ~/.meeting-harness/、不下載套件、不載入真的模型；HOME、MH_RECORD_HOME、MH_ASR_VENV 一律指到暫存目錄。
新模組還不存在時以 assert 判 FAIL（不得匯入失敗、不得跳過）。
"""
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

from tests.record import test_ms_support as s

ASR_ENV_PY = s.BIN / "lib" / "_asr_env.py"
ASR_ENV_TXT = s.BIN / "lib" / "_asr_env.txt"
INSTALL_HINT = "_asr_env.py install"
OLD_LOCK = "0" * 64
IMPORT_ERROR_TEXT = "範例匯入錯誤"
SYSTEM_PATH = "/usr/bin:/bin:/usr/sbin:/sbin"
BASE_PYTHON = getattr(sys, "_base_executable", None) or sys.executable

MODULE_OK = 'def transcribe(audio, **kw):\n    return {"text": "", "segments": [], "language": "zh"}\n'
MODULE_BROKEN = f'raise RuntimeError("{IMPORT_ERROR_TEXT}")\n'

# pip／uv 裝出來的 CLI：第一行寫死 Python 直譯器的絕對路徑
GENERAL_CLI = '''#!{py}
# -*- coding: utf-8 -*-
import sys
import mlx_whisper
if "-h" in sys.argv or "--help" in sys.argv:
    print("usage: mlx_whisper")
sys.exit(0)
'''


def write_exec(path, text):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    p.chmod(0o755)
    return p


def require_asr_env(tc):
    tc.assertTrue(ASR_ENV_PY.is_file(), "bin/lib/_asr_env.py 不存在（pipeline-asr-env 負責）")


def current_lock():
    """目前鎖定檔的 sha256；鎖定檔還不存在時回固定值（轉綠前的紅燈由各測試的 assert 判定）。"""
    return hashlib.sha256(ASR_ENV_TXT.read_bytes()).hexdigest() if ASR_ENV_TXT.is_file() else "f" * 64


def write_marker(venv, lock=None):
    (Path(venv) / "mh-asr-env.json").write_text(json.dumps({
        "lock": lock or current_lock(), "python": "3.12.0", "installedAt": "2026-12-26T10:00:00+08:00"}),
        encoding="utf-8")


def make_python(root, module=MODULE_OK):
    """手工建一個最小的 Python 環境（pyvenv.cfg＋symlink，不執行 pip）；site-packages 只有 mlx_whisper 替身。
    module＝None 時不放 mlx_whisper。回傳 bin/python3。"""
    root = Path(root)
    (root / "bin").mkdir(parents=True)
    (root / "pyvenv.cfg").write_text(
        f"home = {Path(BASE_PYTHON).parent}\ninclude-system-site-packages = false\n"
        f"version = {'.'.join(map(str, sys.version_info[:3]))}\n", encoding="utf-8")
    for n in ("python3", "python"):
        (root / "bin" / n).symlink_to(BASE_PYTHON)
    if module is not None:
        pkg = root / "lib" / f"python{sys.version_info[0]}.{sys.version_info[1]}" / "site-packages" / "mlx_whisper"
        pkg.mkdir(parents=True)
        (pkg / "__init__.py").write_text(module, encoding="utf-8")
    return root / "bin" / "python3"


def make_venv(root, module=MODULE_OK, lock=None, marker=True, log=None):
    """假的轉錄環境。log 有值時 bin/python 是包一層的腳本：每次執行附加一行「<pid> <參數>」，再 exec 真的直譯器
    （pid 不變、sys.prefix 仍是這個環境）。"""
    root = Path(root)
    py = make_python(root, module)
    write_exec(root / "bin" / "mlx_whisper", GENERAL_CLI.format(py=py))
    if log is not None:
        (root / "bin" / "python").unlink()
        write_exec(root / "bin" / "python",
                   f'#!/bin/bash\nprintf \'%s %s\\n\' "$$" "$*" >> "{log}"\nexec "{py}" "$@"\n')
    if marker:
        write_marker(root, lock)
    return root


def log_lines(path):
    p = Path(path)
    return [x for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.is_file() else []


def json_lines(path):
    return [json.loads(x) for x in log_lines(path)]


def clean_env(home, path=SYSTEM_PATH, **over):
    """只帶必要變數的環境（不繼承呼叫端的 PYTHONPATH、MH_*、HF_*）。uv 的網路一律關掉：
    就算實作繞過 PATH 找到真的 uv，也不會下載任何東西。"""
    env = {"HOME": str(home), "PATH": str(path), "LC_ALL": "en_US.UTF-8", "LANG": "en_US.UTF-8",
           "TMPDIR": os.environ.get("TMPDIR", "/tmp"), "USER": "example", "LOGNAME": "example",
           "UV_OFFLINE": "1", "UV_PYTHON_DOWNLOADS": "never", "PIP_NO_INDEX": "1",
           "UV_CACHE_DIR": str(Path(home) / "uv-cache")}
    env.update({k: str(v) for k, v in over.items()})
    return env


def user_site_with_probe(base):
    """建一個使用者 site-packages，內有一匯入就丟例外的 rf_user_site_probe；回傳要設的 PYTHONUSERBASE。"""
    ub = Path(base) / "userbase"
    r = s.run([s.PY, "-c", "import site; print(site.getusersitepackages())"],
              dict(os.environ, PYTHONUSERBASE=str(ub)), timeout=60)
    site_dir = Path(r.stdout.strip())
    if not str(site_dir).startswith(str(ub)):
        raise RuntimeError(f"使用者 site-packages 不在暫存目錄：{site_dir}")
    site_dir.mkdir(parents=True)
    (site_dir / "rf_user_site_probe.py").write_text(
        'raise RuntimeError("Numba needs NumPy 2.0 or less（範例）")\n', encoding="utf-8")
    return ub


# 匯入時碰一下使用者 site-packages 的套件：看得到就失敗（模擬 numba 拒絕 numpy），排除後照常
PROBE_USER_SITE = '''
import importlib.util as _u
if _u.find_spec("rf_user_site_probe") is not None:
    import rf_user_site_probe
'''


def tree_snapshot(root):
    """目錄樹的內容（路徑 → symlink 目標、檔案雜湊或目錄）；不跟隨 symlink。"""
    out = {}
    for d, dirs, files in os.walk(root):
        for n in dirs + files:
            p = Path(d) / n
            rel = str(p.relative_to(root))
            if p.is_symlink():
                out[rel] = "-> " + os.readlink(p)
            elif p.is_dir():
                out[rel] = "dir"
            else:
                out[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def harness_copy(base, *, diarize=True):
    """把 bin/ 與 config.json 複製到暫存目錄（要換掉總結、發佈或 config 的測試用）；回傳新的 harness 根目錄。"""
    h = Path(base) / "harness"
    shutil.copytree(s.BIN, h / "bin", ignore=shutil.ignore_patterns("__pycache__"))
    cfg = json.loads((s.REPO / "config.json").read_text(encoding="utf-8"))
    cfg["diarize"]["enabled"] = bool(diarize)
    (h / "config.json").write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
    return h


# ---------- 前處理用的替身（PATH 上的指令、假的分離環境、有音量紀錄的場次） ----------

def tool_path(*front):
    """PATH：front → 測試用的 python3 → ffmpeg／ffprobe 所在目錄 → 系統目錄（不繼承呼叫端的 PATH）。"""
    return ":".join([str(x) for x in front] + [str(Path(x).parent) for x in (s.PY, s.REAL_FFMPEG, s.REAL_FFPROBE)]
                    + [SYSTEM_PATH])


# 一般安裝的 ASR CLI（mlx_whisper、whisper 兩種參數寫法都認）：成功匯入後才在 log 記一行
ENGINE_BODY = '''
import json, os, sys
argv = sys.argv[1:]
with open({log!r}, "a", encoding="utf-8") as f:
    f.write(json.dumps({{"cli": {tag!r}, "pythonPath": os.environ.get("PYTHONPATH"),
                        "noUserSite": os.environ.get("PYTHONNOUSERSITE")}}) + "\\n")
out = next((argv[argv.index(n) + 1] for n in ("--output-dir", "--output_dir") if n in argv), None)
if out is None:
    sys.exit(0)
os.makedirs(out, exist_ok=True)
stem = os.path.join(out, os.path.splitext(os.path.basename(argv[0]))[0])
with open(stem + ".txt", "w", encoding="utf-8") as f:
    f.write("範例內容\\n")
with open(stem + ".json", "w", encoding="utf-8") as f:
    json.dump({{"text": "範例內容", "language": "zh",
               "segments": [{{"id": 0, "start": 0.0, "end": 2.0, "text": "範例內容"}}]}}, f, ensure_ascii=False)
'''


def engine_cli(path, py, tag, log, probe=False):
    """寫死直譯器 py 的 ASR CLI 替身；probe＝True 時看得到使用者 site-packages 的壞套件就失敗。"""
    return write_exec(path, f"#!{py}\n# -*- coding: utf-8 -*-\n" + (PROBE_USER_SITE if probe else "")
                      + ENGINE_BODY.format(log=str(log), tag=tag))


# 每場的行為由 錄音/ 裡的隱藏檔決定（.rf-asr.json＝段落、.rf-asr-fail＝引擎失敗、.rf-diar＝voice｜empty｜fail），
# 一次 prep 就能跑多種場次
ASR_SHIM = '''#!/usr/bin/env bash
d="$(cd "$(dirname "$1")" && pwd)"
if [[ -f "$d/.rf-asr-fail" ]]; then echo "範例引擎失敗" >&2; exit 1; fi
if [[ -f "$d/.rf-asr.json" ]]; then export FAKE_ASR_SEGMENTS="$d/.rf-asr.json"; fi
exec "{py}" "{fake}" "$@"
'''

DIARIZE_PYTHON = '''#!/bin/bash
if [[ "${{1:-}}" == "-c" && "${{2:-}}" == *"import pyannote.audio"* ]]; then exit 0; fi
if [[ "${{1:-}}" != *"_diarize_pyannote.py" ]]; then exec "{py}" "$@"; fi
out="$3"
mode=voice
if [[ -f "$(dirname "$out")/.rf-diar" ]]; then mode="$(cat "$(dirname "$out")/.rf-diar")"; fi
case "$mode" in
  empty) echo '{{"segments": [], "segmentsOverlapped": [], "numSpeakers": 0, "meta": {{"engine": "fake"}}}}' > "$out" ;;
  fail)  echo "範例分離失敗" >&2; exit 5 ;;
  *)     echo '{{"segments": [{{"start": 0.0, "end": 4.0, "speaker": "SPEAKER_00"}}], "segmentsOverlapped": [], '\\
'"numSpeakers": 1, "meta": {{"engine": "fake"}}}}' > "$out" ;;
esac
'''


def prep_shims(base):
    """mlx_whisper（包裝程式）、whisper（一律失敗，擋住真的）、caffeinate（只記參數）；回 (目錄, caffeinate 紀錄)。"""
    d, log = Path(base) / "shims", Path(base) / "caffeinate.log"
    write_exec(d / "mlx_whisper", ASR_SHIM.format(py=s.PY, fake=s.FAKES / "asr" / "mlx_whisper"))
    write_exec(d / "whisper", "#!/usr/bin/env bash\nexit 1\n")
    write_exec(d / "caffeinate", f'#!/bin/bash\nprintf \'%s\\n\' "$*" >> "{log}"\n')
    return d, log


def diarize_venv(base):
    d = Path(base) / "diarize-venv"
    write_exec(d / "bin" / "python", DIARIZE_PYTHON.format(py=s.PY))
    return d


def write_levels(sess, system, mic=None):
    """錄音/tracks/manifest.json：每格 0.5 秒的音量（dBFS 或 None）。"""
    tracks = s.tracks_of(sess)
    tracks.mkdir(parents=True, exist_ok=True)
    mic = [-90.0] * 8 if mic is None else mic
    (tracks / "manifest.json").write_text(json.dumps({
        "schemaVersion": 1, "segmentSeconds": 60,
        "segments": [{"file": "seg-0001.mov", "startedAt": 0.0, "finishedAt": 4.0}],
        "levels": {"windowSeconds": 0.5, "system": system, "mic": mic}}), encoding="utf-8")


def set_mode(sess, *, texts=None, diar="voice", asr_fail=False):
    """設定這一場的轉錄文字（每段 1 秒；None＝替身預設的「範例內容」）、分離結果與引擎是否失敗。"""
    rec = Path(sess) / "錄音"
    (rec / ".rf-diar").write_text(diar, encoding="utf-8")
    for n in (".rf-asr.json", ".rf-asr-fail"):
        (rec / n).unlink(missing_ok=True)
    if asr_fail:
        (rec / ".rf-asr-fail").touch()
    elif texts is not None:
        (rec / ".rf-asr.json").write_text(json.dumps(
            [{"start": float(i), "end": i + 1.0, "text": t} for i, t in enumerate(texts)], ensure_ascii=False),
            encoding="utf-8")


# ---------- pyannote 替身（給真的 _diarize_pyannote.py 用） ----------

FAKE_PYANNOTE = '''
import os


class Turn:
    def __init__(self, a, b):
        self.start, self.end = a, b


class Annotation:
    """與 pyannote 的 Annotation 一樣有長度：沒有任何段落時布林值為假。"""

    def __init__(self, rows):
        self.rows = rows

    def __len__(self):
        return len(self.rows)

    def itertracks(self, yield_label=False):
        for a, b, k in self.rows:
            yield Turn(a, b), "A", k

    def get_overlap(self):
        return []


class Output:
    def __init__(self, rows, embeddings):
        self.exclusive_speaker_diarization = Annotation(rows)
        self.speaker_diarization = Annotation(rows)
        self.speaker_embeddings = embeddings


class Pipeline:
    @classmethod
    def from_pretrained(cls, model, token=None):
        return cls()

    def to(self, device):
        return self

    def __call__(self, audio, return_embeddings=False, **kw):
        mode = os.environ.get("RF_PIPE", "empty")
        if mode == "error":
            raise RuntimeError("範例分離錯誤")
        if mode == "annotation":
            return Annotation([])
        if mode == "voice":
            return Output([(0.0, 2.0, "範例甲")], [[1.0, 0.0]])
        return Output([], None if mode == "empty-none" else [])
'''

FAKE_TORCH = '''
class _Mps:
    @staticmethod
    def is_available():
        return False


class backends:
    mps = _Mps


def device(name):
    return name


class _Tensor:
    def unsqueeze(self, n):
        return self


def from_numpy(x):
    return _Tensor()
'''

FAKE_NUMPY = '''
float32 = "float32"


class _Arr:
    def astype(self, t):
        return self

    def __truediv__(self, v):
        return self

    def reshape(self, *a):
        return self

    def mean(self, axis=None):
        return self


def frombuffer(raw, dtype=None):
    return _Arr()
'''


def pyannote_stubs(base):
    """torch、numpy、pyannote.audio 的替身套件目錄（放 PYTHONPATH）；行為由環境變數 RF_PIPE 決定。"""
    d = Path(base) / "pyannote-stubs"
    for rel, text in (("torch/__init__.py", FAKE_TORCH), ("numpy/__init__.py", FAKE_NUMPY),
                      ("pyannote/__init__.py", ""), ("pyannote/audio/__init__.py", FAKE_PYANNOTE)):
        (d / rel).parent.mkdir(parents=True, exist_ok=True)
        (d / rel).write_text(text, encoding="utf-8")
    return d
