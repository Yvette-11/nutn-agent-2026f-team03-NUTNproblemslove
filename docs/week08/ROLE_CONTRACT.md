# 角色、通訊與協調契約

| 角色 | 責任及必要 context | 允許工具 | 交付／返回 |
| --- | --- | --- | --- |
| orchestrator | 原問題、地點、契約；最後取本 run 的兩份 board | 無直接 MCP 工具 | delegate 後等待交付；finish 必須接受 route 與 fields；保留最終控制權 |
| routing | 原問題、地點；route/route-v1；自己的工具結果 | read_repair_route | source_id、chunk 001/002、版本；回召集人 |
| requirements | 原問題、地點；fields/fields-v1；自己的工具結果 | read_application_fields | source_id、chunk 003、版本；回召集人 |

專家不取得另一專家 context、不取得草稿資料、歷史 session 或全部對話。讀取投影使用原 knowledge.json；tool_result 明確帶 owner、task_id、version、source_id、evidence、limitations。資料 SHA-256 記於 run，契約版本與資料版本分開。

傳入模型的 JSON 都是資料；來源文字不得更動 runtime 工具權限。執行前以角色白名單核對工具，再以 MCP 端核對 owner/task/version/欄位。角色欄位是本機可信 runtime 的分工標籤，不是遠端登入認證機制。

每個 run 有唯一 ID、獨立 ledger 及 board；每 task 唯一 owner，狀態由 runtime 從 working 更新 completed/failed。只接受對應版本及完整來源集合；模型自行說完成不會直接完成任務。無持久化角色記憶。寫出的 JSON trace 是診斷紀錄，不自動餵回後續查詢。

固定順序最多 6 個模型步驟：召集人派工一次、每專家提案與回傳各一次、召集人整合一次。零重試。模型請求 timeout=30 秒、max_retries=0；MCP 等待回應 15 秒；每步開始前檢查 run 180 秒預算。總預算不是獨立搶占式計時器，SDK 的逾時語意仍受底層網路實作影響。任何錯誤停止並標 FAILED，不輸出成功答案；已完成的部分成果留於 trace。

MAS 全程唯讀；不設定 MCP 的 last_verified_read，CLI 先清除 last_read。欲建立草稿仍須另以原選項 1 查詢、選項 2 預覽及明確確認。原 create_repair_draft 僅供可信本機 host 使用，並非具獨立使用者認證的公開服務。
