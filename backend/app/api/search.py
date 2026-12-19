"""Public search endpoints (FR-01, FR-13)."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from app.analytics import log_search
from app.db import connection
from app.search.engine import MODES, InvalidQuery, SearchParams, search
from app.semantic.embedder import SemanticUnavailable

router = APIRouter(prefix="/api", tags=["search"])


@router.get("/health")
def health():
    with connection() as conn:
        n = conn.execute("SELECT COUNT(*) FROM document_statistics").fetchone()[0]
    return {"status": "ok", "indexed_documents": n}


@router.get("/modes")
def modes():
    return {"modes": list(MODES)}


@router.get("/search")
def search_endpoint(
    q: str = Query(..., max_length=300),
    mode: str = Query("keyword"),
    page: int = Query(1, ge=1, le=1000),
    page_size: int = Query(10, ge=1, le=50),
    domain: str | None = Query(None, max_length=255),
    date_from: str | None = Query(None, pattern=r"^\d{4}-\d{2}-\d{2}$"),
    date_to: str | None = Query(None, pattern=r"^\d{4}-\d{2}-\d{2}$"),
):
    try:
        with connection() as conn:
            result = search(conn, SearchParams(q, mode, page, page_size, domain, date_from, date_to))
            log_search(conn, result["query"], result["mode"], result["total"], result["took_ms"])
            return result
    except InvalidQuery as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except SemanticUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/domains")
def domains():
    with connection() as conn:
        rows = conn.execute("SELECT domain, COUNT(*) AS n FROM documents WHERE status='indexed' GROUP BY domain ORDER BY n DESC").fetchall()
    return {"domains": [dict(r) for r in rows]}


@router.get("/documents/{doc_id}")
def document(doc_id: int):
    with connection() as conn:
        row = conn.execute(
            "SELECT id, url, title, description, content, domain, published_at, crawled_at, status FROM documents WHERE id=?", (doc_id,)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Document not found")
    return dict(row)
