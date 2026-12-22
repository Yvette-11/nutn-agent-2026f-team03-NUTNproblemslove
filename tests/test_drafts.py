import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import main
import mcp_server as server


class DraftTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        drafts = root / "drafts"
        self.enterContext(patch.multiple(server, ROOT=root, DRAFTS_DIR=drafts,
                                         REGISTRY_PATH=drafts / "registry.json"))
        self.state = {}
        self.query = dict(problem_description="宿舍冷氣壞掉了", location="學生宿舍")
        data = self.call("get_repair_information", self.query)["structuredContent"]
        self.proposal = dict(self.query, repair_category=data["repair_category"],
                             unit="測試", building="A", request_id="test-1")

    def call(self, name, args):
        return server.dispatch({"method": "tools/call", "id": 1,
                                "params": {"name": name, "arguments": args}},
                               self.state)["result"]

    def test_replay_and_conflict(self):
        write = "create_repair_draft"
        first = self.call(write, self.proposal)["structuredContent"]
        replay = self.call(write, self.proposal)["structuredContent"]
        self.assertEqual(first["draft_id"], replay["draft_id"])
        self.assertFalse(replay["executed"])
        conflict = self.call(write, dict(self.proposal, building="B"))
        self.assertEqual(conflict["structuredContent"]["error"], "REQUEST_ID_CONFLICT")
        self.assertEqual(len(list(server.DRAFTS_DIR.glob("*.md"))), 1)

    def test_failed_read_revokes_prior_result(self):
        self.assertTrue(self.call("get_repair_information", {})["isError"])
        result = self.call("create_repair_draft", self.proposal)
        self.assertEqual(result["structuredContent"]["error"], "READ_REQUIRED")
        self.assertFalse(server.DRAFTS_DIR.exists())

    def test_confirmation(self):
        for answer, expected in [("取消", 0), ("確認建立", 1)]:
            with patch("builtins.input", side_effect=["", "", "測試", "A", answer]), \
                    patch("builtins.print"), patch.object(main, "save_run"), \
                    patch.object(main, "ROOT", server.ROOT), \
                    patch.object(self, "call_tool", side_effect=self.call, create=True) as tool:
                main.create_draft(self, self.proposal)
                self.assertEqual(tool.call_count, expected)
                self.assertEqual(len(list(server.DRAFTS_DIR.glob("*.md"))), expected)
