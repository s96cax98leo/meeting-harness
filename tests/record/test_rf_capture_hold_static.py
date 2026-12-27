"""recorder-fixes C-4.1.21 的回歸測試：先留著的聲音在停止、繼續、別路先開新段時的接線順序。

補 test_rf_capture_static.py 沒查到的幾處（那邊只查 drainWriters 與 correctedAudio）；只加不改。
"""
import re
import unittest

from tests.record import test_r2_static as r2
from tests.record import test_rf_capture_static as rf


class HeldAudioStatic(rf.RFStatic):
    def session_body(self, name):
        return r2.body(self, r2.code(self, rf.SESSION), name, where=rf.SESSION.name)

    # 停止點 E＝maxEnd：先定 E 才放出的話，起點不早於 E 的聲音會被 ingest 丟掉
    def test_released_before_stop_point(self):
        stop = self.session_body("requestStop")
        r2.assert_in_order(self, stop, ["releaseHeldAudio()", "stopping = true", "stopPoint = maxEnd"], "停止")
        headers = [h.strip() for h in rf.enclosing_headers(stop, stop.find("releaseHeldAudio()"))]
        self.assertIn(headers, ([], ["if !stopping"]), "第一次停止時一律要先寫出留著的聲音")

    # 暫停中送達的聲音要在還暫停時交給閘門丟棄，不得寫進繼續後的新段
    def test_released_before_resume(self):
        resume = self.session_body("resumeRecording")
        r2.assert_in_order(self, resume, ["releaseHeldAudio()", "dispatch(.resume)"], "繼續")
        self.assertEqual(rf.enclosing_headers(resume, resume.find("releaseHeldAudio()")), [], "放出不得放在條件區塊裡")

    # 影片先開新段時，排程器要知道還留著的聲音從哪裡開始
    def test_scheduler_knows_held_audio(self):
        r2.assert_in_order(self, self.session_body("ingest"),
                           ["heldAudioStart = audioHold.earliestStart", ".handle(event)"], "交給排程器")

    # 舊段收尾：留著的聲音放出前要等；睡醒後聲音還沒到時也等，但有上限
    def test_prev_timeout_waits_for_audio(self):
        src = rf.SESSION.with_name("RecordingSession+Segments.swift")
        wait = r2.body(self, r2.code(self, src), "schedulePrevTimeout", where=src.name)
        self.assertRegex(wait, r"audioHold\.earliestStart != nil\s*\|\| "
                               r"\(self\.scheduler\.prevAwaitsAudio && waited < wakePrevMaxSeconds\)")
        self.assertRegex(wait, r"waited: waited \+ 1\)")

    # 等聲音時又暫停或換段會有好幾個舊段：等待與寫檔失敗都要認得每一段，不能只認最近的 prev
    def test_every_old_segment_handled(self):
        src = rf.SESSION.with_name("RecordingSession+Segments.swift")
        text = r2.code(self, src)
        self.assertIn("if self.scheduler.isOld(p),", r2.body(self, text, "schedulePrevTimeout", where=src.name))
        self.assertIn("if tracked, scheduler.isOld(n) {", r2.body(self, text, "writerFailed", where=src.name))

    # 補正值在 settledAudio 算：暫停中也要算（C-4.1.6、C-4.1.18）
    def test_settled_audio_ignores_pause(self):
        settled = r2.body(self, r2.code(self, rf.SLEEP), "settledAudio", where=rf.SLEEP.name)
        self.assertRegex(settled, r"\baudioLag\.offset\(")
        self.assertIsNone(re.search(r"\bpaused\b|\bgate\b", settled), "算補正值不得因暫停而略過")

    # 晚到的聲音可能以新格式寫進舊段：交給 AVAssetWriter 之前要先轉成這段原本的格式，否則會變調
    def test_audio_format_matched_before_append(self):
        src = rf.CAPTURE / "SegmentWriter.swift"
        r2.assert_in_order(self, r2.body(self, r2.code(self, src), "append", where=src.name),
                           ["audioFormats[i].matched(", "inputs[i].append("], "寫檔")


if __name__ == "__main__":
    unittest.main()
