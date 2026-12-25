# ADR：開錄失敗時怎麼不留下殘段

- 狀態：提議（待 recorder-fixes 閘門 2 核准）
- 日期：2026-12-26
- 範圍：`Capture/RecordingSession.swift`

## 背景

- `startCapture()` 還沒回報成功，sample 就可能先到，第 1 段因此先開檔；之後才失敗，留下一個看似正常的 `seg-0001.mov`（`record.log:5954-5957`；`RecordingSession.swift:215` 的註解與事實不符）。
- 重試時會換一條 stream，但舊 stream 晚到的 sample 與中斷回報仍會進來。`didStopWithError` 不分是哪一條，會直接走停止流程。
- 正常開錄時，「第一個 sample」與「開始錄製」兩行 log 緊鄰，開段多半在「開始錄製」之後；抽看最近 8 場，有 1 場先開段。

## 選項

| 選項 | 做法 | 代價 |
|---|---|---|
| A. **開錄成功後才收 sample** | 只處理「已成功開錄的那一條 stream」送來的 sample 與中斷回報，其餘略過 | 成功回報之前的聲音畫面不錄。長度沒有直接量過（log 沒有時刻），從行序看很短；這時介面也還沒顯示「錄製中」 |
| B. 照舊先寫，失敗時移走 | 失敗後收掉 writer，把檔移到 `tracks/failed-start/`，並重設排程器、manifest、段號 | 開頭一點都不漏；但要處理未收尾的 writer、重設六項以上狀態，而且只有失敗時才會執行到，不容易測 |
| C. 失敗時直接刪掉 | `cancelWriting` 或刪檔 | 刪資料要使用者同意，不採用 |

## 決定

採 **A**。從來沒有開檔，就沒有殘段要處理，也不涉及刪檔；兩條 stream 混在一起的問題一併解決。

## 後果

- 放棄了：開錄成功回報之前的零星 sample。
- 兩次都失敗時：`tracks/` 沒有任何 `seg-*.mov`，`manifest.json` 的 `segments` 是空陣列，結束碼照舊是 5。
- 已存在的舊殘段不處理。
- 還沒被採用的 stream 若回報中斷，只寫 log，由 `startCapture()` 的結果決定要不要重試；若它已回報成功、只是還沒登記，登記時要補走原本的中斷流程，不能漏掉。
