"""Load the bundled sample corpus, index it and compute PageRank.  Usage: python -m scripts.seed_sample_data"""
import json

from app.config import BASE_DIR
from app.db import connection, init_db
from app.pipeline import add_links, ingest_document
from app.ranking.pagerank import recompute_pagerank


def main() -> None:
    init_db()
    docs = json.loads((BASE_DIR / "data" / "sample_docs.json").read_text(encoding="utf-8"))
    with connection() as conn:
        for d in docs:
            ingest_document(conn, url=d["url"], title=d["title"], content=d["content"], description=d.get("description", ""))
            add_links(conn, d["url"], d.get("links", []))
        info = recompute_pagerank(conn)
    print(f"Loaded {len(docs)} sample documents. Link graph: {info}")


if __name__ == "__main__":
    main()
