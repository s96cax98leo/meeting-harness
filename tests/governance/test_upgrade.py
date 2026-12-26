"""spec §4.1.1、§4.5.2、§4.5.7：scaffold 升級後長期成立的部分（由 m-upgrade 轉綠；Red 時就應綠）。"""
import unittest

from tests.governance.support import AUTO_MERGE_SPEC, REQUIREMENTS_SPEC, awf, load_guard_config, strip_notes


class UpgradeTest(unittest.TestCase):
    def test_gate_selftest(self):
        """§4.1.1（awf 1.x）：awf 有 merge-gate、publish、checklist；merge-gate --selftest 回 0 並印「全部通過」。"""
        listed = awf("--help").stdout
        for name in ("merge-gate", "publish", "checklist"):
            self.assertRegex(listed, rf"(?m)^  {name}\s", f"awf 沒有子指令 {name}")
        r = awf("merge-gate", "--selftest", timeout=300)
        self.assertEqual(r.returncode, 0, f"awf merge-gate --selftest exit {r.returncode}：{r.stdout[-800:]}{r.stderr[-400:]}")
        self.assertIn("全部通過", r.stdout)

    def test_requirements_config(self):
        """§4.5.2：守門設定的 requirements 等於 spec §3 的 command 設定；protected_branches 含 main。"""
        cfg = load_guard_config()
        self.assertIsInstance(cfg.get("requirements"), dict, "守門設定沒有 requirements 物件")
        self.assertEqual(strip_notes(cfg["requirements"]), REQUIREMENTS_SPEC)
        self.assertIn("main", cfg.get("protected_branches") or [])

    def test_auto_merge_shape(self):
        """§4.5.7：auto_merge 含 §3 全部鍵；enabled 是布林（不檢查值）；merge_method、merger_role、repos 照 §3。"""
        am = load_guard_config().get("auto_merge")
        self.assertIsInstance(am, dict, "守門設定沒有 auto_merge 物件")
        missing = sorted(set(AUTO_MERGE_SPEC) - set(am))
        self.assertEqual(missing, [], f"auto_merge 缺鍵：{missing}")
        self.assertIsInstance(am["enabled"], bool)
        self.assertEqual(am["merge_method"], "merge")
        self.assertEqual(am["merger_role"], "agent-workflow:dev-merge-steward")
        self.assertEqual(am["repos"], {"s96cax98leo/meeting-harness": "medium"})


if __name__ == "__main__":
    unittest.main()
