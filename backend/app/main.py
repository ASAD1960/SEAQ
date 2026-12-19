"""SEAQ API entry point. Run: uvicorn app.main:app --reload"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import admin, search
from app.config import settings
from app.db import init_db

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("seaq")


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    if settings.admin_token == "change-me":
        log.warning("SEAQ_ADMIN_TOKEN is the default value. Set a strong token before exposing the admin API.")
    yield


app = FastAPI(title="SEAQ", version="1.0.0", description="Independent hybrid search engine", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_methods=["GET", "POST"], allow_headers=["*"])
app.include_router(search.router)
app.include_router(admin.router)
