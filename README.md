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

# 南大修繕 Agent

___________________________
## 整合版 jamison/new-feature

沿用 Week 05–07 的流程與記憶、[Week 08 多代理](docs/week08/README.md) 和 [Week 09 提示詞](docs/week09/optimization-record.md)。Week 09 的兩次 404 仍需 live 重測。

### 網頁版

安裝下方套件後，雙擊 `start_web.bat` 或執行 `.\.venv\Scripts\python.exe -X utf8 webapp.py`，開啟 http://127.0.0.1:8765/ 。服務只監聽本機。關閉啟動視窗即可停止。

1. 點「冷氣漏水」並使用本機知識庫查詢，可查看來源、填寫單位和棟別。輸入「確認建立」才會在 drafts/ 寫入 Markdown，不會向學校送件。
2. 多代理模式只讀。若要製作草稿，使用查詢結果的切換按鈕重新查詢。Live 模式需要下方設定，輸入會交由 Gemini 處理，可能產生費用。
3. 開發工具提供 MCP 清單、空白輸入、同 ID 重送及評估器邊界測試。重送測試需先查詢並確認，會建立一份測試草稿。
4. 執行紀錄顯示本分頁最近 30 次操作，重新整理會重設分頁狀態。工作階段一小時到期。runs/ 可能含輸入內容，請避免填入個資。

網頁新增三項測試，涵蓋確認與重送、分頁隔離及多代理唯讀限制。與原有測試合計 17 項離線測試通過，未驗證 Live 模型。

### Windows PowerShell 啟動與測試

使用 Python 3.11 以上版本。首次建立環境後可直接雙擊 start.bat。

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
.\start.bat
```

離線選項 1、2、4–7 不需金鑰。操作紀錄與草稿分別在 runs/、drafts/，請勿提交憑證或個資。

### Gemini Live 設定與 404 排查

網頁的兩個 Live 選項和 CLI 的 3、8 共用設定。本專案使用文字生成和工具呼叫。初次使用請將 .env.example 複製為 .env，已有 .env 時直接編輯，保留原有設定。系統環境變數優先。網頁每次請求重讀 .env，CLI 請重新啟動。

- AI Studio 路徑：將 [API 金鑰](https://aistudio.google.com/apikey) 填入 GEMINI_API_KEY。GEMINI_BACKEND=auto 有金鑰時會使用 Developer API。選擇 Gemini Live → 檢查模型，依 [Google 模型清單](https://ai.google.dev/api/models) 篩選 generateContent。留空 GEMINI_MODEL 會從可用的 Flash 候選中選取一個。要比較提示詞時請固定模型 ID。指定模型不在清單時會停止，不會改用其他模型。
- Vertex 路徑：設 GEMINI_BACKEND=vertex、GOOGLE_CLOUD_PROJECT、GEMINI_MODEL，確認本機 ADC 和 [模型地區](https://cloud.google.com/vertex-ai/generative-ai/docs/learn/locations)。GOOGLE_CLOUD_LOCATION 預設 global。此路徑「檢查模型」只顯示設定，不驗證專案權限。
- 用「宿舍冷氣漏水／學生宿舍」查詢。成功時核對實際模型、來源和必填項目，執行紀錄應為 LIVE_PASS。模型清單可見不保證能完成工具呼叫與結構化評估。404 時核對後端、模型及地區，403 查權限，429 查配額。Live 可能計費，失敗不會改走離線冒充成功。
- tests/test_gemini.py 模擬 Google HTTP 回應，走實際 LangChain 與 MCP。單元測試不代表已用真實憑證驗證。

## 操作步驟

| 選項 | 功能 | 操作說明 |
|---|---|---|
| `1` | 查詢修繕資訊 | 輸入「宿舍冷氣壞掉了」及「學生宿舍」 |
| `2` | 建立本機草稿 | 先成功查詢，再填寫單位與建築，輸入「確認建立」才寫入 |
| `3` | Gemini Live 查詢 | 依上方設定 Developer API 或 Vertex AI；模型呼叫唯讀工具後產生摘要 |
| `4` | 重現輸入錯誤 | 送出空白描述，檢查工具是否拒絕；不呼叫 Gemini |
| `5` | 查看 MCP 工具 | 列出查詢與草稿工具 |
| 6 | 同 ID 重送測試 | 檢查同一請求重送是否避免重複建立草稿；請使用測試資料 |
| `7` | MAS 離線查詢 | 無需金鑰，驗證三角色控制流程 |
| `8` | MAS Gemini Live | 共用上方設定，多代理唯讀查詢 |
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

## 整合版離線健檢

在 Windows 虛擬環境中執行 pip check 通過。14 項單元測試通過，涵蓋多代理、來源核對、草稿確認、失敗後撤銷舊查詢、重送與編號衝突。另執行下列指令，正常多代理、失敗清除、新工作階段三項 CLI 驗證皆通過。

```powershell
.\.venv\Scripts\python.exe scripts/verify_week08.py
```

- 摘要位於 runs/week08/evidence/cli-summary.json。歷史測試證據保留在 docs/。
- 人工確認由本機 CLI 執行，MCP 僅供可信任的本機主程式使用。舊草稿登錄若缺少內容指紋，重送時會拒絕使用舊編號，請先核對原草稿。
- 未呼叫付費模型。展示前仍須分別驗證選項 3、8，確認模型權限及來源引用。
