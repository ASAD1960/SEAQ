"""Custom inverted index stored in SQLite (FR-07). Supports incremental update and removal."""
from __future__ import annotations

import sqlite3
import time
from collections import Counter

from app.db import get_meta, set_meta, utcnow
from app.processing.text import tokenize

INDEXABLE_STATUSES = ("extracted", "indexed")


def build_index_text(title: str, description: str, content: str) -> str:
    # Title is repeated so title matches carry extra weight under BM25.
    return f"{title}\n{title}\n{description}\n{content}"


def _clear_postings(conn: sqlite3.Connection, doc_id: int) -> None:
    conn.execute(
        "UPDATE terms SET document_frequency = document_frequency - 1 "
        "WHERE id IN (SELECT term_id FROM postings WHERE document_id = ?)",
        (doc_id,),
    )
    conn.execute("DELETE FROM postings WHERE document_id = ?", (doc_id,))


def clear_document_index(conn: sqlite3.Connection, doc_id: int) -> None:
    """Remove a document's index entries without deleting the document."""
    _clear_postings(conn, doc_id)
    conn.execute("DELETE FROM embeddings WHERE document_id = ?", (doc_id,))
    conn.execute("DELETE FROM document_statistics WHERE document_id = ?", (doc_id,))
    conn.execute("DELETE FROM terms WHERE document_frequency <= 0")


def index_document(conn: sqlite3.Connection, doc_id: int, text: str) -> int:
    """(Re)index one document. Returns its length in tokens."""
    _clear_postings(conn, doc_id)
    counts = Counter(tokenize(text))
    length = sum(counts.values())
    conn.executemany("INSERT OR IGNORE INTO terms(term) VALUES (?)", [(t,) for t in counts])
    conn.executemany(
        "INSERT INTO postings(term_id, document_id, term_frequency) "
        "SELECT id, ?, ? FROM terms WHERE term = ?",
        [(doc_id, tf, t) for t, tf in counts.items()],
    )
    conn.executemany(
        "UPDATE terms SET document_frequency = document_frequency + 1 WHERE term = ?",
        [(t,) for t in counts],
    )
    conn.execute(
        "INSERT INTO document_statistics(document_id, document_length) VALUES (?, ?) "
        "ON CONFLICT(document_id) DO UPDATE SET document_length = excluded.document_length",
        (doc_id, length),
    )
    conn.execute("UPDATE documents SET status='indexed', updated_at=? WHERE id=?", (utcnow(), doc_id))
    return length


def remove_document(conn: sqlite3.Connection, doc_id: int) -> None:
    """Remove a document and its postings, keeping document frequencies correct."""
    _clear_postings(conn, doc_id)
    conn.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
    conn.execute("DELETE FROM terms WHERE document_frequency <= 0")


def rebuild_index(conn: sqlite3.Connection) -> dict:
    """Rebuild postings for every indexable document. Preserves PageRank scores."""
    start = time.perf_counter()
    conn.execute("DELETE FROM postings")
    conn.execute("DELETE FROM terms")
    rows = conn.execute(
        f"SELECT id, title, description, content FROM documents WHERE status IN ({','.join('?' * len(INDEXABLE_STATUSES))})",
        INDEXABLE_STATUSES,
    ).fetchall()
    for r in rows:
        index_document(conn, r["id"], build_index_text(r["title"], r["description"], r["content"]))
    elapsed = max(time.perf_counter() - start, 1e-9)
    throughput = len(rows) / elapsed
    set_meta(conn, "last_index_at", utcnow())
    set_meta(conn, "last_index_throughput", f"{throughput:.2f}")
    return {"documents": len(rows), "seconds": round(elapsed, 3), "docs_per_second": round(throughput, 2)}


def collection_stats(conn: sqlite3.Connection) -> tuple[int, float]:
    row = conn.execute("SELECT COUNT(*) AS n, COALESCE(AVG(document_length), 0) AS avgdl FROM document_statistics").fetchone()
    return row["n"], float(row["avgdl"])


def fetch_postings(conn: sqlite3.Connection, terms: list[str]) -> dict[str, tuple[int, list[tuple[int, int, int]]]]:
    """term -> (document_frequency, [(doc_id, term_frequency, doc_length), ...])."""
    if not terms:
        return {}
    marks = ",".join("?" * len(terms))
    rows = conn.execute(
        f"""SELECT t.term, t.document_frequency AS df, p.document_id, p.term_frequency, s.document_length
            FROM terms t
            JOIN postings p ON p.term_id = t.id
            JOIN document_statistics s ON s.document_id = p.document_id
            WHERE t.term IN ({marks})""",
        terms,
    ).fetchall()
    out: dict[str, tuple[int, list]] = {}
    for r in rows:
        out.setdefault(r["term"], (r["df"], []))[1].append((r["document_id"], r["term_frequency"], r["document_length"]))
    return out


def index_stats(conn: sqlite3.Connection) -> dict:
    n, avgdl = collection_stats(conn)
    return {
        "documents_indexed": n,
        "terms": conn.execute("SELECT COUNT(*) FROM terms").fetchone()[0],
        "postings": conn.execute("SELECT COUNT(*) FROM postings").fetchone()[0],
        "avg_document_length": round(avgdl, 2),
        "last_index_at": get_meta(conn, "last_index_at"),
        "last_index_docs_per_second": get_meta(conn, "last_index_throughput"),
    }
