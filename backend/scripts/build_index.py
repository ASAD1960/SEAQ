"""Rebuild index, PageRank and (optionally) embeddings.  Usage: python -m scripts.build_index [--embeddings]"""
import argparse

from app.db import connection, init_db
from app.indexing.inverted_index import rebuild_index
from app.ranking.pagerank import recompute_pagerank


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--embeddings", action="store_true", help="also generate semantic embeddings (needs requirements-semantic.txt)")
    a = ap.parse_args()
    init_db()
    with connection() as conn:
        print("index   :", rebuild_index(conn))
        print("pagerank:", recompute_pagerank(conn))
        if a.embeddings:
            from app.semantic.vector_store import generate_embeddings

            print("embed   :", generate_embeddings(conn))


if __name__ == "__main__":
    main()
