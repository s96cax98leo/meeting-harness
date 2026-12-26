"""recorder-fixes：e2e_check.py 認得睡眠造成的提前換段與空隙（specs/recorder-fixes/sub/capture/spec.md C-4.1.15、C-4.1.16）。

紅燈階段就要綠（e2e_check.py 是驗收工具，由同一個子任務修改）。合成素材只在 TMPDIR；狀態檔的 home 指到暫存目錄。
"""
import unittest

from tests.record import _media as m
from tests.record import test_r2_e2e_check as r2e

SEG = "--segment-writer"


def sleep_event(segment_started_at, t=3.4, seconds=22.0):
    """record.meta.json.sleepEvents 的一筆（spec §3.2：恰 4 個鍵）。"""
    return {"t": t, "sleepSeconds": seconds, "wallClock": m.wall_clock(t), "segmentStartedAt": segment_started_at}


class SleepE2E(r2e.R2E2ECase):
    # 段落各約 2 秒。邊界 1（睡眠，→ 3.5）空隙約 1.5 秒；邊界 2（睡眠段落之後，→ 6.5）約 1.0 秒；邊界 3（→ 8.51）約 0.01 秒
    GAP_SEGS = [(0.0, 2.0), (3.5, 2.0), (6.5, 2.0), (8.51, 2.0)]
    # 只核對時間欄位：60 秒定期換段 → 睡醒後 30 秒提前換段 → 60 秒定期換段
    CADENCE_SEGS = [(0.0, 60.0), (60.0, 30.0), (90.0, 60.0), (150.0, 20.0)]

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.gap_base = m.build_pause_mute_session(cls.tmp / "sleep_gap", segs=cls.GAP_SEGS)
        cls.cadence_base = cls.json_session(cls.tmp / "sleep_cadence", cls.CADENCE_SEGS)

    def with_sleep(self, base, *events):
        s = self.copy(base)
        self.edit_meta(s, lambda d: d.update(sleepEvents=list(events)))
        return s

    def move_segment(self, s, index, delta):
        """第 index 段（從 0 起）的 startedAt 往後移 delta 秒，gapStats 照實重算（不讓「與實測不符」混進來）。"""
        def fn(d):
            segs = d["segments"]
            segs[index]["startedAt"] = round(segs[index]["startedAt"] + delta, 3)
            gaps = [round(b["startedAt"] - a["startedAt"] - a["audioDuration"], 3) for a, b in zip(segs, segs[1:])]
            d["gapStats"].update(boundaries=gaps, max=max(gaps), total=round(sum(gaps), 3))
        self.edit_json(self.tracks(s) / "manifest.json", fn)

    # C-4.1.15
    def test_sleep_boundary_exempt(self):
        s = self.with_sleep(self.gap_base, sleep_event(3.5))
        detail = self.assert_pass(s, "gap", SEG)
        self.assertRegex(detail, r"2 個睡眠邊界", "說明應寫出略過幾個邊界")
        # 相差 < 0.5 秒也算同一個段落
        self.assert_pass(self.with_sleep(self.gap_base, sleep_event(3.9)), "gap", SEG)
        # 只豁免睡眠邊界與它之後的那一個：再下一個邊界空隙約 1 秒照判 FAIL
        s = self.with_sleep(self.gap_base, sleep_event(3.5))
        self.move_segment(s, 3, 1.0)
        detail = self.assert_fail(s, "gap", SEG)
        self.assertNotIn("與實測不符", detail)
        # gapStats.max 仍以全部邊界核對：只寫沒有豁免的邊界的最大值 → 與實測不符
        s = self.with_sleep(self.gap_base, sleep_event(3.5))
        self.edit_json(self.tracks(s) / "manifest.json", lambda d: d["gapStats"].update(max=0.01))
        self.assertIn("與實測不符", self.assert_fail(s, "gap", SEG))

        # segment_cadence：睡眠邊界略過；其他邊界照判
        detail = self.assert_pass(self.with_sleep(self.cadence_base, sleep_event(90.0, t=89.9)), "segment_cadence", SEG)
        self.assertRegex(detail, r"1 個睡眠", "說明應寫出略過幾個邊界")
        s = self.with_sleep(self.cadence_base, sleep_event(90.0, t=89.9))
        self.move_segment(s, 3, -15.0)     # 睡眠段落之後的換段間隔 45 秒：segment_cadence 不豁免
        self.assertIn("seg-0004.mov", self.assert_fail(s, "segment_cadence", SEG))

    # C-4.1.16
    def test_no_sleep_still_fails(self):
        cases = {
            "沒有 sleepEvents 鍵": (None, None),
            "sleepEvents 是空陣列": ([], []),
            "segmentStartedAt 差 0.5 秒": ([sleep_event(4.0)], [sleep_event(90.5, t=89.9)]),
            "segmentStartedAt 為 null": ([sleep_event(None)], [sleep_event(None, t=89.9)]),
        }
        for label, (gap_events, cadence_events) in cases.items():
            for name, base, events in (("gap", self.gap_base, gap_events),
                                       ("segment_cadence", self.cadence_base, cadence_events)):
                with self.subTest(case=label, check=name):
                    s = self.copy(base) if events is None else self.with_sleep(base, *events)
                    self.assertNotIn("睡眠", self.assert_fail(s, name, SEG))
        # 不豁免的那一筆不影響其他筆：另一筆照 C-4.1.15 豁免
        with self.subTest(case="null 與有效的紀錄並存"):
            self.assert_pass(self.with_sleep(self.gap_base, sleep_event(3.5), sleep_event(None, t=10.0)), "gap", SEG)
            self.assert_pass(self.with_sleep(self.cadence_base, sleep_event(90.0, t=89.9), sleep_event(None, t=165.0)),
                             "segment_cadence", SEG)


if __name__ == "__main__":
    unittest.main()
