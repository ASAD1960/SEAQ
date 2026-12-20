"""Polite, bounded web crawler (FR-03, NFR-09)."""
from __future__ import annotations

import logging
import threading
from urllib.parse import urlsplit

import httpx

from app.config import settings
from app.crawler.extractor import extract_page
from app.crawler.robots import RobotsChecker
from app.crawler.transport import PinnedHTTPTransport
from app.crawler.url_manager import add_urls, is_public_host, normalize_url, seed_domains
from app.db import connection, utcnow
from app.pipeline import add_links, ingest_document

log = logging.getLogger("seaq.crawler")


class FetchError(Exception):
    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


class Crawler:
    def __init__(self, max_pages: int | None = None, delay: float | None = None, max_depth: int | None = None,
                 client: httpx.Client | None = None, on_progress=None):
        self.max_pages = max_pages or settings.crawl_max_pages
        self.delay = settings.crawl_delay if delay is None else delay
        self.max_depth = settings.crawl_max_depth if max_depth is None else max_depth
        self.client = client
        self.on_progress = on_progress or (lambda n: None)

    # -- helpers ---------------------------------------------------------------------------------
    @staticmethod
    def _log(conn, url, result, status_code=None, error=None):
        conn.execute(
            "INSERT INTO crawl_logs(url, status_code, result, error_message, created_at) VALUES (?,?,?,?,?)",
            (url, status_code, result, error, utcnow()),
        )

    @staticmethod
    def _mark(conn, url, status):
        conn.execute("UPDATE urls SET status=?, last_attempted_at=? WHERE url=?", (status, utcnow(), url))

    def _allowed_domains(self, conn) -> set[str]:
        return set(settings.allowed_domains) | seed_domains(conn)

    def _fetch(self, client: httpx.Client, url: str, allowed_domains: set[str]) -> tuple[str, str, str]:
        current_url = normalize_url(url)
        visited = set()

        try:
            for _ in range(6):
                current_url = normalize_url(current_url)
                host = urlsplit(current_url).hostname or ""

                if host not in allowed_domains or not is_public_host(host):
                    raise FetchError("Redirect target is outside the allowed public scope")
                if current_url in visited:
                    raise FetchError("Redirect loop detected")
                visited.add(current_url)

                with client.stream(
                    "GET", current_url,
                    headers={"Accept": "text/html,application/xhtml+xml"},
                    follow_redirects=False,
                ) as resp:
                    if resp.status_code in (301, 302, 303, 307, 308):
                        location = resp.headers.get("location")
                        if not location:
                            raise FetchError("Redirect response missing Location header", resp.status_code)
                        try:
                            target = normalize_url(location, current_url)
                        except ValueError as exc:
                            raise FetchError(f"Invalid redirect target: {exc}", resp.status_code) from exc
                        target_host = urlsplit(target).hostname or ""
                        if target_host not in allowed_domains or not is_public_host(target_host):
                            raise FetchError("Redirected outside allowed public domains", resp.status_code)
                        current_url = target
                        continue

                    if resp.status_code != 200:
                        raise FetchError(f"HTTP {resp.status_code}", resp.status_code)

                    content_length = resp.headers.get("content-length")
                    if content_length is not None:
                        try:
                            if int(content_length) < 0 or int(content_length) > settings.crawl_max_bytes:
                                raise FetchError("Response too large", resp.status_code)
                        except ValueError as exc:
                            raise FetchError("Invalid Content-Length", resp.status_code) from exc

                    ctype = resp.headers.get("content-type", "").split(";")[0].strip().lower()
                    if ctype not in settings.allowed_content_types:
                        raise FetchError(f"Unsupported content type: {ctype or 'unknown'}", resp.status_code)

                    body = bytearray()
                    for chunk in resp.iter_bytes():
                        if len(body) + len(chunk) > settings.crawl_max_bytes:
                            raise FetchError("Response too large", resp.status_code)
                        body.extend(chunk)

                    return bytes(body).decode(resp.encoding or "utf-8", errors="replace"), current_url, ctype

            raise FetchError("Too many redirects")
        except httpx.HTTPError as exc:
            raise FetchError(f"{type(exc).__name__}: {exc}") from exc

    # -- main loop -------------------------------------------------------------------------------
    def run(self, stop: threading.Event | None = None, pause: threading.Event | None = None) -> int:
        stop = stop or threading.Event()
        pause = pause or threading.Event()
        own_client = self.client is None
        client = self.client or httpx.Client(
            transport=PinnedHTTPTransport(limits=httpx.Limits(max_connections=2)),
            headers={"User-Agent": settings.user_agent},
            timeout=settings.crawl_timeout,
            follow_redirects=True,
            trust_env=False,
        )
        robots = RobotsChecker(client, settings.user_agent)
        crawled = 0
        try:
            with connection() as conn:
                conn.execute("UPDATE urls SET status='pending' WHERE status='fetching'")
            while crawled < self.max_pages and not stop.is_set():
                if pause.is_set():
                    stop.wait(0.5)
                    continue
                with connection() as conn:
                    allowed = sorted(self._allowed_domains(conn))
                    if not allowed:
                        break
                    row = conn.execute(
                        f"SELECT * FROM urls WHERE status='pending' AND domain IN ({','.join('?' * len(allowed))}) "
                        "ORDER BY depth, id LIMIT 1", allowed,
                    ).fetchone()
                    if row is None:
                        break
                    self._mark(conn, row["url"], "fetching")
                    url, depth = row["url"], row["depth"]
                delay = self.delay
                try:
                    with connection() as conn:
                        ok, delay = self._process(conn, client, robots, url, depth, allowed)
                except Exception as exc:  # noqa: BLE001 - never let one page kill the crawl
                    log.exception("Unexpected crawl error for %s", url)
                    with connection() as conn:
                        self._mark(conn, url, "failed")
                        self._log(conn, url, "error", error=str(exc))
                    ok = False
                if ok:
                    crawled += 1
                    self.on_progress(crawled)
                stop.wait(delay)
        finally:
            if own_client:
                client.close()
        return crawled

    def _process(self, conn, client, robots, url, depth, allowed_domains) -> tuple[bool, float]:
        host = urlsplit(url).hostname or ""
        delay = self.delay
        if not is_public_host(host):
            self._mark(conn, url, "blocked")
            self._log(conn, url, "blocked", error="Non-public address")
            return False, 0
        if not robots.allowed(url):
            self._mark(conn, url, "blocked_robots")
            self._log(conn, url, "blocked_robots")
            return False, 0
        delay = max(delay, robots.crawl_delay(url) or 0)
        try:
            html, final_url, ctype = self._fetch(client, url, allowed_domains)
            final_url = normalize_url(final_url)
            final_host = urlsplit(final_url).hostname or ""
            if final_host not in allowed_domains or not is_public_host(final_host):
                raise FetchError("Redirected outside allowed domains")
        except FetchError as exc:
            self._mark(conn, url, "failed")
            self._log(conn, url, "failed", exc.status_code, str(exc))
            return False, delay

        page = extract_page(html, final_url)
        doc_id, status = ingest_document(
            conn, url=final_url, title=page.title or final_url, description=page.description, content=page.content,
            canonical_url=page.canonical_url, published_at=page.published_at, content_type=ctype,
        )
        add_links(conn, final_url, page.links)
        if depth < self.max_depth:
            same_scope = [l for l in page.links if (urlsplit(l).hostname or "") in allowed_domains]
            add_urls(conn, same_scope, source_url=final_url, depth=depth + 1)
        self._mark(conn, url, "done")
        self._log(conn, url, f"ok:{status}", 200)
        return True, delay
