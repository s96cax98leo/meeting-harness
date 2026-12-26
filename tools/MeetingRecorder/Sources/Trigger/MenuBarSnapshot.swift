// Trigger/MenuBarSnapshot.swift —— 選單例行更新用的快照：在背景序列佇列一次讀完所有檔，回主執行緒套用
// （recorder-fixes app spec C3-9–C3-11；adr-app-snapshot.md）。
// 使用者主動操作（停止、取消收尾、暫停、開錄、設定視窗）仍在按下時讀最新的檔，不用快照。
import Foundation

/// 某一刻的檔案內容；主執行緒只讀它，不再讀檔。
struct MenuSnapshot {
    /// 遞增序號：同一份快照可以重複套用，異常中止的「連續兩份」以它計
    let seq: Int
    let status: RecordStatus?
    let pidAlive: Bool
    let jobs: [BackgroundFinalizeJob]
    let settings: MenuBarSettings
    let prefs: MenuBarPrefs
    /// record.defaults.json 讀得到而且有 harness（開始錄製的前提；spec §4.20.6）
    let hasHarness: Bool
    let defaultsRoot: String?
    /// 狀態檔那一場被判定異常中止時的場次路徑；nil＝沒有
    let abnormal: String?

    /// 「存到」目前的位置：menubar.prefs.json 的 root，沒有就用 record.defaults.json 的 root
    var root: String? {
        if let r = prefs.root, !r.isEmpty { return r }
        return defaultsRoot
    }
}

/// 讀一份快照。只在 MenuSnapshotReader 的背景佇列呼叫。
private func readMenuSnapshot(home: URL, seq: Int, jobs: () -> [BackgroundFinalizeJob]) -> MenuSnapshot {
    let status = readStatus(home.appendingPathComponent("record.status.json"))
    let pid = status?.pid ?? readPid(home.appendingPathComponent("record.pid")) ?? 0
    let defaults = RecordDefaults.load(home.appendingPathComponent("record.defaults.json"))
    return MenuSnapshot(seq: seq, status: status, pidAlive: pidAlive(pid), jobs: jobs(),
                        settings: loadMenuBarSettings(home: home),
                        prefs: loadMenuBarPrefs(home.appendingPathComponent(menuBarPrefsFileName)),
                        hasHarness: defaults?.harness != nil, defaultsRoot: defaults?.root,
                        abnormal: status.flatMap(abnormalStopCandidate))
}

/// 快照讀取器。除了讀檔，其餘（含所有屬性）都只在主執行緒使用。
final class MenuSnapshotReader {
    private let home: URL
    /// 序列佇列；不用更低的等級：轉錄把 CPU 用滿時，選單仍要即時反應
    private let queue = DispatchQueue(label: "mh.menubar.snapshot", qos: .userInitiated)
    private let apply: (MenuSnapshot) -> Void
    private var gate = RefreshGate()
    private var actions: [Int: () -> Void] = [:]
    private var lastToken = 0
    private var lastSeq = 0

    /// apply：在主執行緒套用一份快照
    init(home: URL, apply: @escaping (MenuSnapshot) -> Void) {
        self.home = home
        self.apply = apply
    }

    /// 要求讀一份新的快照。jobs 在背景佇列執行；then 等「這次要求之後才開始讀」的快照套用完才在主執行緒執行。
    /// 讀取中再有要求不另開讀取，讀完只再讀一輪（RefreshGate）。
    func request(jobs: @escaping () -> [BackgroundFinalizeJob], then: (() -> Void)?) {
        var token: Int?
        if let then {
            lastToken += 1
            actions[lastToken] = then
            token = lastToken
        }
        if gate.request(token: token) { read(jobs) }
    }

    private func read(_ jobs: @escaping () -> [BackgroundFinalizeJob]) {
        lastSeq += 1
        let seq = lastSeq, home = self.home
        queue.async { [weak self] in
            let snapshot = readMenuSnapshot(home: home, seq: seq, jobs: jobs)
            DispatchQueue.main.async { self?.finished(snapshot, jobs: jobs) }
        }
    }

    private func finished(_ snapshot: MenuSnapshot, jobs: @escaping () -> [BackgroundFinalizeJob]) {
        let (tokens, again) = gate.finish()
        if again { read(jobs) }
        apply(snapshot)
        for token in tokens { actions.removeValue(forKey: token)?() }
    }
}
