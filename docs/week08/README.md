# Week 08：南大修繕 Multi-Agent 增量

## 成果與狀態

沿用 Week 07 原專題，實作路線 B（中央分工）：召集人 + 修繕分類專家 routing + 申請資訊專家 requirements。原 `main.py` 可選 7 執行離線控制流程，選 8 執行真實 Gemini 多角色模型呼叫。選項 1–6 保留。

**已驗證：11 項自動化測試、CLI 原入口正常路徑、兩項專家交付與來源整合、session 草稿阻擋。尚未驗證：真實 Gemini 成功、同模型 SAS/MAS 品質與成本、遠端提交狀態見版本紀錄。**

- 基線：`origin/week07-memory`，完整 SHA 見 [版本紀錄](versions.json)。main 分支並不包含完整 Week 07 程式，故不以 main 作增量基線。
- Candidate 程式 SHA 見 `versions.json`；該檔在後續證據整理 commit 記錄先前程式 commit，以避免 SHA 自我引用。本分支由 main 上傳而來；Week 07 SHA 僅指功能來源，不宣稱是本分支祖先。此次修補基線為 `3bf0187da794122198418b3c7cee1daeae735aa4`。
- 正常 run ID、資料 SHA-256、角色事件、帳本與結果板：[normal.json](evidence/normal.json)。
- 原查詢工具基線：[baseline.json](evidence/baseline.json)。此為固定資料工具比較，不是 SAS 模型實驗。
- 測試輸出：[tests.txt](evidence/tests.txt)。原入口證據：[cli.txt](evidence/cli.txt)。
- [角色與通訊契約](ROLE_CONTRACT.md)、[架構決策 ADR](ADR.md)。

## 啟動與重現

在 repository 根目錄使用 Python 3.11 以上：

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

選 7 → 輸入「宿舍冷氣壞掉了」→ 輸入「學生宿舍」。應看到 `OFFLINE_PASS`、三種角色事件、route/fields 的 completed、來源及尚未送出報修聲明。離線角色使用 TEST_PROVIDER 固定決策，不屬於真實 LLM 推論成功證據。

真實 MAS：沿用根 README 的 `.env` 設定 GEMINI_API_KEY 與帳號可用的 GEMINI_MODEL，再重新啟動並選 8。每個角色以獨立 context 呼叫同一 Gemini 模型；正常情況共 6 次模型步驟。請勿將金鑰提交至 Git。結果儲存在 `runs/`；只有 `LIVE_PASS` 才能記錄為成功，失敗不自動重試。此次未提供金鑰，因此未執行付費模型請求。

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

測試會重新產生 normal.json 與 baseline.json。run ID、時間數值會改變。另可重現三項原入口測試：

```powershell
.\.venv\Scripts\python.exe scripts/verify_week08.py
```

結果見 [cli-summary.json](evidence/cli-summary.json)，包含正常 MAS、失敗後 session 清除與新程序隔離。

## 架構與原程式接點

```mermaid
flowchart TD
    UI[main.py 原選單 7 / 8] --> O[orchestrator 獨立模型步驟]
    O --> R[routing 專家]
    R --> RT[read_repair_route MCP 唯讀工具]
    RT --> R
    R --> B[run-local 帳本與結果板]
    B --> F[requirements 專家]
    F --> FT[read_application_fields MCP 唯讀工具]
    FT --> F
    F --> B2[可信 runtime 驗證交付]
    B2 --> O2[orchestrator 檢查兩份成果]
    O2 --> V[可信 renderer 整合答案與來源]
```

這是委派回傳，並非 Handoff。兩位專家依序執行，不宣稱並行加速。

| 檔案／函式 | 實際修改 |
| --- | --- |
| main.py / main | 新增原選單 7/8，先清除 last_read，再啟動 MAS；不以 MAS 結果自動授予草稿權限 |
| main.py / MCPClient.request、close | 15 秒 MCP 回應等待上限、清理子程序串流 |
| mas.py / run_mas | 中央派工、專家獨立上下文、ledger/board、來源驗證、整合與停止事件 |
| mas.py / GeminiModel.step | 真實模型角色步驟，JSON 決策；每次獨立模型上下文，無全歷史廣播 |
| mas.py / checked_tool、validate_return | 執行前工具白名單；回收時核對版本與來源 |
| mcp_server.py / scoped_read、dispatch | 新增兩個限定投影工具，核對 owner/task/version/參數，不設定 last_verified_read |
| tests/test_mas.py | 正常、邊界與隔離測試 |

## 測試矩陣

| 案例 | 結果 | 證據 |
| --- | --- | --- |
| 正常路徑及工具基線共同事實 | PASS | test_normal_trace_and_baseline；normal/baseline.json |
| 原 main.py 入口 → MAS → 草稿阻擋 | PASS | cli.txt |
| 缺必要輸入 | PASS：模型呼叫前拒絕 | test_missing_input |
| 非宿舍空調 | PASS：工具拒絕、無最終答案 | test_out_of_scope |
| 專家要求寫入工具 | PASS：執行前拒絕 | test_write_tool_denied_before_execution |
| MCP owner/task/version/額外參數錯誤 | PASS | test_server_role_and_version_validation |
| 偽造來源／缺 chunk／過期交付 | PASS | test_sources_and_stale_delivery_rejected |
| 模型逾時注入 | PASS：一次失敗後停止 | test_model_failure_bounded |
| 召集人過早完成 | PASS：拒絕 | test_early_finish_rejected |
| 專家 context 與 run 隔離 | PASS：不共享另一專家板；新 run 空板 | test_context_scope_and_fresh_run |
| MAS 不授予草稿寫入前置條件 | PASS：READ_REQUIRED | test_mas_does_not_authorize_draft |
| 缺少 Live 設定的計數 | PASS：0 次實際請求 | test_missing_live_config_counts_no_requests |
| 真實 Gemini、tokens、模型延遲 | NOT_RUN | 需本機設定後以選項 8 驗證 |
| 多使用者身分隔離 | 未實作登入，不宣稱已驗證 | 目前僅 process/run 範圍隔離 |

## 基線比較與限制

相同問題「宿舍冷氣壞掉了」、位置「學生宿舍」、同一 knowledge.json；共同終點是系統、類別、必填資訊、來源與尚未報修。原選項 1 一次讀取完整工具結果；MAS 兩次讀取各自投影，檢查三個 chunk 後整合，固定離線 6 個角色步驟、0 次真實模型請求。正常 trace 的 elapsed_seconds 只代表這次離線程式執行時間。

原選項 3 的 create_agent、grounding evaluator 與一次修訂規則保留。Week 08 新路徑採受限 JSON 決策和可信事實渲染，沒有直接複用原自由文字 evaluator；只能產生工具支持的固定欄位摘要，不能任意撰寫正式回報文。因此未宣稱與原 SAS 模型品質已完成公平比較。

## 待辦與提交

1. 設定 Gemini 後以選項 8 收集真實正常 trace，人工核對內容與來源；失敗保留 FAILED 證據，不改成成功。
2. 在相同可用模型、輸入、資料版本與共同終點下執行原選項 3 與選項 8，記錄所有模型 calls/tokens/latency。原路徑目前僅儲存部分 usage，需補齊後再作完整成本比較。
3. 檢查原 repository 的 `week08-mas` 分支及遠端 SHA。遠端可見的本文件與版本紀錄可供檢查提交狀態。
4. CLI 沒有登入；要支援多人服務前，需增加可信身分及每使用者 session 隔離。


## 本次遠端內容檢查與修補

- 原第八週分支已有 MAS 程式，但缺 requirements.txt、.gitignore 及 docs 全部作業文件，導致 README 連結失效、環境無法照指令安裝、測試證據寫出失敗。
- 補回 Week 07 歷史說明、Week 08 契約／ADR／版本與證據，以及依賴安裝清單。
- 測試自行建立證據目錄，避免首次執行失敗；移除已追蹤的 Python 快取，加入忽略規則。
- 修正缺少 API 設定時被誤計為真實模型呼叫：區分角色步驟、實際請求嘗試與成功回覆；彙整已回傳 token 用量，未知值保留 null。
- 清除 .env.example 的預設模型名稱，要求使用者填入帳號實際可用 ID；修正無效選單提示。
- 本次重跑 11 項測試及三項 CLI 場景全部通過。正常 JSON、CLI 紀錄與 tests.txt 均是本次 checkout 重新產生。
- 尚無 Live 金鑰設定，未發出真實 Gemini 請求；Live 與同模型 SAS/MAS 成本品質比較仍為待辦，沒有以離線結果替代。
