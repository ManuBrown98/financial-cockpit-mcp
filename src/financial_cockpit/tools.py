"""Read-only MCP tools. Every tool only reads; none writes or trades."""
from __future__ import annotations

import json
import os
from pathlib import Path

from .connectors.x_api import RateLimited, XClient
from .models import ModelStore
from .news_db import NewsDB
from .store import CompanyStore

TICKER = {"type": "string", "description": "Company ticker, e.g. DEMO1"}

TOOL_SPECS = [
    {"name": "list_companies", "description": "List companies available in the connector.",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "company_profile", "description": "Company card: name, sector, currency, profile.",
     "inputSchema": {"type": "object", "properties": {"ticker": TICKER}, "required": ["ticker"]}},
    {"name": "consensus", "description": "Analyst consensus snapshot (target price, rating, forward estimates).",
     "inputSchema": {"type": "object", "properties": {"ticker": TICKER}, "required": ["ticker"]}},
    {"name": "results", "description": "Reported results by fiscal period (revenue, operating income, EPS).",
     "inputSchema": {"type": "object", "properties": {"ticker": TICKER}, "required": ["ticker"]}},
    {"name": "segments_kpis", "description": "Revenue by segment and operating KPIs.",
     "inputSchema": {"type": "object", "properties": {"ticker": TICKER}, "required": ["ticker"]}},
    {"name": "user_model", "description": "The user's own valuation model, read from their local folder. Kept separate from consensus.",
     "inputSchema": {"type": "object", "properties": {"ticker": TICKER}, "required": ["ticker"]}},
    {"name": "news", "description": "News metadata and links (no article bodies).",
     "inputSchema": {"type": "object", "properties": {"ticker": TICKER, "query": {"type": "string"},
                                                      "limit": {"type": "integer", "minimum": 1, "maximum": 100}}}},
    {"name": "x_signals", "description": "Recent posts mentioning the cashtag, via the official X API and the user's own credentials.",
     "inputSchema": {"type": "object", "properties": {"ticker": TICKER}, "required": ["ticker"]}},
]


class Toolbox:
    def __init__(self, company_file=None, models_dir=None, news_db=None, x_client=None):
        demo = os.environ.get("COCKPIT_DEMO", "1") == "1"
        self.store = CompanyStore(company_file or os.environ.get("COCKPIT_COMPANIES") or None)
        default_models = Path(__file__).resolve().parents[2] / "examples" / "models" if demo else None
        self.models = ModelStore(models_dir or os.environ.get("MODELS_DIR") or default_models)
        self.news = news_db or NewsDB(os.environ.get("NEWS_DB", ":memory:"))
        if demo and news_db is None:
            demo_news = Path(__file__).parent / "data" / "demo_news.json"
            self.news.ingest(json.loads(demo_news.read_text(encoding="utf-8")))
        self.x = x_client or XClient()

    def call(self, name: str, args: dict | None = None) -> dict:
        args = args or {}
        if name == "list_companies":
            return {"companies": self.store.list(), "notice": self.store.notice}
        if name == "news":
            return {"items": self.news.search(args.get("ticker"), args.get("query"), args.get("limit", 20))}
        ticker = args.get("ticker")
        if not ticker:
            raise ValueError("ticker is required")
        if name == "user_model":
            model = self.models.get(ticker)
            return {"model": model} if model else {"model": None, "reason": "no local model for this ticker"}
        if name == "x_signals":
            if not self.x.configured:
                return {"posts": [], "reason": "X API not configured (set X_BEARER_TOKEN)"}
            try:
                return {"posts": self.x.search_cashtag(ticker)}
            except RateLimited as e:
                return {"posts": [], "reason": "rate_limited", "reset_epoch": e.reset_epoch}
        c = self.store.get(ticker)
        if name == "company_profile":
            return {k: c.get(k) for k in ("name", "sector", "currency", "profile")}
        if name == "consensus":
            return {"consensus": c.get("consensus")}
        if name == "results":
            return {"currency": c.get("currency"), "unit": "millions", "results": c.get("results", [])}
        if name == "segments_kpis":
            return {"segments": c.get("segments", []), "kpis": c.get("kpis", [])}
        raise ValueError(f"unknown tool: {name}")
