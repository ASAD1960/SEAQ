"""Reproducible evaluation of Systems A-E (SRS section 10).

Usage:
    python -m scripts.evaluate                    # systems A-E on data/eval/queries.json
    python -m scripts.evaluate --sweep            # also sweep hybrid weights (RQ3)
    python -m scripts.evaluate --queries my.json  # your own judged queries
Results are written to data/eval/results/. Systems needing embeddings are skipped if unavailable.
"""
import argparse
import csv
import json
import statistics
import time

from app.config import BASE_DIR
from app.db import connection, init_db
from app.evaluation import ndcg_at_k, precision_at_k, recall_at_k, reciprocal_rank
from app.search.engine import rank
from app.semantic.embedder import SemanticUnavailable

SYSTEMS = {
    "A_tfidf": ("tfidf", None),
    "B_bm25": ("keyword", None),
    "C_semantic": ("semantic", None),
    "D_hybrid": ("hybrid", {"alpha": 0.5, "beta": 0.5}),
    "E_hybrid_pagerank": ("hybrid_pagerank", {"alpha": 0.45, "beta": 0.45, "gamma": 0.10}),
}


def run_system(conn, queries, id_to_url, mode, weights, k=10):
    rows, latencies = [], []
    for q in queries:
        t0 = time.perf_counter()
        ranked = [id_to_url[d] for d, _, _ in rank(conn, q["query"], mode, weights)]
        latencies.append((time.perf_counter() - t0) * 1000)
        rel = q["relevant"]
        rows.append((precision_at_k(ranked, rel, k), recall_at_k(ranked, rel, k), reciprocal_rank(ranked, rel), ndcg_at_k(ranked, rel, k)))
    mean = lambda i: statistics.mean(r[i] for r in rows)
    return {"P@10": mean(0), "R@10": mean(1), "MRR": mean(2), "nDCG@10": mean(3),
            "latency_ms_median": statistics.median(latencies), "latency_ms_mean": statistics.mean(latencies)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--queries", default=str(BASE_DIR / "data" / "eval" / "queries.json"))
    ap.add_argument("--sweep", action="store_true")
    a = ap.parse_args()
    init_db()
    queries = json.load(open(a.queries, encoding="utf-8"))["queries"]
    out_dir = BASE_DIR / "data" / "eval" / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    with connection() as conn:
        id_to_url = {r["id"]: r["url"] for r in conn.execute("SELECT id, url FROM documents")}
        n_docs = len(id_to_url)
        results = {}
        for name, (mode, weights) in SYSTEMS.items():
            try:
                results[name] = run_system(conn, queries, id_to_url, mode, weights)
            except SemanticUnavailable as exc:
                print(f"[skip] {name}: {exc}")
        sweep = {}
        if a.sweep:
            for i in range(0, 11):
                alpha = i / 10
                try:
                    sweep[alpha] = run_system(conn, queries, id_to_url, "hybrid", {"alpha": alpha, "beta": round(1 - alpha, 2)})
                except SemanticUnavailable:
                    break

    header = ["system", "P@10", "R@10", "MRR", "nDCG@10", "latency_ms_median", "latency_ms_mean"]
    with open(out_dir / "systems.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(header)
        for name, m in results.items():
            w.writerow([name] + [round(m[h], 4) for h in header[1:]])
    lines = [f"Documents: {n_docs}  Queries: {len(queries)}", "", "| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + name + " | " + " | ".join(f"{m[h]:.3f}" for h in header[1:]) + " |" for name, m in results.items()]
    if sweep:
        lines += ["", "Weight sweep (hybrid, alpha=lexical, beta=1-alpha)", "", "| alpha | MRR | nDCG@10 | P@10 |", "|---|---|---|---|"]
        lines += [f"| {al:.1f} | {m['MRR']:.3f} | {m['nDCG@10']:.3f} | {m['P@10']:.3f} |" for al, m in sweep.items()]
    report = "\n".join(lines)
    (out_dir / "report.md").write_text(report, encoding="utf-8")
    print(report)
    print(f"\nSaved to {out_dir}")


if __name__ == "__main__":
    main()
