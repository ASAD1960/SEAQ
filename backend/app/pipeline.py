"""Document ingestion: store -> detect duplicates -> index (FR-05, FR-07)."""
from __future__ import annotations

import hashlib
import sqlite3
from urllib.parse import urlsplit

from app.db import utcnow
from app.indexing.inverted_index import build_index_text, clear_document_index, index_document
from app.semantic.vector_store import invalidate_embedding_cache

MIN_CONTENT_CHARS = 40


def ingest_document(
    conn: sqlite3.Connection,
    *,
    url: str,
    title: str,
    content: str,
    description: str = "",
    canonical_url: str | None = None,
    published_at: str | None = None,
    content_type: str = "text/html",
) -> tuple[int, str]:
    """Insert or update a document and index it. Returns (document_id, status)."""
    now = utcnow()
    content = (content or "").strip()
    digest = hashlib.sha256(content.encode("utf-8")).hexdigest()
    domain = (urlsplit(url).hostname or "").lower()

    status = "extracted"
    if len(content) < MIN_CONTENT_CHARS:
        status = "empty"
    else:
        dup = conn.execute(
            "SELECT id FROM documents WHERE content_hash=? AND url!=? AND status='indexed'", (digest, url)
        ).fetchone()
        if dup is None and canonical_url and canonical_url != url:
            dup = conn.execute("SELECT id FROM documents WHERE url=? AND status='indexed'", (canonical_url,)).fetchone()
        if dup is not None:
            status = "duplicate"

    conn.execute(
        """INSERT INTO documents(url, canonical_url, title, description, content, domain, content_type,
                                 content_hash, published_at, crawled_at, updated_at, status)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
           ON CONFLICT(url) DO UPDATE SET canonical_url=excluded.canonical_url, title=excluded.title,
               description=excluded.description, content=excluded.content, content_type=excluded.content_type,
               content_hash=excluded.content_hash, published_at=excluded.published_at,
               updated_at=excluded.updated_at, status=excluded.status""",
        (url, canonical_url, title, description, content, domain, content_type, digest, published_at, now, now, status),
    )
    doc_id = conn.execute("SELECT id FROM documents WHERE url=?", (url,)).fetchone()["id"]
    conn.execute("DELETE FROM embeddings WHERE document_id = ?", (doc_id,))
    invalidate_embedding_cache()
    if status == "extracted":
        index_document(conn, doc_id, build_index_text(title, description, content))
        status = "indexed"
    else:
        clear_document_index(conn, doc_id)
    return doc_id, status


def add_links(conn: sqlite3.Connection, source_url: str, targets: list[str]) -> None:
    conn.executemany(
        "INSERT OR IGNORE INTO links(source_url, target_url) VALUES (?, ?)",
        [(source_url, t) for t in set(targets) if t != source_url],
    )
