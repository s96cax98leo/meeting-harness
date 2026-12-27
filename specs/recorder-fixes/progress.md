# progress：recorder-fixes

由主 session 依整合結果更新；子任務不改本檔。

## 閘門
- [x] 閘門 1（intent）：使用者 2026-12-26 核准
- [x] 閘門 2（design）：spec＋plan（01aef15）使用者 2026-12-26 核准
- [x] 閘門 3（test）：使用者 2026-12-27 核准（`7879422`：140 pass、0 fail、21 項待實機或主 session 處理；安全審查沒有阻擋項）
- [x] 閘門 4（deliver）：使用者 2026-12-27 核准，同意整條分支一個 PR（超過大小上限）

## 第 1 層
- [x] `pipeline-tests`
- [x] `capture-red`

## 第 2 層
- [x] `pipeline-asr-env`
- [x] `pipeline-no-speech`
- [x] `capture-core`

## 第 3 層
- [x] `pipeline-prep`
- [x] `capture-session`
- [x] `capture-preflight`

## 第 4 層
- [x] `app-tests`
- [x] `int-contract`

## 第 5 層
- [x] `app-menubar`
- [x] `app-cli-docs`

## 每次 push 前（主 session）
- [x] 名稱清單已在本機（沿用前一個 epic 的清單）
- [ ] 名稱掃描印「沒有」並回 0（4.3.5；每次 push 都要重跑）

## 實機（使用者同意後）
- [ ] 4.4.1 轉錄環境、doctor、補跑 8 場
- [ ] 4.4.2 闔蓋測試
- [ ] 4.4.3 CPU 量測
- [ ] 4.4.4 告警出現與解除
- [ ] 4.4.5 錄製中消失後接手
- [ ] 4.4.6 切換深淺色、對比、透明度，看圖示（A3-7）
- [ ] 4.4.7 四個階段的選單項目與文字（C3-12）
- [ ] 4.4.8 藍牙耳機開錄，看重試與錯誤代碼
- [ ] 4.4.9 播放聲音時的視窗順序
