# Evaluation procedure (RQ1 to RQ4)

1. **Corpus.** Crawl a permitted site (`python -m scripts.crawl ...`) or load open-licensed documents. Record corpus size and sources.
2. **Queries.** Write 30 to 50 queries that real users might ask, including paraphrases that share few words with the answer.
3. **Judgments.** For each query, grade relevance 0 to 3 for the top results pooled from all systems. Ideally two people judge independently.
   Store in the format of `data/eval/queries.json` (`relevant: {url: grade}`).
4. **Embeddings.** `python -m scripts.build_index --embeddings`.
5. **Run.** `python -m scripts.evaluate --queries your.json --sweep` writes `data/eval/results/systems.csv` and `report.md`.
6. **Report** P@10, R@10, MRR, nDCG@10 and latency per system (A to E); show the weight sweep for RQ3; time `build_index` for throughput.
7. **Analyse honestly.** Report cases where hybrid does not help. With few queries, avoid claims of significance; consider a paired test.

The bundled 7-query set is a smoke test only.
