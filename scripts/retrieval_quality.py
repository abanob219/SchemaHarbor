"""Compare SchemaHarbor scanned TF-IDF and SQLite FTS5 BM25 on synthetic queries.

The generator contains seven repeated ticket templates. Labels are assigned from
the title prefix before ranking; two independently written queries per label give
a small, easy-to-audit probe, not production or generalization evidence. Seven
paraphrases separately probe lexical mismatch.
"""
import argparse
import json
import platform
import re
import sqlite3
import statistics
import tempfile
import time
from pathlib import Path

from schemaharbor.access import Principal
from schemaharbor.demo import seed
from schemaharbor.retrieval import reference, vectorize
from schemaharbor.store import Store

QUERIES = [
    ("gateway packet loss", "Gateway offline"),
    ("uplink timeout", "Gateway offline"),
    ("fan temperature warning", "Cooling system warning"),
    ("cooling vibration", "Cooling system warning"),
    ("disk capacity exceeded", "Storage capacity alert"),
    ("database storage capacity", "Storage capacity alert"),
    ("sensor battery depleted", "Sensor battery depleted"),
    ("wireless telemetry gap", "Sensor battery depleted"),
    ("login expired", "Authentication error"),
    ("authentication session configuration", "Authentication error"),
    ("slow API queue", "Latency regression"),
    ("network latency regression", "Latency regression"),
    ("backup snapshot", "Backup job failed"),
    ("expired database backup", "Backup job failed"),
]
PARAPHRASES = [
    ("router stopped responding", "Gateway offline"),
    ("cooling unit is overheating", "Cooling system warning"),
    ("filesystem nearly full", "Storage capacity alert"),
    ("wireless device no longer reporting", "Sensor battery depleted"),
    ("sign in credentials rejected", "Authentication error"),
    ("endpoint response time increased", "Latency regression"),
    ("nightly recovery copy missing", "Backup job failed"),
]
K = 5


def metrics(ids, target, labels, k=K):
    relevant = [labels[i] == target for i in ids[:k]]
    p = sum(relevant) / k
    rr = next((1 / rank for rank, value in enumerate(relevant, 1) if value), 0.0)
    return p, rr


def benchmark(n=700, repeats=3):
    if not 7 <= n <= 5000 or not 1 <= repeats <= 15:
        raise ValueError("Use 7–5000 rows and 1–15 repeats")
    with tempfile.TemporaryDirectory() as folder:
        store = Store(Path(folder) / "quality.db")
        seed(store, n)
        p = Principal("demo", "quality", "reader")
        # Stable IDs are positions in title order, not randomly generated UUIDs.
        rows = sorted((r["data"] for r in store.search_rows(p, "tickets")),
                      key=lambda r: r["title"])
    labels = [r["title"].split(" · ")[0] for r in rows]
    texts = [r["title"] + " " + r["description"] for r in rows]
    with sqlite3.connect(":memory:") as db:
        start = time.perf_counter()
        db.execute("CREATE VIRTUAL TABLE ticket_index USING fts5(text)")
        db.executemany("INSERT INTO ticket_index(rowid,text) VALUES(?,?)",
                       ((i + 1, text) for i, text in enumerate(texts)))
        db.commit()
        index_time = (time.perf_counter() - start) * 1000
        cases = []
        probes = [("direct", q, t) for q, t in QUERIES] + [("paraphrase", q, t) for q, t in PARAPHRASES]
        for query_set, query, target in probes:
            # FTS input is made of plain words ORed together; tokenization is
            # deliberately comparable to the hash vectorizer's English words.
            expr = " OR ".join(re.findall(r"[a-z0-9]+", query.lower()))
            measurements = {}
            for engine in ("hashed_tfidf", "sqlite_fts5_bm25"):
                times = []
                for _ in range(repeats):
                    t = time.perf_counter()
                    if engine == "hashed_tfidf":
                        *vecs, q = vectorize([*texts, query])
                        ids = [i for i, _ in reference(vecs, q, K)]
                    else:
                        ids = [i - 1 for (i,) in db.execute(
                            "SELECT rowid FROM ticket_index WHERE ticket_index MATCH ? "
                            "ORDER BY bm25(ticket_index),rowid LIMIT ?", (expr, K))]
                    times.append((time.perf_counter() - t) * 1000)
                precision, reciprocal_rank = metrics(ids, target, labels)
                measurements[engine] = {
                    "precision_at_5": precision, "reciprocal_rank_at_5": reciprocal_rank,
                    "median_query_ms": round(statistics.median(times), 4),
                    "top5_labels": [labels[i] for i in ids],
                }
            cases.append({"query_set": query_set, "query": query, "target": target, **measurements})
    def summarize(cases):
        summary = {}
        for engine in ("hashed_tfidf", "sqlite_fts5_bm25"):
            summary[engine] = {
                "mean_precision_at_5": round(statistics.mean(c[engine]["precision_at_5"] for c in cases), 4),
                "mrr_at_5": round(statistics.mean(c[engine]["reciprocal_rank_at_5"] for c in cases), 4),
                "median_of_query_medians_ms": round(statistics.median(c[engine]["median_query_ms"] for c in cases), 4),
            }
        return summary
    return {
        "dataset": "Synthetic maintenance tickets: 7 repeated templates, fixed generator seed 42",
        "tickets": n, "queries": len(cases), "k": K, "repeats_per_query": repeats,
        "environment": {"python": platform.python_version(), "sqlite": sqlite3.sqlite_version, "os": platform.system(), "machine": platform.machine()},
        "fts5_in_memory_index_build_ms": round(index_time, 4),
        "method": "Both rank identical title/description text; TF-IDF recomputes vectors and scans on each query, FTS5 uses a prebuilt in-memory lexical BM25 index. Query times exclude DB extraction for both. Synthetic template labels are exact; one label per query. Stable tie ordering is title order. No native/vector/LLM or production speedup claim.",
        "summary": summarize(cases), "by_query_set": {group: summarize([c for c in cases if c["query_set"] == group]) for group in ("direct", "paraphrase")}, "cases": cases,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--rows", type=int, default=700)
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--out", type=Path, help="Optional JSON output path")
    args = ap.parse_args()
    try:
        result = benchmark(args.rows, args.repeats)
    except sqlite3.OperationalError as exc:
        ap.exit(1, f"SQLite FTS5 is required for this benchmark: {exc}\n")
    output = json.dumps(result, indent=2) + "\n"
    if args.out:
        args.out.write_text(output)
    print(output, end="")


if __name__ == "__main__":
    main()
