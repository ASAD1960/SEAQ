"""Crawler integration test using an in-memory HTTP transport (no network)."""
import httpx

from app.crawler import crawler as crawler_mod
from app.crawler import url_manager as url_manager_mod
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
    monkeypatch.setattr(url_manager_mod, "is_public_host", lambda host: True)
    from app.crawler import robots as robots_mod
    monkeypatch.setattr(robots_mod, "is_public_host", lambda host: True)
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



def test_fetch_allows_same_scope_redirect(monkeypatch):
    monkeypatch.setattr(crawler_mod, "is_public_host", lambda host: True)
    requested = []

    def redirect_handler(request):
        requested.append(str(request.url))
        if request.url.path == "/start":
            return httpx.Response(302, headers={"Location": "/final"})
        return httpx.Response(200, headers={"content-type": "text/html"}, text="<html>ok</html>")

    client = httpx.Client(transport=httpx.MockTransport(redirect_handler), follow_redirects=True)
    html, final_url, ctype = Crawler(client=client)._fetch(
        client, "https://site.test/start", {"site.test"}
    )
    assert final_url == "https://site.test/final"
    assert ctype == "text/html"
    assert "ok" in html
    assert len(requested) == 2


def test_fetch_blocks_out_of_scope_redirect_before_request(monkeypatch):
    monkeypatch.setattr(crawler_mod, "is_public_host", lambda host: True)
    requested = []

    def handler(request):
        requested.append(str(request.url))
        return httpx.Response(302, headers={"Location": "https://other.test/private"})

    client = httpx.Client(transport=httpx.MockTransport(handler), follow_redirects=True)
    try:
        Crawler(client=client)._fetch(client, "https://site.test/start", {"site.test"})
        assert False, "Expected redirect to be blocked"
    except crawler_mod.FetchError as exc:
        assert "outside" in str(exc).lower()
    assert len(requested) == 1


def test_fetch_blocks_private_redirect_before_request(monkeypatch):
    monkeypatch.setattr(
        crawler_mod, "is_public_host",
        lambda host: host != "private.test",
    )
    requested = []

    def handler(request):
        requested.append(str(request.url))
        return httpx.Response(302, headers={"Location": "http://private.test/internal"})

    client = httpx.Client(transport=httpx.MockTransport(handler), follow_redirects=True)
    try:
        Crawler(client=client)._fetch(client, "https://site.test/start", {"site.test", "private.test"})
        assert False, "Expected private redirect to be blocked"
    except crawler_mod.FetchError as exc:
        assert "outside" in str(exc).lower()
    assert len(requested) == 1


def test_robots_blocks_private_redirect_before_request(monkeypatch):
    from app.crawler import robots as robots_mod

    monkeypatch.setattr(
        robots_mod, "is_public_host",
        lambda host: host != "private.test",
    )
    requested = []

    def handler(request):
        requested.append(str(request.url))
        return httpx.Response(302, headers={"Location": "http://private.test/robots.txt"})

    client = httpx.Client(transport=httpx.MockTransport(handler), follow_redirects=True)
    checker = robots_mod.RobotsChecker(client, "SEAQBot/1.0")

    assert checker.allowed("https://site.test/page") is False
    assert len(requested) == 1


def test_fetch_rejects_oversized_content_length(monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings, "crawl_max_bytes", 32)
    monkeypatch.setattr(crawler_mod, "is_public_host", lambda host: True)
    requested = []

    def handler(request):
        requested.append(request.url.path)
        return httpx.Response(
            200,
            headers={"content-type": "text/html", "content-length": "1000"},
            content=b"<html>small body</html>",
        )

    client = httpx.Client(transport=httpx.MockTransport(handler))
    try:
        try:
            Crawler(client=client)._fetch(client, "https://site.test/", {"site.test"})
            assert False, "Expected oversized response to be rejected"
        except crawler_mod.FetchError as exc:
            assert "too large" in str(exc).lower()
        assert requested == ["/"]
    finally:
        client.close()


def test_fetch_rejects_oversized_actual_body(monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings, "crawl_max_bytes", 32)
    monkeypatch.setattr(crawler_mod, "is_public_host", lambda host: True)

    def handler(request):
        return httpx.Response(
            200,
            headers={"content-type": "text/html"},
            content=b"x" * 100,
        )

    client = httpx.Client(transport=httpx.MockTransport(handler))
    try:
        try:
            Crawler(client=client)._fetch(client, "https://site.test/", {"site.test"})
            assert False, "Expected oversized response to be rejected"
        except crawler_mod.FetchError as exc:
            assert "too large" in str(exc).lower()
    finally:
        client.close()
