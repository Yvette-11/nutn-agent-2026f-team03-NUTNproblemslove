# 網站雲端執行準備

本專案可使用 Dockerfile 建立 Python 容器。Cloud Run 會提供 PORT，網站會使用該連接埠。未設定 PORT 時仍使用本機 127.0.0.1:8000，原本的 start-web.bat 可繼續使用。

## 部署前確認

- Cloud Run 和 Gemini 呼叫可能產生成本，部署前先確認使用的 Google Cloud 專案與預算。
- Gemini 使用 Vertex AI。雲端執行時需有可呼叫該模型的執行身分，並設定 GOOGLE_CLOUD_PROJECT、GOOGLE_CLOUD_LOCATION 和 GEMINI_WEB_MODEL。模型須為專案實際可用的 ID。
- 雲端檔案系統中的 drafts/ 和 runs/ 為暫存。執行個體停止時資料可能消失。需長期保存時另行設計儲存方式。
- 目前是課堂原型。正式對外開放前需規劃使用範圍、費用及資料保存。請用合成資料展示。
- 未串接校方正式報修系統。使用者須自行在校方系統完成申請。

## 參考

https://docs.cloud.google.com/run/docs/container-contract
https://docs.cloud.google.com/run/docs/securing/service-identity
