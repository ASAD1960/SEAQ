"""Text normalisation and tokenisation (FR-06). Used identically at index and query time."""
from __future__ import annotations

import re
import unicodedata

from app.config import settings

STOP_WORDS = frozenset(
    """a about above after again against all am an and any are as at be because been before being below
    between both but by can could did do does doing down during each few for from further had has have having he her
    here hers him his how i if in into is it its itself just me more most my no nor not now of off on once only or
    other our ours out over own same she should so some such than that the their theirs them then there these they
    this those through to too under until up very was we were what when where which while who whom why will with
    would you your yours""".split()
)

_TOKEN_RE = re.compile(r"[a-z0-9]+")
_WS_RE = re.compile(r"\s+")


def normalize_text(text: str) -> str:
    """Unicode-normalise, lowercase, drop apostrophes and collapse whitespace."""
    text = unicodedata.normalize("NFKC", text or "").lower().replace("'", "").replace("\u2019", "")
    return _WS_RE.sub(" ", text).strip()


def light_stem(token: str) -> str:
    """Conservative plural stemmer (costs -> cost, policies -> policy)."""
    if len(token) <= 3 or token.isdigit():
        return token
    if token.endswith("sses"):
        return token[:-2]
    if token.endswith("ies") and len(token) > 4:
        return token[:-3] + "y"
    if token.endswith("s") and not token.endswith(("ss", "us", "is")):
        return token[:-1]
    return token


def tokenize(text: str, remove_stopwords: bool | None = None, stem: bool | None = None) -> list[str]:
    remove_stopwords = settings.remove_stopwords if remove_stopwords is None else remove_stopwords
    stem = settings.use_stemming if stem is None else stem
    tokens = _TOKEN_RE.findall(normalize_text(text))
    if remove_stopwords:
        tokens = [t for t in tokens if t not in STOP_WORDS]
    if stem:
        tokens = [light_stem(t) for t in tokens]
    return tokens
