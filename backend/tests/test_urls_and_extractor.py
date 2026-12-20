import pytest

from app.crawler.extractor import extract_page
from app.crawler import url_manager as url_manager_mod
from app.crawler.url_manager import add_urls, is_public_host, normalize_url
from app.db import connection


def test_normalize_url():
    assert normalize_url("HTTP://Example.COM:80/a#frag") == "http://example.com/a"
    assert normalize_url("/x", base="https://e.org/y/z") == "https://e.org/x"
    for bad in ["", "ftp://e.org", "javascript:alert(1)", "http://"]:
        with pytest.raises(ValueError):
            normalize_url(bad)


def test_private_hosts_rejected():
    for host in ["127.0.0.1", "10.0.0.5", "192.168.1.1", "169.254.169.254", "localhost"]:
        assert not is_public_host(host)
    assert is_public_host("8.8.8.8")


def test_add_urls_deduplicates(db, monkeypatch):
    monkeypatch.setattr(url_manager_mod, 'is_public_host', lambda host: True)
    with connection() as conn:
        r1 = add_urls(conn, ["https://e.org/a", "https://e.org/a#x", "nope"])
        assert r1["added"] == 1 and r1["duplicates"] == 1 and len(r1["rejected"]) == 1


def test_extractor_basic():
    html = """<html><head><title>My Page</title><meta name="description" content="Desc">
    <link rel="canonical" href="/canon"><meta property="article:published_time" content="2025-03-04T10:00:00Z"></head>
    <body><nav>menu</nav><p>Real article text about search engines and ranking.</p><script>evil()</script>
    <a href="/next">n</a></body></html>"""
    page = extract_page(html, "https://e.org/p")
    assert page.title == "My Page" and page.description == "Desc"
    assert page.canonical_url == "https://e.org/canon" and page.published_at == "2025-03-04"
    assert "https://e.org/next" in page.links and "evil" not in page.content


def test_add_urls_rejects_private_hosts(db, monkeypatch):
    monkeypatch.setattr(
        url_manager_mod, "is_public_host",
        lambda host: host != "127.0.0.1",
    )
    with connection() as conn:
        result = add_urls(conn, ["http://127.0.0.1/admin"])
        assert result["added"] == 0
        assert len(result["rejected"]) == 1
        assert "public" in result["rejected"][0]["reason"]


def test_is_public_host_rejects_mixed_dns_answers(monkeypatch):
    import socket

    monkeypatch.setattr(
        url_manager_mod.socket, "getaddrinfo",
        lambda *args, **kwargs: [
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("8.8.8.8", 0)),
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", 0)),
        ],
    )
    assert is_public_host("mixed.example") is False
