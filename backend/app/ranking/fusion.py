"""Score normalisation and weighted fusion (FR-12)."""
from __future__ import annotations

from collections import defaultdict


def min_max(scores: dict[int, float]) -> dict[int, float]:
    if not scores:
        return {}
    lo, hi = min(scores.values()), max(scores.values())
    if hi == lo:
        return {k: (1.0 if hi > 0 else 0.0) for k in scores}
    return {k: (v - lo) / (hi - lo) for k, v in scores.items()}


def fuse(signals: list[tuple[dict[int, float], float]]) -> dict[int, float]:
    """signals: [(raw_scores, weight), ...]. Each signal is min-max normalised before weighting."""
    out: dict[int, float] = defaultdict(float)
    for scores, weight in signals:
        if weight == 0 or not scores:
            continue
        for doc_id, value in min_max(scores).items():
            out[doc_id] += weight * value
    return dict(out)
