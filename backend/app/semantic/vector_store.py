"""Embedding storage in SQLite plus exact cosine search with NumPy (FR-11).

Exact search is fast enough for a local corpus of tens of thousands of documents and keeps the
project dependency-light. FAISS can replace `semantic_scores` later without touching callers.
"""
from __future__ import annotations

import sqlite3

from app.config import settings
from app.db import utcnow
from app.semantic.embedder import SemanticUnavailable, embed_query, embed_texts

_cache: dict = {"key": None, "ids": None, "matrix": None}


def invalidate_embedding_cache() -> None:
    """Force semantic vectors to reload on the next search."""
    _cache.update(key=None, ids=None, matrix=None)


def _cache_key(conn: sqlite3.Connection):
    database = conn.execute("PRAGMA database_list").fetchone()["file"]
    row = conn.execute(
        """SELECT COUNT(*) AS n, MAX(e.created_at) AS m
           FROM embeddings e
           JOIN documents d ON d.id = e.document_id
           WHERE e.model = ? AND d.status = 'indexed'""",
        (settings.embedding_model,),
    ).fetchone()
    return (database, settings.embedding_model, row["n"], row["m"])


def _load(conn: sqlite3.Connection):
    import numpy as np

    key = _cache_key(conn)
    if _cache["key"] != key:
        rows = conn.execute(
            """SELECT e.document_id, e.vector
               FROM embeddings e
               JOIN documents d ON d.id = e.document_id
               WHERE e.model = ? AND d.status = 'indexed'""",
            (settings.embedding_model,),
        ).fetchall()
        ids = [r["document_id"] for r in rows]
        matrix = np.vstack([np.frombuffer(r["vector"], dtype="float32") for r in rows]) if rows else np.zeros((0, 0), dtype="float32")
        _cache.update(key=key, ids=ids, matrix=matrix)
    return _cache["ids"], _cache["matrix"]


def generate_embeddings(conn: sqlite3.Connection, only_missing: bool = True, batch_size: int = 32) -> dict:
    where = "AND d.id NOT IN (SELECT document_id FROM embeddings WHERE model=?)" if only_missing else ""
    params = (settings.embedding_model,) if only_missing else ()
    rows = conn.execute(f"SELECT d.id, d.title, d.content FROM documents d WHERE d.status='indexed' {where}", params).fetchall()
    done = 0
    for i in range(0, len(rows), batch_size):
        batch = rows[i : i + batch_size]
        texts = [f"{r['title']}. {r['content'][: settings.embedding_max_chars]}" for r in batch]
        vectors = embed_texts(texts, batch_size=batch_size)
        conn.executemany(
            "INSERT OR REPLACE INTO embeddings(document_id, model, dim, vector, created_at) VALUES (?,?,?,?,?)",
            [(r["id"], settings.embedding_model, int(v.shape[0]), v.tobytes(), utcnow()) for r, v in zip(batch, vectors)],
        )
        done += len(batch)
    if done:
        invalidate_embedding_cache()
    return {"embedded": done, "model": settings.embedding_model}


def semantic_scores(conn: sqlite3.Connection, query: str, top_k: int, include_ids: set[int] | None = None) -> dict[int, float]:
    """Cosine similarity for the top_k documents plus any explicitly requested ids."""
    import numpy as np

    ids, matrix = _load(conn)
    if not ids:
        raise SemanticUnavailable("No embeddings found. Generate them from the admin dashboard or run: python -m scripts.build_index --embeddings")
    sims = matrix @ embed_query(query)
    k = min(top_k, len(ids))
    top = np.argpartition(-sims, k - 1)[:k] if k < len(ids) else np.arange(len(ids))
    out = {ids[i]: float(sims[i]) for i in top}
    if include_ids:
        pos = {d: i for i, d in enumerate(ids)}
        for d in include_ids:
            if d in pos:
                out[d] = float(sims[pos[d]])
    return out
