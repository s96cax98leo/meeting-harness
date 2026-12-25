# progress：recorder-fixes

由主 session 依整合結果更新；子任務不改本檔。

## 閘門
- [x] 閘門 1（intent）：使用者 2026-12-26 核准
- [ ] 閘門 2（design）：設計細節 9 項已於 2026-12-26 回答（`spec.md` §7.1）；spec＋plan 尚未核准
- [ ] 閘門 3（test）
- [ ] 閘門 4（deliver）

## 第 1 層
- [ ] `pipeline-tests`
- [ ] `capture-red`

## 第 2 層
- [ ] `pipeline-asr-env`
- [ ] `pipeline-no-speech`
- [ ] `capture-core`

## 第 3 層
- [ ] `pipeline-prep`
- [ ] `capture-session`
- [ ] `capture-preflight`

## 第 4 層
- [ ] `app-tests`
- [ ] `int-contract`

## 第 5 層
- [ ] `app-menubar`
- [ ] `app-cli-docs`

## 每次 push 前（主 session）
- [ ] 名稱清單已在本機建立（一次性，要使用者同意）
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
