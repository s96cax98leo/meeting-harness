"""選單 app 實作形狀的靜態檢查（recorder-fixes sub/app spec §1 測試欄的 `static:`；Story A3、A4、B2、C1、C3）。

判斷本身由 Swift 測試 MSCoreTests.swift 的 testRF* 涵蓋；這裡只查 Trigger/ 有沒有接上、接在哪裡。
掃整個 Trigger/ 或 MenuBar*.swift，不綁函式放在哪一檔。檔案或函式不存在一律判 FAIL，不得跳過；失敗訊息不印整段原始碼。
"""
import re
import unittest

from tests.record import test_ms_app_static as ms
from tests.record import test_rf_capture_static as cap
from tests.record.test_static_rules import blank_swift_strings, strip_swift_comments, swift_functions

TRIGGER = ms.TRIGGER
CORE = ms.CORE
SNAPSHOT = TRIGGER / "MenuBarSnapshot.swift"
NOTIFICATIONS = TRIGGER / "MenuBar+Notifications.swift"

# spec C3-9：例行更新不得在主執行緒讀的檔
FILE_READS = ("readStatus(", "readPid(", "loadMenuBarSettings(", "RecordDefaults.load(", "prefsStore.current",
              "effectiveRoot(", "startReady(", "lastSessionPath(")
ROUTINE = ("refresh", "updateButton", "updateHUD", "checkObscured", "startMeterTimer", "notify", "enqueueAutoPrep")

SELF_REFRESH = r"(?<![\w.])(?:self[?!]?\.)?refresh\("
BARE_REFRESH = SELF_REFRESH + r"\s*(?:nil\s*)?\)(?!\s*\{)"
MODEL_READ = r"(?<![\w.])(?:self[?!]?\.)?(?:model|status)\b(?!\s*(?::|=(?!=)))"
CONTROL = r"^\s*(?:if|else|guard|for|while|do|switch|repeat|catch)\b"


def spans(src, pattern):
    """每個符合 pattern（以「{」結尾）的區塊內容範圍 [(起, 迄)]。"""
    masked = blank_swift_strings(src)
    return [(m.end(), cap.closing(masked, m.end() - 1)) for m in re.finditer(pattern, masked)]


def then_closures(src):
    """每個 `refresh(…then: …)` 呼叫的範圍 [(起, 迄)]。"""
    masked = blank_swift_strings(src)
    out = []
    for m in re.finditer(SELF_REFRESH, masked):
        end = cap.closing(masked, m.end() - 1, "()")
        if re.search(r"\bthen\s*:", masked[m.end():end]):
            out.append((m.start(), end))
    return out


def reads_after(body, pos):
    """body（以函式的「{」開頭）中，從 pos 起同一條執行路徑上直接讀 model／status 的片段；沒有回 None。
    由最內層區塊往外看：遇到 return 或 closure 的邊界就停；switch 只看同一個 case。"""
    masked = blank_swift_strings(body)
    opens = []
    for i in range(pos):
        if masked[i] == "{":
            opens.append(i)
        elif masked[i] == "}" and opens:
            opens.pop()
    at = pos
    for open_i in reversed(opens):
        end = cap.closing(masked, open_i)
        rest = masked[at:end]
        header = re.split(r"[;{}\n]", masked[:open_i])[-1]
        case = None if not re.search(r"\bswitch\b", header) else re.search(r"\n\s*(?:case\b|default\s*:)", rest)
        rest = rest[:case.start()] if case else rest
        stop = re.search(r"\breturn\b", rest)
        hit = re.search(MODEL_READ, rest[:stop.start()] if stop else rest)
        if hit:
            return body[at + hit.start():at + hit.end()]
        if stop or not re.search(CONTROL, header):
            return None
        at = end + 1
    return None


class AppStatic(ms.ShortMessages):
    def setUp(self):
        self.trigger = ms.files(TRIGGER)
        self.menubar = ms.files(TRIGGER, "MenuBar")
        self.assertTrue(self.trigger and self.menubar, "Sources/Trigger/ 應有 MenuBar*.swift")

    def code(self, path):
        self.assertTrue(path.is_file(), f"{path.name} 不存在（不得因檔案不存在而跳過）")
        return strip_swift_comments(path.read_text(encoding="utf-8"))

    def body(self, name, paths=None):
        """函式 name 的本體（MenuBar*.swift 或指定的檔）；同名多個時串起來。"""
        found = ms.functions(self.menubar if paths is None else paths).get(name, [])
        self.assertTrue(found, f"找不到 func {name}(")
        return "\n".join(found)

    def detector_enabled(self):
        """MeetingDetector( 的 enabled closure 內容。"""
        src = ms.code(self.menubar)
        at = src.find("MeetingDetector(")
        self.assertGreaterEqual(at, 0, "MenuBar*.swift 應建立 MeetingDetector(")
        m = re.compile(r"\benabled\s*:\s*\{").search(blank_swift_strings(src), at)
        self.assertIsNotNone(m, "MeetingDetector( 應帶 enabled: closure")
        return src[m.end():cap.closing(blank_swift_strings(src), m.end() - 1)]


class IconStatic(AppStatic):
    # A3-1：只有 updateButton 一處設圖，而且先比對 menuBarIconKey
    def test_image_set_only_on_key_change(self):
        assign = r"\bbutton[?!]?\.image\s*=(?!=)"
        self.assertEqual(len(re.findall(assign, ms.code(self.trigger))), 1, "Trigger/ 應只有一處 button.image =")
        body = self.body("updateButton")
        image = re.search(assign, body)
        self.assertIsNotNone(image, "button.image = 應在 updateButton")
        before = body[:image.start()]
        key = before.find("menuBarIconKey(")
        self.assertGreaterEqual(key, 0, "設圖之前應先算 menuBarIconKey(")
        self.assertRegex(before[key:] + before[max(0, key - 80):key], r"[!=]=", "設圖之前應與上次的 key 比對")
        guarded = any(re.search(r"\bif\b|[!=]=", h) for h in cap.enclosing_headers(body, image.start()))
        self.assertTrue(guarded or re.search(r"\bguard\b[^{}]*[!=]=[^{}]*\belse\s*\{[^{}]*\breturn\b", before),
                        "key 沒變時不得執行 button.image =")

    # A3-4：外觀監聽保留，closure 經 appearanceRedrawMinInterval 去抖後才重畫
    def test_appearance_observer_debounced(self):
        src = ms.code(self.menubar)
        blocks = spans(src, r"observe\(\\\.effectiveAppearance[^{}]*\{")
        self.assertTrue(blocks, r"應保留 observe(\.effectiveAppearance")
        self.assertRegex(src, r"\bTriggerDebouncer\(\s*interval:\s*appearanceRedrawMinInterval\s*\)",
                         "去抖間隔應取自 appearanceRedrawMinInterval")
        funcs = ms.functions(self.menubar)
        redraw = r"\b(?:redrawButton|updateButton)\("
        for a, b in blocks:
            closure = src[a:b]
            called = [x for n in re.findall(r"\b([A-Za-z_]\w*)\s*\(", closure)
                      if n not in ("redrawButton", "updateButton") for x in funcs.get(n, [])]
            gated = [t for t in [closure] + called if ".accept(" in t]
            self.assertTrue(gated, "外觀監聽的 closure 應先經 TriggerDebouncer.accept(")
            for text in gated:
                m = re.search(redraw, text)
                self.assertTrue(m and text.find(".accept(") < m.start(), "accept( 通過之後才重畫")
            if ".accept(" not in closure:
                self.assertNotRegex(closure, redraw, "closure 不得繞過去抖直接重畫")


class AlertStatic(AppStatic):
    # C3-5：浮動視窗的外框與告警文字只看未解除的告警
    def test_hud_uses_active_alerts(self):
        body = self.body("update", ms.files(TRIGGER, "HUD"))
        self.assertRegex(body, r"alertBorder\s*=[^\n]*\bactiveAlerts\(", "外框應取自 activeAlerts(")
        self.assertRegex(body, r"alertMessage\s*=\s*hudAlertText\(\s*current:", "告警文字應取自 hudAlertText(current:warnings:)")
        # design §3.3：讀到時就已解除的新告警只發通知，不展開浮動視窗
        fresh = self.body("notifyNewAlerts")
        at = fresh.find("hud.newAlert(")
        self.assertGreaterEqual(at, 0, "新告警仍應交給浮動視窗")
        self.assertRegex(fresh[:at], r"\bclearedAt\b|\bactiveAlerts\(", "已解除的新告警不得展開浮動視窗")

    # C3-7
    def test_all_alert_displays_use_active_alerts(self):
        core = [CORE / "Trigger.swift", CORE / "BackgroundFinalize.swift"]
        bad = [p.name for p in self.trigger + core
               if re.search(r"warnings[?!]?\s*\.\s*\w+\s*(?:\(\s*(?:where:\s*)?)?\{[^{}]*\bkind\.isAlert\b", self.code(p))]
        self.assertEqual(bad, [], "告警顯示應經 activeAlerts(，不得自己以 kind.isAlert 篩 warnings")
        for p in core:
            self.assertIn("activeAlerts(", self.code(p), f"{p.name} 應使用 activeAlerts(")


class SnapshotStatic(AppStatic):
    # C3-9
    def test_routine_paths_do_not_read_files(self):
        for name in ROUTINE:
            body = self.body(name)
            for call in FILE_READS:
                with self.subTest(func=name, call=call):
                    self.assertNotIn(call, body, f"{name} 是例行更新，應使用快照，不得有 {call}")
        self.assertNotIn("loadMenuBarSettings(", self.detector_enabled(), "會議偵測的 enabled 應使用快照的設定")

    # C3-10
    def test_snapshot_reader_off_main(self):
        # refresh：loadBackgroundJobs( 在交給讀取器的 closure 裡
        refresh = self.body("refresh")
        at = refresh.find("loadBackgroundJobs(")
        self.assertGreaterEqual(at, 0, "refresh 本體應含 loadBackgroundJobs(")
        headers = cap.enclosing_headers(refresh, at)
        self.assertTrue([h for h in headers if not re.search(CONTROL, h)], "loadBackgroundJobs( 應放在交給讀取器的 closure 內")
        # 讀取器：讀檔都在自己的背景佇列，結果回主執行緒
        src = self.code(SNAPSHOT)
        m = re.search(r"\b(\w+)\s*(?::\s*DispatchQueue\s*)?=\s*DispatchQueue\(\s*label:", src)
        self.assertIsNotNone(m, "MenuBarSnapshot.swift 應以 DispatchQueue(label:) 建立背景佇列")
        self.assertNotRegex(src, r"attributes:\s*\.concurrent", "應為序列佇列，一次只讀一份")
        blocks = spans(src, r"\b" + m.group(1) + r"\.async\s*(?:\([^{}]*\))?\s*\{")
        self.assertTrue(blocks, f"應以 {m.group(1)}.async 讀檔")
        funcs = swift_functions(src)
        inside = "\n".join(src[a:b] for a, b in blocks)
        reached = inside + "\n" + "\n".join(
            cap.reachable(funcs, n) for n in set(re.findall(r"\b([A-Za-z_]\w*)\s*\(", inside)) if n in funcs)
        self.assertIn("DispatchQueue.main.async", reached, "結果應以 DispatchQueue.main.async 交回")
        for call in ("readStatus(", "loadMenuBarSettings("):
            self.assertIn(call, reached, f"{call} 應在背景佇列的 .async 內執行")
        owners = [(src.find(b), src.find(b) + len(b), b) for bs in funcs.values() for b in bs]
        for call in ("readStatus(", "readPid(", "loadMenuBarSettings(", "loadMenuBarPrefs(", "RecordDefaults.load(",
                     "abnormalStopSegmentsPending("):
            for hit in re.finditer(r"(?<!func )\b" + re.escape(call), src):
                queued = any(a <= hit.start() < b for a, b in blocks)
                around = [(b - a, text) for a, b, text in owners if a <= hit.start() < b]
                helper = bool(around) and min(around)[1] in reached    # 所在函式是由 .async 內呼叫的
                self.assertTrue(queued or helper, f"{call} 不得在背景佇列之外執行")

    # C3-13
    def test_notification_start_waits_for_snapshot(self):
        src = self.code(NOTIFICATIONS)
        self.assertIn("meetingDetectStartActionID", src, "通知的「開始錄製」應在 MenuBar+Notifications.swift")
        waits = then_closures(src)
        self.assertTrue(waits, "「開始錄製」應以 refresh(then:) 等按下之後才讀的快照")
        for word in (r"\bcanStart\b", r"\bstartRecording\("):
            hits = [m.start() for m in re.finditer(word, blank_swift_strings(src))]
            self.assertTrue(hits, f"應有 {word}")
            self.assertTrue(all(any(a < h < b for a, b in waits) for h in hits), f"{word} 應在 refresh(then:) 的 closure 內")

    # C3-13：setup 以外，不帶 then 的 refresh() 之後不得直接讀 model／status
    def test_no_model_read_after_refresh(self):
        calls, bad = 0, []
        for name, bodies in ms.functions(self.trigger).items():
            for b in bodies:
                for m in re.finditer(BARE_REFRESH, blank_swift_strings(b)):
                    calls += 1
                    hit = None if name == "setup" else reads_after(b, m.end())
                    if hit:
                        bad.append(f"{name}：refresh() 之後讀 {hit}")
        self.assertGreater(calls, 0, "前提：Trigger/ 應有不帶 then 的 refresh()")
        self.assertEqual(bad, [], "refresh() 回來時快照還沒讀完，應改用 refresh(then:)")

    # C3-14
    def test_stop_reapplies_snapshot(self):
        body = self.body("performStop")
        at = re.search(r"\bstopRequestedRunId\s*=(?!=)", body)
        self.assertIsNotNone(at, "performStop 應記下 stopRequestedRunId")
        rest = body[at.end():]
        reapply = re.search(SELF_REFRESH + r"\s*(?!nil\b|then\s*:)[\w.]+", rest)
        self.assertIsNotNone(reapply, "設定 stopRequestedRunId 之後，應先以現有快照呼叫 refresh(<快照>)，立刻顯示收尾中")
        self.assertRegex(rest[reapply.end():], BARE_REFRESH, "套用現有快照之後應再呼叫 refresh() 讀新的一份")
        for call in FILE_READS:
            self.assertNotIn(call, rest, f"停止後的更新不得等讀檔（{call}）")

    # C3-15
    def test_start_requires_first_snapshot(self):
        start = self.body("startRecording")
        send = start.find("openSelf(")
        self.assertGreaterEqual(send, 0, "startRecording 應以 openSelf( 開錄")
        waits = then_closures(start)
        self.assertTrue(waits, "第一份快照之前，startRecording 應以 refresh(then:) 等快照")
        a, b = waits[0]
        self.assertRegex(start[:a], r"(?i)snapshot", "應先看快照套用過了沒有")
        self.assertRegex(start[a:b], r"\bcanStart\b|\bstartRecording\(", "快照套用後應再依 canStart 判斷")
        self.assertLess(b, send, "等快照的判斷應在開錄之前")
        self.assertTrue(re.match(r"\)\s*(?:;\s*)?(?:return\b|\}\s*else\b)", start[b:send]) or re.search(r"\breturn\s+$", start[:a]),
                        "還沒有快照時不得直接開錄：refresh(then:) 之後應 return")
        window = self.body("recordWindow")
        self.assertRegex(window[:max(0, window.find("openSelf("))], r"(?i)snapshot", "還沒有快照時 recordWindow 應不動作")
        enabled = self.detector_enabled()
        self.assertRegex(enabled, r"(?i)snapshot", "會議偵測應依快照判斷")
        self.assertRegex(enabled, r"\bfalse\b|==\s*true\b", "還沒有快照時會議偵測應視為關閉")


class NoticeStatic(AppStatic):
    # C1-1
    def test_silence_text_uses_constant(self):
        body = self.body("alertNotificationBody")
        self.assertIn("silenceAlertSeconds", body, "無聲告警的秒數應取自 silenceAlertSeconds")
        self.assertRegex(body, r"\bInt\(\s*silenceAlertSeconds\s*\)|%\.0f|%g", "秒數應印成整數（180，不是 180.0）")
        self.assertNotRegex(body, r"180\s*秒", "秒數不得寫死")
        lits = ms.literals(body)
        for head, tail in (("系統聲音已連續 ", " 秒幾乎沒有聲音：檢查會議 app 的輸出與音量"),
                           ("麥克風已連續 ", " 秒幾乎沒有聲音：檢查麥克風是否被拔掉或靜音")):
            self.assertTrue(any(x.startswith(head) and x.endswith(tail) for x in lits), f"內文應為「{head}180{tail}」")
        for p in self.trigger:
            self.assertFalse([x for x in ms.literals(self.code(p)) if re.search(r"15\s*秒", x)],
                             f"{p.name} 的字串不得再有「15 秒」")

    # A4-4
    def test_autoprep_passes_notice(self):
        src = ms.code(self.trigger)
        blocks = spans(src, r"\bclass\s+AutoPrepRunner\b[^{}]*\{")
        self.assertEqual(len(blocks), 1, "Trigger/ 應有 class AutoPrepRunner")
        cls = src[blocks[0][0]:blocks[0][1]]
        at = cls.find("prepNotice(")
        self.assertGreaterEqual(at, 0, "應以 prepNotice(pipelineState:runId:) 讀這次的 notice")
        self.assertRegex(ms.call_text(cls, at), r"\bpipelineState\s*:[\s\S]*\brunId\s*:\s*prepRunId\b", "應只認這一次的 runId")
        at = cls.find("prepNotification(")
        self.assertGreaterEqual(at, 0, "應以 prepNotification( 決定通知")
        self.assertRegex(ms.call_text(cls, at), r"\bnotice\s*:", "prepNotice 的結果應交給 prepNotification(notice:)")


class AbnormalStopStatic(AppStatic):
    # B2-4：每份快照都觀察；啟動檢查已通知的也要記下，才不會重複通知
    def test_abnormal_stop_observed_in_refresh(self):
        refresh = self.body("refresh")
        self.assertRegex(refresh, r"\bobserve\(", "refresh 應以快照觀察異常中止")
        self.assertNotIn("finish(session:", refresh, "不得自動執行收尾（B2-5）")
        src = ms.code(self.trigger)
        self.assertIn("AbnormalStopWatch(", src, "應以 Core 的 AbnormalStopWatch 判斷連續兩份")
        self.assertRegex(src, r"\.observe\(\s*runId:[^\n]*\bseq:", "應把快照的 seq 交給 AbnormalStopWatch")
        launch = self.body("checkOnLaunch", self.trigger)
        funcs = ms.functions([TRIGGER / "AbnormalStop.swift"])
        self.assertIn("markNotified(", launch + cap.reachable(funcs, "checkOnLaunch"), "啟動檢查已通知的場次應以 markNotified( 記下")


if __name__ == "__main__":
    unittest.main()
