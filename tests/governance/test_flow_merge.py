"""spec §4.1.2、§4.1.6、§4.5.3、§4.5.4：methodology.json 與 workflows（由 flow-merge 轉綠）。"""
import json
import re
import unittest

from tests.governance.support import REPO, awf, read, tmpdir

WF = REPO / ".claude" / "workflows"
METH_RE = re.compile(r"/\*@methodology\*/ (.*?) /\*@end\*/", re.S)
GUIDANCE_MUST = (
    "GH_CONFIG_DIR=/Users/yuktang/.config/meeting-harness/gh/merger",
    "--merge",
    "scan_names.py",
    "agent-merge-gate/decision",
    "--watch",
    "tests/governance",
)


def methodology() -> dict:
    return json.loads(read(".claude/teams/methodology.json"))


def merge_guidance(m: dict) -> str:
    g = ((m.get("stages") or {}).get("merge") or {}).get("guidance")
    return "\n".join(g) if isinstance(g, list) else str(g or "")


class FlowMergeTest(unittest.TestCase):
    def test_build_check(self):
        """§4.1.2：sdlc-merge.js、event-post-merge.js 存在；awf build --check 回 0。"""
        for name in ("sdlc-merge.js", "event-post-merge.js"):
            self.assertTrue((WF / name).is_file(), f".claude/workflows/{name} 不存在")
        r = awf("build", "--check", cwd=REPO)
        self.assertEqual(r.returncode, 0, f"awf build --check exit {r.returncode}：{r.stdout[-600:]}{r.stderr[-400:]}")

    def test_check_workflows(self):
        """§4.1.2（awf 1.x）：awf render --all 產生全部 workflow，awf check-agents 通過。"""
        out = tmpdir(self, "mh-wf-")
        r = awf("render", "--all", "--out", str(out), cwd=REPO, timeout=300)
        self.assertEqual(r.returncode, 0, f"awf render exit {r.returncode}：{r.stdout[-800:]}{r.stderr[-400:]}")
        made = {f.name for f in out.rglob("*.js")}
        for name in ("plan", "design", "design-revise", "build", "test", "deliver", "merge"):
            self.assertIn(f"sdlc-{name}.js", made)
        for f in out.rglob("*.js"):
            self.assertGreater(f.stat().st_size, 0, f"{f.name} 是空的")
        r = awf("check-agents", cwd=REPO)
        self.assertEqual(r.returncode, 0, f"awf check-agents exit {r.returncode}：{r.stdout[-800:]}{r.stderr[-400:]}")

    def test_d8_kept(self):
        """§4.1.6：sdlc-build.js 給 implementer 的派工含「不要改 progress.md」，全檔不含「更新 progress.md 對應項」。"""
        src = (WF / "sdlc-build.js").read_text(encoding="utf-8")
        # 不用 assertIn：失敗訊息會把整支 workflow 印進 log
        self.assertTrue("不要改 progress.md" in src, "sdlc-build.js 缺「不要改 progress.md」")
        self.assertFalse("更新 progress.md 對應項" in src, "sdlc-build.js 仍含「更新 progress.md 對應項」")

    def test_merge_guidance(self):
        """§4.5.3：stages.merge.guidance 含本 repo 的合併做法關鍵字。"""
        g = merge_guidance(methodology())
        for s in GUIDANCE_MUST:
            self.assertIn(s, g, f"stages.merge.guidance 缺「{s}」")

    def test_trailer_convention(self):
        """§4.5.4：conventions.commit.format 含 `Spec-Epic: <epic>`。"""
        fmt = str(((methodology().get("conventions") or {}).get("commit") or {}).get("format") or "")
        self.assertIn("Spec-Epic: <epic>", fmt)

    def test_guidance_embedded(self):
        """§4.5.4：sdlc-merge.js 內嵌的 METHODOLOGY 含 §4.5.3 的 guidance 原文。"""
        m = METH_RE.search((WF / "sdlc-merge.js").read_text(encoding="utf-8"))
        self.assertIsNotNone(m, "sdlc-merge.js 沒有 /*@methodology*/ 內嵌標記")
        embedded = json.loads(m.group(1))
        self.assertIsInstance(embedded, dict, "sdlc-merge.js 沒有內嵌 methodology（仍是 null）")
        g = merge_guidance(embedded)
        self.assertEqual(g, merge_guidance(methodology()), "內嵌的 merge guidance 與 methodology.json 不同")
        for s in GUIDANCE_MUST:
            self.assertIn(s, g, f"內嵌的 merge guidance 缺「{s}」")


if __name__ == "__main__":
    unittest.main()
