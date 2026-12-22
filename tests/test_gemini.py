import json
import os
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

import httpx

import main
import webapp
from gemini_config import Settings, LiveError, diagnostic


class GeminiTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("gemini_config.ENV", Path("tests/absent.env")))
        self.enterContext(patch.dict(os.environ, {
            "GEMINI_API_KEY": "test-only", "GEMINI_MODEL": "", "GOOGLE_API_KEY": "",
            "GEMINI_BACKEND": "auto", "GOOGLE_CLOUD_PROJECT": "test-project",
            "WEEK06_INJECT_PROVIDER_FAILURE": "0",
        }))
        self.requests = []
        self.parts = iter([
            {"functionCall": {"name": "get_repair_information", "args": {
                "problem_description": "宿舍冷氣漏水", "location": "學生宿舍"}}},
            {"text": "國立臺南大學修繕系統"},
            {"text": json.dumps({"verdict": "pass", "unsupported_claims": [], "feedback": "ok"})},
        ])
        self.enterContext(patch.object(httpx.Client, "send", side_effect=self.fake))
        self.enterContext(patch("builtins.print"))
        self.fail = False

    def fake(self, request, **kw):
        self.requests.append(request.url.path)
        if request.method == "GET":
            payload = {"models": [
                {"name": "models/gemini-3.6-flash", "supportedGenerationMethods": ["embedContent"]},
                {"name": "models/gemini-2.5-flash", "supportedGenerationMethods": ["generateContent"]}]}
        elif self.fail:
            return httpx.Response(404, request=request, json={"error": {
                "code": 404, "message": "NOT_FOUND test-only", "status": "NOT_FOUND"}})
        else:
            payload = {"candidates": [{"content": {"role": "model", "parts": [next(self.parts)]},
                                       "finishReason": "STOP"}]}
        return httpx.Response(200, request=request, json=payload)

    def query(self):
        with closing(main.MCPClient()) as client:
            return webapp.perform(client, {}, dict(mode="live", problem="宿舍冷氣漏水", location="學生宿舍"))

    def test_developer_with_real_agent_and_simulated_http(self):
        result = self.query()
        self.assertEqual(result["status"], "LIVE_PASS")
        self.assertEqual(result["model"], "gemini-2.5-flash")
        self.assertEqual(result["backend"], "developer")
        self.assertEqual(len(self.requests), 4)
        self.assertIn("source_id", result["info"])

    def test_unlisted_model_no_generation(self):
        os.environ["GEMINI_MODEL"] = "models/gemini-3.6-flash"
        with self.assertRaisesRegex(LiveError, "清單"):
            self.query()
        self.assertEqual(len(self.requests), 1)

    def test_404_no_retry(self):
        self.fail = True
        with self.assertRaisesRegex(LiveError, "404") as caught:
            self.query()
        self.assertNotIn("test-only", str(caught.exception))
        self.assertEqual(len(self.requests), 2)

    def test_vertex_explicit(self):
        os.environ.update(GEMINI_BACKEND="vertex", GEMINI_MODEL="gemini-3.6-flash",
                          GOOGLE_CLOUD_LOCATION="us-central1")
        with patch("gemini_config.ChatGoogleGenerativeAI") as cls:
            Settings().resolve().chat()
            self.assertTrue(cls.call_args.kwargs["vertexai"])
            self.assertEqual(cls.call_args.kwargs["location"], "us-central1")
            self.assertIsNone(cls.call_args.kwargs["api_key"])
        self.assertFalse(self.requests)

    def test_errors_redacted(self):
        for code in ("403", "404", "429", "503"):
            hint = diagnostic(RuntimeError(code + " test-only"))
            self.assertIn(code, hint)
            self.assertNotIn("test-only", hint)
