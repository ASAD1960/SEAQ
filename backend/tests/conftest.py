import pytest

from app.config import settings
from app.db import connection, init_db
from app.pipeline import add_links, ingest_document


@pytest.fixture
def db(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "db_path", tmp_path / "test.db")
    init_db()
    return tmp_path


DOCS = [
    ("local://a", "Renewable energy", "Solar and wind power lower electricity costs for households and businesses everywhere."),
    ("local://b", "Fossil fuels", "Coal plants burn fuel and electricity costs depend on volatile fuel prices in markets."),
    ("local://c", "Baking bread", "Sourdough bread needs flour water salt and a long fermentation in a warm kitchen."),
]


@pytest.fixture
def loaded(db):
    with connection() as conn:
        for url, title, content in DOCS:
            ingest_document(conn, url=url, title=title, content=content)
        add_links(conn, "local://a", ["local://b"])
        add_links(conn, "local://b", ["local://a"])
    return db
