"""Minimal client for the official X API v2 (recent search).

* Uses only the official API with the user's OWN bearer token (X_BEARER_TOKEN).
* No scraping. No credentials are shipped with this project.
* Respects rate limits: on HTTP 429 it reads `x-rate-limit-reset` and either
  waits (up to max_wait seconds) or raises RateLimited.
* Returns post ids, timestamps, metrics and links; it does not persist post text.
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.x.com/2/tweets/search/recent"


class RateLimited(Exception):
    def __init__(self, reset_epoch: int):
        super().__init__(f"X API rate limit reached; resets at {reset_epoch}")
        self.reset_epoch = reset_epoch


class XClient:
    def __init__(self, bearer_token: str | None = None, opener=None, max_wait: int = 0,
                 sleep=time.sleep, now=time.time):
        self.token = bearer_token or os.environ.get("X_BEARER_TOKEN")
        self._open = opener or urllib.request.urlopen
        self.max_wait, self._sleep, self._now = max_wait, sleep, now

    @property
    def configured(self) -> bool:
        return bool(self.token)

    def search_cashtag(self, ticker: str, max_results: int = 10) -> list[dict]:
        if not self.configured:
            raise RuntimeError("X_BEARER_TOKEN not set: bring your own X API credentials")
        params = {
            "query": f"${ticker.upper()} -is:retweet lang:en",
            "max_results": str(max(10, min(max_results, 100))),
            "tweet.fields": "created_at,public_metrics",
        }
        req = urllib.request.Request(f"{API}?{urllib.parse.urlencode(params)}",
                                     headers={"Authorization": f"Bearer {self.token}"})
        for _ in range(2):
            try:
                with self._open(req) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                break
            except urllib.error.HTTPError as e:
                if e.code != 429:
                    raise
                reset = int(e.headers.get("x-rate-limit-reset", "0") or 0)
                wait = max(0, reset - int(self._now()))
                if wait > self.max_wait:
                    raise RateLimited(reset) from None
                self._sleep(wait)
        else:
            raise RateLimited(0)
        return [{
            "id": p["id"],
            "created_at": p.get("created_at"),
            "metrics": p.get("public_metrics", {}),
            "url": f"https://x.com/i/web/status/{p['id']}",
        } for p in data.get("data", [])]
