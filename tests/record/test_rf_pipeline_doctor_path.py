"""doctor 不得沿用目前 shell 的 PATH、PYTHONPATH（recorder-fixes sub/pipeline spec P2.1；Story A2）。

test_rf_pipeline_doctor.test_same_answer_any_shell 的 .zprofile 把固定目錄放在 PATH 最前面，蓋掉了呼叫端的差異，
看不出 doctor 有沒有沿用呼叫端的 PATH。這裡讓兩條路徑各自記下收到的環境，直接檢查；結果不受本機裝了什麼影響。
"""
import json
import unittest

from tests.record import test_rf_pipeline_support as rf
from tests.record.test_rf_pipeline_doctor import DoctorCase


class TestDoctorIgnoresShellPath(DoctorCase):
    def test_shell_env_not_inherited(self):
        self.app()
        logs = {"增量轉錄": self.base / "worker.log", "自動前處理": self.base / "prep.log"}

        defaults = self.mh / "record.defaults.json"
        conf = json.loads(defaults.read_text(encoding="utf-8"))
        conf["python3"] = str(rf.write_exec(
            self.base / "recording-python3",
            f'#!/bin/bash\nprintf \'%s|%s\\n\' "$PATH" "${{PYTHONPATH:-}}" >> "{logs["增量轉錄"]}"\n'
            f'exec "{conf["python3"]}" "$@"\n'))
        defaults.write_text(json.dumps(conf), encoding="utf-8")

        # 要在改 PATH 之前記錄，才看得到登入 shell 收到的值
        zprofile = self.home / ".zprofile"
        zprofile.write_text(
            f'printf \'%s|%s\\n\' "$PATH" "${{PYTHONPATH:-}}" >> "{logs["自動前處理"]}"\n'
            + zprofile.read_text(encoding="utf-8"), encoding="utf-8")

        shell_bin = rf.make_python(self.base / "current-shell").parent
        shell_lib = self.base / "current-shell-lib"
        lines = self.asr_doctor(path=f"{shell_bin}:{rf.SYSTEM_PATH}", PYTHONPATH=shell_lib)

        self.assertTrue(lines[0].startswith("✓ mlx-whisper"), lines)
        for label, log in logs.items():
            with self.subTest(路徑=label):
                seen = rf.log_lines(log)
                self.assertTrue(seen, "這條路徑沒有執行到，檢查沒有意義")
                for line in seen:
                    self.assertNotIn(str(shell_bin), line, "沿用了目前 shell 的 PATH")
                    self.assertNotIn(str(shell_lib), line, "沿用了目前 shell 的 PYTHONPATH")


if __name__ == "__main__":
    unittest.main()
