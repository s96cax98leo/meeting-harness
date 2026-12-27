# 安全審查：recorder-fixes

- 範圍：`git diff origin/main...HEAD`，HEAD 為 `1993bc3`，103 個檔。
- 方式：唯讀審查，加上相依套件稽核與既有測試。沒有做主動探測，沒有執行真的轉錄環境安裝。
- 門檻：只報信心 0.8 以上、講得出攻擊路徑的問題。

## 1. 結論

沒有找到可利用的安全問題，沒有 blocker 或 should_fix。

有一件範圍上的事要知道：這次改到的 `SKILL.md` 是 **4 份**（`meeting-record`、`meeting-speakers`、`meeting-summary`、`meeting-transcribe`），不是派工說明寫的 3 份。4 份都已審查。它們以 symlink 裝成全域 skill，主工作區更新後會影響所有 session。

## 2. Threat model（本專案沒有 `docs/security/`，先寫在這裡）

| 項目 | 內容 |
|---|---|
| 要保護的資產 | 會議錄音與逐字稿、場次名稱與路徑、客戶名稱、聲紋、HuggingFace token |
| 信任邊界 | 本機使用者帳號以內視為可信；PyPI、HuggingFace 與 public repo 在邊界外 |
| 入口 | 第三方套件安裝、會議內容（視窗標題、逐字稿）、場次目錄與 `~/.meeting-harness/` 的 JSON、給 agent 讀的 `SKILL.md` |
| 主要威脅 | 供應鏈置換、機密寫進 public repo、通知在分享螢幕時洩漏場次、skill 夾帶指示或權限、暫停或靜音時的聲音被寫進檔案 |
| 不在範圍 | 已能以同一個使用者身分執行程式的攻擊者、DoS、理論 timing |

## 3. 檢查結果

### 3.1 SKILL.md
- 4 份的 frontmatter（檔案前 14 行）與 `origin/main` 相同，沒有新增 `allowed-tools` 或其他權限。
- 整份差異的新增行沒有隱形或雙向控制字元；skill 的新增行沒有 HTML 註解。
- 新增的指令只有本 repo 的 `_asr_env.py install`、`meeting.sh doctor`、`meeting prep`、`meeting record finish` 與 `summarize-local`。沒有要求 agent 讀機敏檔、對外傳送或略過核准。
- 新增的內容偏向收緊：沒有人聲的場次不得編造會議內容，不產生總結、不發佈。

### 3.2 轉錄環境安裝的供應鏈
- 安裝用 `--require-hashes`（`bin/lib/_asr_env.py` 的 `build()`），鎖定 36 個套件，每個都有版本與 sha256。
- 用鎖定檔檔頭的條件對官方 PyPI 重新解析（`uv pip compile`，`--exclude-newer 2026-12-26`）：36 個套件的名稱與版本完全相同，鎖定檔的雜湊全部在官方結果裡。
- `pip-audit`（OSV 資料庫）：沒有已知漏洞。這個模式只確認有寫雜湊、不驗雜湊是否正確，正確性靠上一項。
- `httpx2`、`httpcore2` 名稱看起來像冒名套件，已查來源：由 `huggingface-hub` 帶入。本機快取裡 2.18.1 版的 metadata 寫的專案是 `github.com/pydantic/httpx2`。metadata 是套件自己填的，鎖定的 2.18.2 版沒有另外看。
- 安裝失敗只刪這次用 `mkdir` 新建的目錄；目標是既有的一般目錄或檔案時不動它，回 5。

### 3.3 通知與紀錄
- 新增或改過的通知（前處理結果、睡眠、異常中止、無聲告警）只有固定句、秒數與場次代號（日期時間，或 runId 前 8 碼），不含場次名、路徑或視窗標題。
- `prep.notice` 只接受 `no_meeting_audio` 與 `no_speech` 兩個值，其他值在 app 端當作沒有，不會把檔案內容帶進通知。
- 錄製器新增的 log 只多了睡眠秒數、聲音時間戳、錯誤代碼與音訊裝置名稱，寫在本機。
- `meeting prep` 的結尾摘要會印場次目錄名，自動前處理時會進本機的 `autoprep.log`；不進通知，也不進 repo。

### 3.4 機敏值與名稱
- 差異與 `origin/main..HEAD` 每個 commit 的內容、訊息都比對過常見的 token 與私鑰格式：0 筆。
- 以客戶名稱清單掃描差異新增行、所有 commit 的新增行與 commit 訊息：都是「沒有」。
- 沒有比對實際機敏值清單。push 前仍要照規則 5 做一次。

### 3.5 指令執行與暫停、靜音
- 新增的子程序呼叫都用參數陣列，或引號包住的 shell 變數；場次路徑不會被當成指令解讀。
- 靜音在聲音進入「先留著」的佇列之前就歸零；暫停中留著的聲音在恢復前交給暫停閘門。從程式看，睡眠修正不會把靜音或暫停期間的聲音寫進檔案，沒有實機驗證。

### 3.6 文件與程式是否相符
抽查相符：無聲告警 180 秒、`prep.notice` 的值與意義、包裝程式優先、doctor 在模型已快取時不查線上授權、`finish` 接手 `recording` 與 `stopping`、視窗排序。
app 與 pipeline 的 70 支測試（含文件測試）在 `1993bc3` 全部通過。

## 4. 看過、不列為發現

- **doctor 把 token 放在 `curl` 的命令列參數**（`bin/meeting.sh` 的 `doctor()`）：`origin/main` 就有。要有另一個本機帳號剛好在那一刻看程序清單才拿得到。這次改動讓模型已快取時不再送出 token，暴露比原本少。
- **`verifier-*.md` 有 4 處本機絕對路徑**：露出的帳號名稱在 `origin/main` 的 34 個檔案裡已經有，沒有新增資訊。
- **`MH_ASR_VENV` 與 PATH 上的包裝程式可以決定執行哪支程式**：能改這兩者的人已經能以使用者身分執行程式。

## 5. 限制

- 沒有執行真的安裝，也沒有看套件內容；雜湊一致只代表和官方索引相同，不代表套件本身無害。
- 轉錄模型的下載方式不在這次差異內，沒有審查。
- 測試檔與各份驗證報告以格式比對為主，沒有逐行讀。
