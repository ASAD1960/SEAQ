import math

from app.evaluation import ndcg_at_k, precision_at_k, recall_at_k, reciprocal_rank
from app.ranking.fusion import fuse, min_max
from app.ranking.pagerank import pagerank


def test_pagerank_sums_to_one_and_favours_inlinks():
    pr = pagerank([1, 2, 3], [(1, 3), (2, 3), (3, 1)])
    assert math.isclose(sum(pr.values()), 1.0, rel_tol=1e-6)
    assert pr[3] > pr[1] > pr[2]


def test_pagerank_handles_dangling_and_empty():
    assert pagerank([], []) == {}
    pr = pagerank([1, 2], [(1, 2)])
    assert math.isclose(sum(pr.values()), 1.0, rel_tol=1e-6)


def test_min_max_and_fuse():
    assert min_max({1: 2.0, 2: 4.0}) == {1: 0.0, 2: 1.0}
    assert min_max({1: 3.0}) == {1: 1.0}
    fused = fuse([({1: 1.0, 2: 0.0}, 0.7), ({1: 0.0, 2: 1.0}, 0.3)])
    assert fused[1] > fused[2]


def test_metrics():
    rel = {"a": 3, "b": 1}
    ranked = ["x", "a", "y", "b"]
    assert precision_at_k(ranked, rel, 4) == 0.5
    assert recall_at_k(ranked, rel, 2) == 0.5
    assert reciprocal_rank(ranked, rel) == 0.5
    assert math.isclose(ndcg_at_k(["a", "b"], rel, 10), 1.0)
    assert 0 < ndcg_at_k(ranked, rel, 10) < 1



def test_metrics_handle_non_positive_cutoffs():
    relevance = {"a": 2, "b": 1}
    ranked = ["a", "b"]

    for k in (0, -1):
        assert precision_at_k(ranked, relevance, k) == 0.0
        assert recall_at_k(ranked, relevance, k) == 0.0
        assert ndcg_at_k(ranked, relevance, k) == 0.0


def test_precision_uses_fixed_cutoff_with_short_results():
    assert precision_at_k(["a", "x"], {"a": 1}, 5) == 0.2


def test_metrics_handle_empty_relevance():
    assert precision_at_k(["a"], {}, 5) == 0.0
    assert recall_at_k(["a"], {}, 5) == 0.0
    assert ndcg_at_k(["a"], {}, 5) == 0.0
    assert reciprocal_rank(["a"], {}) == 0.0
