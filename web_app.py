"""Local web interface for the NUTN repair agent."""
from __future__ import annotations

import json
import os
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from langchain.agents import create_agent
from langchain.tools import tool
from langchain_google_genai import ChatGoogleGenerativeAI

from main import (
    MCPClient, evaluate_grounding, load_dotenv, run_grounding_cycle,
    save_run, unpack_tool_result,
)

ROOT = Path(__file__).resolve().parent
PAGE = ROOT / "web" / "index.html"
WRITE_LOCK = threading.Lock()
DEPARTMENT = {
    "name": "總務處營繕組（建議洽詢）",
    "source": "https://www.nutn.edu.tw/personnel/upload/files/2024080610334418.pdf#page=19",
    "note": "依校方總務工作介紹；實際受理單位仍以校方公告為準。",
}
REPAIR_PORTAL = "https://gaweb.nutn.edu.tw/Reparation/login.asp"


def required(data: dict[str, Any], name: str) -> str:
    value = data.get(name)
    if not isinstance(value, str) or not value.strip() or len(value) > 1000:
        raise ValueError(f"{name} 必須填寫，且不可超過 1000 字。")
    return value.strip()


def read_evidence(problem: str, location: str) -> dict[str, Any]:
    client = MCPClient()
    try:
        return unpack_tool_result(client.call_tool("get_repair_information", {
            "problem_description": problem, "location": location,
        }))
    finally:
        client.close()


def answer_live(problem: str, location: str) -> dict[str, Any]:
    run_id = uuid.uuid4().hex
    calls: list[dict[str, str]] = []
    results: list[dict[str, Any]] = []
    client = MCPClient()

    @tool
    def get_repair_information(problem_description: str, location: str) -> str:
        """唯讀查詢學生宿舍空調修繕資訊與來源。"""
        if calls:
            raise RuntimeError("模型重複呼叫查詢工具，已停止。")
        args = {"problem_description": problem_description, "location": location}
        calls.append(args)
        if problem_description != problem or location != location_input:
            raise RuntimeError("模型改動了使用者輸入，已停止。")
        result = unpack_tool_result(client.call_tool("get_repair_information", args))
        results.append(result)
        return json.dumps(result, ensure_ascii=False)

    location_input = location
    model = os.environ.get("GEMINI_WEB_MODEL", "gemini-3.8-flash").strip()
    try:
        options: dict[str, Any] = {
            "model": model, "vertexai": True,
            "location": os.environ.get("GOOGLE_CLOUD_LOCATION", "global"),
            "retries": 0, "request_timeout": 120,
        }
        project = os.environ.get("GOOGLE_CLOUD_PROJECT", "gen-lang-client-0106448579").strip()
        if project:
            options["project"] = project
        chat = ChatGoogleGenerativeAI(**options)
        agent = create_agent(model=chat, tools=[get_repair_information], system_prompt=(
            "你是南大學生宿舍空調修繕助理。原樣使用使用者的問題與地點呼叫一次查詢工具。"
            "只根據工具結果整理修繕系統、類別、必填資訊與來源 ID。"
            "不可自行增加要求或聲稱已送出報修。工具失敗時停止。"
        ))
        response = agent.invoke({"messages": [{"role": "user", "content": (
            f"問題：{problem}\n地點：{location}"
        )}]}, config={"recursion_limit": 6})
        messages = response.get("messages", [])
        model_calls = [call for msg in messages for call in (getattr(msg, "tool_calls", None) or [])]
        if len(calls) != 1 or len(results) != 1 or len(model_calls) != 1 or model_calls[0].get("name") != "get_repair_information":
            raise RuntimeError("模型未完成一次有效的唯讀工具呼叫。")
        final = next((msg for msg in reversed(messages) if getattr(msg, "type", None) == "ai"), None)
        content = getattr(final, "content", "")
        if isinstance(content, list):
            content = "\n".join(b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text")
        draft = str(content).strip()
        if not draft:
            raise RuntimeError("模型未回傳文字回答。")
        def evaluate(text: str):
            return evaluate_grounding(chat, problem, location, results[0], text)
        def revise(text, evaluation):
            reply = chat.invoke([
                ("system", "只依 evidence 修正回答，刪除未支持的主張。"),
                ("human", json.dumps({"evidence": results[0], "draft": text, "feedback": evaluation.model_dump()}, ensure_ascii=False)),
            ])
            value = reply.content
            if isinstance(value, list):
                return "\n".join(b.get("text", "") for b in value if isinstance(b, dict) and b.get("type") == "text")
            return str(value).strip()
        cycle = run_grounding_cycle(draft, evaluate, revise)
        if cycle["status"] != "PASS":
            raise RuntimeError("GROUNDING_REJECTED：回答未通過資料核對。")
        save_run({"run_id": run_id, "mode": "WEB_GEMINI", "status": "LIVE_PASS", "model": model,
                  "input": {"problem_description": problem, "location": location}, "tool_result": results[0],
                  "evaluation_trace": cycle["evaluation_trace"], "final_answer": cycle["final_answer"], "write_executed": False})
        return {"status": "LIVE_PASS", "run_id": run_id, "answer": cycle["final_answer"], "evidence": results[0]}
    except Exception as exc:
        # Keep provider diagnostics useful without returning raw request details to the browser.
        description = str(exc)
        code = next((c for c in ("404", "403", "429", "503", "504") if c in description), None)
        reason = f"HTTP {code}" if code else type(exc).__name__
        if "GROUNDING_REJECTED" in description:
            reason = "GROUNDING_REJECTED"
        save_run({"run_id": run_id, "mode": "WEB_GEMINI", "status": "LIVE_FAIL", "model": model,
                  "error": reason, "tool_call_count": len(calls), "write_executed": False})
        raise RuntimeError(f"Gemini 查詢失敗（{reason}）。紀錄編號 {run_id}") from exc
    finally:
        client.close()


def create_draft(data: dict[str, Any]) -> dict[str, Any]:
    if data.get("confirmed") is not True:
        raise ValueError("請先確認草稿內容。")
    problem = required(data, "problem_description")
    location = required(data, "location")
    unit = required(data, "unit")
    building = required(data, "building")
    application_category = required(data, "application_category")
    applicant = required(data, "applicant")
    request_id = required(data, "request_id")
    with WRITE_LOCK:
        client = MCPClient()
        try:
            evidence = unpack_tool_result(client.call_tool("get_repair_information", {
                "problem_description": problem, "location": location,
            }))
            proposal = {"application_category": application_category, "applicant": applicant, "problem_description": problem, "location": location, "unit": unit,
                        "building": building, "request_id": request_id, "repair_category": evidence["repair_category"]}
            result = unpack_tool_result(client.call_tool("create_repair_draft", proposal))
            path = (ROOT / result["file"]).resolve()
            if not path.is_relative_to((ROOT / "drafts").resolve()):
                raise RuntimeError("草稿位置不正確。")
            content = path.read_text(encoding="utf-8")
            if not all(proposal[k] in content for k in ("problem_description", "location", "unit", "building", "repair_category", "application_category", "applicant")):
                raise RuntimeError("草稿內容讀回核對失敗，請保留原申請編號。")
            run_id = uuid.uuid4().hex
            save_run({"run_id": run_id, "mode": "WEB_DRAFT", "status": "WRITE_AND_READBACK_PASS",
                      "request_id": request_id, "result": result, "readback_verified": True})
            return {"status": "LOCAL_DRAFT_CREATED", "run_id": run_id, "result": result, "content": content}
        finally:
            client.close()


class Handler(BaseHTTPRequestHandler):
    def reply(self, status: int, data: Any) -> None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path != "/":
            self.reply(404, {"error": "找不到頁面。"})
            return
        body = PAGE.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self) -> None:
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length < 1 or length > 65536:
                raise ValueError("輸入長度不正確。")
            data = json.loads(self.rfile.read(length).decode("utf-8"))
            if not isinstance(data, dict):
                raise ValueError("輸入格式不正確。")
            if self.path in ("/api/query", "/api/local-query"):
                problem = required(data, "problem_description")
                location = required(data, "location")
                if self.path == "/api/query":
                    result = answer_live(problem, location)
                else:
                    result = {"status": "LOCAL_TOOL_SUCCESS", "evidence": read_evidence(problem, location)}
                result.update({"department": DEPARTMENT, "repair_portal": REPAIR_PORTAL})
            elif self.path == "/api/draft":
                result = create_draft(data)
            else:
                self.reply(404, {"error": "找不到功能。"})
                return
            self.reply(200, result)
        except (ValueError, UnicodeError) as exc:
            self.reply(400, {"error": str(exc)})
        except RuntimeError as exc:
            self.reply(503, {"error": str(exc)})
        except Exception:
            self.reply(500, {"error": "處理失敗，請查看程式執行紀錄。"})

    def log_message(self, format: str, *args: Any) -> None:
        return


if __name__ == "__main__":
    load_dotenv()
    host = "0.0.0.0" if os.environ.get("PORT") else "127.0.0.1"
    port = int(os.environ.get("PORT", os.environ.get("WEB_PORT", "8000")))
    address = (host, port)
    print(f"NUTN Repair Agent: http://{address[0]}:{address[1]}/", flush=True)
    with ThreadingHTTPServer(address, Handler) as server:
        server.serve_forever()
