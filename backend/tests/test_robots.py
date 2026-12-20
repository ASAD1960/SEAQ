import httpx

from app.crawler import robots as robots_module
from app.crawler.robots import RobotsChecker



def test_robots_rejects_oversized_content_length(monkeypatch):
    monkeypatch.setattr(robots_module, 'is_public_host', lambda host: True)
    from app.config import settings
    monkeypatch.setattr(settings, "crawl_max_bytes", 32)
    requested = []

    def handler(request):
        requested.append(request.url.path)
        return httpx.Response(
            200,
            headers={"Content-Type": "text/plain", "Content-Length": "1000"},
            content=b"User-agent: *\nAllow: /\n",
        )

    client = httpx.Client(transport=httpx.MockTransport(handler))
    try:
        checker = RobotsChecker(client, "SEAQBot/1.0")
        assert checker.allowed("https://site.test/page") is False
        assert requested == ["/robots.txt"]
    finally:
        client.close()


def test_robots_rejects_oversized_body(monkeypatch):
    monkeypatch.setattr(robots_module, 'is_public_host', lambda host: True)
    from app.config import settings
    monkeypatch.setattr(settings, "crawl_max_bytes", 32)

    def handler(request):
        return httpx.Response(
            200,
            headers={"Content-Type": "text/plain"},
            content=b"x" * 100,
        )

    client = httpx.Client(transport=httpx.MockTransport(handler))
    try:
        checker = RobotsChecker(client, "SEAQBot/1.0")
        assert checker.allowed("https://site.test/page") is False
    finally:
        client.close()
