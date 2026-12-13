"""The hosted pipeline against a real Postgres. Skipped unless STELLENPILOT_TEST_DSN points at a throwaway database."""
import os
import unittest
from datetime import date, timedelta

from stellenpilot.hosted.regions import place

DSN = os.environ.get("STELLENPILOT_TEST_DSN")
try:
    import psycopg  # noqa: F401
except ImportError:
    psycopg = None

DAY = date(2026, 12, 13)
PLAN = {"cities": ["Berlin"], "keywords": ["Data"]}
LONG = "Python SQL dbt " * 20


def _job(title, company, location="Berlin", desc=LONG):
    return {"title": title, "company": company, "location": location, "remote": False,
            "url": f"https://x.test/{company}", "posted_at": "", "description": desc}


class PlaceTests(unittest.TestCase):
    def test_cities_states_remote(self):
        self.assertEqual(place("10115 Berlin, Germany", False), ("Berlin", "Berlin"))
        self.assertEqual(place("München", False)[1], "Bavaria")
        self.assertEqual(place("Somewhere, Nordrhein-Westfalen", False), (None, "North Rhine-Westphalia"))
        self.assertEqual(place("", True)[0], "Remote")
        self.assertEqual(place("Paris", False), (None, None))


@unittest.skipUnless(DSN and psycopg, "set STELLENPILOT_TEST_DSN and install the hosted extra")
class HostedPipelineTests(unittest.TestCase):
    def setUp(self):
        from stellenpilot.hosted import pipeline
        self.p = pipeline
        self.conn = pipeline.connect(DSN)
        self.conn.execute("TRUNCATE pipeline_runs, stage_runs, raw_jobs, source_health, jobs, region_stats, alerts RESTART IDENTITY")

    def tearDown(self):
        self.conn.close()

    def _run(self, fetchers, day=DAY):
        rid = self.p.run(self.conn, fetchers, PLAN, day, sleep=lambda s: None)
        return self.conn.execute("SELECT status FROM pipeline_runs WHERE id = %s", (rid,)).fetchone()[0]

    def _alerts(self):
        return [k for (k,) in self.conn.execute("SELECT kind FROM alerts ORDER BY id")]

    def test_rerun_same_day_adds_no_duplicates(self):
        fetchers = {"a": lambda s: [_job("Data Engineer", "Acme"), _job("Analyst", "Beta")]}
        self.assertEqual(self._run(fetchers), "ok")
        self._run(fetchers)
        self.assertEqual(self.conn.execute("SELECT count(*) FROM jobs").fetchone()[0], 2)
        self.assertEqual(self.conn.execute("SELECT count(*) FROM raw_jobs").fetchone()[0], 2)
        self.assertEqual(self.conn.execute("SELECT count(*) FROM region_stats WHERE day = %s", (DAY,)).fetchone()[0], 2)

    def test_same_ad_on_two_boards_merges_sources(self):
        self._run({"a": lambda s: [_job("Data Engineer (m/w/d)", "Acme GmbH", desc="short")],
                   "b": lambda s: [_job("Data Engineer", "Acme", desc=LONG)]})
        rows = self.conn.execute("SELECT sources, description FROM jobs").fetchall()
        self.assertEqual(len(rows), 1)
        self.assertEqual(sorted(rows[0][0]), ["a", "b"])
        self.assertEqual(rows[0][1], LONG)

    def test_broken_source_gives_partial_run_and_alert(self):
        def broken(s):
            raise ConnectionError("down")
        self.assertEqual(self._run({"ok": lambda s: [_job("Data Engineer", "Acme")], "bad": broken}), "partial")
        self.assertIn("source_failed", self._alerts())

    def test_drop_against_weekly_average(self):
        many = [_job(f"Role {i}", f"Co {i}") for i in range(10)]
        for back in range(1, 4):
            self._run({"a": lambda s: many}, DAY - timedelta(days=back))
        self.conn.execute("TRUNCATE alerts")
        self._run({"a": lambda s: many[:3]})
        self.assertEqual(self._alerts(), ["source_drop"])

    def test_region_stats_counts(self):
        self._run({"a": lambda s: [_job("A", "X"), _job("B", "Y", "Munich"), _job("C", "Z", "Augsburg")]})
        stats = {(s, c): (o, n) for s, c, o, n in self.conn.execute(
            "SELECT state, city, open_jobs, new_jobs FROM region_stats WHERE day = %s", (DAY,))}
        self.assertEqual(stats[("Bavaria", "")], (2, 2))
        self.assertEqual(stats[("Bavaria", "Munich")], (1, 1))
        self.assertEqual(stats[("Berlin", "Berlin")], (1, 1))


if __name__ == "__main__":
    unittest.main()
