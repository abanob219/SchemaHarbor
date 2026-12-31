import sqlite3
import unittest

from scripts.retrieval_quality import benchmark, metrics


class RetrievalQualityTests(unittest.TestCase):
    def test_precision_penalizes_missing_results_and_rr_uses_first_relevant(self):
        self.assertEqual(metrics([2, 0, 1], "A", ["A", "A", "B"]), (0.4, 0.5))
        self.assertEqual(metrics([], "A", ["A"]), (0.0, 0.0))

    def test_report_records_direct_and_paraphrase_probes(self):
        with sqlite3.connect(":memory:") as db:
            try:
                db.execute("CREATE VIRTUAL TABLE probe USING fts5(text)")
            except sqlite3.OperationalError:
                self.skipTest("SQLite built without FTS5")
        result = benchmark(n=35, repeats=1)
        self.assertEqual(result["queries"], 21)
        self.assertEqual(set(result["by_query_set"]), {"direct", "paraphrase"})
        self.assertEqual(result["k"], 5)
        for engine in ("hashed_tfidf", "sqlite_fts5_bm25"):
            self.assertEqual(result["by_query_set"]["direct"][engine]["mean_precision_at_5"], 1.0)
            for row in result["cases"]:
                self.assertGreaterEqual(row[engine]["precision_at_5"], 0)
                self.assertLessEqual(row[engine]["precision_at_5"], 1)
                self.assertGreaterEqual(row[engine]["median_query_ms"], 0)
