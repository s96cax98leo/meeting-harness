// Core/SegmentScheduler.swift —— 換段排程的純狀態機（spec §3.20、§4.36.1–§4.36.9、§4.36.11；design R3-D10，Q6）。
// 輸入事件（sample 到達、暫停、繼續、輸出裝置變更、writer 失敗、prev 收尾逾時、停止），輸出動作清單；
// 不碰 AVAssetWriter、不碰時鐘。PauseGate／pauseRoute／openReason／routeSample 照 R2 語意由這裡呼叫。
// 時間單位為秒（錄製時鐘，與 sample PTS 同一把尺）；段號從 1 起編。
import Foundation

enum SchedulerTrack: String, CaseIterable, Equatable { case video, system, mic }

enum SchedulerEvent: Equatable {
    case sample(track: SchedulerTrack, start: Double, end: Double, formatChanged: Bool)
    case pause, resume, outputDeviceChange, writerFailed(segment: Int), prevTimeout(segment: Int), stop
    case wake(at: Double)       // 發現電腦睡過；at＝發現那一刻的錄製時鐘 D（recorder-fixes C-4.1.2）
}

enum SchedulerAction: Equatable {
    case open(segment: Int, reason: SwitchReason, boundary: Double)
    case write(segment: Int, track: SchedulerTrack)
    case drop(track: SchedulerTrack)
    case finish(segment: Int)
    case cancel(segment: Int)
}

struct SegmentScheduler {
    let segmentSeconds: Double

    /// 目前段（新 sample 預設寫入的段）；writer 失敗、暫停、停止後為 nil。
    private(set) var current: Int?
    /// 剛換段、還收邊界前 sample 的舊段（有好幾段時是最近的一段）。
    var prev: Int? { olds.last?.segment }
    /// 暫停閘門（R2-D3a）。
    private(set) var gate = PauseGate()
    /// 睡醒後還沒換段：第一個 start ≥ 這個時刻的 sample 開新段；任何原因開的新段邊界 ≥ 它就清掉。
    private(set) var wakePoint: Double?
    /// 醒後先留著、還沒交進來的聲音最早的起點（AudioHold.earliestStart）；每個 sample 之前由呼叫端更新。
    var heldAudioStart: Double?

    /// 睡醒換段留下的舊段還在等聲音：至少一路還沒送來新段的聲音，晚到的可能屬於舊段。
    var prevAwaitsAudio: Bool { olds.contains(where: \.awaitsAudio) }

    /// 這一段是不是還收晚到 sample 的舊段。
    func isOld(_ segment: Int) -> Bool { olds.contains { $0.segment == segment } }

    /// 一個舊段。平常最多一個；睡醒後還在等聲音時又暫停或換段，等著的那幾段都留著（C-4.1.21）。
    private struct OldSegment {
        let segment: Int
        let end: Double                             // 收尾點：下一段的起點，或暫停的停止點 E
        let afterSleep: Bool                        // 睡醒換段留下的，或接在還在等聲音的舊段後面
        var sawPast: Set<SchedulerTrack> = []       // 已送來收尾點之後內容的軌道
        var awaitsAudio: Bool { afterSleep && !sawPast.isSuperset(of: [.system, .mic]) }
    }
    private var olds: [OldSegment] = []             // 由舊到新，收尾點遞增

    /// 已處理 sample 的最大 end（prevOnly、drop 不更新；spec §4.18.2）。
    private var maxEnd: Double?
    private var lastIndex = 0
    private var everOpened = false
    private var switchOnNextSample = false            // writer 失敗：以下一個 sample 開新段
    private var outputDeviceChangePending = false     // 輸出裝置變更：以下一個 sample 開新段（R3-D9）
    private var outputDeviceChangeFrom = -Double.infinity   // 等留著的聲音放出時，之前的內容不觸發這次換段
    private var currentStart: Double?
    private var currentHasContent = false
    private var lastSegmentStart: Double?
    private var nextBoundary: Double?
    private var lastFormatChange: [SchedulerTrack: Double] = [:]
    private var stopped = false

    init(segmentSeconds: Double = 60) {
        self.segmentSeconds = segmentSeconds
    }

    mutating func handle(_ e: SchedulerEvent) -> [SchedulerAction] {
        switch e {
        case let .sample(track, start, end, formatChanged):
            return ingest(track: track, start: start, end: end, formatChanged: formatChanged)
        case .pause:
            return pauseCurrent()
        case .resume:
            if stopped { return [] }
            gate = resuming(gate)
            return []
        case .outputDeviceChange:
            // 暫停中（含已繼續、還沒開段）發生的變更由 resume 的換段吸收，不另開段
            if !stopped, !gate.paused, !gate.resumePending { outputDeviceChangePending = true }
            return []
        case let .writerFailed(segment):
            if segment == current {
                current = nil
                currentStart = nil
                currentHasContent = false
                nextBoundary = nil
                if !stopped { switchOnNextSample = true }
            }
            olds.removeAll { $0.segment == segment }
            return []
        case let .prevTimeout(segment):
            guard isOld(segment) else { return [] }
            olds.removeAll { $0.segment == segment }
            return [.finish(segment: segment)]
        case .stop:
            return stopAll()
        case let .wake(d):
            // 暫停中（含已繼續、還沒開段）的睡眠由 resume 的換段吸收；還沒換段又睡一次時取較晚的
            if !stopped, !gate.paused, !gate.resumePending { wakePoint = max(wakePoint ?? d, d) }
            return []
        }
    }

    /// 一個 sample 進來：暫停閘門 → 更新 maxEnd → 必要時開新段 → 以 routeSample 分流寫進舊段／新段。
    private mutating func ingest(track: SchedulerTrack, start: Double, end: Double, formatChanged: Bool) -> [SchedulerAction] {
        if stopped { return [.drop(track: track)] }
        // 暫停閘門（spec §4.18.2）：在 maxEnd 更新之前判斷；prevOnly、drop 不更新 maxEnd、不自動開段
        let route = pauseRoute(gate, sampleStart: start)
        if route == .prevOnly || route == .drop {      // 停止點 E 之前晚到的 sample 只進舊段，之後的不寫
            return distribute(track: track, start: start, end: end, route: route)
        }
        if end > (maxEnd ?? -Double.infinity) { maxEnd = end }
        // 還有留著、或還沒送到的醒後聲音時，先不因輸出裝置變更換段：再換一次就會收掉它們所屬的舊段（C-4.1.21）
        let audioDue = heldAudioStart != nil || prevAwaitsAudio
        if outputDeviceChangePending, audioDue { outputDeviceChangeFrom = maxEnd ?? start }

        var actions: [SchedulerAction] = []
        if let reason = openReason(route: route, hasCurrent: current != nil, everOpened: everOpened,
                                   switchOnNextSample: switchOnNextSample) {
            // 第一段：第一個 sample 的起點；writer 失敗後：下一個 sample 的起點，但不早於上一段起點；
            // 繼續：第一個起點 ≥ 停止點 E 的 sample。
            let from = includingHeldAudio(start, notBefore: route == .resumeBoundary ? gate.cutPoint : wakePoint)
            let b = lastSegmentStart.map { max($0, from) } ?? from
            actions += openSegment(boundary: b, reason: reason)
            if route == .resumeBoundary { gate = segmentOpened(gate) }
        } else if let w = wakePoint, start >= w {
            // 睡醒後第一個起點 ≥ D 的 sample：優先於格式變更、輸出裝置變更與定期換段
            actions += openSegment(boundary: includingHeldAudio(start, notBefore: w), reason: .sleep)
        } else if formatChanged, let cs = currentStart, formatSwitchAllowed(track, at: start), start > cs {
            // 格式變更提前換段：以第一個新格式 sample 的起點為邊界（design §7.5）
            actions += openSegment(boundary: start, reason: .formatChange)
        } else if outputDeviceChangePending, !audioDue, let cs = currentStart, start >= max(cs, outputDeviceChangeFrom) {
            // 輸出裝置變更：下一個 sample 提前換段（R3-D9）
            actions += openSegment(boundary: max(start, cs), reason: .outputDeviceChange)
        } else if let nb = nextBoundary, start >= nb || end > nb {
            // 定期換段：第一個越過邊界的 sample（起點 ≥ 邊界，或音訊緩衝跨過邊界）到達時切換
            actions += openSegment(boundary: nb, reason: .periodic)
        }

        return actions + distribute(track: track, start: start, end: end, route: route)
    }

    /// 把一個 sample 分到它蓋到的舊段與目前段（跨過交界的兩邊都寫），三路都過收尾點的舊段收尾。
    /// 暫停閘門擋下的（prevOnly、drop）不進目前段；它們只替還在等聲音的舊段記「這一路已送到」，不改平常暫停的收尾時機。
    private mutating func distribute(track: SchedulerTrack, start: Double, end: Double, route: PauseSampleRoute) -> [SchedulerAction] {
        let gated = route == .prevOnly || route == .drop
        var actions: [SchedulerAction] = []
        var reaches = true          // 蓋到這一段：沒有整個落在更早的舊段裡
        for i in olds.indices {
            let r = routeSample(start: start, end: end, boundary: olds[i].end)
            // 停止點之前的一律有舊段收：目前段沒內容而捨棄時，最後一個舊段的收尾點早於停止點
            let takesRest = route == .prevOnly && i == olds.count - 1
            if reaches, route != .drop, r != .new || takesRest { actions.append(.write(segment: olds[i].segment, track: track)) }
            if r != .old, !gated || olds[i].awaitsAudio { olds[i].sawPast.insert(track) }
            reaches = r != .old
        }
        if !gated, reaches, let c = current {
            actions.append(.write(segment: c, track: track))
            currentHasContent = true
        }
        if actions.isEmpty { actions.append(.drop(track: track)) }
        // write 在前、finish 在後（spec §4.36.2）
        actions += finishOlds { $0.sawPast.count == SchedulerTrack.allCases.count }
        return actions
    }

    /// 收掉符合條件的舊段，由舊到新。
    private mutating func finishOlds(where done: (OldSegment) -> Bool) -> [SchedulerAction] {
        let finished = olds.filter(done)
        olds.removeAll(where: done)
        return finished.map { .finish(segment: $0.segment) }
    }

    /// 目前段轉成舊段：不等聲音的舊段先收掉；還在等的留著，新的舊段也跟著等，晚到的聲音可能屬於其中任何一段（C-4.1.21）。
    private mutating func retire(_ segment: Int, end: Double, afterSleep: Bool) -> [SchedulerAction] {
        let actions = finishOlds { !$0.awaitsAudio }
        olds.append(OldSegment(segment: segment, end: end, afterSleep: afterSleep || !olds.isEmpty))
        return actions
    }

    /// 醒後（或繼續後）的新段由別路先開時，起點提早到還留著的聲音，放出時才寫得進新段（C-4.1.21）；
    /// 不早於 floor（D 或停止點 E），沒有 floor 時不提早。之後補正也不影響對齊：聲音相對段起點的位移會保留。
    private func includingHeldAudio(_ start: Double, notBefore floor: Double?) -> Double {
        guard let held = heldAudioStart, let floor else { return start }
        return min(start, max(held, floor))
    }

    /// 開新段：目前段（若有）轉成 prev（原本的 prev 先收掉，除非還在等聲音）；回傳 finish（若有）與 open。
    private mutating func openSegment(boundary b: Double, reason: SwitchReason) -> [SchedulerAction] {
        var actions: [SchedulerAction] = []
        switchOnNextSample = false
        outputDeviceChangePending = false
        outputDeviceChangeFrom = -Double.infinity
        if let w = wakePoint, b >= w { wakePoint = nil }
        if let old = current { actions += retire(old, end: b, afterSleep: reason == .sleep) }
        lastIndex += 1
        everOpened = true
        current = lastIndex
        currentStart = b
        currentHasContent = false
        lastSegmentStart = b
        nextBoundary = b + segmentSeconds
        actions.append(.open(segment: lastIndex, reason: reason, boundary: b))
        return actions
    }

    /// 同一路 1 秒內再變一次格式時不再提前換段（避免 HFP 協商抖動時連續開檔，design §7.5）。
    private mutating func formatSwitchAllowed(_ track: SchedulerTrack, at t: Double) -> Bool {
        defer { lastFormatChange[track] = t }
        if let last = lastFormatChange[track], t - last < 1.0 { return false }
        return true
    }

    /// 暫停（R2-D3 第 1 步）：停止點 E＝maxEnd ?? 目前段起點；目前段有內容 → 轉成 prev（只收 E 之前晚到的 sample）；
    /// 沒有內容 → cancel（防禦性分支）。沒有目前段時不開段、不 cancel。
    private mutating func pauseCurrent() -> [SchedulerAction] {
        guard !stopped, !gate.paused else { return [] }
        gate = pausing(gate, maxEnd: maxEnd, segmentStart: currentStart)
        var actions: [SchedulerAction] = []
        if let c = current {
            if currentHasContent {
                actions += retire(c, end: gate.cutPoint ?? currentStart ?? 0, afterSleep: false)
            } else {
                actions.append(.cancel(segment: c))
            }
        }
        current = nil
        currentStart = nil
        currentHasContent = false
        nextBoundary = nil
        switchOnNextSample = false
        outputDeviceChangePending = false
        outputDeviceChangeFrom = -Double.infinity
        return actions
    }

    /// 停止：prev 與有內容的目前段 finish；目前段沒有內容 → cancel（防禦性分支）。之後任何 sample → drop。
    private mutating func stopAll() -> [SchedulerAction] {
        guard !stopped else { return [] }
        stopped = true
        var actions = finishOlds { _ in true }
        if let c = current { actions.append(currentHasContent ? .finish(segment: c) : .cancel(segment: c)) }
        current = nil
        currentStart = nil
        currentHasContent = false
        nextBoundary = nil
        return actions
    }
}
