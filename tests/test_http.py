import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import json
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

from financial_cockpit.server import make_handler
from financial_cockpit.tools import Toolbox


class HttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(Toolbox(), "test-token"))
        cls.base = f"http://127.0.0.1:{cls.srv.server_address[1]}"
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def post(self, body, token="test-token"):
        req = urllib.request.Request(self.base + "/mcp", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json", "Authorization": f"Bearer {token}"})
        return urllib.request.urlopen(req)

    def test_requires_token(self):
        with self.assertRaises(urllib.error.HTTPError) as cm:
            self.post({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}, token="wrong")
        self.assertEqual(cm.exception.code, 401)

    def test_mcp_over_http(self):
        out = json.load(self.post({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                   "params": {"name": "results", "arguments": {"ticker": "DEMO2"}}}))
        self.assertEqual(out["result"]["structuredContent"]["currency"], "EUR")

    def test_metadata_advertises_read_scope(self):
        meta = json.load(urllib.request.urlopen(self.base + "/.well-known/oauth-protected-resource"))
        self.assertEqual(meta["scopes_supported"], ["cockpit.read"])

    def test_demo_page_served(self):
        html = urllib.request.urlopen(self.base + "/").read().decode()
        self.assertIn("Demo data", html)


if __name__ == "__main__":
    unittest.main()
