"""URL validation, normalisation, de-duplication and SSRF protection (FR-02, NFR-08)."""
from __future__ import annotations

import ipaddress
import socket
import sqlite3
from urllib.parse import urljoin, urlsplit, urlunsplit

from app.db import utcnow

MAX_URL_LENGTH = 2048


def normalize_url(url: str, base: str | None = None) -> str:
    """Return a canonical absolute http(s) URL, or raise ValueError."""
    url = (url or "").strip()
    if not url or len(url) > MAX_URL_LENGTH:
        raise ValueError("URL is empty or too long")
    if base:
        url = urljoin(base, url)
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise ValueError(f"Unsupported or malformed URL: {url!r}")
    try:
        port = parts.port
    except ValueError as exc:
        raise ValueError("Invalid port") from exc
    host = parts.hostname.lower()
    default = 80 if parts.scheme == "http" else 443
    netloc = host if port in (None, default) else f"{host}:{port}"
    return urlunsplit((parts.scheme, netloc, parts.path or "/", parts.query, ""))


def is_public_host(host: str) -> bool:
    """Reject loopback, private, link-local and otherwise non-public addresses."""
    try:
        addrs = [ipaddress.ip_address(host)]
    except ValueError:
        try:
            addrs = [ipaddress.ip_address(info[4][0]) for info in socket.getaddrinfo(host, None)]
        except (OSError, UnicodeError):
            return False
    return bool(addrs) and all(a.is_global for a in addrs)


def add_urls(conn: sqlite3.Connection, urls: list[str], source_url: str | None = None, depth: int = 0) -> dict:
    added, duplicates, rejected = 0, 0, []
    for raw in urls:
        try:
            url = normalize_url(raw)
        except ValueError as exc:
            rejected.append({"url": raw, "reason": str(exc)})
            continue
        host = urlsplit(url).hostname
        if not host or not is_public_host(host):
            rejected.append({"url": raw, "reason": "Host does not resolve exclusively to public addresses"})
            continue

        cur = conn.execute(
            "INSERT OR IGNORE INTO urls(url, source_url, domain, depth, discovered_at) VALUES (?,?,?,?,?)",
            (url, source_url, host, depth, utcnow()),
        )
        if cur.rowcount:
            added += 1
        else:
            duplicates += 1
    return {"added": added, "duplicates": duplicates, "rejected": rejected}


def seed_domains(conn: sqlite3.Connection) -> set[str]:
    return {r["domain"] for r in conn.execute("SELECT DISTINCT domain FROM urls WHERE depth = 0")}
