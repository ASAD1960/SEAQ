"""Anonymous search logging and system statistics (FR-14, FR-15). No user identifiers are stored."""
from __future__ import annotations

import sqlite3

from app.config import settings
from app.db import utcnow
from app.indexing.inverted_index import index_stats


def log_search(conn: sqlite3.Connection, query: str, mode: str, result_count: int, took_ms: float) -> None:
    conn.execute(
        "INSERT INTO search_logs(query_text, search_method, result_count, execution_time, created_at) VALUES (?,?,?,?,?)",
        (query[:300], mode, result_count, took_ms, utcnow()),
    )


def _counts(conn, table: str, column: str) -> dict:
    return {r[0]: r[1] for r in conn.execute(f"SELECT {column}, COUNT(*) FROM {table} GROUP BY {column}")}


def system_stats(conn: sqlite3.Connection) -> dict:
    crawl = _counts(conn, "crawl_logs", "result")
    ok = sum(v for k, v in crawl.items() if k.startswith("ok"))
    total_crawl = sum(crawl.values())
    searches = conn.execute("SELECT COUNT(*), COALESCE(AVG(execution_time),0) FROM search_logs").fetchone()
    db_size = settings.db_path.stat().st_size if settings.db_path.exists() else 0
    return {
        "documents": _counts(conn, "documents", "status"),
        "urls": _counts(conn, "urls", "status"),
        "index": index_stats(conn),
        "embeddings": conn.execute("SELECT COUNT(*) FROM embeddings").fetchone()[0],
        "links": conn.execute("SELECT COUNT(*) FROM links").fetchone()[0],
        "crawl": {"attempts": total_crawl, "success_rate": round(ok / total_crawl, 3) if total_crawl else None},
        "searches": {
            "total": searches[0], "avg_ms": round(searches[1], 2),
            "by_method": _counts(conn, "search_logs", "search_method"),
        },
        "db_size_bytes": db_size,
        "recent_activity": [dict(r) for r in conn.execute("SELECT url, result, status_code, created_at FROM crawl_logs ORDER BY id DESC LIMIT 10")],
    }
