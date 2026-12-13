"""Structured financial news index (SQLite).

Stores metadata and links only (title, source, URL, date, tags). Article bodies
are never stored, so copyrighted content is not republished.
"""
from __future__ import annotations

import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS news (
    id        INTEGER PRIMARY KEY,
    ticker    TEXT NOT NULL,
    published TEXT NOT NULL,          -- ISO-8601 UTC
    source    TEXT NOT NULL,          -- domain or feed name
    title     TEXT NOT NULL,
    url       TEXT NOT NULL UNIQUE,   -- link to the original article
    tags      TEXT NOT NULL DEFAULT '' -- comma-separated
);
CREATE INDEX IF NOT EXISTS news_ticker_date ON news(ticker, published DESC);
"""

ALLOWED_FIELDS = {"ticker", "published", "source", "title", "url", "tags"}


class NewsDB:
    def __init__(self, path: str = ":memory:"):
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)

    def ingest(self, items: list[dict]) -> int:
        """Insert news metadata. Unknown fields (e.g. 'body') are dropped on purpose."""
        n = 0
        for it in items:
            row = {k: it.get(k) for k in ALLOWED_FIELDS}
            if not all(row[k] for k in ("ticker", "published", "source", "title", "url")):
                continue
            if not str(row["url"]).startswith(("https://", "http://")):
                continue
            tags = row["tags"] or []
            row["tags"] = ",".join(tags) if isinstance(tags, list) else str(tags)
            row["ticker"] = row["ticker"].upper()
            cur = self.conn.execute(
                "INSERT OR IGNORE INTO news(ticker, published, source, title, url, tags) "
                "VALUES (:ticker, :published, :source, :title, :url, :tags)", row)
            n += cur.rowcount
        self.conn.commit()
        return n

    def search(self, ticker: str | None = None, query: str | None = None, limit: int = 20) -> list[dict]:
        sql, args = "SELECT ticker, published, source, title, url, tags FROM news WHERE 1=1", []
        if ticker:
            sql += " AND ticker = ?"
            args.append(ticker.upper())
        if query:
            sql += " AND (title LIKE ? OR tags LIKE ?)"
            args += [f"%{query}%", f"%{query}%"]
        sql += " ORDER BY published DESC LIMIT ?"
        args.append(max(1, min(int(limit), 100)))
        return [dict(r) for r in self.conn.execute(sql, args)]
