"""Token-protected administration endpoints (FR-15, NFR-08)."""
from __future__ import annotations

import secrets

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field

from app.analytics import system_stats
from app.config import settings
from app.crawler.controller import controller
from app.crawler.url_manager import add_urls
from app.db import connection
from app.indexing.inverted_index import rebuild_index
from app.ranking.pagerank import recompute_pagerank
from app.semantic.embedder import SemanticUnavailable


def require_admin(x_admin_token: str = Header(default="")):
    if not secrets.compare_digest(x_admin_token.encode(), settings.admin_token.encode()):
        raise HTTPException(status_code=401, detail="Invalid or missing admin token")


router = APIRouter(prefix="/api/admin", tags=["admin"], dependencies=[Depends(require_admin)])


class SeedRequest(BaseModel):
    urls: list[str] = Field(min_length=1, max_length=100)


class CrawlRequest(BaseModel):
    max_pages: int | None = Field(default=None, ge=1, le=5000)


@router.get("/stats")
def stats():
    with connection() as conn:
        return system_stats(conn)


@router.post("/seeds")
def add_seeds(req: SeedRequest):
    with connection() as conn:
        return add_urls(conn, req.urls, depth=0)


@router.get("/urls")
def list_urls(status: str | None = None, limit: int = 100):
    limit = max(1, min(limit, 500))
    with connection() as conn:
        if status:
            rows = conn.execute("SELECT url, status, depth, domain, last_attempted_at FROM urls WHERE status=? ORDER BY id DESC LIMIT ?", (status, limit))
        else:
            rows = conn.execute("SELECT url, status, depth, domain, last_attempted_at FROM urls ORDER BY id DESC LIMIT ?", (limit,))
        return {"urls": [dict(r) for r in rows]}


@router.get("/failures")
def failures(limit: int = 100):
    limit = max(1, min(limit, 500))
    with connection() as conn:
        rows = conn.execute("SELECT url, status_code, result, error_message, created_at FROM crawl_logs WHERE result NOT LIKE 'ok%' ORDER BY id DESC LIMIT ?", (limit,))
        return {"failures": [dict(r) for r in rows]}


@router.post("/crawl/start")
def crawl_start(req: CrawlRequest | None = None):
    if not controller.start(req.max_pages if req else None):
        raise HTTPException(status_code=409, detail="A crawl is already running")
    return controller.status()


@router.post("/crawl/pause")
def crawl_pause():
    controller.pause()
    return controller.status()


@router.post("/crawl/resume")
def crawl_resume():
    controller.resume()
    return controller.status()


@router.post("/crawl/stop")
def crawl_stop():
    controller.stop()
    return controller.status()


@router.get("/crawl/status")
def crawl_status():
    return controller.status()


@router.post("/index/rebuild")
def index_rebuild():
    with connection() as conn:
        return rebuild_index(conn)


@router.post("/pagerank")
def pagerank_recalc():
    with connection() as conn:
        return recompute_pagerank(conn)


@router.post("/embeddings")
def embeddings_generate():
    from app.semantic.vector_store import generate_embeddings

    try:
        with connection() as conn:
            return generate_embeddings(conn)
    except SemanticUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
