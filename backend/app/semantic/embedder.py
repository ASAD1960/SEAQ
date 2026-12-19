"""Local sentence-embedding model (FR-11). Loaded lazily so lexical search works without it."""
from __future__ import annotations

from app.config import settings


class SemanticUnavailable(RuntimeError):
    """Raised when semantic search cannot run (missing package, model, or embeddings)."""


_model = None


def get_model():
    global _model
    if _model is None:
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:
            raise SemanticUnavailable("sentence-transformers is not installed. Run: pip install -r requirements-semantic.txt") from exc
        try:
            _model = SentenceTransformer(settings.embedding_model)
        except Exception as exc:  # noqa: BLE001 - model download/load problems vary widely
            raise SemanticUnavailable(f"Could not load embedding model '{settings.embedding_model}': {exc}") from exc
    return _model


def embed_texts(texts: list[str], batch_size: int = 32):
    import numpy as np

    vectors = get_model().encode(texts, batch_size=batch_size, normalize_embeddings=True, show_progress_bar=False)
    return np.asarray(vectors, dtype="float32")


def embed_query(query: str):
    return embed_texts([query])[0]
