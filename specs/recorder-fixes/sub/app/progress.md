# progress：recorder-fixes／app

併入總覽後以 `../../progress.md` 為準；子任務不改本檔。

## 前置
- [x] `pipeline` 的介面進整合分支（`prep.notice`、轉錄環境安裝指令）
- [x] `capture` 的介面進整合分支（`silenceAlertSeconds`、`clearedAt`、`activeAlerts(_:)`）
- [x] 設計細節（使用者 2026-12-26 回答）：CPU 上限、執行中偵測異常中止、`status` 的告警行、視窗清單順序
- [x] 閘門 2（design）：使用者 2026-12-26 核准（`01aef15`）

## 子任務
- [x] `app-tests`
- [x] `app-menubar`
- [x] `app-cli-docs`

## 實機驗收
- [ ] A3-5 待機 CPU
- [ ] A3-6 錄製中 CPU
- [ ] A3-7 外觀切換
- [ ] C3-12 四個階段的選單項目與文字
- [ ] C3-1、C3-5 告警解除
- [ ] B2-4 執行中的異常中止通知與收尾
