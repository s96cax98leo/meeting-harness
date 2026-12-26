"""recorder-fixes：收尾的 gapStats 只算相鄰段落（specs/recorder-fixes/sub/capture/spec.md C-4.1.14）。

合成素材只在 TMPDIR；錄製器一律替身，不開真的 app。
"""
import json
import unittest

from tests.record import _media as m
from tests.record._helpers import Sandbox

SEG = dict(dur=2.0, w=160, h=120)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


class RFCaptureFinalize(unittest.TestCase):
    def finish(self, sb, sess):
        r = sb.meeting("record", "finish", sess, timeout=300)
        self.assertEqual(r.returncode, 0, f"record finish 應回 0\nstdout:{r.stdout}\nstderr:{r.stderr}")
        return read_json(sess / "錄音" / "tracks" / "manifest.json")

    @staticmethod
    def drop_audio(sess, index):
        """把 seg-<index> 換成沒有任何聲音的段落（只留影片軌）。"""
        seg = sess / "錄音" / "tracks" / f"seg-{index:04d}.mov"
        tmp = seg.with_name("tmp.mov")
        m.ff("-i", seg, "-map", "0:v:0", "-c", "copy", tmp)
        tmp.replace(seg)

    def assert_gaps(self, got, want, msg):
        self.assertEqual(len(got), len(want), f"{msg}：boundaries {got}，預期 {want}")
        for g, w in zip(got, want):
            self.assertAlmostEqual(g, w, delta=0.002, msg=f"{msg}：boundaries {got}，預期 {want}")

    # C-4.1.14：第 2 段沒有聲音長度 → 1→2、3→4 算得出空隙；2→3 不算，也不得把 1 與 3 當成相鄰
    def test_silent_segment_not_bridged(self):
        sb = Sandbox(self)
        sess = m.make_record_session(sb.root, [SEG] * 4)
        self.drop_audio(sess, 2)
        mf = self.finish(sb, sess)
        recs, gs = mf["segments"], mf["gapStats"]
        self.assertIsNone(recs[1]["audioDuration"], "前提：第 2 段沒有聲音長度")
        want = [recs[k + 1]["startedAt"] - recs[k]["startedAt"] - recs[k]["audioDuration"] for k in (0, 2)]
        self.assert_gaps(gs["boundaries"], want, "沒有聲音的段落前後兩段不得當成相鄰")
        self.assertAlmostEqual(gs["max"], max(want), delta=0.002, msg="max 由剩下的邊界算")
        self.assertAlmostEqual(gs["total"], sum(want), delta=0.003, msg="total 由剩下的邊界算")

    # C-4.1.14：其他場次的 gapStats 與修改前相同（含暫停邊界；迴歸守門，修改前後都要綠）
    def test_other_gaps_unchanged(self):
        sb = Sandbox(self)
        sess = m.make_record_session(sb.root, [SEG] * 3)
        tracks = sess / "錄音" / "tracks"
        mf = read_json(tracks / "manifest.json")
        shift = 30.0 - mf["segments"][2]["startedAt"]
        for key in ("requestedAt", "startedAt", "finishedAt"):
            mf["segments"][2][key] = round(mf["segments"][2][key] + shift, 3)
        (tracks / "manifest.json").write_text(json.dumps(mf, ensure_ascii=False), encoding="utf-8")
        meta = read_json(tracks / "record.meta.json")
        meta["pauseEvents"] = m.pause_events([(4.0, "pause"), (30.0, "resume")], 0.0)
        (tracks / "record.meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
        mf = self.finish(sb, sess)
        recs, gs = mf["segments"], mf["gapStats"]
        want = [recs[k + 1]["startedAt"] - recs[k]["startedAt"] - recs[k]["audioDuration"] for k in range(2)]
        want[1] -= 26.0     # 暫停邊界扣暫停長度（MR §3.11）
        self.assert_gaps(gs["boundaries"], want, "每段都有聲音時照原公式")
        self.assertAlmostEqual(gs["max"], max(want), delta=0.002)
        self.assertAlmostEqual(gs["total"], sum(want), delta=0.003)
        self.assertAlmostEqual(gs["pausedTotal"], 26.0, delta=0.001)
        self.assertEqual(gs["wallClock"], recs[-1]["finishedAt"], "wallClock 不變")


if __name__ == "__main__":
    unittest.main()
