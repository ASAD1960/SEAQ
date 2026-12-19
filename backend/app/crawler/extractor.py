"""HTML -> structured page (FR-04). Uses Trafilatura when installed, BeautifulSoup otherwise."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from bs4 import BeautifulSoup

from app.crawler.url_manager import normalize_url

_DATE_RE = re.compile(r"(\d{4}-\d{2}-\d{2})")
_WS = re.compile(r"\s+")
NOISE_TAGS = ["script", "style", "noscript", "nav", "footer", "header", "aside", "form", "svg", "iframe"]


@dataclass
class ExtractedPage:
    url: str
    title: str = ""
    description: str = ""
    content: str = ""
    canonical_url: str | None = None
    published_at: str | None = None
    links: list[str] = field(default_factory=list)


def _meta(soup: BeautifulSoup, **attrs) -> str:
    tag = soup.find("meta", attrs=attrs)
    return (tag.get("content") or "").strip() if tag else ""


def extract_page(html: str, url: str) -> ExtractedPage:
    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.get_text(strip=True) if soup.title else ""
    title = title or _meta(soup, property="og:title") or (soup.h1.get_text(strip=True) if soup.h1 else "")
    description = _meta(soup, name="description") or _meta(soup, property="og:description")

    canonical = None
    link = soup.find("link", rel="canonical")
    if link and link.get("href"):
        try:
            canonical = normalize_url(link["href"], base=url)
        except ValueError:
            canonical = None

    published = _meta(soup, property="article:published_time") or _meta(soup, name="date")
    if not published:
        t = soup.find("time", attrs={"datetime": True})
        published = t["datetime"] if t else ""
    m = _DATE_RE.search(published or "")

    links: list[str] = []
    for a in soup.find_all("a", href=True):
        try:
            links.append(normalize_url(a["href"], base=url))
        except ValueError:
            continue

    content = ""
    try:
        import trafilatura

        content = trafilatura.extract(html, include_comments=False, include_tables=False) or ""
    except ImportError:
        pass
    if not content:
        for tag in soup(NOISE_TAGS):
            tag.decompose()
        content = soup.get_text(" ")

    return ExtractedPage(
        url=url,
        title=_WS.sub(" ", title).strip(),
        description=_WS.sub(" ", description).strip(),
        content=_WS.sub(" ", content).strip(),
        canonical_url=canonical,
        published_at=m.group(1) if m else None,
        links=list(dict.fromkeys(links)),
    )
