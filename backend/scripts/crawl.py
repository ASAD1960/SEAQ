"""Crawl from the command line.  Usage: python -m scripts.crawl https://example.org --max-pages 50"""
import argparse

from app.crawler.crawler import Crawler
from app.crawler.url_manager import add_urls
from app.db import connection, init_db


def main() -> None:
    ap = argparse.ArgumentParser(description="SEAQ crawler")
    ap.add_argument("seeds", nargs="+")
    ap.add_argument("--max-pages", type=int, default=None)
    ap.add_argument("--max-depth", type=int, default=None)
    ap.add_argument("--delay", type=float, default=None)
    a = ap.parse_args()
    init_db()
    with connection() as conn:
        print(add_urls(conn, a.seeds, depth=0))
    n = Crawler(max_pages=a.max_pages, delay=a.delay, max_depth=a.max_depth, on_progress=lambda n: print(f"crawled {n}")).run()
    print(f"Finished. Pages stored: {n}")


if __name__ == "__main__":
    main()
