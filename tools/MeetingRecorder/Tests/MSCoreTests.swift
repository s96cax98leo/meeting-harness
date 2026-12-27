// meeting-speed spec §3.10 的 Swift Core 新名稱、§4 驗法欄 `swift:` 前綴的測試（Red 層 red-swift）。
// 每個測試的註解標明對應的 spec 條號；斷言的字面一律照 spec §3.10「字面」段逐字。
// 型別一律寫全名（例如 `PrepOutcome.ok`），避免 Core 尚未實作時出現「缺名稱」以外的編譯錯誤。
// 範例場次名一律用「[Stand-up] 範例專案」。
import Foundation

let mrtMSCoreTests: [MRTCase] = [
    // §4.1.3
    ("testMSStatusFieldsOmittedWhenNil", testMSStatusFieldsOmittedWhenNil),
    ("testMSCanvasLockCodable", testMSCanvasLockCodable),
    ("testMSOldStatusDecodes", testMSOldStatusDecodes),
    // §4.2.8
    ("testMSIsAudioReadyLine", testMSIsAudioReadyLine),
    // §4.2.9
    ("testMSAutoPrepPickEarly", testMSAutoPrepPickEarly),
    ("testMSAutoPrepPickNoDoubleEnqueue", testMSAutoPrepPickNoDoubleEnqueue),
    ("testMSAutoPrepPickDoneFallback", testMSAutoPrepPickDoneFallback),
    // §4.8.6
    ("testMSPrepOutcomeOk", testMSPrepOutcomeOk),
    ("testMSPrepOutcomeFailed", testMSPrepOutcomeFailed),
    ("testMSPrepOutcomeUnknown", testMSPrepOutcomeUnknown),
    // §4.8.7、§4.12.2
    ("testMSPrepNotification", testMSPrepNotification),
    // §4.10.1
    ("testMSAudioProbeDeviceFailed", testMSAudioProbeDeviceFailed),
    ("testMSAudioProbePassthrough", testMSAudioProbePassthrough),
    ("testMSAudioDeviceFailedMessage", testMSAudioDeviceFailedMessage),
    // §4.10.3
    ("testMSStopPathLogLine", testMSStopPathLogLine),
    // §4.11.1
    ("testMSAsrWorkerShouldStart", testMSAsrWorkerShouldStart),
    // §4.12.1
    ("testMSSessionCodeLabel", testMSSessionCodeLabel),
    // §4.12.3
    ("testMSCompletionNotificationBody", testMSCompletionNotificationBody),
    // §4.16.1
    ("testMSAbnormalStopDetected", testMSAbnormalStopDetected),
    ("testMSAbnormalStopNotWhenAlive", testMSAbnormalStopNotWhenAlive),
    ("testMSAbnormalStopNotWhenOtherPhase", testMSAbnormalStopNotWhenOtherPhase),
    ("testMSAbnormalStopNotWhenSessionMissing", testMSAbnormalStopNotWhenSessionMissing),
    ("testMSAbnormalStopNotWhenNoStatus", testMSAbnormalStopNotWhenNoStatus),
    ("testMSAbnormalStopNotWhenNoPendingSegments", testMSAbnormalStopNotWhenNoPendingSegments),
    // §4.16.2
    ("testMSAbnormalStopNotification", testMSAbnormalStopNotification),
    // ---- recorder-fixes sub/app spec §1 的 `swift:` 測試欄 ----
    // A3
    ("testRFIconKeyIdleIgnoresAppearance", testRFIconKeyIdleIgnoresAppearance),
    ("testRFIconKeyChangesWithInputs", testRFIconKeyChangesWithInputs),
    ("testRFAppearanceDebounce", testRFAppearanceDebounce),
    // C3
    ("testRFClearedAlertRestoresRecording", testRFClearedAlertRestoresRecording),
    ("testRFOtherActiveAlertKeepsWarning", testRFOtherActiveAlertKeepsWarning),
    ("testRFPausedAndFinalizingCountActiveOnly", testRFPausedAndFinalizingCountActiveOnly),
    ("testRFLatestAlertMessageActiveOnly", testRFLatestAlertMessageActiveOnly),
    ("testRFHudAlertText", testRFHudAlertText),
    ("testRFClearedIsNotNewAlert", testRFClearedIsNotNewAlert),
    ("testRFRefreshGateCoalesces", testRFRefreshGateCoalesces),
    ("testRFRefreshGateTokens", testRFRefreshGateTokens),
    // B2
    ("testRFAbnormalStopRecordingGuards", testRFAbnormalStopRecordingGuards),
    ("testRFAbnormalStopWatch", testRFAbnormalStopWatch),
    // A4
    ("testRFPrepNoticeParsing", testRFPrepNoticeParsing),
    ("testRFPrepNotificationNotices", testRFPrepNotificationNotices),
]

// MARK: - 共用夾具

let mrtMSRunId = "6F1C2A3B-0000-4000-8000-000000000021"
let mrtMSStartedAt = "2026-10-21T09:30:00+08:00"
let mrtMSSessionName = "[Stand-up] 範例專案"
let mrtMSSession = "/x/20261021/[Stand-up] 範例專案"
/// `mrtMSStartedAt` 在 UTC+8 的場次代號（spec §3.10 sessionCodeLabel 字面）。
let mrtMSLabel = "10/21 09:30 開始的場次"
let mrtMSTZ = TimeZone(secondsFromGMT: 8 * 3600)!

func mrtMSStatus(_ phase: RecordPhase, code: Int32 = 0, runId: String = mrtMSRunId, pid: Int32 = 4242,
                 session: String = mrtMSSession, startedAt: String = mrtMSStartedAt) -> RecordStatus {
    RecordStatus(schemaVersion: 1, runId: runId, pid: pid, phase: phase, code: code, message: "",
                 session: session, startedAt: startedAt, updatedAt: startedAt, segments: 3,
                 preflight: [], warnings: [])
}

func mrtMSDecode<T: Decodable>(_ type: T.Type, _ json: String,
                               file: StaticString = #fileID, line: UInt = #line) -> T? {
    do { return try JSONDecoder().decode(type, from: Data(json.utf8)) } catch {
        mrtFail("解碼失敗：\(error)", file: file, line: line)
        return nil
    }
}

// MARK: - §4.1.3 狀態檔與 record.meta.json 新欄位

// §4.1.3、§3.1、§3.3：audioReady、droppedFrames、canvasLock 為 nil 時省略鍵；有值時寫出。
func testMSStatusFieldsOmittedWhenNil() throws {
    var s = mrtMSStatus(.finalizing)
    let plain = mrtJSONObject(s)
    mrtExpect(plain["audioReady"] == nil, "audioReady 為 nil 時不得有該鍵")
    mrtExpect(plain["droppedFrames"] == nil, "droppedFrames 為 nil 時不得有該鍵")

    s.audioReady = true
    s.droppedFrames = 3
    let filled = mrtJSONObject(s)
    mrtEqual(filled["audioReady"] as? Bool, true, "audioReady true 時應寫出")
    mrtEqual(filled["droppedFrames"] as? Int, 3, "droppedFrames 有值時應寫出")

    var meta = mrtSampleMeta()
    mrtExpect(mrtJSONObject(meta)["canvasLock"] == nil, "canvasLock 為 nil 時不得有該鍵")
    meta.canvasLock = CanvasLock(width: 1920, height: 1080)
    let lock = mrtJSONObject(meta)["canvasLock"] as? [String: Any]
    mrtEqual(Set((lock ?? [:]).keys), ["width", "height"], "canvasLock 的鍵恰為 width、height")
    mrtEqual(lock?["width"] as? Int, 1920)
    mrtEqual(lock?["height"] as? Int, 1080)
}

// §4.1.3、§3.3：CanvasLock 是 Codable、Equatable，可來回編解碼；RecordMeta 帶 canvasLock 可來回。
func testMSCanvasLockCodable() throws {
    let lock = CanvasLock(width: 1280, height: 720)
    let lockObj = mrtJSONObject(lock)
    mrtEqual(Set(lockObj.keys), ["width", "height"], "CanvasLock 的鍵恰為 width、height")
    let lockJSON = String(decoding: try JSONSerialization.data(withJSONObject: lockObj), as: UTF8.self)
    mrtEqual(mrtMSDecode(CanvasLock.self, lockJSON), lock, "CanvasLock 來回編解碼應相等")
    mrtEqual(mrtMSDecode(CanvasLock.self, #"{"width":1920,"height":1080}"#), CanvasLock(width: 1920, height: 1080))

    var meta = mrtSampleMeta()
    meta.canvasLock = lock
    let metaBack = try JSONDecoder().decode(RecordMeta.self, from: try JSONEncoder().encode(meta))
    mrtEqual(metaBack.canvasLock, lock, "RecordMeta.canvasLock 來回編解碼應保留")
    mrtEqual(metaBack, meta)
}

// §4.1.3：舊版狀態檔（沒有 audioReady、droppedFrames）與舊 record.meta.json（沒有 canvasLock）應能解碼，新欄位為 nil。
func testMSOldStatusDecodes() throws {
    let oldStatus = """
    {"schemaVersion":1,"runId":"\(mrtMSRunId)","pid":4242,"phase":"finalizing","code":0,"message":"",
     "session":"\(mrtMSSession)","startedAt":"\(mrtMSStartedAt)","updatedAt":"\(mrtMSStartedAt)",
     "segments":3,"preflight":[],"warnings":[],"background":true}
    """
    let st = mrtMSDecode(RecordStatus.self, oldStatus)
    mrtExpect(st != nil, "舊版狀態檔應能解碼")
    mrtEqual(st?.audioReady, nil, "舊檔沒有 audioReady → nil")
    mrtEqual(st?.droppedFrames, nil, "舊檔沒有 droppedFrames → nil")
    mrtEqual(st?.phase, .finalizing)

    let newStatus = """
    {"schemaVersion":1,"runId":"\(mrtMSRunId)","pid":4242,"phase":"finalizing","code":0,"message":"",
     "session":"\(mrtMSSession)","startedAt":"\(mrtMSStartedAt)","updatedAt":"\(mrtMSStartedAt)",
     "segments":3,"preflight":[],"warnings":[],"audioReady":true,"droppedFrames":2}
    """
    let st2 = mrtMSDecode(RecordStatus.self, newStatus)
    mrtEqual(st2?.audioReady, true)
    mrtEqual(st2?.droppedFrames, 2)

    // 舊 record.meta.json：以現行（不含 canvasLock）的編碼結果當舊檔。
    let oldMeta = mrtSampleMeta()
    let oldObj = mrtJSONObject(oldMeta)
    mrtExpect(oldObj["canvasLock"] == nil, "前提：舊 meta 沒有 canvasLock 鍵")
    let oldData = try JSONSerialization.data(withJSONObject: oldObj)
    let decoded = try JSONDecoder().decode(RecordMeta.self, from: oldData)
    mrtEqual(decoded.canvasLock, nil, "舊 meta 沒有 canvasLock → nil")
}

// MARK: - §4.2.8 音訊就緒行

// §4.2.8、§3.8：去掉前導空白後以「音訊就緒：」開頭才成立。
func testMSIsAudioReadyLine() throws {
    mrtExpect(isAudioReadyLine("音訊就緒：錄音/\(mrtMSSessionName) 2026-10-21 09.30.00.wav"), "標準行")
    mrtExpect(isAudioReadyLine("  音訊就緒：錄音/a.wav"), "前導空白應去掉")
    mrtExpect(isAudioReadyLine("\t音訊就緒：錄音/a.wav"), "前導 tab 應去掉")
    mrtExpect(!isAudioReadyLine("成品就緒：影片/a.mov"), "成品就緒不是音訊就緒")
    mrtExpect(!isAudioReadyLine(""), "空字串")
    mrtExpect(!isAudioReadyLine("· 音訊就緒：錄音/a.wav"), "前面有其他字元")
    mrtExpect(!isAudioReadyLine("音訊就緒"), "缺全形冒號")
    mrtExpect(!isAudioReadyLine("音訊就緒:錄音/a.wav"), "半形冒號不算")
}

// MARK: - §4.2.9 autoPrepPick

/// `.finalizing`＋`audioReady == true` 的狀態（§4.2.9 `.early` 的前提）。
func mrtMSFinalizingReady(runId: String = mrtMSRunId) -> RecordStatus {
    var s = mrtMSStatus(.finalizing, runId: runId)
    s.audioReady = true
    return s
}

// §4.2.9：finalizing＋audioReady＋未捨棄＋曾在進行中被看見＋尚未排過 → .early；任一條件不成立 → nil。
func testMSAutoPrepPickEarly() throws {
    let seen: Set<String> = [mrtMSRunId]
    let ready = mrtMSFinalizingReady()
    mrtEqual(autoPrepPick(autoPrep: true, status: ready, seenInProgressRunIds: seen, enqueuedRunIds: []),
             AutoPrepPick.early(session: mrtMSSession, runId: mrtMSRunId), "條件全部成立 → .early")

    mrtEqual(autoPrepPick(autoPrep: false, status: ready, seenInProgressRunIds: seen, enqueuedRunIds: []), nil,
             "自動前處理關閉")
    mrtEqual(autoPrepPick(autoPrep: true, status: nil, seenInProgressRunIds: seen, enqueuedRunIds: []), nil,
             "沒有狀態")

    var notReady = mrtMSStatus(.finalizing)
    mrtEqual(autoPrepPick(autoPrep: true, status: notReady, seenInProgressRunIds: seen, enqueuedRunIds: []), nil,
             "audioReady nil")
    notReady.audioReady = false
    mrtEqual(autoPrepPick(autoPrep: true, status: notReady, seenInProgressRunIds: seen, enqueuedRunIds: []), nil,
             "audioReady false")

    var discarded = ready
    discarded.discarded = true
    mrtEqual(autoPrepPick(autoPrep: true, status: discarded, seenInProgressRunIds: seen, enqueuedRunIds: []), nil,
             "discarded true")

    mrtEqual(autoPrepPick(autoPrep: true, status: ready, seenInProgressRunIds: [], enqueuedRunIds: []), nil,
             "runId 沒在進行中被看見")

    for phase in [RecordPhase.recording, .stopping] {
        var s = mrtMSStatus(phase)
        s.audioReady = true
        mrtEqual(autoPrepPick(autoPrep: true, status: s, seenInProgressRunIds: seen, enqueuedRunIds: []), nil,
                 "phase \(phase.rawValue) 不排 .early")
    }
}

// §4.2.9：同一 runId 排過 .early 之後，finalizing 不再回 .early、done 時不得再回 .done。
func testMSAutoPrepPickNoDoubleEnqueue() throws {
    let seen: Set<String> = [mrtMSRunId]
    let enqueued: Set<String> = [mrtMSRunId]
    mrtEqual(autoPrepPick(autoPrep: true, status: mrtMSFinalizingReady(), seenInProgressRunIds: seen,
                          enqueuedRunIds: enqueued), nil, "已排過 → 不再回 .early")

    var done = mrtMSStatus(.done)
    done.audioReady = true
    mrtEqual(autoPrepPick(autoPrep: true, status: done, seenInProgressRunIds: seen, enqueuedRunIds: enqueued), nil,
             "排過 .early 的 runId 在 .done 時不得再回 .done")

    // 別的 runId 已排過，不影響這一場。
    mrtEqual(autoPrepPick(autoPrep: true, status: mrtMSFinalizingReady(), seenInProgressRunIds: seen,
                          enqueuedRunIds: ["other-run"]),
             AutoPrepPick.early(session: mrtMSSession, runId: mrtMSRunId), "別場排過不影響")
}

// §4.2.9：沒排過 .early 的場次在 .done 時照 shouldAutoPrep 的條件回 .done。
func testMSAutoPrepPickDoneFallback() throws {
    let seen: Set<String> = [mrtMSRunId]
    let done = mrtMSStatus(.done)
    mrtEqual(autoPrepPick(autoPrep: true, status: done, seenInProgressRunIds: seen, enqueuedRunIds: []),
             AutoPrepPick.done(session: mrtMSSession, runId: mrtMSRunId), "done＋code 0＋看見過＋沒排過 → .done")
    mrtEqual(shouldAutoPrep(autoPrep: true, status: done, seenInProgressRunIds: seen, lastAutoPrepRunId: nil),
             mrtMSSession, "前提：shouldAutoPrep 對同一輸入成立")

    // 舊錄製器沒有 audioReady 時，只走 .done 路徑。
    mrtEqual(autoPrepPick(autoPrep: true, status: mrtMSStatus(.finalizing), seenInProgressRunIds: seen,
                          enqueuedRunIds: []), nil, "finalizing 但沒有 audioReady → 等 done")

    mrtEqual(autoPrepPick(autoPrep: false, status: done, seenInProgressRunIds: seen, enqueuedRunIds: []), nil,
             "自動前處理關閉")
    mrtEqual(autoPrepPick(autoPrep: true, status: mrtMSStatus(.done, code: 5), seenInProgressRunIds: seen,
                          enqueuedRunIds: []), nil, "code 5（同 shouldAutoPrep）")
    mrtEqual(autoPrepPick(autoPrep: true, status: done, seenInProgressRunIds: [], enqueuedRunIds: []), nil,
             "沒在進行中被看見（同 shouldAutoPrep）")
    mrtEqual(autoPrepPick(autoPrep: true, status: mrtMSStatus(.done, session: ""), seenInProgressRunIds: seen,
                          enqueuedRunIds: []), nil, "session 空（同 shouldAutoPrep）")
    var discarded = done
    discarded.discarded = true
    mrtEqual(autoPrepPick(autoPrep: true, status: discarded, seenInProgressRunIds: seen, enqueuedRunIds: []), nil,
             "discarded true（同 shouldAutoPrep）")
    mrtEqual(autoPrepPick(autoPrep: true, status: mrtMSStatus(.failed, code: 5), seenInProgressRunIds: seen,
                          enqueuedRunIds: []), nil, "failed 不排")
}

// MARK: - §4.8.6 prepOutcome

func mrtMSPipeline(_ json: String) -> Data { Data(json.utf8) }

// §4.8.6、§3.5：prep.runId 等於這次、expect 的每個 stage 都是 done 且帶同一 runId → .ok。
func testMSPrepOutcomeOk() throws {
    let ok = mrtMSPipeline("""
    {"prep":{"runId":"R1","startedAt":"2026-10-21T11:30:15+08:00","expect":["transcribe","diarize"]},
     "stages":{"record":{"status":"done"},
               "transcribe":{"status":"done","runId":"R1"},
               "diarize":{"status":"done","runId":"R1"}}}
    """)
    mrtEqual(prepOutcome(pipelineState: ok, runId: "R1"), PrepOutcome.ok)

    // 不在 expect 的 stage（record 不帶 runId、別次的 slide-ocr）不影響結果。
    let extra = mrtMSPipeline("""
    {"prep":{"runId":"R1","expect":["transcribe"]},
     "stages":{"record":{"status":"done"},
               "transcribe":{"status":"done","runId":"R1"},
               "slide-ocr":{"status":"failed","runId":"R0"}}}
    """)
    mrtEqual(prepOutcome(pipelineState: extra, runId: "R1"), PrepOutcome.ok, "只看 expect 列的 stage")
}

// §4.8.6：expect 中有任何 stage 不是 done、或 runId 不同、或缺 → .failed([stage…])，依 expect 順序。
func testMSPrepOutcomeFailed() throws {
    let diarizeFailed = mrtMSPipeline("""
    {"prep":{"runId":"R1","expect":["transcribe","diarize"]},
     "stages":{"transcribe":{"status":"done","runId":"R1"},
               "diarize":{"status":"failed","runId":"R1"}}}
    """)
    mrtEqual(prepOutcome(pipelineState: diarizeFailed, runId: "R1"), PrepOutcome.failed(["diarize"]))

    let order = mrtMSPipeline("""
    {"prep":{"runId":"R1","expect":["transcribe","slide-ocr","diarize"]},
     "stages":{"diarize":{"status":"failed","runId":"R1"},
               "slide-ocr":{"status":"done","runId":"R1"},
               "transcribe":{"status":"failed","runId":"R1"}}}
    """)
    mrtEqual(prepOutcome(pipelineState: order, runId: "R1"), PrepOutcome.failed(["transcribe", "diarize"]),
             "依 expect 順序列出")

    let staleRun = mrtMSPipeline("""
    {"prep":{"runId":"R1","expect":["transcribe","diarize"]},
     "stages":{"transcribe":{"status":"done","runId":"R1"},
               "diarize":{"status":"done","runId":"R0"}}}
    """)
    mrtEqual(prepOutcome(pipelineState: staleRun, runId: "R1"), PrepOutcome.failed(["diarize"]),
             "done 但 runId 是上一次 → 不算")

    let missing = mrtMSPipeline("""
    {"prep":{"runId":"R1","expect":["transcribe","diarize"]},
     "stages":{"transcribe":{"status":"done","runId":"R1"}}}
    """)
    mrtEqual(prepOutcome(pipelineState: missing, runId: "R1"), PrepOutcome.failed(["diarize"]),
             "expect 列了但沒有該 stage")
}

// §4.8.6：讀不到檔、JSON 壞、prep.runId 不同 → .unknown。
func testMSPrepOutcomeUnknown() throws {
    mrtEqual(prepOutcome(pipelineState: nil, runId: "R1"), PrepOutcome.unknown, "讀不到檔")
    mrtEqual(prepOutcome(pipelineState: mrtMSPipeline("{not json"), runId: "R1"), PrepOutcome.unknown, "JSON 壞")
    let otherRun = mrtMSPipeline("""
    {"prep":{"runId":"R0","expect":["transcribe"]},
     "stages":{"transcribe":{"status":"done","runId":"R0"}}}
    """)
    mrtEqual(prepOutcome(pipelineState: otherRun, runId: "R1"), PrepOutcome.unknown, "prep.runId 不同")
    let legacy = mrtMSPipeline("""
    {"stages":{"transcribe":{"status":"done"}}}
    """)
    mrtEqual(prepOutcome(pipelineState: legacy, runId: "R1"), PrepOutcome.unknown,
             "舊格式沒有 prep → prep.runId 不等於這次")
}

// MARK: - §4.8.7、§4.12.2 prepNotification

// §3.10 字面：.ok＋0 → 完成；.failed＋0、.unknown＋0、結束碼 ≠ 0 → 失敗；內文以 label 開頭，不含場次名或路徑。
func testMSPrepNotification() throws {
    let label = mrtMSLabel
    let ok = prepNotification(outcome: PrepOutcome.ok, exitCode: 0, label: label)
    mrtEqual(ok.title, "前處理完成")
    mrtEqual(ok.body, label)

    let failed = prepNotification(outcome: PrepOutcome.failed(["transcribe", "diarize"]), exitCode: 0, label: label)
    mrtEqual(failed.title, "前處理失敗")
    mrtEqual(failed.body, "\(label)：transcribe、diarize 失敗，詳見 autoprep.log")

    let one = prepNotification(outcome: PrepOutcome.failed(["diarize"]), exitCode: 0, label: label)
    mrtEqual(one.body, "\(label)：diarize 失敗，詳見 autoprep.log")

    let unknown = prepNotification(outcome: PrepOutcome.unknown, exitCode: 0, label: label)
    mrtEqual(unknown.title, "前處理失敗")
    mrtEqual(unknown.body, "\(label)：無法確認結果，詳見 autoprep.log")

    for outcome in [PrepOutcome.ok, PrepOutcome.failed(["diarize"]), PrepOutcome.unknown] {
        let n = prepNotification(outcome: outcome, exitCode: 3, label: label)
        mrtEqual(n.title, "前處理失敗", "結束碼 ≠ 0 一律失敗（\(outcome)）")
        mrtEqual(n.body, "\(label)：結束碼 3，詳見 autoprep.log", "結束碼 ≠ 0 的內文（\(outcome)）")
    }

    for n in [ok, failed, one, unknown] {
        mrtExpect(n.body.hasPrefix(label), "內文以場次代號開頭：\(n.body)")
        mrtExpect(!n.title.contains(mrtMSSessionName) && !n.body.contains(mrtMSSessionName), "不得含場次名")
        mrtExpect(!n.body.contains(mrtMSSession) && !n.body.contains("/x/"), "不得含路徑：\(n.body)")
    }
}

// MARK: - §4.10.1 preflight 音訊裝置

// §4.10.1：probe stream 開不起來 → .deviceFailed，不論 peak 值。
func testMSAudioProbeDeviceFailed() throws {
    mrtEqual(audioProbeVerdict(opened: false, targetPeakDBFS: -10, displayPeakDBFS: -10, thresholdDBFS: -60),
             AudioProbeVerdict.deviceFailed, "peak 高於門檻也要回 deviceFailed")
    mrtEqual(audioProbeVerdict(opened: false, targetPeakDBFS: -.infinity, displayPeakDBFS: nil, thresholdDBFS: -60),
             AudioProbeVerdict.deviceFailed, "全靜音、沒有 display peak")
    mrtEqual(audioProbeVerdict(opened: false, targetPeakDBFS: .nan, displayPeakDBFS: -80, thresholdDBFS: -60),
             AudioProbeVerdict.deviceFailed)
}

// §4.10.1：開得起來時應等於 .check(systemAudioCheck(…))；既有 SystemAudioCheck 不改。
func testMSAudioProbePassthrough() throws {
    let cases: [(Double, Double?, Double)] = [
        (-20, nil, -60),       // pass
        (-80, -20, -60),       // warnTargetSilent
        (-80, -90, -60),       // fail
        (-80, nil, -60),       // fail
        (.nan, nil, -60),      // NaN 視同 -∞ → fail
    ]
    for (t, d, th) in cases {
        mrtEqual(audioProbeVerdict(opened: true, targetPeakDBFS: t, displayPeakDBFS: d, thresholdDBFS: th),
                 AudioProbeVerdict.check(systemAudioCheck(targetPeakDBFS: t, displayPeakDBFS: d, thresholdDBFS: th)),
                 "target \(t) display \(String(describing: d)) 門檻 \(th)")
    }
    mrtEqual(audioProbeVerdict(opened: true, targetPeakDBFS: -20, displayPeakDBFS: nil, thresholdDBFS: -60),
             AudioProbeVerdict.check(SystemAudioCheck.pass))
    mrtEqual(audioProbeVerdict(opened: true, targetPeakDBFS: -80, displayPeakDBFS: -20, thresholdDBFS: -60),
             AudioProbeVerdict.check(SystemAudioCheck.warnTargetSilent))
    mrtEqual(audioProbeVerdict(opened: true, targetPeakDBFS: -80, displayPeakDBFS: -90, thresholdDBFS: -60),
             AudioProbeVerdict.check(SystemAudioCheck.fail))
}

// §4.10.1、§3.10 字面：音訊裝置無法啟動（輸入：<input>／<inputTransport>；輸出：<output>／<outputTransport>）。
func testMSAudioDeviceFailedMessage() throws {
    mrtEqual(audioDeviceFailedMessage(input: "MacBook 麥克風", inputTransport: "builtIn",
                                      output: "範例藍牙耳機", outputTransport: "bluetooth"),
             "音訊裝置無法啟動（輸入：MacBook 麥克風／builtIn；輸出：範例藍牙耳機／bluetooth）")
    mrtEqual(audioDeviceFailedMessage(input: "", inputTransport: "", output: "", outputTransport: ""),
             "音訊裝置無法啟動（輸入：／；輸出：／）")
}

// MARK: - §4.10.3 停止路徑 log

// §3.10 字面：停止略過（<source>）：<reason>。
func testMSStopPathLogLine() throws {
    mrtEqual(stopPathLogLine(source: "hudStop", reason: "沒有進行中的錄製"), "停止略過（hudStop）：沒有進行中的錄製")
    mrtEqual(stopPathLogLine(source: "Onboarding.sendStop", reason: "record.sh 不存在"),
             "停止略過（Onboarding.sendStop）：record.sh 不存在")
    mrtEqual(stopPathLogLine(source: "", reason: ""), "停止略過（）：")
}

// MARK: - §4.11.1 增量轉錄 worker 啟動條件

// §4.11.1：第一段收尾、worker 檔存在、incremental 不是 false、尚未起過 → 起一次；其餘不起。
func testMSAsrWorkerShouldStart() throws {
    mrtExpect(asrWorkerShouldStart(finishedSegments: 1, alreadyStarted: false, workerScriptExists: true,
                                   incrementalEnabled: true), "第一段收尾 → 起 worker")
    mrtExpect(!asrWorkerShouldStart(finishedSegments: 0, alreadyStarted: false, workerScriptExists: true,
                                    incrementalEnabled: true), "還沒有段落收尾")
    mrtExpect(!asrWorkerShouldStart(finishedSegments: 1, alreadyStarted: true, workerScriptExists: true,
                                    incrementalEnabled: true), "已起過 → 只起一次")
    mrtExpect(!asrWorkerShouldStart(finishedSegments: 3, alreadyStarted: true, workerScriptExists: true,
                                    incrementalEnabled: true), "已起過、之後的段落收尾不再起")
    mrtExpect(!asrWorkerShouldStart(finishedSegments: 1, alreadyStarted: false, workerScriptExists: false,
                                    incrementalEnabled: true), "bin/lib/_asr_worker.py 不存在 → 走舊流程")
    mrtExpect(!asrWorkerShouldStart(finishedSegments: 1, alreadyStarted: false, workerScriptExists: true,
                                    incrementalEnabled: false), "transcribe.incremental.enabled 為 false")
}

// MARK: - §4.12.1 場次代號

// §3.10 字面：startedAt 可解析 → `M/d HH:mm 開始的場次`；不可解析 → `場次 <runId 前 8 個字元>`；backgroundJobLabel 輸出不變。
func testMSSessionCodeLabel() throws {
    mrtEqual(sessionCodeLabel(startedAt: mrtMSStartedAt, runId: mrtMSRunId, timeZone: mrtMSTZ), mrtMSLabel)
    mrtEqual(sessionCodeLabel(startedAt: "2026-01-05T08:05:00+08:00", runId: mrtMSRunId, timeZone: mrtMSTZ),
             "1/5 08:05 開始的場次", "月日不補零、時分補零")
    mrtEqual(sessionCodeLabel(startedAt: "2026-10-21T01:30:00Z", runId: mrtMSRunId, timeZone: mrtMSTZ),
             mrtMSLabel, "依 timeZone 換算")
    mrtEqual(sessionCodeLabel(startedAt: "", runId: mrtMSRunId, timeZone: mrtMSTZ), "場次 6F1C2A3B")
    mrtEqual(sessionCodeLabel(startedAt: "不是時間", runId: "abc", timeZone: mrtMSTZ), "場次 abc",
             "runId 不足 8 字元時整串")

    for startedAt in [mrtMSStartedAt, "", "2026-01-05T08:05:00+08:00"] {
        let job = BackgroundFinalizeJob(status: mrtMSStatus(.finalizing, startedAt: startedAt), ownerAlive: true)
        mrtEqual(backgroundJobLabel(job, timeZone: mrtMSTZ),
                 sessionCodeLabel(startedAt: startedAt, runId: mrtMSRunId, timeZone: mrtMSTZ),
                 "backgroundJobLabel 與 sessionCodeLabel 輸出相同（startedAt「\(startedAt)」）")
    }
}

// MARK: - §4.12.3 錄製完成通知內文

// §3.10 字面：ok true → <label>；ok false → <label>：收尾有錯誤，詳見 record.log。
func testMSCompletionNotificationBody() throws {
    mrtEqual(completionNotificationBody(ok: true, label: mrtMSLabel), mrtMSLabel)
    mrtEqual(completionNotificationBody(ok: false, label: mrtMSLabel), "\(mrtMSLabel)：收尾有錯誤，詳見 record.log")
    for ok in [true, false] {
        let body = completionNotificationBody(ok: ok, label: mrtMSLabel)
        mrtExpect(!body.contains(mrtMSSessionName) && !body.contains(mrtMSSession), "不得含場次名或路徑")
    }
}

// MARK: - §4.16.1 異常中止判定

/// 異常中止的典型狀態：phase stopping、pid 4242。
func mrtMSStopping(pid: Int32 = 4242, session: String = mrtMSSession) -> RecordStatus {
    mrtMSStatus(.stopping, pid: pid, session: session)
}

// §4.16.1：stopping＋pid > 0＋pid 已不在＋session 非空且存在＋段落待收尾 → 回 status.session。
func testMSAbnormalStopDetected() throws {
    mrtEqual(abnormalStopSession(status: mrtMSStopping(), pidAlive: false, sessionExists: true, segmentsPending: true),
             mrtMSSession)
    mrtEqual(abnormalStopSession(status: mrtMSStopping(pid: 1), pidAlive: false, sessionExists: true,
                                 segmentsPending: true), mrtMSSession, "pid 1 也是正整數")
}

// §4.16.1：狀態檔記錄的 pid 還在、或 pid 不是正整數 → nil。
func testMSAbnormalStopNotWhenAlive() throws {
    mrtEqual(abnormalStopSession(status: mrtMSStopping(), pidAlive: true, sessionExists: true, segmentsPending: true),
             nil, "pid 還活著（正常停止中）")
    mrtEqual(abnormalStopSession(status: mrtMSStopping(pid: 0), pidAlive: false, sessionExists: true,
                                 segmentsPending: true), nil, "pid 0 不算")
    mrtEqual(abnormalStopSession(status: mrtMSStopping(pid: -1), pidAlive: false, sessionExists: true,
                                 segmentsPending: true), nil, "pid 負數不算")
}

// §4.16.1：phase 不是 stopping 也不是 recording → nil；recording → 回場次（recorder-fixes app spec B2-3、intent §5.2 第 4 項）。
func testMSAbnormalStopNotWhenOtherPhase() throws {
    let others: [RecordPhase] = [.preflight, .preflightFailed, .finalizing, .done, .failed]
    for phase in others {
        mrtEqual(abnormalStopSession(status: mrtMSStatus(phase), pidAlive: false, sessionExists: true,
                                     segmentsPending: true), nil, "phase \(phase.rawValue)")
    }
    mrtEqual(abnormalStopSession(status: mrtMSStatus(.recording), pidAlive: false, sessionExists: true,
                                 segmentsPending: true), mrtMSSession, "錄製中程序消失也算異常中止")
}

// §4.16.1：場次目錄不存在或 session 空 → nil。
func testMSAbnormalStopNotWhenSessionMissing() throws {
    mrtEqual(abnormalStopSession(status: mrtMSStopping(), pidAlive: false, sessionExists: false, segmentsPending: true),
             nil, "場次目錄不存在")
    mrtEqual(abnormalStopSession(status: mrtMSStopping(session: ""), pidAlive: false, sessionExists: true,
                                 segmentsPending: true), nil, "session 空字串")
}

// §4.16.1：沒有狀態檔 → nil。
func testMSAbnormalStopNotWhenNoStatus() throws {
    mrtEqual(abnormalStopSession(status: nil, pidAlive: false, sessionExists: true, segmentsPending: true), nil)
    mrtEqual(abnormalStopSession(status: nil, pidAlive: false, sessionExists: false, segmentsPending: false), nil)
}

// §4.16.1、§7 疑慮 15：段落不是待收尾（已收尾、keep-segments 留著段落）→ nil，壓掉收尾後的重複通知。
func testMSAbnormalStopNotWhenNoPendingSegments() throws {
    mrtEqual(abnormalStopSession(status: mrtMSStopping(), pidAlive: false, sessionExists: true,
                                 segmentsPending: false), nil)
}

// MARK: - §4.16.2 異常中止通知

// §3.10 字面：(上次錄製異常中止, <label>：段落還在，按「收尾」執行 meeting record finish)；不含場次名或路徑。
func testMSAbnormalStopNotification() throws {
    let label = sessionCodeLabel(startedAt: mrtMSStartedAt, runId: mrtMSRunId, timeZone: mrtMSTZ)
    let n = abnormalStopNotification(label: label)
    mrtEqual(n.title, "上次錄製異常中止")
    mrtEqual(n.body, "\(mrtMSLabel)：段落還在，按「收尾」執行 meeting record finish")
    mrtExpect(!n.title.contains(mrtMSSessionName) && !n.body.contains(mrtMSSessionName), "不得含場次名")
    mrtExpect(!n.body.contains(mrtMSSession), "不得含路徑")
}

// MARK: - recorder-fixes（specs/recorder-fixes/sub/app/spec.md §1；條號見各測試註解）

/// 錄製中、開錄已 5 分鐘的狀態（now＝mrtRFNow）。
let mrtRFNow = ISO8601DateFormatter().date(from: "2026-10-21T09:35:00+08:00")!

func mrtRFStatus(_ phase: RecordPhase = .recording, warnings: [RecordWarning] = [], paused: Bool = false,
                 micMuted: Bool = false) -> RecordStatus {
    var s = mrtMSStatus(phase)
    s.recordingStartedAt = mrtMSStartedAt
    s.warnings = warnings
    s.paused = paused
    s.micMuted = micMuted
    if paused { s.pausedAt = "2026-10-21T09:34:00+08:00" }
    return s
}

func mrtRFModel(_ s: RecordStatus?, after seconds: Double = 0) -> MenuBarModel {
    menuBarModel(status: s, pidAlive: s != nil, now: mrtRFNow.addingTimeInterval(seconds))
}

func mrtRFAlert(_ t: Double, _ kind: WarningKind, _ message: String, clearedAt: Double? = nil) -> RecordWarning {
    RecordWarning(t: t, kind: kind, message: message, clearedAt: clearedAt)
}

// A3-2：待機時深淺色、增加對比、減少透明度怎麼變，key 都不變（template 圖由系統上色）。
func testRFIconKeyIdleIgnoresAppearance() throws {
    let idle = mrtRFModel(nil)
    let base = menuBarIconKey(idle, dark: false, increaseContrast: false, reduceTransparency: false, showTimer: true)
    for dark in [false, true] {
        for contrast in [false, true] {
            for reduce in [false, true] {
                let key = menuBarIconKey(idle, dark: dark, increaseContrast: contrast, reduceTransparency: reduce,
                                         showTimer: true)
                mrtExpect(key == base, "待機的 key 不得隨外觀改變（\(dark)、\(contrast)、\(reduce)）")
            }
        }
    }
}

// A3-3：非待機時，深淺色、對比、透明度、外觀、告警標記、畫出的計時任一改變 → key 改變；showTimer 關掉時計時不影響。
func testRFIconKeyChangesWithInputs() throws {
    for appearance in MenuBarAppearance.allCases where appearance != MenuBarAppearance.idle {
        var m = mrtRFModel(mrtRFStatus())
        m.appearance = appearance
        let base = menuBarIconKey(m, dark: false, increaseContrast: false, reduceTransparency: false, showTimer: true)
        let same = menuBarIconKey(m, dark: false, increaseContrast: false, reduceTransparency: false, showTimer: true)
        let dark = menuBarIconKey(m, dark: true, increaseContrast: false, reduceTransparency: false, showTimer: true)
        let contrast = menuBarIconKey(m, dark: false, increaseContrast: true, reduceTransparency: false, showTimer: true)
        let reduce = menuBarIconKey(m, dark: false, increaseContrast: false, reduceTransparency: true, showTimer: true)
        mrtExpect(same == base, "\(appearance.rawValue)：輸入相同 → key 相同")
        mrtExpect(dark != base, "\(appearance.rawValue)：深淺色改變")
        mrtExpect(contrast != base, "\(appearance.rawValue)：增加對比改變")
        mrtExpect(reduce != base, "\(appearance.rawValue)：減少透明度改變")
    }

    let recording = mrtRFModel(mrtRFStatus())
    let muted = mrtRFModel(mrtRFStatus(micMuted: true))
    let nextSecond = mrtRFModel(mrtRFStatus(), after: 1)
    mrtExpect(recording.timerText != nextSecond.timerText, "前提：過 1 秒計時不同")
    let shown = menuBarIconKey(recording, dark: true, increaseContrast: false, reduceTransparency: false, showTimer: true)
    let shownMuted = menuBarIconKey(muted, dark: true, increaseContrast: false, reduceTransparency: false, showTimer: true)
    let shownNext = menuBarIconKey(nextSecond, dark: true, increaseContrast: false, reduceTransparency: false,
                                   showTimer: true)
    mrtExpect(shownMuted != shown, "外觀改變（麥克風靜音）")
    mrtExpect(shownNext != shown, "畫出的計時改變")
    let hidden = menuBarIconKey(recording, dark: true, increaseContrast: false, reduceTransparency: false,
                                showTimer: false)
    let hiddenNext = menuBarIconKey(nextSecond, dark: true, increaseContrast: false, reduceTransparency: false,
                                    showTimer: false)
    mrtExpect(hidden == hiddenNext, "showTimer 為 false：計時改變不得重畫")
    mrtExpect(hidden != shown, "計時由顯示改為不顯示也要重畫")

    var plain = mrtRFModel(mrtRFStatus(paused: true))
    plain.alertBadge = false
    var badged = plain
    badged.alertBadge = true
    let plainKey = menuBarIconKey(plain, dark: true, increaseContrast: false, reduceTransparency: false, showTimer: true)
    let badgedKey = menuBarIconKey(badged, dark: true, increaseContrast: false, reduceTransparency: false, showTimer: true)
    mrtExpect(plainKey != badgedKey, "告警標記改變")
}

// A3-4：外觀監聽在 0.5 秒內重複觸發只重畫一次。
func testRFAppearanceDebounce() throws {
    let interval: Double = appearanceRedrawMinInterval
    mrtNear(interval, 0.5, tol: 0, "去抖間隔")
    var d = TriggerDebouncer(interval: interval)
    mrtExpect(d.accept("appearance", at: 100), "第一次觸發要重畫")
    for t in [100.0, 100.01, 100.25, 100.49] {
        mrtExpect(!d.accept("appearance", at: t), "0.5 秒內重複觸發不重畫（\(t)）")
    }
    mrtExpect(d.accept("appearance", at: 100.5), "滿 0.5 秒後再觸發要重畫")
    mrtExpect(!d.accept("appearance", at: 100.9), "由上一次重畫起算")
}

// C3-1：告警都已解除而且仍在錄製中 → 回到錄製中（靜音時為靜音外觀）。
func testRFClearedAlertRestoresRecording() throws {
    let cleared = [mrtRFAlert(180, .silenceSystem, "系統聲音告警", clearedAt: 200),
                   mrtRFAlert(240, .silenceMic, "麥克風告警", clearedAt: 250)]
    let m = mrtRFModel(mrtRFStatus(warnings: cleared))
    mrtEqual(m.appearance, MenuBarAppearance.recording)
    mrtEqual(m.state, MenuBarState.recording)
    mrtExpect(m.canStop, "仍可停止")
    mrtExpect(m.statusLine.hasPrefix("錄製中") && !m.statusLine.contains("告警"), "狀態列不得再寫告警：\(m.statusLine)")
    let muted = mrtRFModel(mrtRFStatus(warnings: cleared, micMuted: true))
    mrtEqual(muted.appearance, MenuBarAppearance.recordingMuted)
    mrtEqual(muted.state, MenuBarState.recording)
}

// C3-2：還有任一則未解除 → 維持告警，狀態列用最新一則未解除的訊息。
func testRFOtherActiveAlertKeepsWarning() throws {
    let m = mrtRFModel(mrtRFStatus(warnings: [mrtRFAlert(100, .black, "畫面全黑"),
                                              mrtRFAlert(180, .silenceSystem, "系統聲音告警"),
                                              mrtRFAlert(240, .silenceMic, "麥克風告警", clearedAt: 250)]))
    mrtEqual(m.appearance, MenuBarAppearance.recordingAlert)
    mrtEqual(m.state, MenuBarState.warning)
    mrtEqual(m.statusLine, "告警：系統聲音告警", "最新一則已解除，應取未解除中最新的")
}

// C3-3：暫停中、收尾中、背景收尾中的告警標記與則數只計未解除的。
func testRFPausedAndFinalizingCountActiveOnly() throws {
    let cleared = [mrtRFAlert(180, .silenceSystem, "系統聲音告警", clearedAt: 200),
                   mrtRFAlert(240, .silenceMic, "麥克風告警", clearedAt: 250)]
    let mixed = cleared + [mrtRFAlert(260, .black, "畫面全黑")]

    let paused = mrtRFModel(mrtRFStatus(warnings: mixed, paused: true))
    mrtEqual(paused.appearance, MenuBarAppearance.paused)
    mrtExpect(paused.alertBadge, "還有未解除的告警")
    mrtContains(paused.statusLine, "（告警 1 則）")
    let pausedClear = mrtRFModel(mrtRFStatus(warnings: cleared, paused: true))
    mrtExpect(!pausedClear.alertBadge, "都已解除 → 沒有角標")
    mrtExpect(!pausedClear.statusLine.contains("告警"), "都已解除 → 不寫則數：\(pausedClear.statusLine)")

    for phase in [RecordPhase.stopping, RecordPhase.finalizing] {
        mrtEqual(mrtRFModel(mrtRFStatus(phase, warnings: mixed)).statusLine, "收尾中…（告警 1 則）", phase.rawValue)
        mrtEqual(mrtRFModel(mrtRFStatus(phase, warnings: cleared)).statusLine, "收尾中…", phase.rawValue)
    }

    func background(_ warnings: [RecordWarning]) -> String {
        var s = mrtRFStatus(.finalizing, warnings: warnings)
        s.background = true
        return applyBackgroundFinalize(mrtRFModel(s), status: s,
                                       jobs: [BackgroundFinalizeJob(status: s, ownerAlive: true)]).statusLine
    }
    mrtEqual(background(mixed), "背景收尾中…（告警 1 則）・\(mrtMSSessionName)")
    mrtEqual(background(cleared), "背景收尾中…・\(mrtMSSessionName)")
}

// C3-4：沒有未解除的告警 → latestAlertMessage 回 nil；VoiceOver 與 toolTip 不含「有告警」。
func testRFLatestAlertMessageActiveOnly() throws {
    func latest(_ s: RecordStatus?) -> String? { latestAlertMessage(s) }
    mrtEqual(latest(nil), nil, "沒有狀態檔")
    mrtEqual(latest(mrtRFStatus()), nil, "沒有告警")
    mrtEqual(latest(mrtRFStatus(warnings: [mrtRFAlert(10, .deviceChange, "換裝置")])), nil, "紀錄類不算")

    let cleared = mrtRFStatus(warnings: [mrtRFAlert(180, .silenceMic, "麥克風告警", clearedAt: 200)])
    mrtEqual(latest(cleared), nil, "都已解除")
    let m = mrtRFModel(cleared)
    let label = menuBarAccessibilityLabel(appearance: m.appearance, alertBadge: m.alertBadge, spoken: m.spokenDuration,
                                          alertText: latest(cleared), status: m.statusLine)
    mrtExpect(!label.contains("有告警"), "toolTip 與 VoiceOver 不得含「有告警」：\(label)")

    // 順序不代表新舊：取 t 最大的未解除告警
    let mixed = mrtRFStatus(warnings: [mrtRFAlert(180, .silenceSystem, "系統聲音告警"), mrtRFAlert(100, .black, "畫面全黑"),
                                       mrtRFAlert(240, .silenceMic, "麥克風告警", clearedAt: 250)])
    mrtEqual(latest(mixed), "系統聲音告警")
}

// C3-5：浮動視窗的告警文字。current 為 nil → nil；沒有未解除的 → nil；其餘為最新一則未解除告警的 40 字截斷。
func testRFHudAlertText() throws {
    func text(_ current: String?, _ warnings: [RecordWarning]) -> String? {
        hudAlertText(current: current, warnings: warnings)
    }
    let system = mrtRFAlert(180, .silenceSystem, "系統聲音告警")
    mrtEqual(text(nil, [system]), nil, "原本沒有顯示文字就不補顯示")
    mrtEqual(text("系統聲音告警", []), nil, "沒有告警")
    mrtEqual(text("系統聲音告警", [mrtRFAlert(180, .silenceSystem, "系統聲音告警", clearedAt: 200)]), nil, "都已解除 → 清掉")
    mrtEqual(text("麥克風告警", [system, mrtRFAlert(240, .silenceMic, "麥克風告警", clearedAt: 250)]), "系統聲音告警",
             "還有其他未解除的 → 換成其中最新一則")
    let long = String(repeating: "長", count: 50)
    mrtEqual(text("舊文字", [mrtRFAlert(300, .black, long)]), String(repeating: "長", count: 39) + "…", "40 字截斷")
}

// C3-6：只填上 clearedAt 不是新告警；同一種解除後再次發生是新的一筆。
func testRFClearedIsNotNewAlert() throws {
    let before = [mrtRFAlert(180, .silenceMic, "麥克風告警")]
    let cleared = [mrtRFAlert(180, .silenceMic, "麥克風告警", clearedAt: 200)]
    mrtEqual(newAlertWarnings(previous: before, current: cleared), [], "只填上 clearedAt")
    let again = mrtRFAlert(420, .silenceMic, "麥克風告警")
    mrtEqual(newAlertWarnings(previous: cleared, current: cleared + [again]), [again], "解除後再次無聲")
}

// C3-11：讀取中再收到要求不另開讀取，完成後只再讀一輪。
// finish() 回 again == true 時視為下一輪已開始，呼叫端直接去讀，不必再 request()。
func testRFRefreshGateCoalesces() throws {
    var g = RefreshGate()
    mrtExpect(g.request(), "閒置時的要求 → 現在開始讀")
    for _ in 0..<3 { mrtExpect(!g.request(), "讀取中 → 不另開讀取") }
    mrtExpect(g.finish().again, "讀取中收過要求 → 再讀一輪")
    mrtExpect(!g.finish().again, "要求多次也只再讀一輪")
    mrtExpect(g.request(), "回到閒置 → 可以再開始讀")
    mrtExpect(!g.finish().again, "讀取中沒有要求 → 不再讀")
}

// C3-11、C3-13：讀取中收到的後續動作要等下一輪完成才執行；每個動作只執行一次。
func testRFRefreshGateTokens() throws {
    var g = RefreshGate()
    mrtExpect(g.request(token: 1), "閒置時的要求算這一輪")
    mrtExpect(!g.request(token: 2), "讀取中")
    mrtExpect(!g.request(), "沒帶後續動作的要求")
    mrtExpect(!g.request(token: 3), "讀取中")
    let first = g.finish()
    mrtEqual(first.tokens, [1], "這一輪只執行開始讀之前要求的動作")
    mrtExpect(first.again, "還有下一輪")
    mrtExpect(!g.request(token: 4), "第二輪讀取中")
    let second = g.finish()
    mrtEqual(second.tokens, [2, 3], "第一輪讀取中的要求在第二輪完成後執行，順序不變")
    mrtExpect(second.again, "第二輪讀取中又有要求")
    let third = g.finish()
    mrtEqual(third.tokens, [4])
    mrtExpect(!third.again, "沒有新的要求")
    mrtExpect(g.request(), "回到閒置")
    let last = g.finish()
    mrtExpect(last.tokens.isEmpty, "執行過的動作不得再執行")
    mrtExpect(!last.again, "沒有新的要求")
}

// B2-1、B2-3：錄製中只有程序已不在、場次存在、段落待收尾才算異常中止（正常錄製中不得誤報）。
func testRFAbnormalStopRecordingGuards() throws {
    let s = mrtMSStatus(.recording)
    mrtEqual(abnormalStopSession(status: s, pidAlive: true, sessionExists: true, segmentsPending: true), nil, "正常錄製中")
    mrtEqual(abnormalStopSession(status: s, pidAlive: false, sessionExists: false, segmentsPending: true), nil, "場次不存在")
    mrtEqual(abnormalStopSession(status: s, pidAlive: false, sessionExists: true, segmentsPending: false), nil, "已收尾")
}

// B2-4、C3-14：連續兩份 seq 不同的快照都判定同一 runId 才通知；同一 runId 只通知一次；啟動檢查已通知的不再通知。
func testRFAbnormalStopWatch() throws {
    var w = AbnormalStopWatch()
    mrtExpect(!w.observe(runId: "A", seq: 1), "第一份不通知")
    mrtExpect(!w.observe(runId: "A", seq: 1), "同一個 seq 重複觀察不多算")
    mrtExpect(!w.observe(runId: "A", seq: 1), "同一個 seq 重複觀察不多算")
    mrtExpect(w.observe(runId: "A", seq: 2), "連續第二份 → 通知")
    mrtExpect(!w.observe(runId: "A", seq: 2), "同一份不重複通知")
    mrtExpect(!w.observe(runId: "A", seq: 3), "同一 runId 只通知一次")
    mrtExpect(!w.observe(runId: "B", seq: 4), "換一場要重新算")
    mrtExpect(w.observe(runId: "B", seq: 5), "另一場連續兩份 → 通知")
    mrtExpect(!w.observe(runId: "A", seq: 6), "回到已通知的那一場")
    mrtExpect(!w.observe(runId: "A", seq: 7), "已通知過的不再通知")

    var broken = AbnormalStopWatch()
    mrtExpect(!broken.observe(runId: "A", seq: 1), "第一份")
    mrtExpect(!broken.observe(runId: nil, seq: 2), "中間一份正常")
    mrtExpect(!broken.observe(runId: "A", seq: 3), "不連續 → 重新算")
    mrtExpect(broken.observe(runId: "A", seq: 4), "連續第二份")

    var launched = AbnormalStopWatch()
    launched.markNotified("A")
    mrtExpect(!launched.observe(runId: "A", seq: 1), "啟動檢查已通知")
    mrtExpect(!launched.observe(runId: "A", seq: 2), "啟動檢查已通知")
}

// A4-3：notice 不存在、值不認得、runId 不是這一次、讀不到或 JSON 壞 → nil。
func testRFPrepNoticeParsing() throws {
    func parse(_ json: String?) -> String? {
        let notice = prepNotice(pipelineState: json.map { mrtMSPipeline($0) }, runId: "R1")
        return notice?.rawValue
    }
    mrtEqual(parse(#"{"prep":{"runId":"R1","notice":"no_meeting_audio"}}"#), "no_meeting_audio")
    mrtEqual(parse(#"{"prep":{"runId":"R1","notice":"no_speech"}}"#), "no_speech")
    mrtEqual(parse(#"{"prep":{"runId":"R1"}}"#), nil, "沒有 notice")
    mrtEqual(parse(#"{"prep":{"runId":"R1","notice":"something_else"}}"#), nil, "值不認得")
    mrtEqual(parse(#"{"prep":{"runId":"R1","notice":1}}"#), nil, "型別不對")
    mrtEqual(parse(#"{"prep":{"runId":"R0","notice":"no_speech"}}"#), nil, "上一次的 notice")
    mrtEqual(parse(#"{"stages":{}}"#), nil, "沒有 prep")
    mrtEqual(parse("{not json"), nil, "JSON 壞")
    mrtEqual(parse(nil), nil, "讀不到檔")
}

// A4-1、A4-2、A4-3：完成時依 notice 換字；沒有 notice 與現在相同；失敗時不看 notice。
func testRFPrepNotificationNotices() throws {
    let noAudio = prepNotification(outcome: PrepOutcome.ok, exitCode: 0, label: mrtMSLabel,
                                   notice: PrepNotice.noMeetingAudio)
    mrtEqual(noAudio.title, "前處理完成，但沒有會議聲音")
    mrtEqual(noAudio.body, "\(mrtMSLabel)：沒有錄到會議聲音，可能找不到音源")
    let noSpeech = prepNotification(outcome: PrepOutcome.ok, exitCode: 0, label: mrtMSLabel, notice: PrepNotice.noSpeech)
    mrtEqual(noSpeech.title, "前處理完成")
    mrtEqual(noSpeech.body, "\(mrtMSLabel)：沒有偵測到人聲")
    let none: PrepNotice? = nil
    let plain = prepNotification(outcome: PrepOutcome.ok, exitCode: 0, label: mrtMSLabel, notice: none)
    mrtEqual(plain.title, "前處理完成")
    mrtEqual(plain.body, mrtMSLabel)

    let failures: [(PrepOutcome, Int32)] = [(PrepOutcome.failed(["diarize"]), 0), (PrepOutcome.unknown, 0),
                                            (PrepOutcome.ok, 3)]
    for (outcome, code) in failures {
        let before = prepNotification(outcome: outcome, exitCode: code, label: mrtMSLabel)
        let after = prepNotification(outcome: outcome, exitCode: code, label: mrtMSLabel, notice: PrepNotice.noSpeech)
        mrtEqual(after.title, "前處理失敗")
        mrtEqual(after.title, before.title, "失敗時不看 notice")
        mrtEqual(after.body, before.body, "失敗時不看 notice")
    }
}
