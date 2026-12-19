from fastapi.testclient import TestClient

from app.config import settings
from app.db import connection
from app.main import app
from app.pipeline import ingest_document
from app.ranking.pagerank import recompute_pagerank
from app.search.engine import InvalidQuery, SearchParams, search

import pytest


def test_duplicate_content_not_indexed_twice(loaded):
    with connection() as conn:
        _, status = ingest_document(conn, url="local://copy", title="Copy", content="Sourdough bread needs flour water salt and a long fermentation in a warm kitchen.")
        assert status == "duplicate"


def test_empty_content_not_indexed(db):
    with connection() as conn:
        assert ingest_document(conn, url="local://e", title="t", content="hi")[1] == "empty"


def test_reingest_updates_without_duplicating_postings(loaded):
    with connection() as conn:
        ingest_document(conn, url="local://c", title="Baking bread", content="Sourdough bread needs flour water salt and a long fermentation in a warm kitchen. Updated.")
        assert conn.execute("SELECT COUNT(*) FROM document_statistics").fetchone()[0] == 3


def test_search_filters_and_pagination(loaded):
    with connection() as conn:
        res = search(conn, SearchParams("electricity costs", page_size=1))
        assert res["total"] == 2 and len(res["results"]) == 1
        assert search(conn, SearchParams("electricity costs", domain="nonexistent.org"))["total"] == 0
        with pytest.raises(InvalidQuery):
            search(conn, SearchParams("   "))


def test_pagerank_stored(loaded):
    with connection() as conn:
        assert recompute_pagerank(conn)["edges"] == 2
        assert conn.execute("SELECT SUM(pagerank_score) FROM document_statistics").fetchone()[0] == pytest.approx(1.0)


def test_api_search_and_errors(loaded):
    with TestClient(app) as client:
        r = client.get("/api/search", params={"q": "renewable electricity"})
        assert r.status_code == 200 and r.json()["results"][0]["url"] == "local://a"
        assert client.get("/api/search", params={"q": "  "}).status_code == 400
        assert client.get("/api/search", params={"q": "x", "mode": "bogus"}).status_code == 400
        assert client.get("/api/search", params={"q": "x", "page": 0}).status_code == 422
        assert client.get("/api/documents/9999").status_code == 404
        assert client.get("/api/health").json()["indexed_documents"] == 3


def test_admin_requires_token_and_works(loaded):
    with TestClient(app) as client:
        assert client.get("/api/admin/stats").status_code == 401
        h = {"X-Admin-Token": settings.admin_token}
        assert client.get("/api/admin/stats", headers=h).status_code == 200
        assert client.post("/api/admin/seeds", headers=h, json={"urls": ["https://e.org", "bad"]}).json()["added"] == 1
        assert client.post("/api/admin/index/rebuild", headers=h).json()["documents"] == 3
        assert client.post("/api/admin/pagerank", headers=h).status_code == 200

def test_reingest_as_duplicate_removes_old_index(loaded):
    with connection() as conn:
        doc_id = conn.execute("SELECT id FROM documents WHERE url=?", ("local://a",)).fetchone()["id"]
        _, status = ingest_document(conn, url="local://a", title="Fossil fuels", content="Coal plants burn fuel and electricity costs depend on volatile fuel prices in markets.")
        assert status == "duplicate"
        assert conn.execute("SELECT COUNT(*) FROM postings WHERE document_id=?", (doc_id,)).fetchone()[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM document_statistics WHERE document_id=?", (doc_id,)).fetchone()[0] == 0


def test_reingest_as_empty_removes_old_index(loaded):
    with connection() as conn:
        doc_id = conn.execute("SELECT id FROM documents WHERE url=?", ("local://a",)).fetchone()["id"]
        _, status = ingest_document(conn, url="local://a", title="Renewable energy", content="hi")
        assert status == "empty"
        assert conn.execute("SELECT COUNT(*) FROM postings WHERE document_id=?", (doc_id,)).fetchone()[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM document_statistics WHERE document_id=?", (doc_id,)).fetchone()[0] == 0
