import shutil
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

import main
import webapp


class WebTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        for name in ("mcp_server.py", "knowledge.json"):
            shutil.copy(main.ROOT / name, self.root)
        self.enterContext(patch.object(webapp, "ROOT", self.root))
        self.enterContext(patch.multiple(main, ROOT=self.root, SERVER_PATH=self.root / "mcp_server.py"))
        self.state = {}
        self.query = dict(problem="宿舍冷氣漏水", location="學生宿舍")
        self.request = dict(mode="draft", unit="學生", building="測試棟", confirm="確認建立",
                            ticket=self.call(mode="read", **self.query)["ticket"])

    def call(self, **body):
        with closing(main.MCPClient()) as client:
            return webapp.perform(client, self.state, body)

    def test_confirm_and_replay(self):
        with self.assertRaises(ValueError):
            self.call(**dict(self.request, confirm=""))
        self.assertFalse((self.root / "drafts").exists())
        self.assertIn("測試棟", self.call(**self.request)["content"])
        self.assertTrue(self.call(**self.request)["result"]["replayed"])
        self.assertTrue(self.call(**dict(self.request, mode="replay"))["passed"])
        self.assertEqual(len(list((self.root / "drafts").glob("*.md"))), 2)

    def test_session(self):
        old = self.state
        self.state = {}
        with self.assertRaises(ValueError):
            self.call(**self.request)
        self.state = old
        self.assertTrue(self.call(mode="invalid")["passed"])
        with self.assertRaises(ValueError):
            self.call(**self.request)

    def test_mas_read_only(self):
        self.assertEqual(self.call(mode="multi", **self.query)["status"], "OFFLINE_PASS")
        with self.assertRaises(ValueError):
            self.call(**self.request)
        self.assertTrue(self.call(mode="tools")["tools"])
