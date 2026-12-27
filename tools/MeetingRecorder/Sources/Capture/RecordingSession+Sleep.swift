// Capture/RecordingSession+Sleep.swift —— 電腦睡眠：發現、換段、紀錄、通知，以及醒後聲音時間戳的補正
// （recorder-fixes capture spec C-4.1.*；ADR adr-rf-sleep-switch.md）。判斷在 Core/SleepWatch.swift，這裡只讀時鐘與落盤。
// 只在 q 上呼叫。D（發現睡眠的時刻）給排程器與補正用 host clock 秒數，寫紀錄時減 t0 換成錄製時鐘。
import CoreMedia
import Foundation

/// mach 時鐘一個 tick 的秒數。
private let machTickSeconds: Double = {
    var info = mach_timebase_info_data_t()
    mach_timebase_info(&info)
    return Double(info.numer) / Double(info.denom) / 1_000_000_000
}()

/// 送達的一個聲音緩衝與寫它要用的資料（先留著時一起留；C-4.1.21）。
struct AudioArrival {
    let sample: CMSampleBuffer
    let t: Double               // 原本的 PTS，錄製時鐘
    let pts: CMTime, end: CMTime
    let format: AudioFormat?
    let dbfs: Double?
    let arrival: Double         // 送達時刻（host clock 秒）
}

extension RecordingSession {
    /// 比對睡眠時停的時鐘與照走的時鐘，發現剛睡過就寫 log、記帳，並請排程器在 D 之後換段。
    /// 每個 sample 寫檔之前、每 0.5 秒的 closeLevels、開始停止時各呼叫一次。
    func noticeSleep() {
        let host = Double(mach_absolute_time()) * machTickSeconds
        let continuous = Double(mach_continuous_time()) * machTickSeconds
        guard let seconds = sleepClock.observe(host: host, continuous: continuous) else { return }
        let d = host - t0
        let at = String(format: "%.3f", d)
        log.line("● 電腦睡眠約 \(Int(seconds.rounded())) 秒，在錄製時鐘 \(at) 秒發現")
        // 聲音的時間戳不論有沒有在寫檔都要重新檢查：暫停中睡過，繼續之後一樣可能落後
        releaseHeldAudio()      // 還留著的是這次睡著之前的
        audioLag.wake(at: host)
        audioHold.wake(at: host)
        for source in [AudioSource.system, .mic] { audioResumeSince[source] = host }
        // 暫停中與停止中只寫 log：那段本來就不錄
        guard !gate.paused, !stopping else { return }
        sleepLedger.add(at: d, seconds: seconds, wallClock: isoNow())
        dispatch(.wake(at: host))
    }

    /// 寫一筆 sleepEvents 並發一則通知；resumed＝醒後有開新段。不寫進狀態檔的告警清單。
    func recordSleepEvent(_ event: SleepEvent, resumed: Bool) {
        meta.sleepEvents = (meta.sleepEvents ?? []) + [event]
        writeMeta()
        let text = sleepNotificationText(seconds: event.sleepSeconds, resumed: resumed)
        let logger = log
        // Notifier.post 最多等 3 秒，不能佔住 q
        DispatchQueue.global(qos: .utility).async {
            Notifier.post(title: text.title, body: text.body, log: logger)
        }
    }

    /// 來了一個聲音：算出要補幾秒；醒後還分不清、又會進新段的先留著。回現在要依序寫出的聲音與各自要補的秒數。
    func settledAudio(_ source: AudioSource, _ a: AudioArrival) -> [AudioHold<AudioArrival>.Ready] {
        guard a.end.isNumeric else { return [.init(item: a, shift: 0)] }
        let shift = audioLag.offset(source, end: a.end.seconds, arrival: a.arrival)
        return audioHold.feed(source, a, start: a.pts.seconds, end: a.end.seconds, arrival: a.arrival, shift: shift,
                              undecided: audioLag.isUndecided(source), usualLag: audioLag.usualLag(source))
    }

    /// 把還留著的聲音寫出來：expiredAt 為 nil 時全部，否則只寫到那個時刻（host clock 秒）已留滿的。
    func releaseHeldAudio(expiredAt now: Double? = nil) {
        for source in [AudioSource.system, .mic] {
            let ready = now.map { audioHold.expired(source, now: $0) } ?? audioHold.release(source)
            for r in ready { writeAudio(source, r.item, shift: r.shift) }
        }
    }

    /// 要補 wanted 秒時，回補正過的緩衝與實際補了幾秒；不必補（或補不了）時回原緩衝與 0。
    func correctedAudio(_ source: AudioSource, _ a: AudioArrival, shift wanted: Double) -> (sample: CMSampleBuffer, shift: Double) {
        guard a.end.isNumeric else { return (a.sample, 0) }
        var shift = wanted
        var out = a.sample
        if shift != 0 {
            if let copy = retimedAudioSample(a.sample, by: shift) {
                out = copy
            } else {
                shift = 0
                if !audioRetimeFailed {
                    audioRetimeFailed = true
                    log.line("⚠ 改不了聲音的時間戳，照原本的時間戳寫入")
                }
            }
        }
        logAudioResume(source, end: a.end.seconds, arrival: a.arrival, shift: shift)
        return (out, shift)
    }

    /// 醒後每一路第一個聲音寫一行 log（實機闔蓋時靠它分辨聲音是晚到、時間戳落後，還是沒有來）。
    /// 睡前已排隊的緩衝不算：補正後仍早於 D、補正值也沒變的略過。
    private func logAudioResume(_ source: AudioSource, end: Double, arrival: Double, shift: Double) {
        let before = audioShift[source] ?? 0
        audioShift[source] = shift
        let who = source == .system ? "系統聲音" : "麥克風"
        func f(_ v: Double) -> String { String(format: "%.3f", v) }
        guard let d = audioResumeSince[source], shift != before || end + shift > d else {
            if audioResumeSince[source] == nil, shift != before {
                log.line("● \(who)的時間戳補正由 \(f(before)) 秒改為 \(f(shift)) 秒")
            }
            return
        }
        audioResumeSince[source] = nil
        let lag = arrival - end
        let fix = shift == 0 ? "沒有補正" : "已補正 \(f(shift)) 秒"
        log.line("● \(who)恢復：醒後 \(f(max(0, arrival - d))) 秒到、時間戳落後 \(f(lag)) 秒、\(fix)、剩餘落後 \(f(lag - shift)) 秒")
    }
}
