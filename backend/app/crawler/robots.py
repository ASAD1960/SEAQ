"""robots.txt compliance (FR-03, NFR-09)."""
from __future__ import annotations

from urllib.robotparser import RobotFileParser
from urllib.parse import urlsplit

import httpx

from app.config import settings
from app.crawler.url_manager import is_public_host, normalize_url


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
            current_url = f"{origin}/robots.txt"
            visited = set()

            try:
                for _ in range(6):
                    current_url = normalize_url(current_url)
                    host = urlsplit(current_url).hostname or ""

                    if not is_public_host(host) or current_url in visited:
                        raise ValueError("Unsafe or looping robots.txt redirect")

                    visited.add(current_url)

                    with self.client.stream(
                        "GET", current_url, follow_redirects=False
                    ) as resp:
                        if resp.status_code in (301, 302, 303, 307, 308):
                            location = resp.headers.get("location")
                            if not location:
                                raise ValueError("Robots redirect missing Location")

                            target = normalize_url(location, current_url)
                            target_host = urlsplit(target).hostname or ""

                            if not is_public_host(target_host):
                                raise ValueError("Robots redirect targets a non-public host")

                            current_url = target
                            continue

                        if resp.status_code == 200:
                            content_length = resp.headers.get("content-length")
                            if content_length is not None:
                                try:
                                    length = int(content_length)
                                    if length < 0 or length > settings.crawl_max_bytes:
                                        raise ValueError("Robots.txt exceeds size limit")
                                except ValueError as exc:
                                    raise ValueError("Invalid or oversized robots.txt Content-Length") from exc

                            body = bytearray()
                            for chunk in resp.iter_bytes():
                                if len(body) + len(chunk) > settings.crawl_max_bytes:
                                    raise ValueError("Robots.txt exceeds size limit")
                                body.extend(chunk)

                            rp.parse(bytes(body).decode("utf-8", errors="replace").splitlines())

                        elif 400 <= resp.status_code < 500:
                            rp.parse([])
                        else:
                            rp.parse(["User-agent: *", "Disallow: /"])

                        break
                else:
                    raise ValueError("Too many robots.txt redirects")

            except (httpx.HTTPError, ValueError):
                rp.parse(["User-agent: *", "Disallow: /"])

            self._cache[origin] = rp

        return self._cache[origin]

    def allowed(self, url: str) -> bool:
        return self._parser(url).can_fetch(self.user_agent, url)

    def crawl_delay(self, url: str) -> float | None:
        delay = self._parser(url).crawl_delay(self.user_agent)
        return float(delay) if delay else None
