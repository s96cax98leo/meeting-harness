// Core/SleepWatch.swift —— 電腦睡眠：睡了多久、聲音時間戳要補幾秒、還沒寫進紀錄的睡眠、通知文字
// （recorder-fixes capture spec §3.3、C-4.1.*；ADR adr-rf-sleep-switch.md）。
// 不讀時鐘、不發通知；時間單位為秒，除 continuous 外都是錄製時鐘（host clock，睡眠時不走）。
import CoreMedia
import Foundation

/// 兩個時鐘的差一次變大這麼多才算睡過；醒著時差值不變，只為避開讀取誤差。
let sleepMinSeconds: Double = 0.5
/// 醒後聲音的時間戳落後超過這麼多才補正；平時送達只晚幾十毫秒。
let audioLagThresholdSeconds: Double = 1.0
/// 補正後超前這麼多，代表時間戳自己恢復了。
private let audioAheadResetSeconds: Double = 0.5

/// 比對睡眠時停的時鐘（host）與照走的時鐘（continuous）。
struct SleepClock {
    private var lastDifference: Double?

    /// 差比上一次大 ≥ sleepMinSeconds 時回增加的秒數；第一次呼叫或沒睡回 nil。
    mutating func observe(host: Double, continuous: Double) -> Double? {
        let difference = continuous - host
        defer { lastDifference = difference }
        guard let last = lastDifference, difference - last >= sleepMinSeconds - 1e-9 else { return nil }
        return difference - last
    }
}

/// 醒後聲音時間戳落後時要補的秒數；系統聲音與麥克風各自計算。
struct AudioLagCorrector {
    private struct Track {
        var usualLag: Double?       // 平時的送達延遲（觀測到的最小值，避免把一時的壅塞當成平時）
        var applied: Double = 0     // 目前補正的秒數
        var wokeAt: Double?         // 醒來的時刻 D；還沒確認醒後的時間戳正不正常時非 nil
    }
    private var tracks: [AudioSource: Track] = [.system: Track(), .mic: Track()]

    mutating func wake(at d: Double) {
        for s in tracks.keys { tracks[s]?.wokeAt = d }
    }

    /// end＝sample 原本的結束時間戳，arrival＝送達時刻；回要加到時間戳的秒數。
    mutating func offset(_ s: AudioSource, end: Double, arrival: Double) -> Double {
        var k = tracks[s] ?? Track()
        defer { tracks[s] = k }
        let lag = arrival - end
        if k.applied > 0, k.applied - lag >= audioAheadResetSeconds - 1e-9 { k.applied = 0 }
        if let d = k.wokeAt {
            if lag - k.applied > audioLagThresholdSeconds {
                k.applied = lag - (k.usualLag ?? 0)
            } else if end + k.applied > d {
                // 睡前已排隊的 sample 時間戳早於 D，不能拿來判定醒後正常；晚於 D 才結束檢查。
                k.wokeAt = nil
            }
        } else if k.applied == 0 {
            k.usualLag = max(0, min(k.usualLag ?? lag, lag))
        }
        return k.applied
    }
}

/// 時間戳整段往後移 seconds 秒的複本；資料、格式、frame 數、duration 不變，不改原緩衝。失敗回 nil。
func retimedAudioSample(_ sb: CMSampleBuffer, by seconds: Double) -> CMSampleBuffer? {
    var count: CMItemCount = 0
    guard CMSampleBufferGetSampleTimingInfoArray(sb, entryCount: 0, arrayToFill: nil,
                                                 entriesNeededOut: &count) == noErr, count > 0 else { return nil }
    var timing = [CMSampleTimingInfo](repeating: CMSampleTimingInfo(), count: count)
    guard CMSampleBufferGetSampleTimingInfoArray(sb, entryCount: count, arrayToFill: &timing,
                                                 entriesNeededOut: nil) == noErr else { return nil }
    for i in timing.indices {
        let pts = timing[i].presentationTimeStamp
        guard pts.isNumeric else { return nil }
        // 用 PTS 自己的 timescale：相加不必換算，同一個補正值對每個 sample 都移動一樣多，前後仍然相接
        let shift = CMTime(seconds: seconds, preferredTimescale: pts.timescale)
        guard shift.isNumeric else { return nil }
        timing[i].presentationTimeStamp = CMTimeAdd(pts, shift)
        if timing[i].decodeTimeStamp.isNumeric {
            timing[i].decodeTimeStamp = CMTimeAdd(timing[i].decodeTimeStamp, shift)
        }
    }
    var out: CMSampleBuffer?
    guard CMSampleBufferCreateCopyWithNewTiming(allocator: kCFAllocatorDefault, sampleBuffer: sb,
                                                sampleTimingEntryCount: count, sampleTimingArray: &timing,
                                                sampleBufferOut: &out) == noErr else { return nil }
    return out
}

/// 通知文字；resumed＝醒後有開新段。不含場次名、視窗標題、路徑。
func sleepNotificationText(seconds: Double, resumed: Bool) -> (title: String, body: String) {
    let after = resumed ? "醒來後已換新段繼續錄。" : "醒來後到停止前也沒有新的內容。"
    return ("錄音中間少了一段", "電腦睡眠約 \(Int(seconds.rounded())) 秒，這段時間沒有錄到；\(after)")
}

/// 還沒寫進 sleepEvents 的睡眠；寫出前又睡就合併成一筆。
struct SleepLedger {
    private var pending: (d: Double, seconds: Double, wallClock: String)?

    /// d、wallClock 取最後一次，秒數累加。
    mutating func add(at d: Double, seconds: Double, wallClock: String) {
        pending = (d, (pending?.seconds ?? 0) + seconds, wallClock)
    }

    /// 開了新段：段起點 ≥ d 才回，回了就清空。
    mutating func take(segmentStartedAt: Double) -> SleepEvent? {
        // 兩邊取到同一個精度再比：呼叫端可能傳已捨入成 3 位小數的 startedAt
        guard let p = pending, rounded(segmentStartedAt, 1000) >= rounded(p.d, 1000) else { return nil }
        return flush(segmentStartedAt: rounded(segmentStartedAt, 1000))
    }

    /// 沒開成新段就停止：segmentStartedAt 為 nil，回了就清空。
    mutating func takeAtStop() -> SleepEvent? { flush(segmentStartedAt: nil) }

    private mutating func flush(segmentStartedAt: Double?) -> SleepEvent? {
        guard let p = pending else { return nil }
        pending = nil
        return SleepEvent(t: rounded(p.d, 1000), sleepSeconds: rounded(p.seconds, 10), wallClock: p.wallClock,
                          segmentStartedAt: segmentStartedAt)
    }

    private func rounded(_ v: Double, _ scale: Double) -> Double { (v * scale).rounded() / scale }
}
