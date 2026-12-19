"""Crawler integration test using an in-memory HTTP transport (no network)."""
import httpx

from app.crawler import crawler as crawler_mod
from app.crawler.crawler import Crawler
from app.crawler.url_manager import add_urls
from app.db import connection
from app.search.engine import SearchParams, search

PAGES = {
    "/robots.txt": (200, "text/plain", "User-agent: *\nDisallow: /private\n"),
    "/": (200, "text/html", "<html><title>Home</title><body><p>Welcome to the energy research portal with many articles.</p>"
                            "<a href='/a'>A</a><a href='/private'>P</a><a href='http://other.test/x'>X</a></body></html>"),
    "/a": (200, "text/html", "<html><title>Article A</title><body><p>Wind turbines generate cheap electricity at scale today.</p><a href='/'>home</a></body></html>"),
    "/private": (200, "text/html", "<html><title>Secret</title><body><p>This private page must never be crawled by the bot.</p></body></html>"),
}


def handler(request: httpx.Request) -> httpx.Response:
    status, ctype, body = PAGES.get(request.url.path, (404, "text/plain", "nope"))
    return httpx.Response(status, headers={"content-type": ctype}, text=body)


def test_crawl_respects_robots_and_scope(db, monkeypatch):
    monkeypatch.setattr(crawler_mod, "is_public_host", lambda host: True)
    with connection() as conn:
        add_urls(conn, ["https://site.test/"], depth=0)
    client = httpx.Client(transport=httpx.MockTransport(handler), follow_redirects=True)
    n = Crawler(max_pages=10, delay=0, max_depth=2, client=client).run()
    assert n == 2
    with connection() as conn:
        urls = {r["url"]: r["status"] for r in conn.execute("SELECT url, status FROM urls")}
        assert urls["https://site.test/private"] == "blocked_robots"
        assert "http://other.test/x" not in urls  # out-of-scope domain never queued
        assert search(conn, SearchParams("wind electricity"))["total"] == 1
        assert conn.execute("SELECT COUNT(*) FROM links").fetchone()[0] >= 3
