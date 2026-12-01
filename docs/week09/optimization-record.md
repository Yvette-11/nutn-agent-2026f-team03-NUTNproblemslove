# Week 09 提示詞優化比較紀錄

## 測試設定
- 優化方法：在 Agent system prompt 加入固定回答格式，要求列出修繕系統、申請類別、必填資訊、source_id 和 chunk_ids。
- 測試問題：宿舍冷氣壞掉了
- 測試地點：學生宿舍
- 模型：gemini-3.6-flash
- 修改位置：main.py 的 gemini_live_read() 函式中，create_agent() 的 system_prompt。

## 修改前
- 結果：LIVE_FAIL
- run_id：a0ee6020224a4fd9a8a429838de4f13a
- 錯誤：404 NOT_FOUND，模型不存在或目前專案無權使用
- tool_calls：0
- mcp_tool_results：0
- write_executed：false

## 修改後
- 結果：LIVE_FAIL
- run_id：a7fb26396c174c58b2dab7007834faa8
- 錯誤：404 NOT_FOUND，模型不存在或目前專案無權使用
- tool_calls：0
- mcp_tool_results：0
- write_executed：false

## 觀察與結論
前後測試使用相同問題、地點與模型。兩次呼叫都在工具呼叫前回傳 404；紀錄中的 tool_calls 和 mcp_tool_results 均為空，因此沒有取得工具結果或 evidence，也無法比較提示詞修改前後的回答效果。

gemini-3.6-flash 是有效的模型名稱，但目前專案回報無法使用此模型。先前曾遇到 BILLING_DISABLED，之後已開啟帳戶設定；本次仍回傳 404。提示詞優化效果尚未驗證。