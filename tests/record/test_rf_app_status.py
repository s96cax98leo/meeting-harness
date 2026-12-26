"""`meeting record status` 的告警行只計未解除的告警（recorder-fixes sub/app spec C3-8；Story C3）。

未解除＝warnings 的 clearedAt 不存在或為 null。素材只在 TMPDIR；錄製程序以本測試程序的 pid 代表還活著。
"""
import os
import unittest

from tests.record import test_ms_support as s
from tests.record._helpers import Sandbox

ALERT = "⚠ 告警"


def warning(t, kind, message, **extra):
    return {"t": t, "kind": kind, "message": message, **extra}


class TestStatusAlerts(unittest.TestCase):
    def status(self, warnings):
        sb = Sandbox(self)
        s.write_status(sb.home, phase="recording", pid=os.getpid(), session=str(sb.root / s.SESSION), segments=3,
                       warnings=warnings)
        r = sb.meeting("record", "status", timeout=60)
        self.assertEqual(r.returncode, 0, f"錄製中 status 應回 0{s.out_of(r)}")
        self.assertIn("錄製中", r.stdout, s.out_of(r))
        return r

    # C3-8
    def test_status_counts_active_alerts_only(self):
        with self.subTest(case="已解除的不計；clearedAt 為 null 視為未解除；裝置變更照舊不算告警"):
            r = self.status([
                warning(200.0, "silence_system", "未解除甲"),
                warning(400.0, "black", "未解除乙", clearedAt=None),
                warning(500.0, "device_change", "裝置變更"),
                warning(600.0, "silence_mic", "已解除丙", clearedAt=640.0),
            ])
            self.assertIn(f"{ALERT} 2 次", r.stdout, s.out_of(r))
            self.assertNotIn("已解除丙", r.stdout, f"最新一則應取自未解除的告警{s.out_of(r)}")
            self.assertIn("未解除乙", r.stdout, s.out_of(r))
        with self.subTest(case="全部解除就不印告警行"):
            r = self.status([warning(200.0, "silence_system", "已解除甲", clearedAt=260.0),
                             warning(600.0, "silence_mic", "已解除乙", clearedAt=640.0)])
            self.assertNotIn(ALERT, r.stdout, s.out_of(r))
        with self.subTest(case="舊狀態檔沒有 clearedAt，照舊全部計入"):
            r = self.status([warning(200.0, "silence_system", "甲"), warning(600.0, "silence_mic", "乙")])
            self.assertIn(f"{ALERT} 2 次", r.stdout, s.out_of(r))


if __name__ == "__main__":
    unittest.main()
