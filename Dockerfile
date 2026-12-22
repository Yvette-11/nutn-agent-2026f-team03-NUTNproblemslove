FROM python:3.11-slim
ENV PYTHONUNBUFFERED=1 PYTHONUTF8=1
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY main.py mcp_server.py web_app.py knowledge.json ./
COPY web/ ./web/
CMD ["python", "web_app.py"]
