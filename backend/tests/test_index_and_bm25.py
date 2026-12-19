import math

from app.db import connection
from app.indexing.inverted_index import collection_stats, fetch_postings, index_stats, remove_document, rebuild_index
from app.ranking.lexical import bm25_scores, tfidf_scores


def test_postings_and_stats(loaded):
    with connection() as conn:
        n, avgdl = collection_stats(conn)
        assert n == 3 and avgdl > 0
        df, plist = fetch_postings(conn, ["electricity"])["electricity"]
        assert df == 2 and {p[0] for p in plist} == {1, 2}


def test_bm25_ranks_relevant_first(loaded):
    with connection() as conn:
        scores = bm25_scores(conn, ["renewable", "energy", "electricity"])
        best = max(scores, key=scores.get)
        assert conn.execute("SELECT url FROM documents WHERE id=?", (best,)).fetchone()["url"] == "local://a"
        assert 3 not in scores  # bread document does not match


def test_bm25_matches_manual_formula(loaded):
    with connection() as conn:
        n, avgdl = collection_stats(conn)
        df, plist = fetch_postings(conn, ["bread"])["bread"]
        doc_id, tf, dl = plist[0]
        k1, b = 1.5, 0.75
        expected = math.log(1 + (n - df + 0.5) / (df + 0.5)) * tf * (k1 + 1) / (tf + k1 * (1 - b + b * dl / avgdl))
        assert math.isclose(bm25_scores(conn, ["bread"], k1, b)[doc_id], expected)


def test_tfidf_returns_matches(loaded):
    with connection() as conn:
        assert tfidf_scores(conn, ["bread"])


def test_remove_document_updates_df(loaded):
    with connection() as conn:
        remove_document(conn, 1)
        assert fetch_postings(conn, ["electricity"])["electricity"][0] == 1
        assert index_stats(conn)["documents_indexed"] == 2


def test_rebuild_is_idempotent(loaded):
    with connection() as conn:
        before = index_stats(conn)
        rebuild_index(conn)
        after = index_stats(conn)
        assert before["terms"] == after["terms"] and before["postings"] == after["postings"]
