# Architecture

```
Browser (Next.js) -> FastAPI -> search.engine.rank()
                                  |-- keyword: ranking.lexical.bm25_scores   <- indexing.inverted_index (SQLite postings)
                                  |-- tfidf:   ranking.lexical.tfidf_scores
                                  |-- semantic: semantic.vector_store (NumPy cosine over stored embeddings)
                                  '-- hybrid:  ranking.fusion.fuse(min-max(BM25), min-max(cosine) [, min-max(PageRank)])

Crawl pipeline: url_manager -> crawler (robots, rate limit, SSRF guard) -> extractor -> pipeline.ingest_document
                -> duplicate check -> inverted index; link graph -> pagerank
```

## Requirement traceability

| SRS | Implementation |
|---|---|
| FR-01, FR-13 | `frontend/`, `api/search.py`, `search/engine.py` |
| FR-02 | `crawler/url_manager.py`, `api/admin.py` (`/seeds`, `/urls`) |
| FR-03 | `crawler/crawler.py`, `crawler/robots.py` |
| FR-04 | `crawler/extractor.py` |
| FR-05 | `db.py`, `pipeline.py` |
| FR-06 | `processing/text.py` |
| FR-07 | `indexing/inverted_index.py` |
| FR-08, FR-09 | `ranking/lexical.py` |
| FR-10 | `ranking/pagerank.py` |
| FR-11 | `semantic/` |
| FR-12 | `ranking/fusion.py`, `search/engine.py` |
| FR-14, FR-15 | `analytics.py`, `api/admin.py`, `frontend/app/admin` |
| FR-16 | typed errors -> HTTP 400/401/503; crawler logs failures to `crawl_logs` |
| NFR-08 | token-protected admin, input validation, parameterised SQL, private-IP blocking, redirect re-check |
| §10 | `evaluation.py`, `scripts/evaluate.py` |

## Design decisions

- **Index in SQLite.** Postings live in `terms`/`postings`; queries touch only the rows for query terms, never full documents.
- **Hybrid candidates.** Lexical top-N and semantic top-N are merged; BM25 and cosine are then computed for every candidate, so a
  document found by one signal is not unfairly scored 0 by the other. Signals are min-max normalised before weighting.
- **Titles weighted** by repeating the title in the indexed text.
- **Semantic is optional.** Lexical search works with no ML dependency. Exact NumPy cosine suits a local corpus; swap in FAISS
  inside `semantic_scores` if the corpus grows large.
- **Known limits.** No phrase search yet; documents are embedded whole (first 2000 chars), not chunked; crawl runs single-threaded.
