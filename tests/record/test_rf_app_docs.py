"""meeting-record SKILL.md 與 README.md 的說明（recorder-fixes sub/app spec C1-2、D-1 到 D-4；Story A4、B2、C1、C3）。

比對單位是「一段」：清單項、表格列、標題各自成段，其他相連的行合成一段（說明文字常在句子中間換行）。
"""
import re
import unittest

from tests.record import test_ms_app_static as ms
from tests.record import test_ms_support as s

SKILL = s.REPO / ".claude" / "skills" / "meeting-record" / "SKILL.md"
README = s.REPO / "README.md"
NEW_UNIT = re.compile(r"\s*(?:[-*]\s|\d+\.\s|\||#|>|```)")


def units(text):
    out, open_ = [], False
    for ln in text.splitlines():
        if not ln.strip():
            open_ = False
        elif not open_ or NEW_UNIT.match(ln):
            out.append(ln.strip())
            open_ = True
        else:
            out[-1] += ln.strip()
    return out


def section(text, keyword):
    """標題含 keyword 的那一段，到下一個同級或更高級的標題為止（程式碼區塊裡的 # 不算標題）；沒有時回空字串。"""
    lines, level, fenced, out = text.splitlines(), 0, False, []
    for ln in lines:
        if ln.lstrip().startswith("```"):
            fenced = not fenced
        m = None if fenced else re.match(r"(#+)\s", ln)
        if m and level and len(m.group(1)) <= level:
            break
        if m and not level and keyword in ln:
            level = len(m.group(1))
        if level:
            out.append(ln)
    return "\n".join(out)


class DocsCase(ms.ShortMessages):
    def unit(self, text, msg, *patterns):
        """同時符合每個 pattern 的第一段；沒有就 FAIL。"""
        for u in units(text):
            if all(re.search(p, u) for p in patterns):
                return u
        self.fail(f"{msg}（應有一段同時符合 {patterns}）")

    def section(self, text, keyword):
        out = section(text, keyword)
        self.assertTrue(out, f"找不到標題含「{keyword}」的段落")
        return out


class TestSkill(DocsCase):
    def setUp(self):
        self.text = SKILL.read_text(encoding="utf-8")

    # C1-2：檢查表第 5、6 項與「錄製中會告警的情況」寫 180 秒，不得再寫 15 秒
    def test_skill_silence_seconds(self):
        table = self.section(self.text, "開錄前檢查")
        rows = [("第 5 項", self.unit(table, "檢查表應有第 5 項", r"^\|\s*5\s*\|", "系統聲音")),
                ("第 6 項", self.unit(table, "檢查表應有第 6 項", r"^\|\s*6\s*\|", "麥克風")),
                ("告警情況", self.unit(self.text, "應有告警情況的說明", "錄製中會告警的情況"))]
        for label, u in rows:
            with self.subTest(where=label):
                self.assertRegex(u, r"180\s*秒", f"{label}應寫 180 秒")
                self.assertNotRegex(u, r"15\s*秒", f"{label}不得再寫 15 秒")

    # D-1：不帶參數的 finish 涵蓋錄製中與停止中消失的場次；選單執行中也會通知
    def test_skill_finish_covers_recording(self):
        part = self.section(self.text, "收尾與救援")
        u = self.unit(part, "應說明不帶參數的 finish", r"\*\*不帶參數\*\*", "接手")
        self.assertRegex(u, r"`recording`|錄製中", "應寫明涵蓋錄製中消失的場次")
        self.assertRegex(u, r"`stopping`|停止中", "應寫明涵蓋停止中消失的場次")
        self.unit(part, "應寫明選單執行中也會通知", r"選單[^。]*(?:執行中|開著)", "上次錄製異常中止", "通知")

    # D-2：無聲告警在聲音恢復後解除，其他告警維持到這場結束；暫停或麥克風靜音不算解除（spec §5 第 8 點）
    def test_skill_alert_clears(self):
        part = self.section(self.text, "快捷鍵與 menu bar")
        self.assertNotIn("標籤外框改成告警色直到這場結束", re.sub(r"\s", "", part), "舊說明應改掉")
        u = self.unit(part, "浮動視窗段應說明告警解除", "錄製小窗", "解除")
        self.assertRegex(u, r"(?:無聲|沒有?聲音)[^。]*恢復[^。]*解除|恢復[^。]*(?:無聲|沒有?聲音)[^。]*解除",
                         "應寫明無聲告警在聲音恢復後解除")
        self.assertRegex(u, r"其他[^。；]*告警[^。；]*(?:這場|本場)[^。；]*結束", "應寫明其他告警維持到這場結束")
        self.assertTrue([x for x in re.split(r"[。；]", u) if "暫停" in x and "靜音" in x and "解除" in x],
                        "應寫明暫停或麥克風靜音不算解除")

    # D-3：睡醒換段並通知、睡眠期間沒有聲音；視窗清單的新順序；不到 180 秒的錄音沒有無聲告警
    def test_skill_sleep_window_order_and_blind_spot(self):
        with self.subTest(topic="睡眠"):
            u = self.unit(self.text, "應說明電腦睡眠", "睡醒|喚醒|醒來", "通知", r"換[^。]*段|新[^。]{0,4}段")
            self.assertRegex(u, r"睡眠[^。]*(?:沒有|不會有|錄不到)[^。]*聲音", "應寫明睡眠期間沒有聲音")
        with self.subTest(topic="視窗順序"):
            part = self.section(self.text, "會議視窗標記")
            self.assertNotIn("★ 列排在最前面", part, "舊順序應改掉")
            u = self.unit(part, "應說明視窗清單的新順序", r"(?:有|播放)[^。]*聲音[^。]*最前", "★")
            self.assertRegex(u, r"預設[^。]*第一個 ?★", "按 Enter 的預設仍是第一個 ★")
        with self.subTest(topic="盲區"):
            self.unit(self.text, "應說明短錄音沒有無聲告警", r"不到 ?(?:180 ?秒|3 ?分鐘)[^。]*(?:沒有|不會)[^。]*告警")


class TestReadme(DocsCase):
    # D-4
    def test_readme_sections(self):
        text = README.read_text(encoding="utf-8")
        with self.subTest(topic="轉錄環境的安裝與升級"):
            self.assertIn("python3 bin/lib/_asr_env.py install", text, "應寫明安裝指令（pipeline spec §2.4）")
            self.unit(text, "應寫明安裝與升級用同一個指令", "轉錄環境", "升級")
            self.assertIn("brew install uv", text, "應寫明需要 uv")
        with self.subTest(topic="前處理的兩種新通知"):
            for body in ("沒有錄到會議聲音", "沒有偵測到人聲"):
                self.assertIn(body, text)
        with self.subTest(topic="meeting local"):
            self.unit(text, "應寫明沒有人聲的場次不總結也不發佈", "meeting local", "沒有[^。]*人聲",
                      r"不[^。]*總結", r"不[^。]*發佈")
        with self.subTest(topic="異常中止接手"):
            u = self.unit(text, "應有異常中止接手的說明", r"\*\*異常中止接手\*\*", "record finish")
            self.assertRegex(u, "錄製中", "應寫明錄製中消失也接手")
            self.assertRegex(u, r"選單[^。]*(?:執行中|開著)", "應寫明選單執行中也會通知")


if __name__ == "__main__":
    unittest.main()
