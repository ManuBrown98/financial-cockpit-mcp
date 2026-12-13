import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import io
import json
import os
import unittest
import urllib.error

os.environ.setdefault("COCKPIT_DEMO", "1")
os.environ.pop("X_BEARER_TOKEN", None)

from financial_cockpit.connectors.x_api import RateLimited, XClient
from financial_cockpit.news_db import NewsDB
from financial_cockpit.server import handle
from financial_cockpit.tools import TOOL_SPECS, Toolbox


def rpc(tb, method, params=None, mid=1):
    return handle(tb, {"jsonrpc": "2.0", "id": mid, "method": method, "params": params or {}})


class McpDemoTests(unittest.TestCase):
    def setUp(self):
        self.tb = Toolbox()

    def test_initialize_and_list(self):
        self.assertEqual(rpc(self.tb, "initialize")["result"]["serverInfo"]["name"], "financial-cockpit-mcp")
        names = {t["name"] for t in rpc(self.tb, "tools/list")["result"]["tools"]}
        self.assertEqual(names, {t["name"] for t in TOOL_SPECS})

    def test_every_tool_answers_with_demo_data(self):
        for spec in TOOL_SPECS:
            args = {"ticker": "DEMO1"} if "ticker" in spec["inputSchema"].get("properties", {}) else {}
            res = rpc(self.tb, "tools/call", {"name": spec["name"], "arguments": args})["result"]
            self.assertNotIn("isError", res, spec["name"])
            json.loads(res["content"][0]["text"])

    def test_demo_notice_present(self):
        out = self.tb.call("list_companies")
        self.assertIn("DEMO", out["notice"])
        self.assertTrue(all("(demo)" in c["name"] for c in out["companies"]))

    def test_unknown_ticker_is_tool_error(self):
        res = rpc(self.tb, "tools/call", {"name": "consensus", "arguments": {"ticker": "NOPE"}})["result"]
        self.assertTrue(res["isError"])

    def test_user_model_separate_from_consensus(self):
        m = self.tb.call("user_model", {"ticker": "DEMO1"})["model"]
        self.assertEqual(m["_source"], "user_local_model")
        self.assertIsNone(self.tb.call("user_model", {"ticker": "../etc"})["model"])

    def test_x_without_credentials_degrades(self):
        self.assertIn("not configured", self.tb.call("x_signals", {"ticker": "DEMO1"})["reason"])


class NewsTests(unittest.TestCase):
    def test_body_is_never_stored(self):
        db = NewsDB()
        db.ingest([{"ticker": "x", "published": "2026-01-01T00:00:00Z", "source": "s", "title": "t",
                    "url": "https://example.com/a", "body": "full copyrighted text"}])
        row = db.search("X")[0]
        self.assertNotIn("body", row)
        self.assertEqual(db.ingest([{"ticker": "x", "published": "d", "source": "s", "title": "t",
                                     "url": "javascript:alert(1)"}]), 0)


class FakeResp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class XClientTests(unittest.TestCase):
    def test_rate_limit_raises_when_wait_too_long(self):
        def opener(req):
            raise urllib.error.HTTPError(req.full_url, 429, "Too Many", {"x-rate-limit-reset": "2000"}, None)
        c = XClient("fake-token", opener=opener, max_wait=0, now=lambda: 1000)
        with self.assertRaises(RateLimited):
            c.search_cashtag("DEMO1")

    def test_rate_limit_waits_then_retries(self):
        calls, slept = [], []

        def opener(req):
            calls.append(req)
            if len(calls) == 1:
                raise urllib.error.HTTPError(req.full_url, 429, "Too Many", {"x-rate-limit-reset": "1005"}, None)
            return FakeResp(json.dumps({"data": [{"id": "1", "created_at": "2026-01-01T00:00:00Z"}]}).encode())
        c = XClient("fake-token", opener=opener, max_wait=10, sleep=slept.append, now=lambda: 1000)
        posts = c.search_cashtag("DEMO1")
        self.assertEqual(slept, [5])
        self.assertEqual(posts[0]["url"], "https://x.com/i/web/status/1")
        self.assertEqual(calls[0].get_header("Authorization"), "Bearer fake-token")


if __name__ == "__main__":
    unittest.main()
