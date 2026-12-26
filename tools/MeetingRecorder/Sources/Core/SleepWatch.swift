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
/// 時間戳接著往前走時，落後要維持這麼久才算時間戳落後；排隊的 sample 會在這之前送完或一路變小。
private let audioLagSteadySeconds: Double = 0.3
/// 判斷落後有沒有變小時容許的送達抖動。
private let audioLagSteadyTolerance: Double = 0.1
/// 相鄰結束時間戳相差在這以內才拿來當一個 sample 的長度；更大的是空檔。
private let audioMaxSampleSeconds: Double = 0.2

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
///
/// 落後可能是時間戳落後，也可能是睡前排隊（或壅塞）的 sample 晚送達、時間戳其實正確，要先分清楚：
/// - 原始時間戳比上一個 sample 早：排隊的 sample 只會往前走，所以是醒後的新聲音，立刻補正。
/// - 時間戳接著往前走：落後穩定了 audioLagSteadySeconds 才補正；排隊的會一口氣送達，落後一路變小。
/// 分不清時不補：早於 D 的聲音只會進舊段；誤補則會進新段，讓整段錯位。
struct AudioLagCorrector {
    private struct Track {
        var usualLag: Double?       // 平時的送達延遲（觀測到的最小值，避免把一時的壅塞當成平時）
        var applied: Double = 0     // 目前補正的秒數
        var wokeAt: Double?         // 醒來的時刻 D；還沒確認醒後的時間戳正不正常時非 nil
        var steady: (lag: Double, since: Double)?   // 檢查中：落後從哪個送達時刻起沒有再變小
        var lastEnd: Double?        // 上一個 sample 原本的結束時間戳
        var lastCorrectedEnd: Double?
        var length: Double = 0      // 一個 sample 的長度（由相鄰的結束時間戳推得）

        /// 照目前的落後重算補正值；補正後的起點不早於上一個 sample 補正後的結尾。
        mutating func correct(end: Double, lag: Double) {
            let wanted = lag - (usualLag ?? 0)
            applied = max(wanted, lastCorrectedEnd.map { $0 - (end - length) } ?? wanted)
            wokeAt = nil
            steady = nil
        }

        /// 落後不再變小（容許 audioLagSteadyTolerance）已滿 audioLagSteadySeconds。
        mutating func isSteady(lag: Double, arrival: Double) -> Bool {
            guard let s = steady, lag >= s.lag - audioLagSteadyTolerance else {
                steady = (lag, arrival)
                return false
            }
            return arrival - s.since >= audioLagSteadySeconds
        }
    }
    private var tracks: [AudioSource: Track] = [.system: Track(), .mic: Track()]

    mutating func wake(at d: Double) {
        for s in tracks.keys {
            tracks[s]?.wokeAt = d
            tracks[s]?.steady = nil
        }
    }

    /// end＝sample 原本的結束時間戳，arrival＝送達時刻；回要加到時間戳的秒數。
    mutating func offset(_ s: AudioSource, end: Double, arrival: Double) -> Double {
        var k = tracks[s] ?? Track()
        defer { tracks[s] = k }
        let lag = arrival - end
        let wentBack = k.lastEnd.map { end < $0 } ?? false
        if let last = k.lastEnd, end > last, end - last <= audioMaxSampleSeconds { k.length = end - last }

        if k.applied > 0, k.applied - lag >= audioAheadResetSeconds - 1e-9 {
            // 時間戳恢復就取消補正；仍然落後代表當初補多了（第一個聲音晚送達），改照現在的落後。
            // 醒後檢查中還分不清是落後還是壅塞：先取消，交給下面的檢查決定
            k.applied = k.wokeAt == nil && lag > audioLagThresholdSeconds ? lag - (k.usualLag ?? 0) : 0
        }
        if let d = k.wokeAt {
            if lag - k.applied > audioLagThresholdSeconds {
                if wentBack || k.isSteady(lag: lag, arrival: arrival) { k.correct(end: end, lag: lag) }
            } else {
                k.steady = nil
                // 補正值最多多補 audioAheadResetSeconds，睡前排隊的 sample 補正後可能略晚於 D；超過這個量才算醒後的聲音
                if end + k.applied > d + audioAheadResetSeconds { k.wokeAt = nil }
            }
        } else if k.applied == 0 {
            k.usualLag = max(0, min(k.usualLag ?? lag, lag))
        }
        k.lastEnd = end
        k.lastCorrectedEnd = end + k.applied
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
