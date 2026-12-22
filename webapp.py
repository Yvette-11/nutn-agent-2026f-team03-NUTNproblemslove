"""Loopback only. Each page gets an isolated, short-lived query context."""
import json
from gemini_config import Settings, LiveError
import secrets
import sys
import threading
import time
import webbrowser
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import main
from mas import GeminiModel, OfflineModel, run_mas

ROOT = main.ROOT
sessions = {}
lock = threading.Lock()
writes = threading.Lock()


def config():
    settings = Settings()
    try:
        settings.validate()
        hint = ""
    except LiveError as exc:
        hint = str(exc)
    return dict(live=not hint, multiLive=not hint, hint=hint, backend=settings.backend)


def field(body, key):
    value = body.get(key)
    if not isinstance(value, str) or not value.strip() or len(value) > 500:
        raise ValueError("請完整填寫欄位，每欄最多 500 字。")
    return value.strip()


def read(client, query):
    return main.unpack_tool_result(client.call_tool("get_repair_information", query))


def draft(client, state, body, test):
    if body.get("confirm") != "確認建立":
        raise ValueError("請先確認建立草稿。")
    last = state.get("last")
    if not last or body.get("ticket") != last["ticket"]:
        raise ValueError("請先重新查詢修繕資訊。")
    query = last["query"]
    info = read(client, query)
    if info != last["info"]:
        raise ValueError("資料有更新，請重新查詢。")
    proposal = dict(query, repair_category=info["repair_category"],
                    unit="學生" if test else field(body, "unit"),
                    building="測試用棟別" if test else field(body, "building"),
                    request_id=last["ticket"] + ("-test" if test else "-draft"))

    def write():
        return main.unpack_tool_result(client.call_tool("create_repair_draft", proposal))

    with writes:
        result = write()
        content = (ROOT / result["file"]).read_text(encoding="utf8")
        if not all(v in content for k, v in proposal.items() if k != "request_id"):
            raise ValueError("草稿讀回核對失敗，請檢查 drafts 目錄。")
        out = dict(result=result, content=content)
        if test:
            second = write()
            out.update(second=second, passed=second["replayed"] and not second["executed"]
                       and result["draft_id"] == second["draft_id"])
        return out


def perform(client, state, body):
    mode = body["mode"]
    if mode == "models":
        settings = Settings()
        models = settings.available()
        return dict(backend=settings.backend, models=models,
                    selected=settings.model or "自動選擇 Flash",
                    note="Vertex AI 僅顯示設定值，需實際查詢確認權限。" if settings.backend == "vertex"
                    else "支援文字生成的候選模型，仍需實測工具呼叫。")
    if mode == "boundary": return main.run_grounding_boundary_test()
    if mode == "tools":
        return client.list_tools()
    if mode in ("draft", "replay"):
        return draft(client, state, body, mode == "replay")
    state.pop("last", None)
    if mode == "invalid":
        raw = client.call_tool("get_repair_information", dict(problem_description="", location="學生宿舍"))
        return dict(passed=raw["isError"], result=raw["structuredContent"])
    query = dict(problem_description=field(body, "problem"), location=field(body, "location"))
    if mode in ("live", "multiLive") and not config()[mode]:
        raise LiveError(config()["hint"])
    if mode in ("multi", "multiLive"):
        provider = OfflineModel() if mode == "multi" else GeminiModel()
        run = run_mas(client, provider, *query.values())
        if "error" in run:
            run = dict(status=run["status"], error=run["error"], model=run["model"])
        return run
    extra = {}
    if mode == "live":
        records = []
        answers = iter(query.values())
        value = main.gemini_live_read(client, ask=lambda _: next(answers), record=records.append)
        if not value:
            raise LiveError(records[-1].get("error", "回答未通過來源核對，已停止。"))
        info = records[-1]["mcp_tool_result"]
        extra = dict(status="LIVE_PASS", model=records[-1]["model"], backend=records[-1]["backend"],
                     final_answer=records[-1]["final_answer"], evaluation=records[-1]["evaluation_trace"])
    elif mode == "read":
        info = read(client, query)
    else:
        raise ValueError("未知操作")
    ticket = secrets.token_hex(16)
    state["last"] = dict(ticket=ticket, query=query, info=info)
    return dict(info=info, ticket=ticket, query=query, **extra)


def execute(state, body):
    started = time.monotonic()
    with state["mutex"]:
        try:
            with closing(main.MCPClient()) as client:
                result = perform(client, state, body)
        except LiveError as exc:
            result = dict(error=str(exc))
        except (ValueError, RuntimeError) as exc:
            result = dict(error=str(exc) if body.get("mode") not in ("live","multiLive")
                          else "Live 查詢未完成，請確認模型設定、權限與輸入範圍。")
        except Exception:
            result = dict(error="服務執行失敗，請檢查本機環境。")
        result.setdefault("run_id", secrets.token_hex(16))
        result.update(mode=body.get("mode"), seconds=round(time.monotonic()-started, 3))
        main.save_run({k:v for k,v in result.items() if k not in ("ticket", "content")})
        return result


class Handler(BaseHTTPRequestHandler):
    def reply(self, data, mime="application/json", code=200):
        if not isinstance(data, bytes):
            data = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(data)

    def valid(self):
        return self.headers.get("Host") in (f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}")

    def do_GET(self):
        if not self.valid():
            return self.reply({}, code=403)
        if self.path == "/session":
            sid = secrets.token_urlsafe(32)
            with lock:
                for key in list(sessions):
                    if sessions[key]["until"] < time.monotonic():
                        del sessions[key]
                sessions[sid] = dict(mutex=threading.Lock(), until=time.monotonic()+3600)
            return self.reply(dict(sid=sid, **config()))
        files = {"/":("index.html","text/html"), "/app.js":("app.js","text/javascript"),
                 "/app.css":("app.css","text/css"), "/campus.svg":("campus.svg","image/svg+xml")}
        if self.path not in files:
            return self.reply({}, code=404)
        name, mime = files[self.path]
        self.reply((ROOT / "web" / name).read_bytes(), mime)

    def do_POST(self):
        if not self.valid() or self.path != "/api" or self.headers.get("Origin") != "http://" + self.headers["Host"]:
            return self.reply({}, code=403)
        state = sessions.get(self.headers.get("X-Session"))
        if not state or state["until"] < time.monotonic():
            return self.reply(dict(error="工作階段已過期，請重新整理。"), code=403)
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= 16384:
                raise ValueError()
            body = json.loads(self.rfile.read(size))
            if not isinstance(body, dict) or not isinstance(body.get("mode"), str):
                raise ValueError()
        except ValueError:
            return self.reply(dict(error="格式錯誤"), code=400)
        self.reply(execute(state, body))


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", 8765), Handler) as server:
        url = "http://127.0.0.1:8765/"
        print(url, flush=True)
        if "--open" in sys.argv:
            webbrowser.open(url)
        server.serve_forever()

