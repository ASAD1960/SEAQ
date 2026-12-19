"""Central configuration. SEAQ_* environment variables are preferred; legacy ATLAS_* variables remain supported."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]


def _env(name: str, default=None):
    """Prefer SEAQ_* settings while supporting legacy ATLAS_* variables."""
    legacy_name = "ATLAS_" + name.removeprefix("SEAQ_")
    return os.getenv(name, os.getenv(legacy_name, default))


def _list(name: str) -> list[str]:
    return [x.strip().lower() for x in _env(name, "").split(",") if x.strip()]


@dataclass
class Settings:
    # Storage
    data_dir: Path = Path(_env("SEAQ_DATA_DIR", BASE_DIR / "data"))
    db_path: Path = Path(_env("SEAQ_DB_PATH", Path(_env("SEAQ_DATA_DIR", BASE_DIR / "data")) / "atlassearch.db"))

    # Crawler (FR-03, NFR-09)
    user_agent: str = _env("SEAQ_USER_AGENT", "SEAQBot/1.0")
    crawl_delay: float = float(_env("SEAQ_CRAWL_DELAY", "1.5"))
    crawl_max_pages: int = int(_env("SEAQ_CRAWL_MAX_PAGES", "100"))
    crawl_max_depth: int = int(_env("SEAQ_CRAWL_MAX_DEPTH", "2"))
    crawl_timeout: float = float(_env("SEAQ_CRAWL_TIMEOUT", "10"))
    crawl_max_bytes: int = int(_env("SEAQ_CRAWL_MAX_BYTES", str(2_000_000)))
    allowed_domains: list[str] = field(default_factory=lambda: _list("SEAQ_ALLOWED_DOMAINS"))
    allowed_content_types: tuple[str, ...] = ("text/html", "application/xhtml+xml")

    # Text processing (FR-06)
    remove_stopwords: bool = True
    use_stemming: bool = True

    # Ranking (FR-09, FR-12)
    bm25_k1: float = float(_env("SEAQ_BM25_K1", "1.5"))
    bm25_b: float = float(_env("SEAQ_BM25_B", "0.75"))
    weight_alpha: float = float(_env("SEAQ_WEIGHT_ALPHA", "0.5"))   # lexical
    weight_beta: float = float(_env("SEAQ_WEIGHT_BETA", "0.4"))     # semantic
    weight_gamma: float = float(_env("SEAQ_WEIGHT_GAMMA", "0.1"))   # pagerank
    candidate_depth: int = int(_env("SEAQ_CANDIDATE_DEPTH", "200"))
    pagerank_damping: float = 0.85

    # Semantic search (FR-11)
    embedding_model: str = _env("SEAQ_EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
    embedding_max_chars: int = 2000

    # Security (NFR-08)
    admin_token: str = _env("SEAQ_ADMIN_TOKEN", "change-me")
    cors_origins: list[str] = field(
        default_factory=lambda: _env("SEAQ_CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",")
    )


settings = Settings()
