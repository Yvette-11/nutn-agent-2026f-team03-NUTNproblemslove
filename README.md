## 南大智慧校園問題解決 Agent

專題簡介：本專題希望建立一個 AI Agent，協助國立臺南大學學生快速處理校園生活中遇到的問題。
學生只要輸入文字描述，例如：資誠樓三樓的飲水機沒有水。
Agent 會協助判斷問題類型、整理回報需要的資訊、建議可能負責的單位，並產生可直接使用的正式回報文字。

## 題目發想與最終選題
本組由兩位組員分別提出 AI Agent 專題題目，經討論後，選擇較符合「讓南大更好」目標、且適合課程實作的題目進行開發。

| 組員 | 學號 | 初步題目 |

| 李怡萱 | S11182001 | 南大智慧校園問題解決 Agent |

| 張傑 | S11182016 | 大學生智慧時間規劃 Agent |

### 題目一：南大智慧校園問題解決 Agent
學生描述在校園中遇到的問題後，Agent 可自主判斷問題類型、搜尋相關資訊、尋找可能的負責單位、整理處理流程，並生成回報內容。

**User Story：**
> 身為學生，我希望可以透過 AI Agent 回報校園問題，快速找到適當的負責單位並解決問題，而不需要自己花時間搜尋相關資訊。


### 題目二：大學生智慧時間規劃 Agent
大學生除了課業外，常常還需要兼顧打工、社團、活動與私人行程，因此容易出現時間分配不均、讀書計畫難以維持，以及臨時行程變動後需要重新安排的問題。
此 Agent 可蒐集課程與行程資訊、分析任務的重要性與截止時間、自主安排讀書計畫、追蹤完成進度，並在臨時行程或任務變動時重新規劃。

**User Story：**
> 身為一名可能同時需要兼顧課業、打工與社團的大學生，我希望能透過 AI Agent 協助規劃讀書時間與每日行程，合理分配可使用的時間，降低自行安排課表與調整計畫的成本，讓我能更專注在實際學習上。

### 最終選題與原因
經討論後，本組決定執行：**南大智慧校園問題解決 Agent**

選擇原因如下：
1. 題目直接回應「如何讓南大更好」，與課程要求高度相關。
2. 能解決學生不知道回報單位、流程與回報格式的實際問題。
3. Agent 可展現資訊蒐集、問題分類、判斷、規劃與生成回報內容等能力。
4. 題目範圍明確，適合在課程期間完成可操作的原型。

## 組員與分工
| 姓名 | 學號 | GitHub 帳號 | 分工 |

| 李怡萱 | S11182001 | Yvette-11 | Agent 流程設計、Prompt 設計、問題分類、系統功能整合 |

| 張傑 | S11182016 | jamisonchang | 蒐集南大校園資料、整理負責單位與解決方式、介面設計、測試 |

# 南大修繕 Agent｜

___________________________
## 版本資訊

- 本說明採用分支：`week08-mas`（含 Week 07 session 增量）
- 文件更新前的程式版本 SHA：`cb6e4cd045ac1ae585cbc9152d33fc5f4e6fc318`
- Week 07 測試與證據：[docs/week07/README.md](docs/week07/README.md)

- 
## 環境設定

- Windows、Python 3.11 以上版本。在專案資料夾開啟 PowerShell，依序執行以下指令。
- 解壓縮專案，保留 `main.py`、`mcp_server.py`、`knowledge.json` 等檔案。

確認 Python 版本：

```powershell
py -3 --version
```

依照目前分支的 requirements.txt 安裝套件：

```powershell
py -3 -m pip install -r requirements.txt
```

### Gemini 設定

離線功能不需要 API key。使用 Gemini Live 前，若尚未建立 .env，請執行：

```powershell
Copy-Item .env.example .env
```

若已有 .env，不需重新複製。開啟設定檔：

```powershell
notepad .env
```

將以下說明文字替換成自己的實際設定，兩項各占一行：

# Gemini Live 使用 Vertex AI 和本機 ADC，不需 API key。
GEMINI_MODEL=gemini-3.6-flash

儲存後重新啟動程式。不要將 .env 或金鑰上傳 GitHub。

Gemini Live 會將問題、地點及工具結果傳送至 Google Gemini API，並可能產生 API 用量。請使用虛構資料，避免輸入姓名、房號或其他不必要的個資。

本 README 提供 API key 啟動方式；目前提供的紀錄尚不足以確認 Google Cloud／ADC 驗證成功，因此不宣稱已完成 ADC 要求。

### Vertex AI／ADC 設定

Gemini Live 使用 Google Cloud Vertex AI，透過本機 Application Default Credentials（ADC）驗證；`.env` 不需要放 API key。先安裝 Google Cloud CLI，並在專案終端機執行：

```powershell
gcloud.cmd auth application-default login
gcloud.cmd config set project gen-lang-client-0106448579
gcloud.cmd auth application-default set-quota-project gen-lang-client-0106448579
gcloud.cmd services enable aiplatform.googleapis.com --project=gen-lang-client-0106448579
```

完成設定後，執行 `start.bat`，選擇 `3` 進行 Gemini Live 查詢。請勿提交 ADC 憑證檔或 `.env`。

### Gemini Live 實測狀態

2026-11-04 的 ADC／Vertex AI 實際呼叫結果為 `LIVE_FAIL`，run_id=`e53eeb6ac8ac4f27986cf79246f5026b`。請求因專案未啟用計費而回傳 `BILLING_DISABLED`；沒有模型回答、沒有工具呼叫，也沒有建立草稿。本專案目前未啟用計費，因此尚無 ADC `LIVE_PASS` 紀錄。

## 啟動方式

雙擊 `start.bat`，或在專案資料夾開啟 PowerShell 執行：

```powershell
py -3 main.py
```

主程式會自動啟動 MCP Server，不需另外執行。

## 操作步驟

| 選項 | 功能 | 操作說明 |
|---|---|---|
| `1` | 查詢修繕資訊 | 輸入「宿舍冷氣壞掉了」及「學生宿舍」 |
| `2` | 建立本機草稿 | 先成功查詢，再填寫單位與建築，輸入「確認建立」才寫入 |
| `3` | Gemini Live 查詢 | 需設定 API key；模型呼叫唯讀工具後產生摘要 |
| `4` | 重現輸入錯誤 | 送出空白描述，檢查工具是否拒絕；不呼叫 Gemini |
| `5` | 查看 MCP 工具 | 列出查詢與草稿工具 |
| 6 | 同 ID 重送測試 | 檢查同一請求重送是否避免重複建立草稿；請使用測試資料 |
| `7` | MAS 離線查詢 | 無需金鑰，驗證三角色控制流程 |
| `8` | MAS Gemini Live | 需設定金鑰與可用模型；尚待成功驗證 |
| `0` | 離開 | 結束程式 |

建立草稿時，直接按 Enter 可沿用查詢的問題與地點；若要修改，請先重新查詢。未輸入「確認建立」就會取消寫入。

## 輸出與限制

- `runs/`：本次操作紀錄。
- `drafts/`：本機 Markdown 草稿。
- `evidence/`：歷史測試證據，不代表本次已重新測試。
- 目前僅支援固定資料中的「學生宿舍空調修繕」，不查即時狀態、不送出正式報修。
- Week 07 已記錄 session 清除、重新啟動隔離、拒絕寫入及同 ID 重送測試結果。
- Week 07 正常 Gemini 案例目前記錄為 LIVE_FAIL（503 UNAVAILABLE），尚未取得該候選版本的正常成功證據。
- 完整測試狀態與限制請查看 docs/week07/README.md。

若無法啟動，請確認 Python 與 requirements.txt 套件已安裝；Gemini 失敗時，請查看 `runs/` 的錯誤，檢查金鑰、模型、配額與網路。

###SHA

cb6e4cd045ac1ae585cbc9152d33fc5f4e6fc318
 

## Week 08 MAS

新增選項 7（離線）、8（Gemini Live）；完整角色契約、執行證據、測試與限制見 [docs/week08/README.md](docs/week08/README.md)。

