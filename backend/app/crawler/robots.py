"""robots.txt compliance (FR-03, NFR-09)."""
from __future__ import annotations

from urllib.robotparser import RobotFileParser
from urllib.parse import urlsplit

import httpx


class RobotsChecker:
    def __init__(self, client: httpx.Client, user_agent: str):
        self.client = client
        self.user_agent = user_agent
        self._cache: dict[str, RobotFileParser] = {}

    def _parser(self, url: str) -> RobotFileParser:
        parts = urlsplit(url)
        origin = f"{parts.scheme}://{parts.netloc}"
        if origin not in self._cache:
            rp = RobotFileParser()
            try:
                resp = self.client.get(f"{origin}/robots.txt", follow_redirects=True)
                if resp.status_code == 200:
                    rp.parse(resp.text.splitlines())
                elif 400 <= resp.status_code < 500:
                    rp.parse([])  # no robots file: crawling allowed
                else:
                    rp.parse(["User-agent: *", "Disallow: /"])  # server trouble: be conservative
            except httpx.HTTPError:
                rp.parse(["User-agent: *", "Disallow: /"])
            self._cache[origin] = rp
        return self._cache[origin]

    def allowed(self, url: str) -> bool:
        return self._parser(url).can_fetch(self.user_agent, url)

    def crawl_delay(self, url: str) -> float | None:
        delay = self._parser(url).crawl_delay(self.user_agent)
        return float(delay) if delay else None
