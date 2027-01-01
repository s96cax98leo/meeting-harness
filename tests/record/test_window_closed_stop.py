"""錄製中會議視窗被關掉＝一般停止（meeting-record spec §6 第 161 條）。

只看程式形狀；實際關視窗要在 macOS 上錄一次才驗得到。
"""
import re
import unittest

from tests.record import test_r2_static as r2

STOP = r2.CAPTURE / "RecordingSession+Stop.swift"


def read(path):
    return path.read_text(encoding="utf-8")


class WindowClosedStop(unittest.TestCase):
    def setUp(self):
        m = re.search(r"didStopWithError error: Error\)\s*\{(.*?)\n    \}", read(r2.RECORDING_SESSION), re.S)
        self.assertIsNotNone(m, "找不到 didStopWithError")
        self.body = m.group(1)

    def test_normal_stop_before_forced(self):
        at = self.body.find("isCapturedWindowClosed(error, windowID: self.window.windowID)")
        self.assertGreaterEqual(at, 0, "didStopWithError 應判斷要錄的視窗是不是已經關掉")
        self.assertLess(at, self.body.find("self.forced"), "應在設定 forced（結束碼 5）之前判斷")
        branch = self.body[at:self.body.find("return", at)]
        self.assertIn("self.stopForClosedWindow()", branch)
        self.assertNotIn("hadError", branch)

    def test_needs_error_code_and_missing_window(self):
        m = re.search(r"func isCapturedWindowClosed\(.*?\n\}", read(STOP), re.S)
        self.assertIsNotNone(m, "找不到 isCapturedWindowClosed")
        code = m.group(0)
        self.assertIn("SCStreamErrorDomain", code)
        self.assertIn("SCStreamError.Code.noCaptureSource", code, "其他串流錯誤仍是中斷")
        self.assertIn(".optionIncludingWindow", code, "視窗還在時仍是中斷，所以要實際查視窗")

    def test_stop_notifies_user(self):
        m = re.search(r"func stopForClosedWindow\(\)\s*\{(.*?)\n    \}", read(STOP), re.S)
        self.assertIsNotNone(m, "找不到 stopForClosedWindow")
        code = m.group(1)
        self.assertIn("requestStop()", code)
        self.assertIn("Notifier.post(", code, "會議可能還在進行，要立刻告訴使用者錄音停了")
        self.assertRegex(code, r"guard !stopping", "已經在停止時關視窗，不重複通知")
        for word in ("forced =", "hadError"):
            self.assertNotIn(word, code)


if __name__ == "__main__":
    unittest.main()
