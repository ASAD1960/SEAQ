"""TF-IDF baseline and BM25 (FR-09). Both read postings from the custom inverted index."""
from __future__ import annotations

import math
import sqlite3
from collections import defaultdict

from app.config import settings
from app.indexing.inverted_index import collection_stats, fetch_postings


def bm25_scores(conn: sqlite3.Connection, terms: list[str], k1: float | None = None, b: float | None = None) -> dict[int, float]:
    k1 = settings.bm25_k1 if k1 is None else k1
    b = settings.bm25_b if b is None else b
    n, avgdl = collection_stats(conn)
    if n == 0 or not terms:
        return {}
    avgdl = avgdl or 1.0
    scores: dict[int, float] = defaultdict(float)
    for df, plist in fetch_postings(conn, list(dict.fromkeys(terms))).values():
        idf = math.log(1 + (n - df + 0.5) / (df + 0.5))
        for doc_id, tf, dl in plist:
            scores[doc_id] += idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * dl / avgdl))
    return dict(scores)


def tfidf_scores(conn: sqlite3.Connection, terms: list[str]) -> dict[int, float]:
    """Baseline System A: (1 + log tf) * log((N+1)/df), length-normalised by sqrt(doc length)."""
    n, _ = collection_stats(conn)
    if n == 0 or not terms:
        return {}
    scores: dict[int, float] = defaultdict(float)
    for df, plist in fetch_postings(conn, list(dict.fromkeys(terms))).values():
        idf = math.log((n + 1) / df)
        for doc_id, tf, dl in plist:
            scores[doc_id] += (1 + math.log(tf)) * idf / math.sqrt(max(dl, 1))
    return dict(scores)
