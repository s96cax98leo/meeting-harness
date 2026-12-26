// Core/AudibleApps.swift —— 由音訊程序清單推出哪些 app 正在播放聲音（recorder-fixes capture spec §3.3、C-4.6.3、C-4.6.4）。
// 純函式：向 Core Audio 查程序、讀 app 的 bundle ID 在 Capture/AudioProcesses.swift。
import Foundation

/// 一個音訊程序；bundleID 是 Core Audio 回報的，常是 helper 的 ID 而不是使用者看到的 app。
struct AudioProcessInfo: Equatable {
    var bundleID: String?
    var executablePath: String?
    var runningOutput: Bool
}

/// 路徑中第一個 .app 為止的部分（巢狀時是最外層的 app）；沒有 .app 回 nil。
func outermostAppPath(_ executablePath: String) -> String? {
    let parts = executablePath.components(separatedBy: "/")
    guard let i = parts.firstIndex(where: { $0.hasSuffix(".app") }) else { return nil }
    return parts[...i].joined(separator: "/")
}

/// 正在播放的程序所對應的 bundle ID：回報的與最外層 app 的都算。
func audibleBundleIDs(_ processes: [AudioProcessInfo], bundleIDOfApp: (String) -> String?) -> Set<String> {
    var ids: Set<String> = []
    for p in processes where p.runningOutput {
        if let id = p.bundleID { ids.insert(id) }
        if let app = p.executablePath.flatMap(outermostAppPath), let id = bundleIDOfApp(app) { ids.insert(id) }
    }
    return ids
}
