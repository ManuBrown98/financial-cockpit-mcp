"""Company data store. Loads demo data by default, or a user-provided JSON file."""
from __future__ import annotations

import json
import os
from pathlib import Path

DEMO_FILE = Path(__file__).parent / "data" / "demo_companies.json"


class CompanyStore:
    def __init__(self, path: str | os.PathLike | None = None):
        self.path = Path(path) if path else DEMO_FILE
        raw = json.loads(self.path.read_text(encoding="utf-8"))
        self.notice = raw.get("_notice")
        self.companies: dict = raw.get("companies", {})

    def list(self) -> list[dict]:
        return [{"ticker": t, "name": c.get("name"), "sector": c.get("sector")}
                for t, c in sorted(self.companies.items())]

    def get(self, ticker: str) -> dict:
        key = (ticker or "").upper()
        if key not in self.companies:
            raise KeyError(f"unknown ticker: {ticker}")
        return self.companies[key]
