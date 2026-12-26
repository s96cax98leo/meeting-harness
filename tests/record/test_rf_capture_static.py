"""recorder-fixes 的 capture 子計劃：Sources/Capture/ 實作形狀的靜態檢查（specs/recorder-fixes/sub/capture/spec.md §4）。

判斷本身由 Swift 測試 RFCaptureTests.swift 涵蓋；這裡只查「有沒有接上、接在哪裡」。類別依擁有者分開（capture plan §3）：
SleepStatic、StartGateStatic、SilenceStatic＝capture-session；PreflightTextStatic、ProbeStatic、AudibleStatic＝capture-preflight。
檔案不存在一律判 FAIL，不得跳過；失敗訊息不印整段原始碼。
"""
import re
import unittest

from tests.record import test_r2_static as r2
from tests.record import test_static_rules as sr

CAPTURE = r2.CAPTURE
CORE = sr.SOURCES / "Core"
SESSION = r2.RECORDING_SESSION
SLEEP = CAPTURE / "RecordingSession+Sleep.swift"
MONITOR = CAPTURE / "RecordingSession+Monitor.swift"
STOP = CAPTURE / "RecordingSession+Stop.swift"
PREFLIGHT_RUNNER = CAPTURE / "PreflightRunner.swift"
WINDOW_SOURCE = CAPTURE / "WindowSource.swift"
AUDIO_PROCESSES = CAPTURE / "AudioProcesses.swift"
DETECTORS = CORE / "Detectors.swift"
RECORDS = CORE / "Records.swift"


def session_files():
    return sorted(CAPTURE.glob("RecordingSession*.swift"))


def closing(masked, open_i, pair="{}"):
    """masked[open_i] 是左括號；回傳配對右括號的位置（找不到回結尾）。"""
    depth = 0
    for i in range(open_i, len(masked)):
        if masked[i] == pair[0]:
            depth += 1
        elif masked[i] == pair[1]:
            depth -= 1
            if depth == 0:
                return i
    return len(masked)


def call_text(src, pos):
    """從 pos 起第一個「(」到配對的「)」（含）。"""
    masked = sr.blank_swift_strings(src)
    i = masked.index("(", pos)
    return src[i:closing(masked, i, "()") + 1]


def blocks_after(src, pattern):
    """每個符合 pattern（以「{」結尾）的區塊內容。"""
    masked = sr.blank_swift_strings(src)
    return [src[m.end():closing(masked, m.end() - 1)] for m in re.finditer(pattern, masked)]


def enclosing_headers(body, pos):
    """body（以函式的「{」開頭）中包住 pos 的各層「{」之前的程式片段，不含函式本身那一層。"""
    masked = sr.blank_swift_strings(body)
    stack = []
    for i in range(pos):
        if masked[i] == "{":
            stack.append(i)
        elif masked[i] == "}" and stack:
            stack.pop()
    return [re.split(r"[;{}\n]", masked[:i])[-1] for i in stack[1:]]


def reachable(funcs, name):
    """函式 name 的本體，加上它直接或間接呼叫、而且定義在 funcs 裡的函式本體。"""
    seen, todo, out = set(), [name], []
    while todo:
        n = todo.pop()
        if n in seen:
            continue
        seen.add(n)
        for b in funcs.get(n, []):
            out.append(b)
            todo += [c for c in re.findall(r"\b([A-Za-z_]\w*)\s*\(", b) if c in funcs]
    return "\n".join(out)


class RFStatic(unittest.TestCase):
    def assert_has(self, needle, hay, msg):
        self.assertTrue(needle in hay, f"{msg}（找不到 {needle!r}）")

    def assert_hasnt(self, needle, hay, msg):
        self.assertFalse(needle in hay, f"{msg}（不得有 {needle!r}）")

    def assert_re(self, text, pattern, msg):
        self.assertTrue(re.search(pattern, text), f"{msg}（應符合 /{pattern}/）")

    def assert_no_re(self, text, pattern, msg):
        self.assertFalse(re.search(pattern, text), f"{msg}（不得符合 /{pattern}/）")

    def session_code(self):
        self.assertTrue(session_files(), "找不到 RecordingSession*.swift")
        return "\n".join(r2.code(self, p) for p in session_files())

    def alert_seconds(self):
        """Core 的 silenceAlertSeconds（整個 Sources/ 恰一處定義）。"""
        defs = []
        for p in sr.swift_sources():
            src = sr.strip_swift_comments(p.read_text(encoding="utf-8"))
            defs += [(p, float(v)) for v in
                     re.findall(r"\b(?:let|var)\s+silenceAlertSeconds\s*(?::\s*Double\s*)?=\s*([0-9.]+)", src)]
        self.assertEqual([(r2.rel(p), v) for p, v in defs], [(r2.rel(DETECTORS), 180.0)],
                         "silenceAlertSeconds 應只在 Core/Detectors.swift 定義一次，值為 180")
        return defs[0][1]


def with_write_audio(blocks, funcs):
    """聲音的區塊把判斷與寫檔放在 writeAudio（C-4.1.21：先留著的聲音晚點也走同一段）：在呼叫處展開它的本體再檢查。"""
    out = []
    for b in blocks:
        at = b.find("writeAudio(")
        out.append(b if at < 0 else b[:at] + "\n".join(funcs.get("writeAudio", [])) + b[at:])
    return out


class SleepStatic(RFStatic):
    # C-4.1.9
    def test_notice_sleep_called(self):
        session = r2.code(self, SESSION)
        callback = r2.body(self, session, "stream", must="ingest(", where=SESSION.name)
        blocks = [b for b in with_write_audio(blocks_after(callback, r"\bq\.async\s*\{"), sr.swift_functions(session)) if "ingest(" in b]
        self.assertGreaterEqual(len(blocks), 2, "sample 回呼應在 q 上處理畫面與聲音兩條路")
        for b in blocks:
            r2.assert_in_order(self, b, ["noticeSleep(", "ingest("], "sample 回呼在 q 上的區塊")
        levels = r2.body(self, r2.code(self, MONITOR), "closeLevels", where=MONITOR.name)
        self.assert_has("noticeSleep(", levels, "closeLevels 應呼叫 noticeSleep")
        notice = r2.body(self, r2.code(self, SLEEP), "noticeSleep", where=SLEEP.name)
        for clock in ("mach_continuous_time", "mach_absolute_time"):
            self.assert_has(clock, notice, "noticeSleep 應同時使用兩個時鐘")

    # C-4.1.18
    def test_sleep_logged_on_detect(self):
        notice = r2.body(self, r2.code(self, SLEEP), "noticeSleep", where=SLEEP.name)
        r2.assert_in_order(self, notice, ["電腦睡眠約", ".wake(at:"], "noticeSleep 本體（先寫 log 再送 .wake）")
        at = notice.rfind("log.line(", 0, notice.find("電腦睡眠約"))
        self.assertGreaterEqual(at, 0, "「電腦睡眠約 N 秒」應寫進 log.line(")
        line = call_text(notice, at)
        self.assert_has("電腦睡眠約", line, "「電腦睡眠約 N 秒」應寫進 log.line(")
        self.assertGreaterEqual(line.count("\\("), 2, "log 應含睡眠秒數與發現時刻 D")
        state = r"\b(?:paused|resumePending|stopping)\b"
        for header in enclosing_headers(notice, at):
            self.assert_no_re(header, state, "暫停中、停止中也要寫 log，不得放在狀態判斷裡")
        for guard in re.findall(r"\bguard\b[^{}]*\belse\b", notice[:at]):
            self.assert_no_re(guard, state, "暫停中、停止中也要寫 log，不得先以 guard 離開")
        # 暫停中與停止中只寫 log：記帳之前要看這兩個狀態
        self.assert_has(".add(at:", notice, "noticeSleep 應把睡眠記進 SleepLedger")
        for word in (r"\bpaused\b", r"\bstopping\b"):
            self.assert_re(notice[:notice.find(".add(at:")], word, "記進 SleepLedger 之前應排除暫停中與停止中")

    # C-4.1.10
    def test_sleep_notification(self):
        opened = r2.body(self, r2.code(self, SESSION), "startNewSegment", where=SESSION.name)
        r2.assert_in_order(self, opened, ["openSegment(", "take(segmentStartedAt:"], "startNewSegment 本體（段落開成功後才記）")
        at = opened.find("take(segmentStartedAt:")
        self.assertEqual(enclosing_headers(opened, at), [], "take(segmentStartedAt: 不得放在條件區塊裡：每一種換段原因都要呼叫")
        self.assert_no_re(opened[opened.rfind("\n", 0, at):opened.find("\n", at)], r"\breason\b", "不得依換段原因決定要不要記")
        for guard in re.findall(r"\bguard\b[^{}]*\belse\b", opened[:at]):
            self.assert_no_re(guard, r"\breason\b", "不得依換段原因提早離開")
        code = self.session_code()
        self.assertEqual(code.count("take(segmentStartedAt:"), 1, "只有 startNewSegment 一處取用，才會恰寫一筆")
        self.assert_re(code, r"sleepEvents\s*=|sleepEvents[?!]?\.append\(", "應寫進 meta.sleepEvents")
        self.assert_has("sleepNotificationText(", code, "通知文字應取自 Core 的 sleepNotificationText")
        for p in session_files():
            for name, bodies in sr.swift_functions(r2.code(self, p)).items():
                for b in bodies:
                    if "sleepNotificationText(" in b:
                        for bad in ("ctx.session", "window.title", "meta.window", "lastPathComponent"):
                            self.assert_hasnt(bad, b, f"{name}：睡眠通知不得含場次名、視窗標題、路徑")

    # C-4.1.19
    def test_ledger_flushed_at_stop(self):
        drain = r2.body(self, r2.code(self, STOP), "drainWriters", where=STOP.name)
        self.assert_has("takeAtStop(", drain, "drainWriters 應補記還沒寫進 sleepEvents 的睡眠")
        self.assert_re(drain[:drain.find("takeAtStop(")], r"\bdiscarding\b", "捨棄這次錄製時不補、不通知")
        self.assertEqual(self.session_code().count("takeAtStop("), 1, "只有 drainWriters 一處補記，才會恰寫一筆")

    # C-4.1.11
    def test_no_new_warning_kind(self):
        m = re.search(r"enum WarningKind\b[^{]*\{(.*?)\n\s*(?:///|var isAlert)", RECORDS.read_text(encoding="utf-8"), re.S)
        self.assertIsNotNone(m, "找不到 enum WarningKind")
        cases = re.sub(r"//[^\n]*|\bcase\b|\s", "", m.group(1)).split(",")
        self.assertEqual(len(cases), 8, f"WarningKind 應維持 8 個 case：{cases}")
        sleep = r2.code(self, SLEEP)
        self.assert_no_re(sleep, r"\bwarn\(", "睡眠不得寫進 warnings")
        self.assert_no_re(sleep, r"\bwarnings\b", "睡眠不得寫進 warnings")

    # C-4.1.11
    def test_notifier_off_queue(self):
        sleep = r2.code(self, SLEEP)
        posts = 0
        for name, bodies in sr.swift_functions(sleep).items():
            for b in bodies:
                for m in re.finditer(r"\bNotifier\.post\(", b):
                    posts += 1
                    self.assertTrue(any(re.search(r"DispatchQueue\.global\(.*\)\.async|\bTask\.detached\b", h)
                                        for h in enclosing_headers(b, m.start())),
                                    f"{name}：Notifier.post( 最多等 3 秒，應包在 DispatchQueue.global(…).async 裡")
        self.assertGreaterEqual(posts, 1, f"{SLEEP.name} 應發睡眠通知")
        for path, name in ((SESSION, "startNewSegment"), (STOP, "drainWriters")):
            self.assert_hasnt("Notifier.post(", r2.body(self, r2.code(self, path), name, where=path.name),
                              f"{name} 在 q 上執行，不得直接發通知")

    # C-4.1.12（並核對補正有接上：C-4.1.6、C-4.1.8）
    def test_audio_resume_logged(self):
        bodies = [b for bs in sr.swift_functions(r2.code(self, SLEEP)).values() for b in bs if "剩餘" in b and "log.line(" in b]
        self.assertTrue(bodies, f"{SLEEP.name} 應有一個函式寫醒後每一路第一個聲音的 log（含「剩餘」落後）")
        for word in ("系統聲音", "麥克風", "醒後", "落後", "補正"):
            self.assertTrue(any(word in b for b in bodies), f"醒後聲音的 log 應寫出「{word}」")
        self.assertTrue(any("%.3f" in b for b in bodies), "秒數應為小數 3 位")
        code = self.session_code()
        self.assert_re(code, r"\.offset\(", "應以 AudioLagCorrector.offset 算出要補的秒數")
        self.assert_has("retimedAudioSample(", code, "落後時應以 retimedAudioSample 補正時間戳")

    # C-4.1.18、C-4.1.19：一醒來就停止時，睡眠發生在停止之前，要先記帳
    def test_notice_sleep_before_stopping(self):
        stop = r2.body(self, r2.code(self, SESSION), "requestStop", where=SESSION.name)
        sets = [m.start() for m in re.finditer(r"\bstopping\s*=\s*true\b", stop)]
        self.assertEqual(len(sets), 1, "requestStop 應恰一處設定 stopping = true")
        calls = [m.start() for m in re.finditer(r"\bnoticeSleep\(\)", stop[:sets[0]])]
        self.assertTrue(calls, "stopping = true 之前應先呼叫 noticeSleep()")
        self.assertEqual(enclosing_headers(stop, calls[-1]), [], "noticeSleep() 不得放在條件區塊裡：每一種停止來源都要檢查")
        self.assertEqual(len(re.findall(r"\bstopping\s*=\s*true\b", self.session_code())), 1,
                         "不得有別處繞過 requestStop 直接設定 stopping")

    # C-4.1.18；暫停中睡過，繼續之後聲音一樣可能落後（C-4.1.6）
    def test_paused_sleep_rechecks_audio_only(self):
        notice = r2.body(self, r2.code(self, SLEEP), "noticeSleep", where=SLEEP.name)
        leave = [m for m in re.finditer(r"\bguard\b([^{}]*)\belse\s*\{\s*return\s*\}", notice)
                 if re.search(r"!\s*(?:self\.)?gate\.paused\b", m.group(1))]
        self.assertEqual(len(leave), 1, "noticeSleep 應有恰一個 guard 在暫停中離開")
        self.assert_no_re(leave[0].group(1), r"\|\|", "暫停中、停止中任一成立都要離開")
        before, after = notice[:leave[0].start()], notice[leave[0].end():]
        wake = re.search(r"\baudioLag\.wake\(at:", before)
        self.assertIsNotNone(wake, "暫停中也要重新檢查聲音時間戳：audioLag.wake(at: 應在離開之前")
        self.assertEqual(enclosing_headers(notice, wake.start()), [], "audioLag.wake(at: 不得放在條件區塊裡")
        for call, what in ((".add(at:", "記帳"), (".wake(at: host))", "換段")):
            self.assert_has(call, after, f"沒有暫停時才{what}")
        for bad, what in ((r"\bsleepLedger\b", "記帳"), (r"\bdispatch\(", "換段"),
                          (r"\brecordSleepEvent\(|\bsleepEvents\b", "寫紀錄"), (r"\bNotifier\b|\bsleepNotificationText\(", "通知")):
            self.assert_no_re(before, bad, f"暫停中不得{what}")
        # 暫停中的 sample 也要經過補正，檢查才會真的發生
        session = r2.code(self, SESSION)
        audio = [b for b in with_write_audio(blocks_after(r2.body(self, session, "stream", must="ingest(", where=SESSION.name),
                                                          r"\bq\.async\s*\{"), sr.swift_functions(session)) if "onAudio(" in b]
        self.assertEqual(len(audio), 1, "聲音應只有一條處理路徑")
        r2.assert_in_order(self, audio[0], ["noticeSleep(", "correctedAudio(", "ingest("], "聲音回呼在 q 上的區塊")
        self.assert_no_re(audio[0][:audio[0].find("correctedAudio(")], r"\bpaused\b|\bgate\b", "補正之前不得因暫停而離開")
        corrected = r2.body(self, r2.code(self, SLEEP), "correctedAudio", where=SLEEP.name)
        self.assert_no_re(corrected, r"\bpaused\b|\bgate\b", "補正不得因暫停而略過")


    # C-4.1.21：先留著的聲音在每一個可能不再有下一個聲音的地方都要寫出來，而且要在狀態改變之前
    def test_held_audio_released(self):
        session, sleep = r2.code(self, SESSION), r2.code(self, SLEEP)
        r2.assert_in_order(self, r2.body(self, sleep, "noticeSleep", where=SLEEP.name),
                           ["releaseHeldAudio()", "audioLag.wake(at:", "audioHold.wake(at:", ".wake(at: host))"], "又睡一次")
        r2.assert_in_order(self, r2.body(self, session, "pauseRecording", where=SESSION.name),
                           ["releaseHeldAudio()", "maxEnd", "scheduler.handle(.pause)"], "暫停")
        r2.assert_in_order(self, r2.body(self, r2.code(self, STOP), "drainWriters", where=STOP.name),
                           ["releaseHeldAudio()", "scheduler.handle(.stop)"], "停止")
        self.assert_has("releaseHeldAudio(expiredAt:", r2.body(self, r2.code(self, MONITOR), "closeLevels", where=MONITOR.name),
                        "不再有聲音時，由計時器在到上限後寫出")
        self.assert_has("writeAudio(", r2.body(self, sleep, "releaseHeldAudio", where=SLEEP.name), "與平時走同一段寫檔")


class StartGateStatic(RFStatic):
    GATE = r"\bstream\s*[!=]==\s*(?:self\.)?(\w+)"
    GATE_REV = r"(?:self\.)?\b(\w+)\s*[!=]==\s*stream\b"

    def gate(self, text, where):
        """找出「送來的 stream 是不是採用中的那一條」的比較；回傳（位置, 採用中的變數名）。"""
        m = re.search(self.GATE, text) or re.search(self.GATE_REV, text)
        self.assertIsNotNone(m, f"{where} 應先以 === 比對採用中的 stream")
        self.assertNotEqual(m.group(1), "stream", f"{where}：self.stream 在 startCapture() 之前就設定，不能當成採用中的 stream")
        return m.start(), m.group(1)

    def callback_blocks(self):
        code = r2.code(self, SESSION)
        callback = r2.body(self, code, "stream", must="ingest(", where=SESSION.name)
        return [b for b in with_write_audio(blocks_after(callback, r"\bq\.async\s*\{"), sr.swift_functions(code)) if "ingest(" in b]

    def accept_code(self, name):
        """start() 裡最後一個 startCapture() 之後、寫「● 開始錄製」之前的程式，加上它呼叫的函式本體。"""
        code = r2.code(self, SESSION)
        start = r2.body(self, code, "start", must="startCapture()", where=SESSION.name)
        last = [m.end() for m in re.finditer(r"\btry await [\w.!]+\.startCapture\(\)", start)][-1]
        end = start.find("● 開始錄製")
        self.assertGreater(end, last, "start() 應在 startCapture() 成功後寫「● 開始錄製」")
        funcs = sr.swift_functions(self.session_code())
        assign = r"(?<![\w.])(?:self\.)?" + re.escape(name) + r"\s*=(?!=)"

        def with_calls(text):
            # stream／start／fail 等既有函式不展開，只看直接呼叫的函式
            called = [c for c in re.findall(r"\b([A-Za-z_]\w*)\s*\(", text) if c in funcs and c not in ("stream", "start")]
            return text + "\n" + "\n".join(b for c in called for b in funcs[c])
        return with_calls(start[last:end]), with_calls(start[:last]), assign

    # C-4.2.1
    def test_samples_gated(self):
        blocks = self.callback_blocks()
        self.assertGreaterEqual(len(blocks), 2, "sample 回呼應在 q 上處理畫面與聲音兩條路")
        for b in blocks:
            at, _ = self.gate(b, "sample 回呼在 q 上的區塊")
            for call in ("onScreen(", "onAudio(", "ingest("):
                if call in b:
                    self.assertLess(at, b.find(call), f"{call} 之前就要略過沒被採用的 stream")
            self.assert_re(b[at:], r"\breturn\b", "沒被採用的 stream 送來的 sample 應略過")

    # C-4.2.2（自動檢查只看程式形狀；實際失敗要實機）
    def test_accept_after_start_capture(self):
        _, name = self.gate(self.callback_blocks()[0], "sample 回呼在 q 上的區塊")
        self.assert_re(self.session_code(), r"\bvar\s+" + name + r"\s*:\s*SCStream\?", "採用中的 stream 一開始應為 nil")
        accept, before, assign = self.accept_code(name)
        self.assert_re(accept, assign, "startCapture() 成功後、寫「● 開始錄製」之前應設定採用中的 stream")
        self.assert_no_re(before, assign + r"(?!\s*nil\b)", "startCapture() 成功之前不得設定採用中的 stream")

    # C-4.2.3
    def test_did_stop_gated(self):
        code = r2.code(self, SESSION)
        m = re.search(r"didStopWithError error: Error\)\s*\{(.*?)\n    \}", code, re.S)
        self.assertIsNotNone(m, "找不到 didStopWithError")
        body = m.group(1)
        at, name = self.gate(body, "didStopWithError")
        flow = body.find("isUserStoppedStream(error)")
        self.assertLess(at, flow, "先判斷是不是採用中的 stream，再走原本的中斷流程")
        branch = body[at:flow]
        self.assert_has("log.line(", branch, "還沒被採用的 stream 中斷時應寫 log")
        self.assert_re(branch, r"\breturn\b", "還沒被採用的 stream 中斷時不進停止流程")
        self.assert_hasnt("requestStop(", branch, "還沒被採用的 stream 中斷時不進停止流程")
        kept = re.search(r"(?<!let )(?<!var )(?<![\w.])(?:self\.)?(?!self\b)(\w+)(?:(?:\[[^\]]*\])?\s*=(?!=)|\.append\()", branch)
        self.assertIsNotNone(kept, "應記下這次中斷，採用時才能補走流程")
        accept, _, _ = self.accept_code(name)
        self.assert_re(accept, r"\b" + kept.group(1) + r"\b", "採用時應檢查這條 stream 是否已經中斷")
        self.assert_re(accept, r"didStopWithError:|requestStop\(", "採用時應補走原本的中斷流程")

    def early_frame(self):
        """採用前保留畫面的變數名，與畫面回呼裡「沒被採用」那個分支的內容。"""
        code = r2.code(self, SESSION)
        m = re.search(r"\bvar\s+(\w+)\s*:\s*\(\s*stream:\s*SCStream\s*,\s*sample:\s*CMSampleBuffer\s*\)\?", code)
        self.assertIsNotNone(m, "應有一個變數保留採用前最後一個畫面，連同它來自哪一條 stream")
        screen = [b for b in self.callback_blocks() if "onScreen(" in b]
        self.assertEqual(len(screen), 1, "畫面應只有一條處理路徑")
        branch = re.search(r"\bguard\s+stream\s*===\s*(?:self\.)?\w+\s+else\s*\{(.*?)\n\s*return\b", screen[0], re.S)
        self.assertIsNotNone(branch, "沒被採用的 stream 應在 guard 的 else 分支處理後離開")
        return code, m.group(1), branch.group(1)

    # ADR adr-rf-failed-start〈後果〉實作時補充：採用前最後一個完整畫面
    def test_early_frame_kept_and_written(self):
        code, name, branch = self.early_frame()
        self.assert_re(branch, r"\bif\b[^{}]*\bwritable\b[^{}]*\{\s*(?:self\.)?" + name + r"\s*=\s*\(\s*stream\s*,\s*sb\s*\)",
                       "只保留完整（可寫入）的畫面，後到的蓋掉先到的")
        self.assert_no_re(branch, name + r"\s*==\s*nil", "要留最後一個，不是第一個")
        self.assert_re(code, r"\blet\s+writable\s*=\s*st\s*==\s*\.complete\b", "writable 應只含 complete 的畫面")
        adopt = r2.body(self, code, "adoptStream", where=SESSION.name)
        self.assert_re(adopt, r"\b" + name + r"\b[^\n]*\.stream\s*===", "只寫採用的那一條 stream 送來的畫面")
        self.assert_re(adopt, r"\b" + name + r"\s*=\s*nil\b", "採用後應清掉保留的畫面")
        r2.assert_in_order(self, adopt, ["CMClockGetHostTimeClock()", "retimedVideoSample(", "ingest("], "adoptStream 本體")
        clock = re.search(r"\blet\s+(\w+)\s*=\s*CMClockGetTime\(CMClockGetHostTimeClock\(\)\)", adopt)
        self.assertIsNotNone(clock, "應以採用當下的時間重新打戳")
        now = clock.group(1)
        self.assert_re(call_text(adopt, adopt.find("retimedVideoSample(")), r"\bpts:\s*" + now + r"\b", "重新打戳應用採用當下的時間")
        write = call_text(adopt, adopt.find("ingest("))
        self.assert_re(write, r"\btrack:\s*\.video\b", "應寫進影片軌")
        self.assert_re(write, r"\bstart:\s*" + now + r"\s*,\s*end:\s*" + now + r"\b", "寫入的時間應與重新打戳的時間相同")

    # C-4.2.2：採用前只留在記憶體；開錄失敗時不得建檔
    def test_no_file_before_adopt(self):
        code, name, branch = self.early_frame()
        # write( 只指寫進段落的那個函式，不含寫 pid 檔的 .write(to:
        opens = r"(?<![\w.])(?:self\.)?(?:ingest|startNewSegment|openSegment|write|dispatch|SegmentWriter)\("
        self.assert_no_re(branch, opens, "採用前的畫面不得寫檔")
        _, before, _ = self.accept_code("activeStream")
        self.assert_no_re(before, opens, "startCapture() 成功之前（含兩次都失敗）不得開段")
        fail = r2.body(self, code, "fail", must="exit(", where=SESSION.name)
        self.assert_no_re(fail, opens + r"|\b" + name + r"\b", "開錄失敗時不得寫出保留的畫面")
        start = r2.body(self, code, "start", must="startCapture()", where=SESSION.name)
        failed = blocks_after(start, r"\bcatch\s*\{")
        self.assertTrue(any("startCapture 失敗" in b and re.search(r"\bfail\(code:\s*5\b", b) for b in failed),
                        "第二次 startCapture() 失敗應以結束碼 5 離開")
        for b in failed:
            self.assert_no_re(b, opens + r"|\badoptStream\(", "startCapture() 失敗的分支不得採用 stream 或開段")
        self.assertEqual(len(re.findall(r"(?<!func )\badoptStream\(", self.session_code())), 1, "只有開錄成功後一處採用 stream")
        # 保留的畫面只有一處取用，建 writer 只有 openSegment 一處
        funcs = sr.swift_functions(code)
        users = sorted(n for n, bs in funcs.items() for b in bs if re.search(r"\b" + name + r"\b", b))
        self.assertEqual(users, ["adoptStream", "stream"], "保留的畫面只由回呼存入、由 adoptStream 取用")
        makers = sorted(n for n, bs in sr.swift_functions(self.session_code()).items() for b in bs if "SegmentWriter(" in b)
        self.assertEqual(makers, ["openSegment"], "只有 openSegment 建 writer")

    # C-4.2.3：採用時補走中斷流程後，start() 後半不得把停止蓋掉
    def test_stopping_not_overwritten_by_start(self):
        code = self.session_code()
        start = r2.body(self, r2.code(self, SESSION), "start", must="startCapture()", where=SESSION.name)
        leave = r"\s*guard\s+!\s*(?:self\.)?stopping\s+else\s*\{\s*return\s*\}"
        blocks = blocks_after(start, r"\bq\.sync\s*\{")
        recording = [b for b in blocks if re.search(r"\bphase\s*=\s*\.recording\b", b)]
        self.assertEqual(len(recording), 1, "start() 應有恰一個 q.sync 區塊寫「錄製中」")
        self.assertTrue(re.match(leave, recording[0]), "寫「錄製中」之前應先確認不在停止中")
        self.assert_has("controlEnabled = true", recording[0], "停止中也不得開放控制")
        self.assertEqual(len(re.findall(r"\bphase\s*=\s*\.recording\b", code)), 1, "不得有別處把狀態寫回「錄製中」")
        timers = [b for b in blocks if "repeating(" in b]
        self.assertTrue(timers, "start() 應在 q.sync 區塊裡啟動計時器")
        for b in timers:
            self.assertTrue(re.match(leave, b), "啟動計時器之前應先確認不在停止中")
        self.assertEqual(sum(b.count("repeating(") for b in timers), len(re.findall(r"(?<!func )\brepeating\(", code)),
                         "不得有別處啟動計時器")
        # 採用發生在兩個區塊之前，停止流程才會先排進 q
        self.assertLess(start.find("adoptStream("), start.find("phase = .recording"), "先採用、再寫「錄製中」")


class SilenceStatic(RFStatic):
    # C-4.3.1
    def test_single_source(self):
        self.alert_seconds()
        session = r2.code(self, SESSION)
        for name in ("sysSilence", "micSilence"):
            self.assert_re(session, r"\bvar\s+" + name + r"\s*(?::\s*SilenceAlarm\s*)?=\s*(?:SilenceAlarm|\.init)\(\s*"
                           r"thresholdDBFS:\s*-60\s*,\s*seconds:\s*silenceAlertSeconds\s*,\s*windowSeconds:\s*0\.5\s*\)",
                           f"{name} 應為使用 silenceAlertSeconds 的 SilenceAlarm")
        for p in sorted(CAPTURE.glob("*.swift")):
            code = r2.code(self, p)
            self.assert_no_re(code, r"\bseconds:\s*15\b", f"{p.name} 不得再有 15 秒的無聲偵測器")
            self.assert_no_re(code, r"\bSilenceDetector\(", f"{p.name} 應改用 SilenceAlarm")

    # C-4.3.5（只看 RecordingSession*.swift；PreflightRunner.swift 由 PreflightTextStatic 查）
    def test_no_15_seconds(self):
        self.assertTrue(session_files(), "找不到 RecordingSession*.swift")
        for p in session_files():
            self.assert_no_re(p.read_text(encoding="utf-8"), r"15\s*秒", f"{p.name} 不得再有「15 秒」（含註解）")
        self.assert_has("silenceAlertMessage(", self.session_code(), "告警文字應取自 silenceAlertMessage")

    # C-4.5.5
    def test_clear_written(self):
        code = self.session_code()
        for name in ("sysSilence", "micSilence"):
            self.assert_has(f"{name}.feed(dbfs:", code, "每個時段餵一次 SilenceAlarm")
        self.assert_re(code, r"\.cleared\b", "應處理 SilenceAlarm 的 .cleared")
        writers = [(n, b) for n, bs in sr.swift_functions(code).items() for b in bs if "clearingWarnings(" in b]
        self.assertTrue(writers, "應以 clearingWarnings 更新狀態檔")
        for name, b in writers:
            self.assert_has("status.update", b, f"{name} 應更新狀態檔")
            self.assert_has("log.line(", b, f"{name} 應寫一行 log")
        # 只有無聲告警會解除：更新的函式與呼叫它的地方不得出現其他種類的告警
        names = {"clearingWarnings"} | {n for n, _ in writers if n != "closeLevels"}
        text = "\n".join([b for _, b in writers] + [call_text(code, m.start()) for n in names
                                                    for m in re.finditer(r"(?<!func )\b" + n + r"\(", code)])
        for kind in ("silenceSystem", "silenceMic"):
            self.assert_re(text, r"\." + kind + r"\b", "兩路無聲告警都要能解除")
        self.assert_no_re(text, r"\.(?:black|suspended|diskLow|deviceChange|audioFormatChange|segmentWriteFailed)\b",
                          "其他種類的告警不得填 clearedAt")
        self.assert_no_re(code, r"\bclearedAt\s*[:=](?!=)", "clearedAt 只由 clearingWarnings 填")


class PreflightTextStatic(RFStatic):
    # C-4.3.5（只看 PreflightRunner.swift）
    def test_matches_constant(self):
        raw = PREFLIGHT_RUNNER.read_text(encoding="utf-8")
        self.assert_no_re(raw, r"15\s*秒", "PreflightRunner.swift 不得再有「15 秒」（含註解）")
        code = sr.strip_swift_comments(raw)
        want = f"{self.alert_seconds():g} 秒"
        self.assertEqual(want, "180 秒")
        for item, label in (("system_audio_rms", "第 5 項"), ("mic_rms", "第 6 項")):
            texts = [call_text(code, m.start()) for m in re.finditer(r"\bPreflightResult\(\s*item:\s*\." + item + r"\b", code)]
            warn = [t for t in texts if re.search(r"\bwarnOnly:\s*true", t)]
            self.assertTrue(warn, f"{label}應以 PreflightResult(…, warnOnly: true) 提示")
            for t in warn:
                self.assert_has(want, t, f"{label}的提示應含字串原文，數字等於 silenceAlertSeconds")


class ProbeStatic(RFStatic):
    def capture(self):
        funcs = sr.swift_functions(r2.code(self, PREFLIGHT_RUNNER))
        self.assertIn("capture", funcs, "兩段檢查共用的 ProbeMeter.capture 應仍在")
        return funcs, reachable(funcs, "capture")

    # C-4.4.2
    def test_retry_loop(self):
        funcs, code = self.capture()
        self.assert_has("probeRetryDelay(afterFailure:", code, "等待秒數與次數應取自 probeRetryDelay")
        self.assert_re(code, r"\bTask\.sleep\(", "重試前應等待")
        self.assert_has("userDeclined", code, "使用者拒絕權限的錯誤應不重試")
        loops = blocks_after(code, r"\b(?:while|for|repeat)\b[^{}\n]*\{")
        self.assertTrue(loops, "ProbeMeter.capture 應以迴圈重試")
        inside = [b + "\n" + "\n".join(reachable(funcs, c) for c in re.findall(r"\b([A-Za-z_]\w*)\s*\(", b)
                                       if c in funcs and c != "capture") for b in loops]
        self.assertTrue(any("SCStream(" in b and "startCapture()" in b for b in inside), "每次重試都要重建 stream 再 startCapture()")

    # C-4.4.3
    def test_error_code_logged(self):
        funcs, _ = self.capture()
        logs = [b for bs in funcs.values() for b in bs
                if "log.line(" in b and re.search(r"\.domain\b", b) and re.search(r"\.code\b", b)]
        self.assertTrue(logs, "每次失敗應寫一行 log，含 domain 與 code")
        self.assertTrue(any(re.search(r"第 ?\\\(", b) for b in logs), "log 應寫第幾次失敗")
        self.assertTrue(any("currentDevices()" in b and re.search(r"\.input\b", b) and re.search(r"\.output\b", b)
                            for b in logs), "log 應含輸入與輸出裝置名稱")


class AudibleStatic(RFStatic):
    # C-4.6.5
    def test_timeout_fallback(self):
        code = r2.code(self, AUDIO_PROCESSES)
        self.assert_has("audibleBundleIDs(", code, "應以 Core 的 audibleBundleIDs 對回 app")
        self.assert_re(code, r"(?i)\btimeout\w*\s*(?::\s*\w+\s*)?=\s*1(?:\.0)?\b|\w+timeout\w*\s*(?::\s*\w+\s*)?=\s*1(?:\.0)?\b"
                             r"|\.now\(\)\s*\+\s*1(?:\.0)?\b|\.seconds\(1(?:\.0)?\)", "查詢最多等 1 秒")
        self.assert_re(code, r"(?:return|\?\?|:|=)\s*(?:\[\]|Set(?:<String>)?\(\))", "查詢失敗或逾時應回空集合（照現有順序）")
        self.assert_no_re(code, r"\b(?:exit|die|fatalError|preconditionFailure)\(|\btry!", "查詢失敗不得改變結束碼")

    # C-4.6.5
    def test_read_only(self):
        code = r2.code(self, AUDIO_PROCESSES)
        for name in ("kAudioHardwarePropertyProcessObjectList", "kAudioProcessPropertyIsRunningOutput"):
            self.assert_has(name, code, "應以 Core Audio 查正在播放的程序")
        self.assert_no_re(code, r"\bAudioObjectSetPropertyData\b|\bAudioDevice(?:Start|Create\w*)\b|\bAudioHardwareCreate\w*|"
                                r"\bAudioObjectAddPropertyListener\w*|\bSCStream\w*|\bAVCapture\w*", "只讀，不寫音訊屬性、不錄音")
        # 錄製收音範圍不變：錄製程序不看誰在播放，仍只收目標視窗
        session = self.session_code()
        self.assert_no_re(session, r"(?i)audible", "錄製程序不得依正在播放的 app 改變收音範圍")
        self.assert_has("SCContentFilter(desktopIndependentWindow:", session, "錄製仍只收目標視窗")

    # C-4.6.6
    def test_single_listing(self):
        calls = []
        for p in sr.swift_sources():
            if p.parent.name != "Core":
                src = r2.code(self, p)
                calls += [(p.name, call_text(src, m.start())) for m in re.finditer(r"\bbuildWindowRows\(", src)]
        self.assertEqual([n for n, _ in calls], [WINDOW_SOURCE.name], "只有 WindowListing.rows 一處排序")
        self.assert_re(calls[0][1], r"\baudible:", "WindowListing.rows 應把正在播放的 app 交給 buildWindowRows")
        commands = r2.code(self, CAPTURE / "Commands.swift")
        windows = r2.body(self, commands, "cmdWindows", where="Commands.swift")
        self.assert_has("WindowListing.load(", windows, "windows（文字與 --json）應使用 WindowListing")
        self.assert_re(windows, r"\.rows\b", "windows（文字與 --json）應使用同一份 rows")
        self.assert_re(r2.code(self, r2.MENUBAR), r'\[\s*"windows"\s*,\s*"--json"', "選單「錄其他視窗」應讀 windows --json 的輸出")


if __name__ == "__main__":
    unittest.main()
