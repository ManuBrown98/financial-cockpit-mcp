"""MCP server (JSON-RPC 2.0).

Two transports:
  * stdio  -> `python -m financial_cockpit.server` (for local AI clients)
  * http   -> `python -m financial_cockpit.server --http 8765`
              POST /mcp (JSON-RPC), GET /api/<tool>?ticker=..., GET / (demo web)

HTTP auth: if COCKPIT_TOKEN is set, requests must send `Authorization: Bearer <token>`.
The protected-resource metadata advertises a single read-only scope
(`cockpit.read`) so an OAuth 2.1 authorization server can be plugged in front
(see docs/ARCHITECTURE.md; a full authorization server is on the roadmap).
"""
from __future__ import annotations

import argparse
import hmac
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from . import __version__
from .tools import TOOL_SPECS, Toolbox

PROTOCOL_VERSION = "2025-06-18"
WEB_DIR = Path(__file__).resolve().parents[2] / "web"


def handle(toolbox: Toolbox, msg: dict) -> dict | None:
    mid, method = msg.get("id"), msg.get("method")
    if mid is None:  # notification
        return None
    try:
        if method == "initialize":
            result = {"protocolVersion": PROTOCOL_VERSION, "capabilities": {"tools": {}},
                      "serverInfo": {"name": "financial-cockpit-mcp", "version": __version__}}
        elif method == "tools/list":
            result = {"tools": TOOL_SPECS}
        elif method == "tools/call":
            p = msg.get("params") or {}
            data = toolbox.call(p.get("name"), p.get("arguments"))
            result = {"content": [{"type": "text", "text": json.dumps(data, ensure_ascii=False)}],
                      "structuredContent": data}
        elif method == "ping":
            result = {}
        else:
            return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": "method not found"}}
        return {"jsonrpc": "2.0", "id": mid, "result": result}
    except (KeyError, ValueError) as e:
        return {"jsonrpc": "2.0", "id": mid,
                "result": {"isError": True, "content": [{"type": "text", "text": str(e)}]}}


def run_stdio(toolbox: Toolbox) -> None:
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            out = handle(toolbox, json.loads(line))
        except json.JSONDecodeError:
            out = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}}
        if out is not None:
            sys.stdout.write(json.dumps(out) + "\n")
            sys.stdout.flush()


def make_handler(toolbox: Toolbox, token: str | None):
    class Handler(BaseHTTPRequestHandler):
        def _send(self, code, body, ctype="application/json", extra=None):
            data = body if isinstance(body, bytes) else json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            for k, v in (extra or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(data)

        def _authorized(self) -> bool:
            if not token:
                return True
            got = self.headers.get("Authorization", "")
            return hmac.compare_digest(got, f"Bearer {token}")

        def _deny(self):
            self._send(401, {"error": "unauthorized"},
                       extra={"WWW-Authenticate": 'Bearer resource_metadata="/.well-known/oauth-protected-resource"'})

        def do_GET(self):
            u = urlparse(self.path)
            if u.path == "/.well-known/oauth-protected-resource":
                return self._send(200, {"resource": "/mcp", "scopes_supported": ["cockpit.read"],
                                        "bearer_methods_supported": ["header"]})
            if u.path in ("/", "/index.html"):
                return self._send(200, (WEB_DIR / "index.html").read_bytes(), "text/html; charset=utf-8")
            if u.path.startswith("/api/"):
                if not self._authorized():
                    return self._deny()
                args = {k: v[0] for k, v in parse_qs(u.query).items()}
                try:
                    return self._send(200, toolbox.call(u.path[5:], args))
                except (KeyError, ValueError) as e:
                    return self._send(404, {"error": str(e)})
            self._send(404, {"error": "not found"})

        def do_POST(self):
            if urlparse(self.path).path != "/mcp":
                return self._send(404, {"error": "not found"})
            if not self._authorized():
                return self._deny()
            n = int(self.headers.get("Content-Length", "0") or 0)
            if n > 1_000_000:
                return self._send(413, {"error": "payload too large"})
            try:
                out = handle(toolbox, json.loads(self.rfile.read(n) or b"{}"))
            except json.JSONDecodeError:
                out = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}}
            if out is None:
                return self._send(202, b"", "text/plain")
            self._send(200, out)

        def log_message(self, *a):
            pass

    return Handler


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--http", type=int, metavar="PORT", help="serve over HTTP instead of stdio")
    ap.add_argument("--host", default="127.0.0.1")
    a = ap.parse_args(argv)
    toolbox = Toolbox()
    if a.http:
        srv = ThreadingHTTPServer((a.host, a.http), make_handler(toolbox, os.environ.get("COCKPIT_TOKEN")))
        print(f"financial-cockpit-mcp on http://{a.host}:{a.http}  (demo mode)", file=sys.stderr)
        srv.serve_forever()
    else:
        run_stdio(toolbox)


if __name__ == "__main__":
    main()
