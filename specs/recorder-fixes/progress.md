# progress：recorder-fixes

由主 session 依整合結果更新；子任務不改本檔。

## 閘門
- [x] 閘門 1（intent）：使用者 2026-12-26 核准
- [ ] 閘門 2（design）；要確認的事項見 `spec.md` §7 標「閘門 2 確認」的各點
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

## 實機（使用者同意後）
- [ ] 4.4.1 轉錄環境、doctor、補跑 8 場
- [ ] 4.4.2 闔蓋測試
- [ ] 4.4.3 CPU 量測
- [ ] 4.4.4 告警出現與解除
- [ ] 4.4.5 錄製中消失後接手
