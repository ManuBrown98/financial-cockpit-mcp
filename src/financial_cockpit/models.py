"""Local-first adapter for each user's own valuation models.

Models are plain JSON files in a folder the user controls (MODELS_DIR). They are
read locally and never uploaded anywhere by this project. Spreadsheet or
Google Sheets exporters can write the same JSON shape.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

TICKER_RE = re.compile(r"^[A-Z0-9.\-]{1,12}$")


class ModelStore:
    def __init__(self, folder: str | Path | None):
        self.folder = Path(folder) if folder else None

    def get(self, ticker: str) -> dict | None:
        t = (ticker or "").upper()
        if not self.folder or not TICKER_RE.match(t):
            return None
        f = self.folder / f"{t}.json"
        if not f.is_file():
            return None
        model = json.loads(f.read_text(encoding="utf-8"))
        model["_source"] = "user_local_model"  # never mixed with analyst consensus
        return model
