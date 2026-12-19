"""Search coordinator: keyword, TF-IDF, semantic and hybrid retrieval (FR-08, FR-12, FR-13)."""
from __future__ import annotations

import re
import sqlite3
import time
from dataclasses import dataclass

from app.config import settings
from app.processing.text import STOP_WORDS, tokenize
from app.ranking.fusion import fuse
from app.ranking.lexical import bm25_scores, tfidf_scores
from app.ranking.pagerank import pagerank_for

MODES = ("keyword", "tfidf", "semantic", "hybrid", "hybrid_pagerank")
_ALIASES = {"bm25": "keyword"}


class InvalidQuery(ValueError):
    pass


def _top(scores: dict[int, float], n: int) -> dict[int, float]:
    return dict(sorted(scores.items(), key=lambda kv: kv[1], reverse=True)[:n])


def rank(conn: sqlite3.Connection, query: str, mode: str = "keyword", weights: dict | None = None, depth: int | None = None):
    """Return [(doc_id, final_score, signals)] best-first. Shared by the API and the evaluation scripts."""
    mode = _ALIASES.get(mode, mode)
    if mode not in MODES:
        raise InvalidQuery(f"Unknown search mode '{mode}'. Choose from: {', '.join(MODES)}")
    depth = depth or settings.candidate_depth
    w = {"alpha": settings.weight_alpha, "beta": settings.weight_beta, "gamma": settings.weight_gamma, **(weights or {})}
    terms = list(dict.fromkeys(tokenize(query)))

    if mode == "keyword":
        s = _top(bm25_scores(conn, terms), depth)
        return [(d, v, {"bm25": v}) for d, v in sorted(s.items(), key=lambda kv: -kv[1])]
    if mode == "tfidf":
        s = _top(tfidf_scores(conn, terms), depth)
        return [(d, v, {"tfidf": v}) for d, v in sorted(s.items(), key=lambda kv: -kv[1])]

    from app.semantic.vector_store import semantic_scores  # lazy: needs numpy / model only here

    if mode == "semantic":
        s = semantic_scores(conn, query, depth)
        return [(d, v, {"semantic": v}) for d, v in sorted(s.items(), key=lambda kv: -kv[1])]

    lexical = _top(bm25_scores(conn, terms), depth)
    semantic = semantic_scores(conn, query, depth, include_ids=set(lexical))
    candidates = set(lexical) | set(semantic)
    lexical_full = {d: lexical.get(d, 0.0) for d in candidates}  # BM25 is genuinely 0 for non-matching docs
    signals = [(lexical_full, w["alpha"]), (semantic, w["beta"])]
    pr = {}
    if mode == "hybrid_pagerank":
        pr = pagerank_for(conn, list(candidates))
        signals.append((pr, w["gamma"]))
    fused = fuse(signals)
    ordered = sorted(fused.items(), key=lambda kv: -kv[1])[:depth]
    return [
        (d, v, {"bm25": lexical_full.get(d, 0.0), "semantic": semantic.get(d, 0.0), **({"pagerank": pr.get(d, 0.0)} if pr else {})})
        for d, v in ordered
    ]


def make_snippet(content: str, description: str, query: str, length: int = 240) -> str:
    words = [w for w in re.findall(r"[a-z0-9]+", query.lower()) if len(w) > 2 and w not in STOP_WORDS]
    text = content or description or ""
    lower = text.lower()
    positions = [p for p in (lower.find(w) for w in words) if p >= 0]
    if positions:
        start = max(min(positions) - 60, 0)
        snippet = text[start : start + length]
        return ("…" if start > 0 else "") + snippet.strip() + ("…" if start + length < len(text) else "")
    return (description or text[:length]).strip()


def _chunks(seq, n=500):
    for i in range(0, len(seq), n):
        yield seq[i : i + n]


@dataclass
class SearchParams:
    q: str
    mode: str = "keyword"
    page: int = 1
    page_size: int = 10
    domain: str | None = None
    date_from: str | None = None
    date_to: str | None = None
    weights: dict | None = None


def search(conn: sqlite3.Connection, p: SearchParams) -> dict:
    query = (p.q or "").strip()
    if not query:
        raise InvalidQuery("Query must not be empty.")
    start = time.perf_counter()
    ranked = rank(conn, query, p.mode, p.weights)

    if p.domain or p.date_from or p.date_to:
        conds, params = [], []
        if p.domain:
            conds.append("domain = ?"); params.append(p.domain.lower())
        if p.date_from:
            conds.append("published_at >= ?"); params.append(p.date_from)
        if p.date_to:
            conds.append("published_at <= ?"); params.append(p.date_to)
        keep: set[int] = set()
        for chunk in _chunks([d for d, _, _ in ranked]):
            rows = conn.execute(
                f"SELECT id FROM documents WHERE id IN ({','.join('?' * len(chunk))}) AND " + " AND ".join(conds), [*chunk, *params]
            )
            keep.update(r["id"] for r in rows)
        ranked = [r for r in ranked if r[0] in keep]

    total = len(ranked)
    offset = (p.page - 1) * p.page_size
    page_items = ranked[offset : offset + p.page_size]
    docs = {}
    if page_items:
        ids = [d for d, _, _ in page_items]
        rows = conn.execute(
            f"SELECT id, url, title, description, content, domain, published_at FROM documents WHERE id IN ({','.join('?' * len(ids))})", ids
        )
        docs = {r["id"]: r for r in rows}
    results = [
        {
            "id": d, "title": docs[d]["title"] or docs[d]["url"], "url": docs[d]["url"], "domain": docs[d]["domain"],
            "published_at": docs[d]["published_at"], "snippet": make_snippet(docs[d]["content"], docs[d]["description"], query),
            "score": round(score, 6), "signals": {k: round(v, 6) for k, v in sig.items()},
        }
        for d, score, sig in page_items if d in docs
    ]
    took = (time.perf_counter() - start) * 1000
    return {"query": query, "mode": _ALIASES.get(p.mode, p.mode), "total": total, "page": p.page, "page_size": p.page_size,
            "took_ms": round(took, 2), "results": results}
