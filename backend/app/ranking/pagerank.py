"""PageRank by power iteration (FR-10)."""
from __future__ import annotations

import sqlite3
from typing import Iterable

from app.config import settings


def pagerank(nodes: Iterable, edges: Iterable[tuple], damping: float = 0.85, tol: float = 1e-8, max_iter: int = 100) -> dict:
    nodes = list(nodes)
    n = len(nodes)
    if n == 0:
        return {}
    out: dict = {x: set() for x in nodes}
    for s, d in edges:
        if s in out and d in out and s != d:
            out[s].add(d)
    pr = {x: 1.0 / n for x in nodes}
    for _ in range(max_iter):
        dangling = sum(pr[x] for x in nodes if not out[x])
        base = (1 - damping) / n + damping * dangling / n
        new = {x: base for x in nodes}
        for s, targets in out.items():
            if targets:
                share = damping * pr[s] / len(targets)
                for d in targets:
                    new[d] += share
        err = sum(abs(new[x] - pr[x]) for x in nodes)
        pr = new
        if err < tol:
            break
    return pr


def recompute_pagerank(conn: sqlite3.Connection) -> dict:
    ids = {r["url"]: r["id"] for r in conn.execute("SELECT id, url FROM documents WHERE status='indexed'")}
    edges = [
        (ids[r["source_url"]], ids[r["target_url"]])
        for r in conn.execute("SELECT source_url, target_url FROM links")
        if r["source_url"] in ids and r["target_url"] in ids
    ]
    scores = pagerank(ids.values(), edges, damping=settings.pagerank_damping)
    conn.executemany("UPDATE document_statistics SET pagerank_score=? WHERE document_id=?", [(s, d) for d, s in scores.items()])
    return {"nodes": len(ids), "edges": len(edges)}


def pagerank_for(conn: sqlite3.Connection, doc_ids: list[int]) -> dict[int, float]:
    out: dict[int, float] = {}
    for i in range(0, len(doc_ids), 500):
        chunk = doc_ids[i : i + 500]
        rows = conn.execute(
            f"SELECT document_id, pagerank_score FROM document_statistics WHERE document_id IN ({','.join('?' * len(chunk))})", chunk
        )
        out.update({r["document_id"]: r["pagerank_score"] for r in rows})
    return out
