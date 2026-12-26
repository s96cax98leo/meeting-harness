"""三個 SKILL.md 說明沒有人聲的結果（recorder-fixes sub/pipeline spec P3.14；Story A4）。"""
import re
import unittest

from tests.record import test_ms_support as s

SKILLS = s.REPO / ".claude" / "skills"


def section(text, keyword):
    """標題含 keyword 的那一段（到下一個同級或更高級的標題為止）；沒有時回空字串。"""
    lines = text.splitlines()
    for i, ln in enumerate(lines):
        m = re.match(r"(#+)\s.*" + re.escape(keyword), ln)
        if m:
            stop = re.compile(r"#{1,%d}\s" % len(m.group(1)))
            end = next((j for j in range(i + 1, len(lines)) if stop.match(lines[j])), len(lines))
            return "\n".join(lines[i:end])
    return ""


class TestDocs(unittest.TestCase):
    # P3.14：三份 SKILL.md 各有「沒有人聲」段落；meeting-summary 的該段含兩個 notice 值與「不得編造」
    def test_skills_no_speech(self):
        for name in ("meeting-transcribe", "meeting-speakers", "meeting-summary"):
            with self.subTest(skill=name):
                text = section((SKILLS / name / "SKILL.md").read_text(encoding="utf-8"), "沒有人聲")
                self.assertTrue(text, "應有標題含「沒有人聲」的段落")
                self.assertGreater(len(text.splitlines()), 1, "段落應有內文")
                if name == "meeting-summary":
                    for want in ("no_meeting_audio", "no_speech", "不得編造"):
                        self.assertIn(want, text)


if __name__ == "__main__":
    unittest.main()
