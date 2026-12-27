// recorder-fixes 的 capture 子計劃（specs/recorder-fixes/sub/capture/spec.md §4；條號 C-4.x.y）：
// 睡眠換段、聲音時間戳補正、無聲告警與解除、音訊檢查重試、有聲音的視窗排前面。
// 時間單位為秒；app、路徑、時刻都是範例值。
import AVFoundation
import CoreMedia
import Foundation

let mrtRFCaptureTests: [MRTCase] = [
    ("testRFSleepClock", testRFSleepClock),
    ("testRFSchedulerWake", testRFSchedulerWake),
    ("testRFSchedulerWakePriority", testRFSchedulerWakePriority),
    ("testRFSchedulerWakeMergeAndPause", testRFSchedulerWakeMergeAndPause),
    ("testRFSchedulerWakeClearedByOtherSwitch", testRFSchedulerWakeClearedByOtherSwitch),
    ("testRFSchedulerHeldAudioSleep", testRFSchedulerHeldAudioSleep),
    ("testRFSchedulerHeldAudioOtherSwitch", testRFSchedulerHeldAudioOtherSwitch),
    ("testRFAudioLagBehind", testRFAudioLagBehind),
    ("testRFAudioLagRecovers", testRFAudioLagRecovers),
    ("testRFAudioLagQueuedBeforeWake", testRFAudioLagQueuedBeforeWake),
    ("testRFAudioLagQueuedBacklogOverOneSecond", testRFAudioLagQueuedBacklogOverOneSecond),
    ("testRFAudioLagSecondSleepAddsUp", testRFAudioLagSecondSleepAddsUp),
    ("testRFAudioLagTwoWakesBeforeAudio", testRFAudioLagTwoWakesBeforeAudio),
    ("testRFAudioLagSecondSleepAfterLateFirst", testRFAudioLagSecondSleepAfterLateFirst),
    ("testRFAudioLagSecondSleepNoOverlap", testRFAudioLagSecondSleepNoOverlap),
    ("testRFAudioLagCongestionRecovers", testRFAudioLagCongestionRecovers),
    ("testRFAudioLagThresholdEdges", testRFAudioLagThresholdEdges),
    ("testRFAudioLagForwardSteady", testRFAudioLagForwardSteady),
    ("testRFAudioLagForwardJitter", testRFAudioLagForwardJitter),
    ("testRFAudioLagForwardTracksIndependent", testRFAudioLagForwardTracksIndependent),
    ("testRFAudioLagShrinkingNotCorrected", testRFAudioLagShrinkingNotCorrected),
    ("testRFAudioLagOvercorrectedRecomputes", testRFAudioLagOvercorrectedRecomputes),
    ("testRFAudioLagOvercorrectedThenRecovers", testRFAudioLagOvercorrectedThenRecovers),
    ("testRFAudioLagWakeDuringCheck", testRFAudioLagWakeDuringCheck),
    ("testRFAudioLagLongSilenceAfterWake", testRFAudioLagLongSilenceAfterWake),
    ("testRFAudioLagCorrectFromStart", testRFAudioLagCorrectFromStart),
    ("testRFAudioLagRecoveredButCongested", testRFAudioLagRecoveredButCongested),
    ("testRFSleepLedgerTwoSleepsOneSegment", testRFSleepLedgerTwoSleepsOneSegment),
    ("testRFSleepLedgerRounding", testRFSleepLedgerRounding),
    ("testRFAudioHoldForwardLagAligned", testRFAudioHoldForwardLagAligned),
    ("testRFAudioHoldCongestionKeepsTimestamps", testRFAudioHoldCongestionKeepsTimestamps),
    ("testRFAudioHoldPassesOldAudio", testRFAudioHoldPassesOldAudio),
    ("testRFAudioHoldReleasedUndecided", testRFAudioHoldReleasedUndecided),
    ("testRFAudioHoldThenWentBack", testRFAudioHoldThenWentBack),
    ("testRFAudioHoldTracksIndependent", testRFAudioHoldTracksIndependent),
    ("testRFAudioHoldBriefThenGap", testRFAudioHoldBriefThenGap),
    ("testRFAudioHoldBurstReleasedAsIs", testRFAudioHoldBurstReleasedAsIs),
    ("testRFAudioHoldBurstThenSteady", testRFAudioHoldBurstThenSteady),
    ("testRFSchedulerPrevAwaitsAudioAfterWake", testRFSchedulerPrevAwaitsAudioAfterWake),
    ("testRFSchedulerDeviceChangeWaitsForHeldAudio", testRFSchedulerDeviceChangeWaitsForHeldAudio),
    ("testRFSchedulerPauseKeepsAwaitingAudio", testRFSchedulerPauseKeepsAwaitingAudio),
    ("testRFSchedulerAwaitingAcrossSwitches", testRFSchedulerAwaitingAcrossSwitches),
    ("testRFSchedulerFormatChangeKeepsAwaitingAudio", testRFSchedulerFormatChangeKeepsAwaitingAudio),
    ("testRFSegmentAudioFormatConverts", testRFSegmentAudioFormatConverts),
    ("testRFSegmentAudioFormatWritten", testRFSegmentAudioFormatWritten),
    ("testRFSegmentAudioFormatGap", testRFSegmentAudioFormatGap),
    ("testRFRetimedAudioSample", testRFRetimedAudioSample),
    ("testRFSleepNotificationText", testRFSleepNotificationText),
    ("testRFSleepLedger", testRFSleepLedger),
    ("testRFSleepEventKeys", testRFSleepEventKeys),
    ("testRFSilenceConstant", testRFSilenceConstant),
    ("testRFSilence179And180", testRFSilence179And180),
    ("testRFSilenceFromStart", testRFSilenceFromStart),
    ("testRFSilenceIntermittent", testRFSilenceIntermittent),
    ("testRFSilenceMessage", testRFSilenceMessage),
    ("testRFSilenceClearedAndAgain", testRFSilenceClearedAndAgain),
    ("testRFSilenceResetKeepsActive", testRFSilenceResetKeepsActive),
    ("testRFClearingAndActiveAlerts", testRFClearingAndActiveAlerts),
    ("testRFWarningKeys", testRFWarningKeys),
    ("testRFProbeRetryDelay", testRFProbeRetryDelay),
    ("testRFAudibleFirst", testRFAudibleFirst),
    ("testRFAudibleFallback", testRFAudibleFallback),
    ("testRFAudibleBundleIDs", testRFAudibleBundleIDs),
    ("testRFOutermostAppPath", testRFOutermostAppPath),
]

// MARK: - B1 睡眠後換段

// C-4.1.1
func testRFSleepClock() throws {
    mrtEqual(sleepMinSeconds, 0.5, "sleepMinSeconds")
    var c = SleepClock()
    mrtEqual(c.observe(host: 100, continuous: 150), nil, "第一次呼叫")
    mrtEqual(c.observe(host: 110, continuous: 160), nil, "差不變")
    mrtNear(c.observe(host: 111, continuous: 183), 22.0, tol: 1e-6, "差多了 22 秒")
    mrtEqual(c.observe(host: 112, continuous: 184), nil, "同一次睡眠只回一次")
    mrtEqual(c.observe(host: 113, continuous: 185.4), nil, "只增加 0.4 秒")

    var d = SleepClock()
    _ = d.observe(host: 100, continuous: 100)
    mrtNear(d.observe(host: 101, continuous: 101.5), 0.5, tol: 1e-9, "恰 0.5 秒算睡眠")
    mrtNear(d.observe(host: 102, continuous: 112.5), 10.0, tol: 1e-9, "再睡一次只回這次增加的")
}

/// 第 1 段從 0 秒開始、三路都有內容的排程器。
func mrtRFScheduler() -> SegmentScheduler {
    var s = SegmentScheduler(segmentSeconds: 60)
    _ = s.handle(mrtS(.video, 0.0, 0.0))
    _ = s.handle(mrtS(.system, 0.0, 0.02))
    _ = s.handle(mrtS(.mic, 0.0, 0.02))
    return s
}

func mrtRFOpens(_ actions: [SchedulerAction]) -> [SchedulerAction] {
    actions.filter { if case .open = $0 { return true } else { return false } }
}

// C-4.1.2
func testRFSchedulerWake() throws {
    var s = mrtRFScheduler()
    mrtEqual(s.wakePoint, nil, "沒睡過")
    mrtEqual(s.handle(.wake(at: 30)), [], ".wake 本身不產生動作")
    mrtEqual(s.wakePoint, 30, "記住 D")
    mrtEqual(s.handle(mrtS(.system, 29.90, 29.92)), [.write(segment: 1, track: .system)], "start < D 照舊寫進目前段")
    mrtEqual(s.handle(mrtS(.mic, 29.99, 30.01)), [.write(segment: 1, track: .mic)], "start < D（跨過 D）也不換段")
    mrtEqual(s.wakePoint, 30, "還沒換段，D 仍在")
    mrtEqual(s.handle(mrtS(.video, 30.5, 30.5)),
             [.open(segment: 2, reason: .sleep, boundary: 30.5), .write(segment: 2, track: .video)],
             "第一個 start ≥ D 的 sample 開新段，邊界＝它的 start")
    mrtEqual(s.prev, 1, "舊段轉成 prev")
    mrtEqual(s.wakePoint, nil, "換段後清掉 D")
    mrtEqual(mrtRFOpens(s.handle(mrtS(.system, 30.6, 30.62))), [], "同一次睡眠只換一次段")

    var e = mrtRFScheduler()
    _ = e.handle(.wake(at: 30))
    mrtEqual(mrtRFOpens(e.handle(mrtS(.system, 30, 30.02))), [.open(segment: 2, reason: .sleep, boundary: 30)], "start 恰等於 D")
}

// C-4.1.3
func testRFSchedulerWakePriority() throws {
    var p = mrtRFScheduler()
    _ = p.handle(.wake(at: 50))
    mrtEqual(mrtRFOpens(p.handle(mrtS(.video, 61, 61))), [.open(segment: 2, reason: .sleep, boundary: 61)],
             "同時符合定期換段：只開一段、原因 sleep")
    mrtEqual(mrtRFOpens(p.handle(mrtS(.video, 120.5, 120.5))), [], "下一個定期邊界不是 120")
    mrtEqual(mrtRFOpens(p.handle(mrtS(.video, 121, 121))), [.open(segment: 3, reason: .periodic, boundary: 121)],
             "下一個定期邊界＝新段起點＋60")

    var f = mrtRFScheduler()
    _ = f.handle(.wake(at: 30))
    mrtEqual(mrtRFOpens(f.handle(mrtS(.mic, 31, 31.02, formatChanged: true))), [.open(segment: 2, reason: .sleep, boundary: 31)],
             "同時符合格式變更：只開一段、原因 sleep")
    mrtEqual(mrtRFOpens(f.handle(mrtS(.mic, 31.02, 31.04))), [], "不再因格式變更多換一段")
}

// C-4.1.4
func testRFSchedulerWakeMergeAndPause() throws {
    var s = mrtRFScheduler()
    _ = s.handle(.wake(at: 30))
    mrtEqual(s.handle(.wake(at: 35)), [], "第二個 .wake 不產生動作")
    mrtEqual(s.wakePoint, 35, "以較晚的 D 為準")
    mrtEqual(s.handle(mrtS(.system, 32, 32.02)), [.write(segment: 1, track: .system)], "早於較晚的 D，不換段")
    mrtEqual(mrtRFOpens(s.handle(mrtS(.system, 35.5, 35.52))), [.open(segment: 2, reason: .sleep, boundary: 35.5)])
    mrtEqual(mrtRFOpens(s.handle(mrtS(.system, 36, 36.02))), [], "兩次睡眠只換一次段")

    var p = mrtRFScheduler()
    _ = p.handle(mrtS(.system, 20, 20.02))
    _ = p.handle(.pause)
    mrtEqual(p.handle(.wake(at: 30)), [], "暫停中")
    mrtEqual(p.wakePoint, nil, "暫停中不記 D")
    _ = p.handle(.resume)
    mrtEqual(p.handle(.wake(at: 40)), [], "等待繼續")
    mrtEqual(p.wakePoint, nil, "等待繼續時不記 D")
    mrtEqual(mrtRFOpens(p.handle(mrtS(.system, 41, 41.02))), [.open(segment: 2, reason: .resume, boundary: 41)], "由繼續開新段")
    mrtEqual(mrtRFOpens(p.handle(mrtS(.system, 41.02, 41.04))), [], "不因睡眠多換一段")

    var t = mrtRFScheduler()
    _ = t.handle(.stop)
    mrtEqual(t.handle(.wake(at: 30)), [], "已停止")
    mrtEqual(t.wakePoint, nil, "已停止時不記 D")
}

// C-4.1.20
func testRFSchedulerWakeClearedByOtherSwitch() throws {
    var w = mrtRFScheduler()
    _ = w.handle(.wake(at: 30))
    _ = w.handle(.writerFailed(segment: 1))
    mrtEqual(mrtRFOpens(w.handle(mrtS(.video, 31, 31))), [.open(segment: 2, reason: .writerFailure, boundary: 31)],
             "原因維持 writerFailure")
    mrtEqual(w.wakePoint, nil, "writerFailure 開的新段清掉 D")
    mrtEqual(mrtRFOpens(w.handle(mrtS(.video, 32, 32))), [], "不因同一次睡眠多換一段")

    var r = mrtRFScheduler()
    _ = r.handle(mrtS(.system, 20, 20.02))
    _ = r.handle(.wake(at: 30))
    _ = r.handle(.pause)
    _ = r.handle(.resume)
    mrtEqual(mrtRFOpens(r.handle(mrtS(.video, 40, 40))), [.open(segment: 2, reason: .resume, boundary: 40)], "原因維持 resume")
    mrtEqual(r.wakePoint, nil, "resume 開的新段清掉 D")
    mrtEqual(mrtRFOpens(r.handle(mrtS(.video, 41, 41))), [], "不因同一次睡眠多換一段")
}

// C-4.1.21：影片先開新段時，段落起點提早到還留著的聲音（不早於 D），放出時才寫得進新段
func testRFSchedulerHeldAudioSleep() throws {
    func opened(held: Double?) -> (SegmentScheduler, [SchedulerAction]) {
        var s = mrtRFScheduler()
        _ = s.handle(.wake(at: 30))
        s.heldAudioStart = held
        let actions = s.handle(mrtS(.video, 31, 31))
        return (s, actions)
    }
    var (s, actions) = opened(held: 30.25)
    mrtEqual(actions, [.open(segment: 2, reason: .sleep, boundary: 30.25), .write(segment: 2, track: .video)],
             "起點＝留著的聲音的起點")
    mrtEqual(s.wakePoint, nil, "換段後清掉 D")
    s.heldAudioStart = nil
    mrtEqual(s.handle(mrtS(.system, 30.25, 30.27)), [.write(segment: 2, track: .system)], "放出的第一個聲音只進新段，不丟、不進舊段")
    mrtEqual(mrtRFOpens(s.handle(mrtS(.video, 90, 90))), [], "還沒到新段起點＋60")
    mrtEqual(mrtRFOpens(s.handle(mrtS(.video, 90.25, 90.25))), [.open(segment: 3, reason: .periodic, boundary: 90.25)],
             "定期換段從提早後的起點算")

    mrtEqual(mrtRFOpens(opened(held: 29.5).1), [.open(segment: 2, reason: .sleep, boundary: 30)], "不早於 D")
    mrtEqual(mrtRFOpens(opened(held: 31.5).1), [.open(segment: 2, reason: .sleep, boundary: 31)], "留著的比較晚：不得往後延")
    mrtEqual(mrtRFOpens(opened(held: nil).1), [.open(segment: 2, reason: .sleep, boundary: 31)], "沒有留著的聲音")
}

// C-4.1.21：同上，新段由繼續或 writer 失敗開；繼續時不早於停止點 E，沒睡過時不提早
func testRFSchedulerHeldAudioOtherSwitch() throws {
    func resumed(held: Double) -> [SchedulerAction] {
        var s = mrtRFScheduler()
        _ = s.handle(mrtS(.system, 20, 20.5))      // 停止點 E＝20.5
        _ = s.handle(.pause)
        _ = s.handle(.resume)
        s.heldAudioStart = held
        return mrtRFOpens(s.handle(mrtS(.video, 40, 40)))
    }
    mrtEqual(resumed(held: 39.5), [.open(segment: 2, reason: .resume, boundary: 39.5)], "繼續：提早到留著的聲音")
    mrtEqual(resumed(held: 20.25), [.open(segment: 2, reason: .resume, boundary: 20.5)], "繼續：不早於停止點 E")

    func failed(wake: Double?, held: Double) -> [SchedulerAction] {
        var s = mrtRFScheduler()
        if let wake { _ = s.handle(.wake(at: wake)) }
        _ = s.handle(.writerFailed(segment: 1))
        s.heldAudioStart = held
        return mrtRFOpens(s.handle(mrtS(.video, 31, 31)))
    }
    mrtEqual(failed(wake: 30, held: 30.25), [.open(segment: 2, reason: .writerFailure, boundary: 30.25)], "writer 失敗：提早到留著的聲音")
    mrtEqual(failed(wake: 30, held: 29.5), [.open(segment: 2, reason: .writerFailure, boundary: 30)], "writer 失敗：不早於 D")
    mrtEqual(failed(wake: nil, held: 30.25), [.open(segment: 2, reason: .writerFailure, boundary: 31)], "沒有等待換段的睡眠：不提早")
}

// C-4.1.6
func testRFAudioLagBehind() throws {
    mrtEqual(audioLagThresholdSeconds, 1.0, "audioLagThresholdSeconds")
    var c = AudioLagCorrector()
    mrtNear(c.offset(.system, end: 99.90, arrival: 99.95), 0, tol: 1e-9, "睡前")
    mrtNear(c.offset(.mic, end: 99.85, arrival: 99.95), 0, tol: 1e-9, "睡前")
    c.wake(at: 100)
    mrtNear(c.offset(.system, end: 89.00, arrival: 100.05), 11.0, tol: 0.01, "arrival − end＝11.05，扣掉睡前延遲 0.05")
    mrtNear(c.offset(.mic, end: 84.00, arrival: 100.10), 16.0, tol: 0.01, "麥克風各自計算（睡前延遲 0.10）")
    mrtNear(c.offset(.system, end: 89.02, arrival: 100.07), 11.0, tol: 0.01, "持續套用")
    mrtNear(c.offset(.mic, end: 84.02, arrival: 100.12), 16.0, tol: 0.01, "持續套用")

    var small = AudioLagCorrector()
    _ = small.offset(.system, end: 99.90, arrival: 99.95)
    small.wake(at: 100)
    mrtNear(small.offset(.system, end: 99.20, arrival: 100.05), 0, tol: 1e-9, "落後 0.8 秒不補正")

    var never = AudioLagCorrector()
    _ = never.offset(.system, end: 99.90, arrival: 99.95)
    mrtNear(never.offset(.system, end: 89.00, arrival: 100.05), 0, tol: 1e-9, "沒有睡過一律 0")
}

// C-4.1.7
func testRFAudioLagRecovers() throws {
    var a = AudioLagCorrector()
    _ = a.offset(.system, end: 99.90, arrival: 99.95)
    a.wake(at: 100)
    mrtNear(a.offset(.system, end: 111.00, arrival: 111.05), 0, tol: 1e-9, "情況 a：晚到但時間戳正確")

    var b = AudioLagCorrector()
    _ = b.offset(.system, end: 99.90, arrival: 99.95)
    b.wake(at: 100)
    mrtNear(b.offset(.system, end: 89.00, arrival: 100.05), 11.0, tol: 0.01, "前提：已補正 11 秒")
    mrtNear(b.offset(.system, end: 90.00, arrival: 100.70), 11.0, tol: 0.01, "補正後只超前 0.3 秒，仍套用")
    mrtNear(b.offset(.system, end: 101.00, arrival: 101.05), 0, tol: 1e-9, "時間戳自己恢復（補正後超前 ≥ 0.5 秒）")
    mrtNear(b.offset(.system, end: 101.02, arrival: 101.07), 0, tol: 1e-9, "恢復後維持 0")
}

/// 一個 20 毫秒的聲音緩衝經過補正的結果。real＝它真正的結束時刻；start、end＝補正後的起訖。
struct RFHeard {
    let real: Double, offset: Double, start: Double, end: Double
}

/// 連續餵 count 個 20 毫秒的緩衝。第 1 個的真正結束時刻是 real，時間戳比真正時刻晚 behind 秒；
/// 平時在真正結束後 0.05 秒送達；notBefore 是最早的送達時刻（睡前排隊、壅塞後一次送達）。
func mrtRFHear(_ c: inout AudioLagCorrector, _ s: AudioSource = .system, real: Double, count: Int, behind: Double = 0,
               notBefore: Double = 0) -> [RFHeard] {
    (0..<count).map { i in
        let r = real + Double(i) * 0.02
        let end = r - behind
        let offset = c.offset(s, end: end, arrival: max(r + 0.05, notBefore))
        return RFHeard(real: r, offset: offset, start: end + offset - 0.02, end: end + offset)
    }
}

/// 補正後每個緩衝都不得早於前一個的結尾；只報第一處。
func mrtRFNoOverlap(_ heard: [RFHeard], _ msg: String, line: UInt = #line) {
    for (a, b) in zip(heard, heard.dropFirst()) where b.start < a.end - 1e-6 {
        mrtFail("\(msg)：前一個補正後到 \(a.end)，下一個從 \(b.start) 開始，倒退 \(a.end - b.start) 秒", file: #fileID, line: line)
        return
    }
}

// C-4.1.6：睡前已排隊的緩衝醒後才處理，不得讓醒後檢查提早結束
func testRFAudioLagQueuedBeforeWake() throws {
    for s in [AudioSource.system, .mic] {
        var c = AudioLagCorrector()
        var heard = mrtRFHear(&c, s, real: 99.02, count: 45)                             // 到 99.90
        c.wake(at: 100)
        let queued = mrtRFHear(&c, s, real: 99.92, count: 4, notBefore: 100.0)           // 到 99.98
        mrtExpect(queued.allSatisfy { $0.offset == 0 }, "\(s)：排隊的緩衝時間戳正確，不補正")
        let after = mrtRFHear(&c, s, real: 100.02, count: 100, behind: 11)
        mrtExpect(after.allSatisfy { abs($0.offset - 11) <= 0.01 }, "\(s)：之後真的落後 11 秒，每個都要補 11 秒")
        heard += queued + after
        mrtRFNoOverlap(heard, "\(s)")
    }
}

// C-4.1.6：同上，但睡前積了 1.5 秒的緩衝。積壓中的緩衝要不要補，規格沒有寫，這裡只驗之後真的落後的聲音
func testRFAudioLagQueuedBacklogOverOneSecond() throws {
    var c = AudioLagCorrector()
    _ = mrtRFHear(&c, real: 97.50, count: 50)                                            // 到 98.48
    c.wake(at: 100)
    _ = mrtRFHear(&c, real: 98.50, count: 75, notBefore: 100.01)                         // 到 99.98，全都早於 D
    let after = mrtRFHear(&c, real: 100.02, count: 100, behind: 11)
    mrtNear(after.first?.offset, 11, tol: 0.01, "積壓的緩衝都早於 D，不得結束醒後檢查：第一個落後的聲音要補 11 秒")
    mrtNear(after.last?.offset, 11, tol: 0.01, "2 秒後仍要補 11 秒")
}

// C-4.1.6：第一次已補正 11 秒，又睡一次，時間戳再多落後 5 秒
func testRFAudioLagSecondSleepAddsUp() throws {
    var c = AudioLagCorrector()
    var heard = mrtRFHear(&c, real: 99.00, count: 50)                                    // 到 99.98
    c.wake(at: 100)
    let first = mrtRFHear(&c, real: 100.02, count: 200, behind: 11)                      // 到 104.00
    mrtExpect(first.allSatisfy { abs($0.offset - 11) <= 0.01 }, "前提：第一次補 11 秒")
    c.wake(at: 104.06)
    let queued = mrtRFHear(&c, real: 104.02, count: 2, behind: 11, notBefore: 104.06)    // 第二次睡前排隊的
    mrtExpect(queued.allSatisfy { abs($0.offset - 11) <= 0.01 }, "第二次睡前排隊的緩衝照第一次的補正")
    let second = mrtRFHear(&c, real: 104.08, count: 200, behind: 16)
    mrtExpect(second.allSatisfy { abs($0.offset - 16) <= 0.01 }, "第二次之後總共補 16 秒，不是 5 秒或 27 秒")
    heard += first + queued + second
    mrtRFNoOverlap(heard, "連續睡兩次")
}

// C-4.1.6：第一次睡醒後還沒有新的聲音就又睡了
func testRFAudioLagTwoWakesBeforeAudio() throws {
    var c = AudioLagCorrector()
    var heard = mrtRFHear(&c, real: 99.00, count: 48)                                    // 到 99.94
    c.wake(at: 100)
    let queued = mrtRFHear(&c, real: 99.96, count: 2, notBefore: 100.0)                  // 到 99.98
    c.wake(at: 100.5)
    let after = mrtRFHear(&c, real: 100.52, count: 100, behind: 16)
    mrtExpect(after.allSatisfy { abs($0.offset - 16) <= 0.01 }, "兩次睡眠一起補 16 秒")
    heard += queued + after
    mrtRFNoOverlap(heard, "兩次睡眠之間沒有新的聲音")
}

/// 第一次醒後的第一個聲音晚了 0.3 秒才送達（之後恢復平時的 0.05 秒）；回傳睡前與第一次醒後（到 104.00）的聲音。
func mrtRFLateFirst(_ c: inout AudioLagCorrector) -> [RFHeard] {
    var heard = mrtRFHear(&c, real: 99.00, count: 50)
    c.wake(at: 100)
    heard += mrtRFHear(&c, real: 100.02, count: 1, behind: 11, notBefore: 100.32)
    heard += mrtRFHear(&c, real: 100.04, count: 199, behind: 11, notBefore: 100.32)
    return heard
}

// C-4.1.6、C-4.1.17：第一次補得略多時，第二次睡前排隊的緩衝不得讓檢查提早結束；剩餘落後以 0.3 秒為限
func testRFAudioLagSecondSleepAfterLateFirst() throws {
    var c = AudioLagCorrector()
    let first = mrtRFLateFirst(&c)
    mrtNear(first.last?.offset, 11, tol: 0.3, "前提：第一次的補正與真正落後相差在 0.3 秒內")
    c.wake(at: 104.06)
    _ = mrtRFHear(&c, real: 104.02, count: 2, behind: 11, notBefore: 104.06)
    let second = mrtRFHear(&c, real: 104.08, count: 100, behind: 16)
    mrtNear(second.first?.offset, 16, tol: 0.3, "第二次總共要補 16 秒")
    mrtNear(second.last?.offset, 16, tol: 0.3, "2 秒後仍要補 16 秒")
}

// 派工要求（規格沒有明文）：又睡一次後的補正不得倒退到與前一個緩衝重疊；這裡沒有排隊的緩衝
func testRFAudioLagSecondSleepNoOverlap() throws {
    var c = AudioLagCorrector()
    var heard = mrtRFLateFirst(&c)
    c.wake(at: 104.06)
    let second = mrtRFHear(&c, real: 104.08, count: 100, behind: 16)
    mrtNear(second.first?.offset, 16, tol: 0.3, "第二次總共要補 16 秒")
    heard = Array(heard.suffix(1)) + second
    mrtRFNoOverlap(heard, "第二次睡眠前後")
}

// C-4.1.7：醒後一時壅塞。壅塞中會不會誤補，規格沒有寫；只驗恢復後回到 0，而且不影響下一次睡眠
func testRFAudioLagCongestionRecovers() throws {
    var c = AudioLagCorrector()
    _ = mrtRFHear(&c, real: 99.00, count: 50)
    c.wake(at: 100)
    _ = mrtRFHear(&c, real: 100.02, count: 100, notBefore: 102.05)                       // 積了 2 秒，一次送達
    let normal = mrtRFHear(&c, real: 102.02, count: 100)                                 // 到 104.00
    mrtExpect(normal.allSatisfy { $0.offset == 0 }, "送達恢復正常後不得留下補正")
    mrtRFNoOverlap(normal, "恢復之後")
    c.wake(at: 104.06)
    let slept = mrtRFHear(&c, real: 104.08, count: 100, behind: 11)
    mrtExpect(slept.allSatisfy { abs($0.offset - 11) <= 0.01 }, "下一次睡眠仍照平時的延遲補 11 秒")

    var small = AudioLagCorrector()
    _ = mrtRFHear(&small, real: 99.00, count: 50)
    small.wake(at: 100)
    let brief = mrtRFHear(&small, real: 100.02, count: 45, notBefore: 100.92)            // 最多晚 0.9 秒
    mrtExpect(brief.allSatisfy { $0.offset == 0 }, "壅塞不到 1 秒不補正")
}

// C-4.1.6、C-4.1.7 的門檻邊界。平時延遲取 0、數字取二進位能整除的值，避免把浮點誤差當成邊界
func testRFAudioLagThresholdEdges() throws {
    func woken() -> AudioLagCorrector {
        var c = AudioLagCorrector()
        _ = c.offset(.system, end: 99.5, arrival: 99.5)
        c.wake(at: 100)
        return c
    }
    var exact = woken()
    mrtEqual(exact.offset(.system, end: 99, arrival: 100), 0, "落後恰 1.0 秒：沒有超過門檻，不補正")
    var over = woken()
    mrtNear(over.offset(.system, end: 98.999, arrival: 100), 1.001, tol: 1e-6, "落後 1.001 秒：補正")

    /// 已補 1.5 秒，而且醒後檢查已結束（檢查中會照當下的落後重算，不是這裡要驗的邊界）。
    func corrected() -> AudioLagCorrector {
        var c = woken()
        mrtNear(c.offset(.system, end: 98.5, arrival: 100), 1.5, tol: 1e-9, "前提：補 1.5 秒")
        mrtNear(c.offset(.system, end: 98.75, arrival: 100.25), 1.5, tol: 1e-9, "前提：持續套用")
        return c
    }
    var below = corrected()
    mrtNear(below.offset(.system, end: 99.499, arrival: 100.5), 1.5, tol: 1e-9, "補正後超前 0.499 秒：仍套用")
    var at = corrected()
    mrtEqual(at.offset(.system, end: 99.5, arrival: 100.5), 0, "補正後超前恰 0.5 秒：回到 0")
}

// 以下對照 ADR adr-rf-sleep-switch〈決定〉第 4 點。寫檔端把同一段內的聲音接成連續，只有新段第一個聲音的位移會留下，
// 所以判準是「第一個補正後起點 ≥ D 的聲音」離真正時刻多遠。

/// 新段第一個聲音的誤差（補正後 − 真正時刻）；沒有聲音進新段時回 nil。
func mrtRFNewSegmentError(_ heard: [RFHeard], from d: Double) -> Double? {
    heard.first { $0.start >= d - 1e-9 }.map { $0.end - $0.real }
}

/// 同 mrtRFHear，但送達時刻由 arrival（第幾個, 真正結束時刻）決定。
func mrtRFHearArriving(_ c: inout AudioLagCorrector, _ s: AudioSource = .system, real: Double, count: Int, behind: Double = 0,
                       arrival: (Int, Double) -> Double) -> [RFHeard] {
    (0..<count).map { i in
        let r = real + Double(i) * 0.02
        let offset = c.offset(s, end: r - behind, arrival: arrival(i, r))
        return RFHeard(real: r, offset: offset, start: r - behind + offset - 0.02, end: r - behind + offset)
    }
}

// 時間戳接著往前走、落後 11 秒：睡前聲音只到 88.98，醒後從 89.02 接著走
func testRFAudioLagForwardSteady() throws {
    for s in [AudioSource.system, .mic] {
        var c = AudioLagCorrector()
        _ = mrtRFHear(&c, s, real: 88.00, count: 50)
        c.wake(at: 100)
        let heard = mrtRFHear(&c, s, real: 100.02, count: 200, behind: 11)
        mrtExpect(heard.filter { $0.real - 100.02 < 0.29 }.allSatisfy { $0.offset == 0 }, "\(s)：落後不到 0.3 秒，還分不清，不補")
        mrtExpect(heard.filter { $0.real - 100.02 > 0.33 }.allSatisfy { abs($0.offset - 11) <= 0.01 }, "\(s)：穩定滿 0.3 秒後補 11 秒")
        mrtNear(mrtRFNewSegmentError(heard, from: 100), 0, tol: 0.01, "\(s)：新段第一個聲音對齊")
        mrtRFNoOverlap(heard, "\(s)")
        // 又睡一次，時間戳仍接著往前走，再多落後 5 秒
        c.wake(at: 109)
        let again = mrtRFHear(&c, s, real: 109.02, count: 100, behind: 16)
        mrtNear(again.last?.offset, 16, tol: 0.01, "\(s)：第二次總共補 16 秒")
        mrtNear(mrtRFNewSegmentError(again, from: 109), 0, tol: 0.01, "\(s)：第二個新段對齊")
    }
}

// 送達抖動在 0.1 秒內仍算穩定：每 4 個緩衝一起送達，落後在 11.05 到 11.11 秒之間來回
func testRFAudioLagForwardJitter() throws {
    var c = AudioLagCorrector()
    _ = mrtRFHear(&c, real: 88.00, count: 50)
    c.wake(at: 100)
    let heard = mrtRFHearArriving(&c, real: 100.02, count: 200, behind: 11) { i, r in r + Double(3 - i % 4) * 0.02 + 0.05 }
    mrtExpect(heard.filter { $0.real - 100.02 > 0.45 }.allSatisfy { abs($0.offset - 11) <= 0.1 }, "抖動不得讓補正一直延後")
    mrtNear(mrtRFNewSegmentError(heard, from: 100), 0, tol: 0.1, "新段第一個聲音對齊")
}

// 兩路交錯送達、落後量不同
func testRFAudioLagForwardTracksIndependent() throws {
    for (system, mic) in [(11.0, 16.0), (11.0, 0.0), (0.0, 16.0)] {
        var c = AudioLagCorrector()
        _ = mrtRFHear(&c, .system, real: 83.00, count: 50)
        _ = mrtRFHear(&c, .mic, real: 83.00, count: 50)
        c.wake(at: 100)
        var a: [RFHeard] = [], b: [RFHeard] = []
        for i in 0..<100 {
            a += mrtRFHear(&c, .system, real: 100.02 + Double(i) * 0.02, count: 1, behind: system)
            b += mrtRFHear(&c, .mic, real: 100.02 + Double(i) * 0.02, count: 1, behind: mic)
        }
        for (name, heard, behind) in [("系統聲音", a, system), ("麥克風", b, mic)] {
            let msg = "系統落後 \(system)、麥克風落後 \(mic)：\(name)"
            mrtNear(heard.last?.offset, behind, tol: 0.01, msg)
            mrtNear(mrtRFNewSegmentError(heard, from: 100), 0, tol: 0.01, "\(msg)的新段第一個聲音")
            if behind == 0 { mrtExpect(heard.allSatisfy { $0.offset == 0 }, "\(msg)正常，不得受另一路影響") }
        }
    }
}

// 落後一路變小：排隊或壅塞，時間戳正確。以平時 1.5、2、10 倍的速度送完積壓的 3 秒
func testRFAudioLagShrinkingNotCorrected() throws {
    for rate in [1.5, 2.0, 10.0] {
        var c = AudioLagCorrector()
        _ = mrtRFHear(&c, real: 99.00, count: 50)
        c.wake(at: 100)
        let heard = mrtRFHearArriving(&c, real: 100.02, count: 600) { i, r in max(r + 0.05, 103.07 + Double(i) * 0.02 / rate) }
        mrtExpect(heard.allSatisfy { $0.offset == 0 }, "\(rate) 倍速送完的壅塞不得補正，最多補了 \(heard.map(\.offset).max() ?? 0) 秒")

        // 同樣速度送完的是睡前排隊的；之後才真的落後
        var q = AudioLagCorrector()
        _ = mrtRFHear(&q, real: 96.00, count: 50)
        q.wake(at: 100)
        let queued = mrtRFHearArriving(&q, real: 97.00, count: 150) { i, r in max(r + 0.05, 100.01 + Double(i) * 0.02 / rate) }
        mrtExpect(queued.allSatisfy { $0.offset == 0 }, "\(rate) 倍速送完的排隊不得補正")
        let after = mrtRFHear(&q, real: 103.02, count: 50, behind: 14)
        mrtNear(mrtRFNewSegmentError(after, from: 100), 0, tol: 0.01, "\(rate) 倍速：排隊之後真的落後 14 秒，要補正")
    }
}

/// 第一個聲音晚 late 秒送達、之後恢復平時的延遲，時間戳一直落後 11 秒；回傳醒後到約 104 秒的聲音。
func mrtRFOvercorrected(_ c: inout AudioLagCorrector, late: Double) -> [RFHeard] {
    _ = mrtRFHear(&c, real: 99.00, count: 50)
    c.wake(at: 100)
    return mrtRFHear(&c, real: 100.02, count: 200, behind: 11, notBefore: 100.02 + late)
}

// 補多 0.5 秒以上、之後仍落後：重算，不歸零；ADR〈後果〉訂剩餘誤差小於 0.5 秒
func testRFAudioLagOvercorrectedRecomputes() throws {
    for late in [0.6, 0.8, 1.0, 1.5, 3.0] {
        var c = AudioLagCorrector()
        let heard = mrtRFOvercorrected(&c, late: late)
        mrtExpect(heard.allSatisfy { $0.offset > 10.5 }, "晚 \(late) 秒：不得歸零或少補")
        mrtNear(heard.last?.offset, 11, tol: 0.5, "晚 \(late) 秒：重算後剩餘誤差小於 0.5 秒")
        c.wake(at: 104.06)
        let second = mrtRFHear(&c, real: 104.08, count: 100, behind: 16)
        mrtNear(second.last?.offset, 16, tol: 0.5, "晚 \(late) 秒：下一次睡眠仍會補正")
        mrtNear(mrtRFNewSegmentError(second, from: 104.06), 0, tol: 0.5, "晚 \(late) 秒：下一次睡眠的新段")
    }
    // 只有第一個晚到，下一個已是平時的延遲：直接重算成 11 秒
    var c = AudioLagCorrector()
    _ = mrtRFHear(&c, real: 99.00, count: 50)
    c.wake(at: 100)
    _ = mrtRFHear(&c, real: 100.02, count: 1, behind: 11, notBefore: 100.82)
    let next = mrtRFHear(&c, real: 100.84, count: 50, behind: 11)
    mrtExpect(next.allSatisfy { abs($0.offset - 11) <= 0.01 }, "重算成目前的落後 11 秒")
}

// C-4.1.7：補多而重算之後，時間戳真的恢復時仍要回到 0；只恢復一部分時照剩下的落後補
func testRFAudioLagOvercorrectedThenRecovers() throws {
    for late in [0.6, 0.8, 3.0] {
        var c = AudioLagCorrector()
        _ = mrtRFOvercorrected(&c, late: late)
        let back = mrtRFHear(&c, real: 104.04, count: 100)
        mrtExpect(back.allSatisfy { $0.offset == 0 }, "晚 \(late) 秒：時間戳恢復後回到 0 並維持")
    }
    var part = AudioLagCorrector()
    _ = mrtRFOvercorrected(&part, late: 0.8)
    let some = mrtRFHear(&part, real: 104.04, count: 100, behind: 5)
    mrtExpect(some.allSatisfy { abs($0.offset - 5) <= 0.01 }, "只恢復到落後 5 秒：補 5 秒")
}

// 醒後檢查還沒結束又睡一次
func testRFAudioLagWakeDuringCheck() throws {
    var ok = AudioLagCorrector()
    _ = mrtRFHear(&ok, real: 99.00, count: 50)
    ok.wake(at: 100)
    var heard = mrtRFHear(&ok, real: 100.02, count: 10)
    ok.wake(at: 100.25)
    heard += mrtRFHear(&ok, real: 100.27, count: 100)
    mrtExpect(heard.allSatisfy { $0.offset == 0 }, "時間戳正確：睡兩次也不補")

    var busy = AudioLagCorrector()
    _ = mrtRFHear(&busy, real: 98.00, count: 50)
    busy.wake(at: 100)
    heard = mrtRFHear(&busy, real: 98.98, count: 10, notBefore: 100.2)
    busy.wake(at: 100.25)
    heard += mrtRFHear(&busy, real: 99.18, count: 100, notBefore: 100.55)
    mrtExpect(heard.allSatisfy { $0.offset == 0 }, "排隊的緩衝橫跨兩次睡眠：不補")

    // 穩定時間要從最後一次醒來重新算起，之後仍補足
    var late = AudioLagCorrector()
    _ = mrtRFHear(&late, real: 88.00, count: 50)
    late.wake(at: 100)
    heard = mrtRFHear(&late, real: 100.02, count: 10, behind: 11)
    late.wake(at: 100.25)
    let after = mrtRFHear(&late, real: 100.27, count: 100, behind: 11)
    mrtExpect((heard + after.filter { $0.real - 100.27 < 0.29 }).allSatisfy { $0.offset == 0 }, "第二次醒來後重新計 0.3 秒")
    mrtNear(after.last?.offset, 11, tol: 0.01, "之後補 11 秒")
    mrtNear(mrtRFNewSegmentError(after, from: 100.25), 0, tol: 0.01, "新段第一個聲音對齊")
}

// 醒後很久都沒有聲音，來的時候時間戳正確
func testRFAudioLagLongSilenceAfterWake() throws {
    for wait in [2.0, 60.0, 3600.0] {
        var fresh = AudioLagCorrector()
        _ = mrtRFHear(&fresh, real: 99.00, count: 50)
        fresh.wake(at: 100)
        mrtExpect(mrtRFHear(&fresh, real: 100 + wait, count: 100).allSatisfy { $0.offset == 0 }, "安靜 \(wait) 秒後：不補")

        var again = AudioLagCorrector()
        _ = mrtRFHear(&again, real: 99.00, count: 50)
        again.wake(at: 100)
        _ = mrtRFHear(&again, real: 100.02, count: 200, behind: 11)
        again.wake(at: 104.06)
        mrtExpect(mrtRFHear(&again, real: 104.06 + wait, count: 100).allSatisfy { $0.offset == 0 },
                  "上一次補過 11 秒，這次安靜 \(wait) 秒後時間戳正確：不得沿用")
    }
    // 睡前從來沒有聲音
    var none = AudioLagCorrector()
    none.wake(at: 100)
    mrtExpect(mrtRFHear(&none, real: 160, count: 100).allSatisfy { $0.offset == 0 }, "睡前沒有聲音：不補")
}

// 醒後時間戳一開始就正確；第一個晚一點送達（1 秒以內）也一樣
func testRFAudioLagCorrectFromStart() throws {
    for late in [0.05, 0.3, 0.9] {
        var c = AudioLagCorrector()
        _ = mrtRFHear(&c, real: 99.00, count: 50)
        c.wake(at: 100)
        let heard = mrtRFHear(&c, real: 100.02, count: 300, notBefore: 100.02 + late)
        mrtExpect(heard.allSatisfy { $0.offset == 0 }, "第一個晚 \(late) 秒送達：不補")
    }
}

// 上一次補過 11 秒，這次醒來時間戳已恢復正確，只是積了 2 秒才送達：與沒補過時一樣，不得誤補
func testRFAudioLagRecoveredButCongested() throws {
    var c = AudioLagCorrector()
    _ = mrtRFHear(&c, real: 99.00, count: 50)
    c.wake(at: 100)
    _ = mrtRFHear(&c, real: 100.02, count: 200, behind: 11)
    c.wake(at: 104.06)
    let heard = mrtRFHear(&c, real: 104.08, count: 200, notBefore: 106.13)
    mrtNear(mrtRFNewSegmentError(heard, from: 104.06), 0, tol: 0.3, "新段第一個聲音要對齊，否則整段錯開")
    mrtEqual(heard.last?.offset, 0, "送達恢復正常後回到 0")
}

/// 寫檔看到的一個聲音：real＝真正的結束時刻，end＝寫檔用的結束時間戳，at＝交給寫檔的時刻。
struct RFWritten {
    let real: Double, end: Double, at: Double
}

/// 送達的一個聲音：真正的結束時刻，與它的時間戳晚了幾秒。
struct RFSent {
    let real: Double, behind: Double
}

/// 照錄製實例的接法跑一遍：每個聲音先算補正，再經 AudioHold 決定現在寫、還是先留著。
struct RFAudioPath {
    var lag = AudioLagCorrector()
    var hold = AudioHold<RFSent>()
    var written: [RFWritten] = []

    mutating func wake(at d: Double) {
        take(hold.release(.system), at: d)
        lag.wake(at: d)
        hold.wake(at: d)
    }

    mutating func hear(real: Double, count: Int, behind: Double = 0, arrival: (Int, Double) -> Double = { _, r in r + 0.05 }) {
        for i in 0..<count {
            let r = real + Double(i) * 0.02, at = arrival(i, r), end = r - behind
            let shift = lag.offset(.system, end: end, arrival: at)
            take(hold.feed(.system, RFSent(real: r, behind: behind), start: end - 0.02, end: end, arrival: at, shift: shift,
                           undecided: lag.isUndecided(.system), usualLag: lag.usualLag(.system)), at: at)
        }
    }

    mutating func take(_ ready: [AudioHold<RFSent>.Ready], at: Double) {
        written += ready.map { RFWritten(real: $0.item.real, end: $0.item.real - $0.item.behind + $0.shift, at: at) }
    }

    /// 新段第一個聲音的誤差。
    func newSegmentError(from d: Double) -> Double? { written.first { $0.end - 0.02 >= d - 1e-9 }.map { $0.end - $0.real } }
}

func mrtRFAwake(until end: Double = 99.98) -> RFAudioPath {
    var p = RFAudioPath()
    p.hear(real: end - 0.98, count: 50)
    return p
}

// C-4.1.21：醒後等了落後的秒數才有聲音，時間戳接著睡前往前走；第一個聲音的原始起點已不早於 D，會進新段
func testRFAudioHoldForwardLagAligned() throws {
    for behind in [3.0, 11.0, 16.0] {
        for late in [0.0, 0.8] {        // 第一個聲音另外晚送達
            var p = mrtRFAwake()
            p.wake(at: 100)
            p.hear(real: 100.02 + behind, count: 200, behind: behind) { _, r in max(r + 0.05, 100.07 + behind + late) }
            let msg = "落後 \(behind) 秒、晚 \(late) 秒"
            mrtNear(p.newSegmentError(from: 100), 0, tol: 0.3, "\(msg)：新段第一個聲音要對齊")
            mrtNear(p.written.last.map { $0.end - $0.real }, 0, tol: 0.5, "\(msg)：之後也對齊")
            mrtEqual(p.written.count, 250, "\(msg)：一個都不能少")
            mrtExpect(zip(p.written, p.written.dropFirst()).allSatisfy { $0.real < $1.real }, "\(msg)：順序不變")
        }
    }
}

// C-4.1.21：醒後壅塞、時間戳正確：留著的聲音照原本的時間戳寫，最多留 audioHoldMaxSeconds
func testRFAudioHoldCongestionKeepsTimestamps() throws {
    for rate in [1.5, 2.0, 10.0] {
        var p = mrtRFAwake()
        p.wake(at: 100)
        p.hear(real: 100.02, count: 600) { i, r in max(r + 0.05, 103.07 + Double(i) * 0.02 / rate) }
        mrtExpect(p.written.allSatisfy { abs($0.end - $0.real) < 1e-9 }, "\(rate) 倍速送完：不得改時間戳")
        mrtEqual(p.written.count, 650, "\(rate) 倍速送完：一個都不能少")
        let waited = p.written.first { $0.real > 100 }.map { $0.at - 103.07 } ?? .infinity
        mrtExpect(waited <= audioHoldMaxSeconds + 0.05, "\(rate) 倍速送完：最多留 \(audioHoldMaxSeconds) 秒，實際 \(waited)")
    }
}

// C-4.1.21：早於 D 的聲音只會進舊段，要立刻寫，否則舊段收尾後就丟了
func testRFAudioHoldPassesOldAudio() throws {
    var never = mrtRFAwake()
    mrtEqual(never.written.count, 50, "沒睡過：立刻寫")
    never.hear(real: 100.0, count: 10) { _, r in r + 5 }
    mrtEqual(never.written.count, 60, "沒睡過時晚到也立刻寫")

    var p = mrtRFAwake(until: 96.98)
    p.wake(at: 100)
    p.hear(real: 97.00, count: 100) { i, _ in 100.01 + Double(i) * 0.002 }
    mrtEqual(p.written.count, 150, "睡前排隊的聲音立刻寫")
    mrtExpect(p.written.allSatisfy { abs($0.end - $0.real) < 1e-9 }, "睡前排隊的聲音不改時間戳")
}

// C-4.1.21：還沒確認就暫停、停止、又睡著或不再有聲音：都要寫出，落後沒有變小就照落後補正
func testRFAudioHoldReleasedUndecided() throws {
    var p = mrtRFAwake()
    p.wake(at: 100)
    p.hear(real: 111.02, count: 5, behind: 11)
    mrtEqual(p.written.count, 50, "前提：5 個都先留著")
    mrtEqual(p.hold.expired(.system, now: 111.07 + audioHoldMaxSeconds - 0.01).count, 0, "還沒到上限：繼續留")
    var stopped = p
    let out = stopped.hold.expired(.system, now: 111.07 + audioHoldMaxSeconds)
    mrtEqual(out.count, 5, "到上限：全部寫出")
    mrtExpect(out.allSatisfy { abs($0.shift - 11) < 0.01 }, "留著的期間落後沒有變小：照落後補正，不得落在新段起點之前")
    mrtEqual(stopped.hold.release(.system).count, 0, "只寫一次")
    p.wake(at: 112)
    mrtEqual(p.written.count, 55, "又睡一次之前先寫出")
    p.hear(real: 128.02, count: 100, behind: 16)
    mrtNear(p.newSegmentError(from: 112), 0, tol: 0.3, "第二次醒來重新判斷")
}

// C-4.1.21：留著的時間戳正確，接著的聲音才倒退：補正只套用在倒退之後
func testRFAudioHoldThenWentBack() throws {
    var p = mrtRFAwake()
    p.wake(at: 100)
    p.hear(real: 100.02, count: 5) { _, _ in 102.0 }
    p.hear(real: 102.02, count: 100, behind: 11)
    mrtEqual(p.written.count, 155, "一個都不能少")
    mrtExpect(p.written.allSatisfy { abs($0.end - $0.real) <= 0.05 }, "倒退之前的不補，之後的補 11 秒")
}

// C-4.1.21：兩路各自留、各自放
/// 只來 0.2 秒就停 2 秒以上再繼續（每個都落後 6 秒）：留著的與之後的都要在真正的時刻。
func testRFAudioHoldBriefThenGap() throws {
    var p = mrtRFAwake()
    p.wake(at: 100)
    p.hear(real: 106.02, count: 10, behind: 6)
    mrtEqual(p.written.count, 50, "前提：都先留著")
    p.take(p.hold.expired(.system, now: 106.07 + audioHoldMaxSeconds), at: 108.07)
    mrtEqual(p.written.count, 60, "不再有聲音：留滿就寫出")
    p.hear(real: 108.52, count: 100, behind: 6)
    mrtEqual(p.written.count, 160, "一個都不能少")
    mrtExpect(p.written.allSatisfy { abs($0.end - $0.real) <= 0.1 }, "中斷前後都要對齊")
}

/// 第一批晚到、一口氣送完後才持平，不到 0.3 秒就中斷：看最後一小段，照落後補正。
func testRFAudioHoldBurstThenSteady() throws {
    var p = mrtRFAwake()
    p.wake(at: 100)
    p.hear(real: 106.02, count: 25, behind: 6) { _, r in max(r + 0.05, 106.3) }
    mrtEqual(p.written.count, 50, "前提：都先留著")
    p.take(p.hold.expired(.system, now: 106.3 + audioHoldMaxSeconds), at: 108.3)
    p.hear(real: 109.02, count: 100, behind: 6)
    mrtEqual(p.written.count, 175, "一個都不能少")
    mrtExpect(p.written.allSatisfy { abs($0.end - $0.real) <= 0.1 }, "中斷前後都要對齊")
}

/// 一口氣送達（落後一路變小）時時間戳正確：還沒確認就寫出，也不得補正。
func testRFAudioHoldBurstReleasedAsIs() throws {
    for rate in [1.5, 5.0, 100.0] {
        var p = mrtRFAwake()
        p.wake(at: 100)
        p.hear(real: 100.02, count: 10) { i, _ in 103.07 + Double(i) * 0.02 / rate }
        let out = p.hold.release(.system)
        mrtEqual(out.count, 10, "\(rate) 倍速：都先留著")
        mrtExpect(out.allSatisfy { $0.shift == 0 }, "\(rate) 倍速：照原本的時間戳")
    }
}

func testRFAudioHoldTracksIndependent() throws {
    var h = AudioHold<Int>()
    h.wake(at: 100)
    mrtEqual(h.feed(.system, 1, start: 100, end: 100.02, arrival: 111, shift: 0, undecided: true).count, 0, "系統聲音先留著")
    mrtEqual(h.feed(.mic, 2, start: 100, end: 100.02, arrival: 100.07, shift: 0, undecided: false).map(\.item), [2], "麥克風立刻寫")
    let ready = h.feed(.system, 3, start: 100.02, end: 100.04, arrival: 111.3, shift: 11, undecided: false)
    mrtEqual(ready.map(\.item), [1, 3], "確認後照順序一起寫")
    mrtEqual(ready.map(\.shift), [11, 11], "用確認後的補正值")
}

// C-4.1.8
func testRFRetimedAudioSample() throws {
    let cases: [(String, CMSampleBuffer?)] = [
        ("Float32 非交錯 雙聲道 48 kHz", mrtMakeAudioBuffer(sampleRate: 48000, channels: 2, interleaved: false, kind: .float32,
                                                       frames: 480) { f, _ in 0.5 * sin(2 * Double.pi * 1000 * Double(f) / 48000) }),
        ("Int16 交錯 單聲道 16 kHz", mrtMakeAudioBuffer(sampleRate: 16000, channels: 1, interleaved: true, kind: .int16,
                                                   frames: 160) { f, _ in 0.5 * sin(2 * Double.pi * 440 * Double(f) / 16000) }),
    ]
    for (name, made) in cases {
        guard let orig = made else { mrtFail("\(name)：前提：自建緩衝失敗", file: #fileID, line: #line); continue }
        let before = CMSampleBufferGetPresentationTimeStamp(orig).seconds
        let bytes = mrtR2Bytes(orig)
        mrtExpect(bytes.contains { $0 != 0 }, "\(name)：前提：有非 0 資料")
        guard let moved = retimedAudioSample(orig, by: 11) else { mrtFail("\(name)：應回非 nil", file: #fileID, line: #line); continue }
        mrtNear(CMSampleBufferGetPresentationTimeStamp(moved).seconds, before + 11, tol: 1e-6, "\(name)：PTS 晚 11 秒")
        mrtEqual(CMSampleBufferGetNumSamples(moved), CMSampleBufferGetNumSamples(orig), "\(name)：frame 數相同")
        mrtEqual(CMSampleBufferGetDuration(moved), CMSampleBufferGetDuration(orig), "\(name)：總長相同")
        var tm = CMSampleTimingInfo(), to = CMSampleTimingInfo()
        mrtEqual(CMSampleBufferGetSampleTimingInfo(moved, at: 0, timingInfoOut: &tm), noErr, "\(name)：讀得到 timing")
        mrtEqual(CMSampleBufferGetSampleTimingInfo(orig, at: 0, timingInfoOut: &to), noErr, "\(name)：讀得到 timing")
        mrtEqual(tm.duration, to.duration, "\(name)：每個 sample 的 duration 相同")
        if let fm = CMSampleBufferGetFormatDescription(moved), let fo = CMSampleBufferGetFormatDescription(orig) {
            mrtExpect(CMFormatDescriptionEqual(fm, otherFormatDescription: fo), "\(name)：格式相同")
        } else {
            mrtFail("\(name)：缺 format description", file: #fileID, line: #line)
        }
        mrtEqual(mrtR2Bytes(moved), bytes, "\(name)：資料內容相同")
        mrtNear(CMSampleBufferGetPresentationTimeStamp(orig).seconds, before, tol: 1e-9, "\(name)：原緩衝不變")
    }
}

// C-4.1.10、C-4.1.19
func testRFSleepNotificationText() throws {
    let resumed = sleepNotificationText(seconds: 22, resumed: true)
    mrtEqual(resumed.title, "錄音中間少了一段")
    mrtEqual(resumed.body, "電腦睡眠約 22 秒，這段時間沒有錄到；醒來後已換新段繼續錄。")
    let stopped = sleepNotificationText(seconds: 22, resumed: false)
    mrtEqual(stopped.title, "錄音中間少了一段")
    mrtEqual(stopped.body, "電腦睡眠約 22 秒，這段時間沒有錄到；醒來後到停止前也沒有新的內容。")
}

// C-4.1.10、C-4.1.19
func testRFSleepLedger() throws {
    let w1 = "2026-12-26T10:00:00+08:00", w2 = "2026-12-26T10:05:00+08:00"
    var l = SleepLedger()
    mrtEqual(l.take(segmentStartedAt: 10), nil, "沒睡過就沒有紀錄")
    mrtEqual(l.takeAtStop(), nil, "沒睡過就沒有紀錄")

    l.add(at: 100, seconds: 22, wallClock: w1)
    mrtEqual(l.take(segmentStartedAt: 99.5), nil, "段起點 < D 不算")
    mrtEqual(l.take(segmentStartedAt: 100.25), SleepEvent(t: 100, sleepSeconds: 22, wallClock: w1, segmentStartedAt: 100.25),
             "段起點 ≥ D，而且前一次沒回不會清空")
    mrtEqual(l.take(segmentStartedAt: 160), nil, "只回一次")
    mrtEqual(l.takeAtStop(), nil, "已記過，停止時不再補")

    l.add(at: 200, seconds: 22, wallClock: w1)
    l.add(at: 230, seconds: 8.5, wallClock: w2)
    mrtEqual(l.take(segmentStartedAt: 210), nil, "D 取最後一次")
    mrtEqual(l.take(segmentStartedAt: 230), SleepEvent(t: 230, sleepSeconds: 30.5, wallClock: w2, segmentStartedAt: 230),
             "合併成一筆：秒數累加、D 與 wallClock 取最後一次；段起點恰等於 D")

    l.add(at: 300, seconds: 22, wallClock: w1)
    mrtEqual(l.takeAtStop(), SleepEvent(t: 300, sleepSeconds: 22, wallClock: w1, segmentStartedAt: nil), "沒開成新段就停止")
    mrtEqual(l.takeAtStop(), nil, "只補一筆")
}

// C-4.1.4、C-4.1.10：第一次還沒換段又睡一次，排程器與帳要對得起來——只換一段、只記一筆
func testRFSleepLedgerTwoSleepsOneSegment() throws {
    let w1 = "2026-12-26T10:00:00+08:00", w2 = "2026-12-26T10:00:30+08:00"
    var s = mrtRFScheduler()
    var l = SleepLedger()
    var events: [SleepEvent] = []
    func feed(_ e: SchedulerEvent) {
        for case let .open(_, _, boundary) in s.handle(e) {
            if let event = l.take(segmentStartedAt: boundary) { events.append(event) }
        }
    }
    l.add(at: 30, seconds: 22, wallClock: w1)
    feed(.wake(at: 30))
    feed(mrtS(.system, 29.96, 29.98))                 // 第一次睡前排隊的
    l.add(at: 30.5, seconds: 8.5, wallClock: w2)
    feed(.wake(at: 30.5))
    feed(mrtS(.mic, 30.25, 30.27))                    // 兩次睡眠之間的：早於較晚的 D
    mrtEqual(events, [], "還沒換段，不記")
    feed(mrtS(.video, 30.75, 30.75))
    feed(mrtS(.system, 31, 31.02))
    mrtEqual(events, [SleepEvent(t: 30.5, sleepSeconds: 30.5, wallClock: w2, segmentStartedAt: 30.75)], "合併成一筆")
    mrtEqual(l.takeAtStop(), nil, "停止時不再補")

    // 第一次已記帳後再睡：各記各的，秒數不得帶到下一筆
    l.add(at: 40, seconds: 5, wallClock: w1)
    feed(.wake(at: 40))
    feed(mrtS(.video, 40.25, 40.25))
    mrtEqual(events.count, 2)
    mrtEqual(events.last, SleepEvent(t: 40, sleepSeconds: 5, wallClock: w1, segmentStartedAt: 40.25), "第二筆只算第二次")
}

// C-4.1.10、§3.2：D 與段起點在 3 位小數的邊界；段起點照錄製實例的寫法先捨入再交給 take
func testRFSleepLedgerRounding() throws {
    let w = "2026-12-26T10:00:00+08:00"
    func ms(_ v: Double) -> Double { (v * 1000).rounded() / 1000 }
    var lost: [Double] = [], early: [Double] = [], reversed: [Double] = []
    for base in [0.0, 100.0, 35_999.0] {
        for i in 0..<4000 {
            let d = base + Double(i) * 0.00025           // 涵蓋恰在 0.5 毫秒的值
            var l = SleepLedger()
            l.add(at: d, seconds: 22, wallClock: w)
            if l.take(segmentStartedAt: ms(d) - 0.001) != nil { early.append(d) }
            guard let e = l.take(segmentStartedAt: ms(d)) else { lost.append(d); continue }
            if let started = e.segmentStartedAt, started < e.t { reversed.append(d) }
        }
    }
    mrtExpect(lost.isEmpty, "段起點恰等於 D 時不得因捨入漏記：\(lost.prefix(3))")
    mrtExpect(early.isEmpty, "早 1 毫秒的段落不得記帳：\(early.prefix(3))")
    mrtExpect(reversed.isEmpty, "寫出的 segmentStartedAt 不得早於 t：\(reversed.prefix(3))")

    var l = SleepLedger()
    l.add(at: 100, seconds: 0.54, wallClock: w)
    l.add(at: 100.12345, seconds: 0.54, wallClock: w)
    let e = l.take(segmentStartedAt: 100.2)
    mrtNear(e?.t, 100.123, tol: 1e-9, "t 取 3 位小數")
    mrtNear(e?.sleepSeconds, 1.1, tol: 1e-9, "先累加再捨入到 1 位（1.08 → 1.1，不是 0.5＋0.5）")
}

// C-4.1.13
func testRFSleepEventKeys() throws {
    var meta = mrtSampleMeta()
    mrtExpect(mrtJSONObject(meta)["sleepEvents"] == nil, "nil 時不得有 sleepEvents 鍵")
    let old = try JSONDecoder().decode(RecordMeta.self, from: JSONEncoder().encode(meta))
    mrtExpect(old.sleepEvents == nil, "沒有該鍵的舊檔解得回來")
    mrtEqual(old, meta)

    meta.sleepEvents = [
        SleepEvent(t: 100.125, sleepSeconds: 22.5, wallClock: "2026-12-26T10:00:00+08:00", segmentStartedAt: 100.25),
        SleepEvent(t: 300, sleepSeconds: 8, wallClock: "2026-12-26T10:05:00+08:00", segmentStartedAt: nil),
    ]
    let events = mrtJSONObject(meta)["sleepEvents"] as? [[String: Any]] ?? []
    mrtEqual(events.count, 2)
    for e in events { mrtEqual(Set(e.keys), ["t", "sleepSeconds", "wallClock", "segmentStartedAt"], "恰 4 個鍵") }
    if events.count == 2 {
        mrtNear((events[0]["t"] as? NSNumber)?.doubleValue, 100.125, tol: 1e-9)
        mrtNear((events[0]["sleepSeconds"] as? NSNumber)?.doubleValue, 22.5, tol: 1e-9)
        mrtNear((events[0]["segmentStartedAt"] as? NSNumber)?.doubleValue, 100.25, tol: 1e-9)
        mrtExpect(mrtIsNull(events[1]["segmentStartedAt"]), "segmentStartedAt 為 nil 時寫 null")
    }
    mrtEqual(try JSONDecoder().decode(RecordMeta.self, from: JSONEncoder().encode(meta)), meta, "encode → decode")
}

// MARK: - C1、C3(a) 無聲告警與解除

/// 正式門檻的偵測器（-60 dBFS、silenceAlertSeconds、0.5 秒時段）。
func mrtRFAlarm() -> SilenceAlarm {
    SilenceAlarm(thresholdDBFS: -60, seconds: silenceAlertSeconds, windowSeconds: 0.5)
}

/// 連續餵 windows 個同樣音量的時段；回傳不是 .none 的結果與它是第幾個時段（從 1 起）。
func mrtRFFeed(_ a: inout SilenceAlarm, _ windows: Int, _ dbfs: Double) -> [String] {
    (1...windows).compactMap { n in
        let r = a.feed(dbfs: dbfs)
        return r == .none ? nil : "\(n):\(r)"
    }
}

// C-4.3.1
func testRFSilenceConstant() throws {
    mrtEqual(silenceAlertSeconds, 180)
}

// C-4.3.2
func testRFSilence179And180() throws {
    var a = mrtRFAlarm()
    mrtEqual(mrtRFFeed(&a, 358, -70), [], "179 秒不告警")
    mrtEqual(a.active, false)
    mrtEqual(mrtRFFeed(&a, 2, -70), ["2:alert"], "第 360 個時段（180 秒）告警一次")
    mrtEqual(a.active, true)
    mrtEqual(mrtRFFeed(&a, 720, -70), [], "繼續安靜不再告警")
}

// C-4.3.3
func testRFSilenceFromStart() throws {
    var a = mrtRFAlarm()
    mrtEqual(mrtRFFeed(&a, 400, -Double.infinity), ["360:alert"], "從第 1 個時段起就沒有聲音，同樣在第 360 個時段告警")
}

// C-4.3.4
func testRFSilenceIntermittent() throws {
    var a = mrtRFAlarm()
    var out: [String] = []
    for _ in 0..<20 {
        out += mrtRFFeed(&a, 200, -Double.infinity)     // 安靜 100 秒
        out += mrtRFFeed(&a, 1, -20)                    // 有聲 0.5 秒
    }
    mrtEqual(out, [], "斷斷續續的安靜告警 0 次，也沒有「解除」")
}

// C-4.3.5
func testRFSilenceMessage() throws {
    let system = silenceAlertMessage(source: .system), mic = silenceAlertMessage(source: .mic)
    for m in [system, mic] { mrtContains(m, "連續 180 秒") }
    mrtContains(system, "系統聲音")
    mrtContains(mic, "麥克風")
}

// C-4.5.1
func testRFSilenceClearedAndAgain() throws {
    var a = mrtRFAlarm()
    mrtEqual(mrtRFFeed(&a, 3, -20), [], "沒有告警過不回 .cleared")
    mrtEqual(mrtRFFeed(&a, 360, -70), ["360:alert"])
    mrtEqual(mrtRFFeed(&a, 3, -60), ["1:cleared"], "第一個 ≥ -60 dBFS 的時段解除，只回一次")
    mrtEqual(a.active, false)
    mrtEqual(mrtRFFeed(&a, 360, -60.1), ["360:alert"], "再連續安靜滿 180 秒再告警")
    mrtEqual(a.active, true)
}

// C-4.5.2
func testRFSilenceResetKeepsActive() throws {
    var a = mrtRFAlarm()
    _ = mrtRFFeed(&a, 360, -70)
    a.reset()
    mrtEqual(a.active, true, "告警後 reset()，active 不變")
    mrtEqual(mrtRFFeed(&a, 400, -70), [], "還沒解除，不再告警")
    mrtEqual(mrtRFFeed(&a, 1, -20), ["1:cleared"], "聲音恢復才解除")

    var b = mrtRFAlarm()
    _ = mrtRFFeed(&b, 300, -70)
    b.reset()
    mrtEqual(b.active, false)
    mrtEqual(mrtRFFeed(&b, 360, -70), ["360:alert"], "沒有告警時 reset()，安靜秒數從 0 重算")
}

// C-4.5.3
func testRFClearingAndActiveAlerts() throws {
    let before = [
        RecordWarning(t: 10, kind: .silenceSystem, message: "a", clearedAt: 20),
        RecordWarning(t: 30, kind: .deviceChange, message: "b"),
        RecordWarning(t: 40, kind: .silenceSystem, message: "c"),
        RecordWarning(t: 50, kind: .silenceMic, message: "d"),
        RecordWarning(t: 60, kind: .diskLow, message: "e"),
    ]
    mrtEqual(activeAlerts(before).map(\.message), ["c", "d", "e"], "只留告警類而且沒解除的，順序不變")
    let after = clearingWarnings(before, kind: .silenceSystem, at: 70)
    mrtEqual(after.map(\.message), before.map(\.message), "筆數與順序不變")
    mrtEqual(after.map(\.clearedAt), [20, nil, 70, nil, nil], "只填同一種、還沒解除的；已填的不改")
    mrtEqual(activeAlerts(after).map(\.message), ["d", "e"])
    mrtEqual(activeAlerts([]), [])
}

// C-4.5.4
func testRFWarningKeys() throws {
    var w = RecordWarning(t: 10, kind: .silenceMic, message: "範例")
    mrtEqual(Set(mrtJSONObject(w).keys), ["t", "kind", "message"], "clearedAt 為 nil 時恰三鍵")
    w.clearedAt = 12.5
    mrtEqual(Set(mrtJSONObject(w).keys), ["t", "kind", "message", "clearedAt"])
    mrtEqual(try JSONDecoder().decode(RecordWarning.self, from: JSONEncoder().encode(w)), w, "encode → decode")
    let old = try JSONDecoder().decode(RecordWarning.self, from: Data(#"{"t":1.5,"kind":"silence_system","message":"範例"}"#.utf8))
    mrtEqual(old, RecordWarning(t: 1.5, kind: .silenceSystem, message: "範例"), "沒有 clearedAt 的舊檔")
}

// MARK: - C2 音訊檢查重試

// C-4.4.1
func testRFProbeRetryDelay() throws {
    mrtEqual(probeRetryDelay(afterFailure: 1), 2.0)
    mrtEqual(probeRetryDelay(afterFailure: 2), 4.0)
    mrtEqual(probeRetryDelay(afterFailure: 3), nil)
    mrtEqual(probeRetryDelay(afterFailure: 0), nil)
}

// MARK: - C4 有聲音的排前面

func mrtRFRows(_ audible: Set<String>) -> [WindowListRow] {
    buildWindowRows(candidates: mrtFixtureCandidates, displays: mrtDisplays, chrome: mrtFixtureChrome,
                    automation: .authorized, audible: audible)
}

// C-4.6.1（mrtExpectedOrder＝★ → 前景 → 面積 → windowID 的既有順序）
func testRFAudibleFirst() throws {
    mrtEqual(mrtRFRows(["com.apple.Safari"]).map(\.windowID),
             [4001] + mrtExpectedOrder.filter { $0 != 4001 }, "Safari 在播放：排在 ★ 與前景視窗之前")
    let chrome: [UInt32] = [mrtMPlusID, 1003, 1002, 1004, 1005, 1006, 1007, 1008]
    mrtEqual(mrtRFRows(["com.google.Chrome"]).map(\.windowID), chrome + [2001, 4001, 3001], "兩組內部各照原順序")
    mrtEqual(mrtRFRows(["com.apple.Safari", "com.microsoft.teams2"]).map(\.windowID),
             [2001, 4001] + mrtExpectedOrder.filter { $0 != 2001 && $0 != 4001 }, "有聲音的那一組內 ★ 在前")
}

// C-4.6.2
func testRFAudibleFallback() throws {
    let base = buildWindowRows(candidates: mrtFixtureCandidates, displays: mrtDisplays, chrome: mrtFixtureChrome,
                               automation: .authorized)
    mrtEqual(base.map(\.windowID), mrtExpectedOrder, "沒給 audible：照原順序")
    mrtEqual(mrtRFRows([]), base, "空集合")
    mrtEqual(mrtRFRows(Set(mrtFixtureCandidates.map(\.bundleID))), base, "全部都在播放")
    mrtEqual(mrtRFRows(["com.example.not-listed"]), base, "播放的 app 沒有視窗")
    let sorted = mrtRFRows(["com.apple.Safari"])
    mrtEqual(sorted.sorted { $0.windowID < $1.windowID }, base.sorted { $0.windowID < $1.windowID }, "只改順序，列的內容不變")
    if let first = sorted.first { mrtEqual(mrtJSONObject(first).count, 15, "鍵仍為 15 個") }
}

// C-4.6.3
func testRFAudibleBundleIDs() throws {
    let chromeApp = "/Applications/Google Chrome.app"
    let helper = chromeApp + "/Contents/Frameworks/Google Chrome Framework.framework/Versions/1/Helpers/"
        + "Google Chrome Helper.app/Contents/MacOS/Google Chrome Helper"
    let webApp = "/Users/example/Applications/Chrome Apps.localized/範例.app"
    let ids = [chromeApp: "com.google.Chrome", webApp: "com.google.Chrome.app.example",
               "/Applications/Safari.app": "com.apple.Safari"]
    let processes = [
        AudioProcessInfo(bundleID: "com.google.Chrome.helper", executablePath: helper, runningOutput: true),
        AudioProcessInfo(bundleID: "com.google.Chrome.app.example", executablePath: webApp + "/Contents/MacOS/app_mode_loader",
                         runningOutput: false),
        AudioProcessInfo(bundleID: "com.apple.Safari", executablePath: "/Applications/Safari.app/Contents/MacOS/Safari",
                         runningOutput: false),
    ]
    let got = audibleBundleIDs(processes) { ids[$0] }
    mrtEqual(got, ["com.google.Chrome.helper", "com.google.Chrome"], "回報的與最外層 app 的 bundle ID；沒在播放的不算")
    mrtExpect(!got.contains { $0.hasPrefix("com.google.Chrome.app.") }, "不含網頁 app 的 ID")

    mrtEqual(audibleBundleIDs([AudioProcessInfo(bundleID: "com.example.tool", executablePath: nil, runningOutput: true)]) { ids[$0] },
             ["com.example.tool"], "拿不到路徑：只有回報的")
    mrtEqual(audibleBundleIDs([AudioProcessInfo(bundleID: nil, executablePath: helper, runningOutput: true)]) { ids[$0] },
             ["com.google.Chrome"], "沒有回報 bundle ID：只有最外層 app 的")
    mrtEqual(audibleBundleIDs([AudioProcessInfo(bundleID: nil, executablePath: "/usr/bin/afplay", runningOutput: true)]) { ids[$0] },
             [], "兩者都沒有")
    mrtEqual(audibleBundleIDs([]) { ids[$0] }, [])
}

// C-4.6.4
func testRFOutermostAppPath() throws {
    mrtEqual(outermostAppPath("/Applications/Outer.app/Contents/Frameworks/Inner.app/Contents/MacOS/Inner"),
             "/Applications/Outer.app", "巢狀取最外層")
    mrtEqual(outermostAppPath("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"), "/Applications/Google Chrome.app")
    mrtEqual(outermostAppPath("/usr/bin/afplay"), nil)
    mrtEqual(outermostAppPath("/opt/my.apple/bin/tool"), nil, "只有副檔名是 .app 的目錄才算")
}

/// 還留著聲音時輸出裝置變更：等放出後才換段，舊段才收得到屬於它的聲音；放出的聲音不觸發換段。
func testRFSchedulerDeviceChangeWaitsForHeldAudio() throws {
    var s = SegmentScheduler(segmentSeconds: 60)
    func send(_ t: SchedulerTrack, _ start: Double) -> [SchedulerAction] {
        s.handle(.sample(track: t, start: start, end: start + 0.02, formatChanged: false))
    }
    func opened(_ a: [SchedulerAction]) -> Bool { a.contains { if case .open = $0 { return true } else { return false } } }
    _ = send(.video, 90)
    _ = s.handle(.wake(at: 100))
    s.heldAudioStart = 100
    mrtExpect(opened(send(.video, 102)), "前提：影片先開醒後的新段")
    _ = s.handle(.outputDeviceChange)
    mrtExpect(!opened(send(.video, 102.75)), "還有留著的聲音：先不換段")
    s.heldAudioStart = nil
    mrtEqual(send(.system, 100), [.write(segment: 2, track: .system)], "放出的聲音寫進醒後的新段，不換段")
    mrtExpect(!opened(send(.mic, 100.5)), "另一路放出的聲音也不換段")
    let next = send(.video, 103)
    mrtExpect(next.contains(.open(segment: 3, reason: .outputDeviceChange, boundary: 103)), "放出後的第一個新內容換段：\(next)")
}

/// 睡醒後影片先開新段、聲音還沒到：舊段要等聲音，輸出裝置變更也先不換段；兩路聲音都到了才結束等待。
func testRFSchedulerPrevAwaitsAudioAfterWake() throws {
    var s = SegmentScheduler(segmentSeconds: 60)
    func send(_ t: SchedulerTrack, _ start: Double) -> [SchedulerAction] {
        s.handle(.sample(track: t, start: start, end: start + 0.02, formatChanged: false))
    }
    _ = send(.video, 90)
    mrtExpect(!s.prevAwaitsAudio, "沒睡過：不等")
    _ = s.handle(.wake(at: 100))
    _ = send(.video, 101.5)
    mrtExpect(s.prevAwaitsAudio, "睡醒換段後聲音還沒到：要等")
    _ = s.handle(.outputDeviceChange)
    mrtEqual(send(.video, 102), [.write(segment: 2, track: .video)], "等聲音時先不因裝置變更換段")
    mrtEqual(send(.system, 100), [.write(segment: 1, track: .system)], "早於新段起點的聲音寫進舊段")
    _ = send(.system, 101.6)
    mrtExpect(s.prevAwaitsAudio, "麥克風還沒到：繼續等")
    mrtEqual(send(.mic, 101.6), [.write(segment: 2, track: .mic), .finish(segment: 1)], "都到了：舊段收尾")
    mrtExpect(!s.prevAwaitsAudio, "不再等")
    mrtExpect(send(.video, 102.5).contains(.open(segment: 3, reason: .outputDeviceChange, boundary: 102.5)), "之後才換段")
    mrtExpect(!s.prevAwaitsAudio, "其他原因的換段照舊")
}

/// 第 1 段到 101.5 秒、第 2 段由影片先開，兩路醒後的聲音都還沒到。
func mrtRFAwaitingScheduler() -> SegmentScheduler {
    var s = SegmentScheduler(segmentSeconds: 60)
    _ = s.handle(mrtS(.video, 90, 90))
    _ = s.handle(.wake(at: 100))
    _ = s.handle(mrtS(.video, 101.5, 101.5))
    _ = s.handle(mrtS(.video, 102.5, 102.5))
    return s
}

/// 等聲音時按暫停：睡前那段與剛暫停的那段都繼續等，晚到的聲音照起點分到各段；停止點之後的不寫，但算「已送到」。
func testRFSchedulerPauseKeepsAwaitingAudio() throws {
    var s = mrtRFAwaitingScheduler()
    mrtEqual(s.handle(.pause), [], "暫停時不收還在等聲音的舊段")
    mrtExpect(s.isOld(1) && s.isOld(2), "兩段都還收晚到的聲音")
    mrtExpect(s.prevAwaitsAudio, "暫停後繼續等")
    mrtEqual(s.handle(mrtS(.system, 100, 100.02)), [.write(segment: 1, track: .system)], "早於第 2 段起點：寫進第 1 段")
    mrtEqual(s.handle(mrtS(.system, 101.49, 101.51)),
             [.write(segment: 1, track: .system), .write(segment: 2, track: .system)], "跨過交界：兩段都寫")
    mrtEqual(s.handle(mrtS(.system, 102.49, 102.51)), [.write(segment: 2, track: .system)], "停止點之前：寫進第 2 段")
    mrtEqual(s.handle(mrtS(.system, 102.51, 102.53)), [.drop(track: .system)], "停止點之後：不寫")
    mrtExpect(s.prevAwaitsAudio, "麥克風還沒到：繼續等")
    mrtEqual(s.handle(mrtS(.mic, 101.6, 101.62)), [.write(segment: 2, track: .mic), .finish(segment: 1)], "都過了交界：第 1 段收尾")
    mrtExpect(s.prevAwaitsAudio, "第 2 段的麥克風還沒到停止點")
    mrtEqual(s.handle(mrtS(.mic, 102.6, 102.62)), [.drop(track: .mic)], "停止點之後：不寫")
    mrtExpect(!s.prevAwaitsAudio, "兩路都過了停止點：不再等")
    mrtEqual(s.handle(.prevTimeout(segment: 2)), [.finish(segment: 2)], "第 2 段由逾時收尾")
}

/// 等聲音時暫停又繼續、再暫停，或又睡醒換段：第 1 段仍收得到晚到的聲音；逾時、失敗、停止各自處理每一段。
func testRFSchedulerAwaitingAcrossSwitches() throws {
    var s = mrtRFAwaitingScheduler()
    _ = s.handle(.pause)
    _ = s.handle(.resume)
    mrtEqual(s.handle(mrtS(.video, 104, 104)),
             [.open(segment: 3, reason: .resume, boundary: 104), .write(segment: 3, track: .video)], "繼續開段時不收舊段")
    mrtEqual(s.handle(mrtS(.mic, 100, 100.02)), [.write(segment: 1, track: .mic)], "繼續後才到：仍寫進第 1 段")
    mrtEqual(s.handle(mrtS(.mic, 102, 102.02)), [.write(segment: 2, track: .mic)], "繼續後才到：仍寫進第 2 段")
    mrtEqual(s.handle(.pause), [], "再暫停也不收還在等的舊段")
    mrtEqual(s.handle(.prevTimeout(segment: 1)), [.finish(segment: 1)], "等滿：只收第 1 段")
    mrtEqual(s.handle(.stop), [.finish(segment: 2), .finish(segment: 3)], "停止：其餘依序收尾")

    var again = mrtRFAwaitingScheduler()
    _ = again.handle(.wake(at: 103))
    mrtEqual(again.handle(mrtS(.video, 103.5, 103.5)),
             [.open(segment: 3, reason: .sleep, boundary: 103.5), .write(segment: 3, track: .video)], "又睡醒換段時不收舊段")
    _ = again.handle(.writerFailed(segment: 1))
    mrtExpect(!again.isOld(1) && again.isOld(2), "第 1 段寫檔失敗：只拿掉它")
    mrtEqual(again.handle(mrtS(.system, 102, 102.02)), [.write(segment: 2, track: .system)], "第 2 段照收")
}

/// 等聲音時一路以新格式送到而換段：另一路晚到的聲音仍照起點分到前兩段，不丟。
func testRFSchedulerFormatChangeKeepsAwaitingAudio() throws {
    var s = mrtRFAwaitingScheduler()
    mrtEqual(s.handle(mrtS(.system, 102.6, 102.62, formatChanged: true)),
             [.open(segment: 3, reason: .formatChange, boundary: 102.6), .write(segment: 3, track: .system)], "換段時不收舊段")
    mrtEqual(s.handle(mrtS(.mic, 100, 100.02)), [.write(segment: 1, track: .mic)], "寫進第 1 段")
    mrtEqual(s.handle(mrtS(.mic, 102, 102.02)), [.write(segment: 2, track: .mic), .finish(segment: 1)],
             "寫進第 2 段；三路都過了第 1 段的收尾點才收它")
}

struct MRTRFPCM { let rate: Double, channels: Int, interleaved: Bool, kind: MRTSampleKind }

/// 起點 start、長 20 毫秒的 500 Hz 正弦波；相位照絕對時刻算，任何一點都能獨立核對。
func mrtRFTone(_ f: MRTRFPCM, _ start: Double) -> CMSampleBuffer? {
    guard let sb = mrtMakeAudioBuffer(sampleRate: f.rate, channels: f.channels, interleaved: f.interleaved, kind: f.kind,
                                      frames: Int(f.rate * 0.02), value: { i, _ in
        0.5 * sin(2 * Double.pi * 500 * (start + Double(i) / f.rate))
    }) else { return nil }
    var timing = CMSampleTimingInfo(duration: CMTime(value: 1, timescale: CMTimeScale(f.rate)),
                                    presentationTimeStamp: CMTime(seconds: start, preferredTimescale: 48_000), decodeTimeStamp: .invalid)
    var out: CMSampleBuffer?
    CMSampleBufferCreateCopyWithNewTiming(allocator: kCFAllocatorDefault, sampleBuffer: sb, sampleTimingEntryCount: 1,
                                          sampleTimingArray: &timing, sampleBufferOut: &out)
    return out
}

/// 第 ch 聲道的樣本值（-1…1）。
func mrtRFSamples(_ sb: CMSampleBuffer, _ f: MRTRFPCM, channel ch: Int) -> [Double] {
    let bytes = mrtR2Bytes(sb), n = CMSampleBufferGetNumSamples(sb)
    return (0..<n).map { i in
        let at = f.interleaved ? i * f.channels + ch : ch * n + i
        return bytes.withUnsafeBytes {
            f.kind == .int16 ? Double($0.loadUnaligned(fromByteOffset: at * 2, as: Int16.self)) / 32768
                : Double($0.loadUnaligned(fromByteOffset: at * 4, as: Float32.self))
        }
    }
}

/// 同一段裡聲音換了格式：轉成這段原本的格式再寫，音高、時刻、長度都不變（C-4.1.21）。
func testRFSegmentAudioFormatConverts() throws {
    let mic48 = MRTRFPCM(rate: 48_000, channels: 1, interleaved: true, kind: .int16)
    let mic24 = MRTRFPCM(rate: 24_000, channels: 1, interleaved: true, kind: .int16)
    let mic16 = MRTRFPCM(rate: 16_000, channels: 1, interleaved: true, kind: .float32)
    let sys48 = MRTRFPCM(rate: 48_000, channels: 2, interleaved: false, kind: .float32)
    let sys24 = MRTRFPCM(rate: 24_000, channels: 2, interleaved: false, kind: .float32)
    let mono24 = MRTRFPCM(rate: 24_000, channels: 1, interleaved: true, kind: .float32)
    let cases: [(String, MRTRFPCM, MRTRFPCM)] = [
        ("麥克風 48→24 kHz", mic48, mic24), ("麥克風 24→48 kHz", mic24, mic48), ("麥克風 48→16 kHz 浮點", mic48, mic16),
        ("系統聲音 48→24 kHz", sys48, sys24), ("系統聲音變單聲道", sys48, mono24), ("單聲道變雙聲道", mono24, sys48),
    ]
    for (name, first, later) in cases {
        var m = SegmentAudioFormat()
        guard let a = mrtRFTone(first, 99.98), let want = CMSampleBufferGetFormatDescription(a) else {
            mrtFail("\(name)：前提：自建緩衝失敗", file: #fileID, line: #line); continue
        }
        mrtExpect(m.matched(a) === a, "\(name)：格式沒變就原樣交出")
        var frames = 0, worst = 0.0, next = 100.0
        for k in 0..<50 {
            guard let sb = mrtRFTone(later, 100 + Double(k) * 0.02) else { mrtFail("\(name)：前提", file: #fileID, line: #line); break }
            guard let out = m.matched(sb) else { continue }
            guard let fd = CMSampleBufferGetFormatDescription(out), CMFormatDescriptionEqual(fd, otherFormatDescription: want) else {
                mrtFail("\(name)：交出的格式應與這段第一個聲音相同", file: #fileID, line: #line); break
            }
            let pts = CMSampleBufferGetPresentationTimeStamp(out).seconds
            mrtNear(pts, next, tol: 1e-4, "\(name)：前後相接")
            for ch in 0..<first.channels {
                for (i, v) in mrtRFSamples(out, first, channel: ch).enumerated() where frames + i > Int(first.rate * 0.005) {
                    worst = max(worst, abs(v - 0.5 * sin(2 * Double.pi * 500 * (pts + Double(i) / first.rate))))
                }
            }
            frames += CMSampleBufferGetNumSamples(out)
            next = pts + Double(CMSampleBufferGetNumSamples(out)) / first.rate
        }
        mrtNear(Double(frames) / first.rate, 1.0, tol: 0.005, "\(name)：1 秒仍是 1 秒")
        mrtExpect(worst < 0.03, "\(name)：與原本的波形最多差 \(worst)")
        mrtEqual(m.failures, 0, "\(name)：沒有轉換失敗")
    }
}

/// 真的寫成 AAC 再解碼：前 0.5 秒 48 kHz、之後 24 kHz，整段仍是 500 Hz、2 秒（不轉換時後半會變 1000 Hz、只剩一半長）。
func testRFSegmentAudioFormatWritten() throws {
    let url = FileManager.default.temporaryDirectory.appendingPathComponent("mrt-format-\(UUID().uuidString).mov")
    defer { try? FileManager.default.removeItem(at: url) }
    let writer = try AVAssetWriter(outputURL: url, fileType: .mov)
    let input = AVAssetWriterInput(mediaType: .audio, outputSettings: [
        AVFormatIDKey: kAudioFormatMPEG4AAC, AVSampleRateKey: 48_000, AVNumberOfChannelsKey: 1, AVEncoderBitRateKey: 128_000,
    ])
    writer.add(input)
    mrtExpect(writer.startWriting(), "前提：開得了檔")
    writer.startSession(atSourceTime: CMTime(value: 100, timescale: 1))
    var m = SegmentAudioFormat()
    for k in 0..<100 {
        let f = MRTRFPCM(rate: k < 25 ? 48_000 : 24_000, channels: 1, interleaved: true, kind: .int16)
        guard let sb = mrtRFTone(f, 100 + Double(k) * 0.02) else { mrtFail("前提：自建緩衝失敗", file: #fileID, line: #line); return }
        guard let out = m.matched(sb) else { continue }
        while !input.isReadyForMoreMediaData, writer.status == .writing { usleep(1000) }
        mrtExpect(input.append(out), "第 \(k) 個寫得進去")
    }
    input.markAsFinished()
    let done = DispatchSemaphore(value: 0)
    writer.finishWriting { done.signal() }
    done.wait()
    mrtEqual(writer.status, .completed, "收尾")

    let file = try AVAudioFile(forReading: url)
    guard let pcm = AVAudioPCMBuffer(pcmFormat: file.processingFormat, frameCapacity: AVAudioFrameCount(file.length)) else {
        mrtFail("前提：解碼緩衝", file: #fileID, line: #line); return
    }
    try file.read(into: pcm)
    let rate = file.processingFormat.sampleRate
    mrtNear(Double(pcm.frameLength) / rate, 2.0, tol: 0.05, "長度")
    guard let p = pcm.floatChannelData?[0], Double(pcm.frameLength) > 1.8 * rate else {
        mrtFail("解碼出的聲音不夠長", file: #fileID, line: #line); return
    }
    let part = (Int(0.8 * rate)..<Int(1.8 * rate)).map { p[$0] }
    mrtNear(Double(zip(part, part.dropFirst()).filter { ($0 < 0) != ($1 < 0) }.count) / 2, 500, tol: 5, "換格式之後的音高")
}

/// 轉換中時間戳跳開：從新的時間戳重新起算；換回原本的格式就原樣交出。
func testRFSegmentAudioFormatGap() throws {
    let a = MRTRFPCM(rate: 48_000, channels: 1, interleaved: true, kind: .int16)
    let b = MRTRFPCM(rate: 24_000, channels: 1, interleaved: true, kind: .int16)
    var m = SegmentAudioFormat()
    guard let first = mrtRFTone(a, 10), let x = mrtRFTone(b, 10.02), let y = mrtRFTone(b, 13), let back = mrtRFTone(a, 13.02) else {
        mrtFail("前提：自建緩衝失敗", file: #fileID, line: #line); return
    }
    _ = m.matched(first)
    mrtNear(m.matched(x).map { CMSampleBufferGetPresentationTimeStamp($0).seconds }, 10.02, tol: 1e-4)
    mrtNear(m.matched(y).map { CMSampleBufferGetPresentationTimeStamp($0).seconds }, 13, tol: 1e-4, "空檔要保留")
    mrtExpect(m.matched(back) === back, "換回原本的格式")
}
