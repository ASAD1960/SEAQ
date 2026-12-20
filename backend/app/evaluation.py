"""Standard IR metrics (SRS section 10.5). `relevance` maps doc key -> graded relevance (0 = not relevant)."""
from __future__ import annotations

import math


def precision_at_k(ranked: list, relevance: dict, k: int = 10) -> float:
    if k <= 0:
        return 0.0
    return sum(1 for d in ranked[:k] if relevance.get(d, 0) > 0) / k


def recall_at_k(ranked: list, relevance: dict, k: int = 10) -> float:
    if k <= 0:
        return 0.0
    total = sum(1 for g in relevance.values() if g > 0)
    return sum(1 for d in ranked[:k] if relevance.get(d, 0) > 0) / total if total else 0.0


def reciprocal_rank(ranked: list, relevance: dict) -> float:
    for i, d in enumerate(ranked, start=1):
        if relevance.get(d, 0) > 0:
            return 1.0 / i
    return 0.0


def ndcg_at_k(ranked: list, relevance: dict, k: int = 10) -> float:
    if k <= 0:
        return 0.0

    def dcg(grades):
        return sum((2**g - 1) / math.log2(i + 2) for i, g in enumerate(grades))

    ideal = dcg(sorted((g for g in relevance.values() if g > 0), reverse=True)[:k])
    return dcg([relevance.get(d, 0) for d in ranked[:k]]) / ideal if ideal else 0.0
