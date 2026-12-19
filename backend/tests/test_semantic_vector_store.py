import pytest

np = pytest.importorskip("numpy")

from app.config import settings
from app.db import connection, init_db
from app.pipeline import ingest_document
from app.semantic import vector_store


def add_embedding(conn, doc_id, vector):
    conn.execute(
        """INSERT INTO embeddings(document_id, model, dim, vector, created_at)
           VALUES (?, ?, ?, ?, ?)""",
        (doc_id, settings.embedding_model, len(vector),
         np.asarray(vector, dtype="float32").tobytes(),
         "2026-01-01T00:00:00+00:00"),
    )


def test_semantic_search_ignores_non_indexed_documents(db, monkeypatch):
    vector_store.invalidate_embedding_cache()
    monkeypatch.setattr(
        vector_store, "embed_query",
        lambda query: np.asarray([1.0, 0.0], dtype="float32"),
    )

    with connection() as conn:
        indexed_id, _ = ingest_document(
            conn, url="local://indexed", title="Indexed",
            content="This is an indexed document with enough content to pass extraction.",
        )
        inactive_id, _ = ingest_document(
            conn, url="local://inactive", title="Inactive",
            content="This is another document with enough content to pass extraction.",
        )
        conn.execute("UPDATE documents SET status='empty' WHERE id=?", (inactive_id,))
        add_embedding(conn, indexed_id, [1.0, 0.0])
        add_embedding(conn, inactive_id, [0.0, 1.0])

        results = vector_store.semantic_scores(conn, "test query", 10)

        assert indexed_id in results
        assert inactive_id not in results


def test_semantic_cache_isolated_between_databases(tmp_path, monkeypatch):
    vector_store.invalidate_embedding_cache()
    monkeypatch.setattr(
        vector_store, "embed_query",
        lambda query: np.asarray([1.0, 0.0], dtype="float32"),
    )

    scores = []
    for filename, vector in (
        ("first.db", [1.0, 0.0]),
        ("second.db", [0.0, 1.0]),
    ):
        monkeypatch.setattr(settings, "db_path", tmp_path / filename)
        init_db()

        with connection() as conn:
            doc_id, _ = ingest_document(
                conn, url="local://same-id", title="Same ID",
                content="This document has enough content to be indexed correctly.",
            )
            add_embedding(conn, doc_id, vector)
            scores.append(vector_store.semantic_scores(conn, "test query", 10)[doc_id])

    assert scores[0] == pytest.approx(1.0)
    assert scores[1] == pytest.approx(0.0)


def test_reingestion_removes_previous_embedding(loaded):
    vector_store.invalidate_embedding_cache()

    with connection() as conn:
        doc_id = conn.execute(
            "SELECT id FROM documents WHERE url=?", ("local://a",)
        ).fetchone()["id"]
        add_embedding(conn, doc_id, [1.0, 0.0])

        ingest_document(
            conn, url="local://a", title="Updated renewable energy",
            content="Updated solar and wind power provide reliable electricity for homes and businesses.",
        )

        count = conn.execute(
            "SELECT COUNT(*) FROM embeddings WHERE document_id=?", (doc_id,)
        ).fetchone()[0]
        assert count == 0

def test_embedding_generation_rebuilds_missing_vectors(db, monkeypatch):
    vector_store.invalidate_embedding_cache()
    generated = []

    def fake_embed_texts(texts, batch_size=32):
        generated.extend(texts)
        return np.asarray([[0.6, 0.8] for _ in texts], dtype="float32")

    monkeypatch.setattr(vector_store, "embed_texts", fake_embed_texts)

    with connection() as conn:
        doc_id, _ = ingest_document(
            conn, url="local://generate", title="New title",
            content="This document contains enough meaningful content for indexing.",
        )

        result = vector_store.generate_embeddings(conn)

        assert result["embedded"] == 1
        assert len(generated) == 1

        row = conn.execute(
            "SELECT vector FROM embeddings WHERE document_id=?", (doc_id,)
        ).fetchone()

        stored = np.frombuffer(row["vector"], dtype="float32")
        assert stored == pytest.approx([0.6, 0.8])
