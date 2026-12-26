// Capture/AudioProcesses.swift —— 向 Core Audio 查哪些程序正在播放聲音，給視窗清單排序用（recorder-fixes capture spec C-4.6.5）
//
// 只「讀」：不寫入任何音訊屬性、不錄音，也不影響錄製的收音範圍（錄製仍只收目標視窗）。
// 對回所屬 app 的規則在 Core/AudibleApps.swift；查詢失敗或逾時一律回空集合，視窗順序就和沒有這個條件時相同。
import CoreAudio
import Darwin
import Foundation

/// 查詢最多等幾秒；超過就當作沒有任何 app 在播放。
private let audibleQueryTimeoutSeconds: Double = 1.0

/// 結果與逾時兩者競速，只 resume 一次。
private final class AudibleQueryOnce: @unchecked Sendable {
    private let lock = NSLock()
    private var cont: CheckedContinuation<Set<String>, Never>?
    init(_ c: CheckedContinuation<Set<String>, Never>) { cont = c }
    func resume(_ ids: Set<String>) {
        lock.lock(); let c = cont; cont = nil; lock.unlock()
        c?.resume(returning: ids)
    }
}

/// 正在播放聲音的 app 的 bundle ID；查不到或逾時回空集合。
func currentAudibleApps() async -> Set<String> {
    await withCheckedContinuation { cont in
        let once = AudibleQueryOnce(cont)
        DispatchQueue.global(qos: .userInitiated).async {
            once.resume(audibleBundleIDs(playingAudioProcesses()) { Bundle(path: $0)?.bundleIdentifier })
        }
        DispatchQueue.global(qos: .userInitiated).asyncAfter(deadline: .now() + audibleQueryTimeoutSeconds) {
            once.resume([])
        }
    }
}

private func globalAddress(_ selector: AudioObjectPropertySelector) -> AudioObjectPropertyAddress {
    AudioObjectPropertyAddress(mSelector: selector, mScope: kAudioObjectPropertyScopeGlobal,
                               mElement: kAudioObjectPropertyElementMain)
}

/// 正在輸出聲音的音訊程序；清單讀不到回空陣列，單一程序讀不到就略過（程序可能剛結束）。
private func playingAudioProcesses() -> [AudioProcessInfo] {
    audioProcessObjects().compactMap { object in
        guard let running = processUInt32(object, kAudioProcessPropertyIsRunningOutput), running != 0 else { return nil }
        return AudioProcessInfo(bundleID: processBundleID(object), executablePath: processExecutablePath(object),
                                runningOutput: true)
    }
}

private func audioProcessObjects() -> [AudioObjectID] {
    let system = AudioObjectID(kAudioObjectSystemObject)
    var addr = globalAddress(kAudioHardwarePropertyProcessObjectList)
    var size: UInt32 = 0
    guard AudioObjectGetPropertyDataSize(system, &addr, 0, nil, &size) == noErr, size > 0 else { return [] }
    let stride = MemoryLayout<AudioObjectID>.stride
    var ids = [AudioObjectID](repeating: 0, count: Int(size) / stride)
    guard AudioObjectGetPropertyData(system, &addr, 0, nil, &size, &ids) == noErr else { return [] }
    // 兩次呼叫之間程序可能減少：只取實際寫回的筆數
    return Array(ids.prefix(Int(size) / stride))
}

private func processUInt32(_ object: AudioObjectID, _ selector: AudioObjectPropertySelector) -> UInt32? {
    var addr = globalAddress(selector)
    var value: UInt32 = 0
    var size = UInt32(MemoryLayout<UInt32>.size)
    return AudioObjectGetPropertyData(object, &addr, 0, nil, &size, &value) == noErr ? value : nil
}

private func processBundleID(_ object: AudioObjectID) -> String? {
    var addr = globalAddress(kAudioProcessPropertyBundleID)
    var ref: Unmanaged<CFString>?
    var size = UInt32(MemoryLayout<Unmanaged<CFString>?>.size)
    let st = withUnsafeMutablePointer(to: &ref) { p in
        AudioObjectGetPropertyData(object, &addr, 0, nil, &size, p)
    }
    guard st == noErr, let id = ref?.takeRetainedValue() as String?, !id.isEmpty else { return nil }
    return id
}

private func processExecutablePath(_ object: AudioObjectID) -> String? {
    guard let raw = processUInt32(object, kAudioProcessPropertyPID) else { return nil }
    let pid = pid_t(bitPattern: raw)
    guard pid > 0 else { return nil }
    var buf = [CChar](repeating: 0, count: 4 * Int(MAXPATHLEN))
    guard proc_pidpath(pid, &buf, UInt32(buf.count)) > 0 else { return nil }
    return String(cString: buf)
}
