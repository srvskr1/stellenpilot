"""The hosted daily pipeline: fetch, clean, dedupe, enrich, aggregate, check. Postgres only.

Every stage is safe to run twice on the same day: raw rows are unique per source and content,
jobs are upserted on one key, and the day's region stats are replaced. So a failed run is fixed
by running it again.

    STELLENPILOT_DSN=postgresql://... python -m stellenpilot.hosted.pipeline
"""
from __future__ import annotations

import argparse
import hashlib
import json
import logging
import os
import time
from datetime import date, timedelta
from pathlib import Path

from .. import sources
from ..config import DEFAULTS, _merge
from ..http import friendly_error
from ..score import _mentioned
from ..text import ad_language, dedupe_key, required_german_level
from .regions import place

log = logging.getLogger("stellenpilot.hosted")

# What the platform searches each morning. Each target runs every source, so cities times
# keywords is the request budget: keep it small and widen it once source health looks good.
# ponytail: one fixed plan in code, move it to a table when recruiters or users can add cities.
PLAN = {
    "cities": ["Berlin", "Hamburg", "Munich", "Cologne", "Frankfurt", "Stuttgart", "Düsseldorf", "Leipzig",
               "Dortmund", "Essen", "Hanover", "Nuremberg", "Dresden", "Bremen"],
    "keywords": ["Werkstudent", "Praktikum", "Junior", "Data", "Software", "Engineer", "Analyst", "Marketing",
                 "Sales", "Finance", "Consultant", "Manager"],
}
SOURCES = ["arbeitsagentur", "arbeitnow", "adzuna", "theirstack", "jobicy", "remotive", "workingstudentjobs"]
RETRIES, DROP_ALERT, QUALITY_LIMIT = 3, 0.5, 0.3


class CrawlSettings:
    """What a source adapter expects from Settings, for one city of the plan."""

    profile: dict = {}

    def __init__(self, city: str, keywords: list[str], enabled: list[str]):
        self.cfg = _merge(DEFAULTS, {
            "search": {"city": city, "keywords": keywords, "radius_km": 30, "max_age_days": 3,
                       "include_remote": True, "exclude_title_words": []},
            "sources": {n: n in enabled for n in SOURCES},
            "watch": {"companies": [], "starter_list": False},
        })

    def __getitem__(self, key):
        return self.cfg[key]

    @staticmethod
    def secret(name: str) -> str | None:
        return os.environ.get(name, "").strip() or None


def connect(dsn: str):
    import psycopg  # only the hosted extra needs it
    conn = psycopg.connect(dsn, autocommit=True)
    conn.execute((Path(__file__).with_name("schema.sql")).read_text(encoding="utf-8"))
    return conn


def _hash(job: dict) -> str:
    return hashlib.sha256(json.dumps(job, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()


def _with_retries(fn, sleep=time.sleep):
    for attempt in range(RETRIES):
        try:
            return fn()
        except Exception:
            if attempt == RETRIES - 1:
                raise
            sleep(2 ** attempt)


class Run:
    def __init__(self, conn, day: date):
        self.conn, self.day, self.failed = conn, day, False
        self.id = conn.execute("INSERT INTO pipeline_runs (day) VALUES (%s) RETURNING id", (day,)).fetchone()[0]

    def stage(self, name: str, fn) -> int:
        self.conn.execute("INSERT INTO stage_runs (run_id, stage) VALUES (%s, %s)", (self.id, name))
        rows, error = 0, ""
        try:
            rows = fn() or 0
        except Exception as e:  # a broken stage is logged and the run carries on with the next one
            log.exception("stage %s failed", name)
            error, self.failed = f"{type(e).__name__}: {e}"[:500], True
        self.conn.execute("UPDATE stage_runs SET finished_at = now(), rows = %s, error = %s WHERE run_id = %s AND stage = %s",
                          (rows, error, self.id, name))
        return rows

    def alert(self, level: str, kind: str, message: str) -> None:
        log.warning("%s: %s", kind, message)
        self.conn.execute("INSERT INTO alerts (run_id, level, kind, message) VALUES (%s, %s, %s, %s)",
                          (self.id, level, kind, message))


def fetch(run: Run, fetchers: dict, plan: dict, sleep=time.sleep) -> int:
    stored = 0
    for name, fetch_fn in fetchers.items():
        t0, found, errors, last = time.monotonic(), 0, 0, ""
        for city in plan["cities"]:
            settings = CrawlSettings(city, plan["keywords"], [name])
            try:
                jobs = _with_retries(lambda: fetch_fn(settings), sleep)
            except Exception as e:
                errors, last = errors + 1, friendly_error(e)
                continue
            found += len(jobs)
            with run.conn.cursor() as cur:
                cur.executemany("INSERT INTO raw_jobs (run_id, source, target, hash, payload) VALUES (%s, %s, %s, %s, %s) "
                                "ON CONFLICT (source, hash) DO NOTHING",
                                [(run.id, name, city, _hash(j), json.dumps(j, ensure_ascii=False, default=str)) for j in jobs])
            stored += len(jobs)
        run.conn.execute("INSERT INTO source_health (run_id, day, source, jobs, errors, seconds, last_error) VALUES (%s, %s, %s, %s, %s, %s, %s)",
                         (run.id, run.day, name, found, errors, time.monotonic() - t0, last[:500]))
    return stored


def clean(run: Run) -> int:
    """Raw rows of this run into one row per real job, merging the same ad from several boards."""
    rows = run.conn.execute("SELECT source, payload FROM raw_jobs WHERE run_id = %s ORDER BY id", (run.id,)).fetchall()
    n = 0
    for source, j in rows:
        if not j.get("title") or not j.get("company"):
            continue
        city, state = place(j.get("location", ""), bool(j.get("remote")))
        key = f"{dedupe_key(j['company'], j['title'])}|{(city or '').lower()}"
        desc = j.get("description") or ""
        posted = j.get("posted_at") or None
        run.conn.execute("""
            INSERT INTO jobs (key, title, company, city, state, remote, job_type, url, description, posted_at, first_seen, last_seen, sources)
            VALUES (%(key)s, %(title)s, %(company)s, %(city)s, %(state)s, %(remote)s, %(type)s, %(url)s, %(desc)s, %(posted)s, %(day)s, %(day)s, ARRAY[%(src)s])
            ON CONFLICT (key) DO UPDATE SET
              last_seen = GREATEST(jobs.last_seen, EXCLUDED.last_seen),
              sources = ARRAY(SELECT DISTINCT unnest(jobs.sources || EXCLUDED.sources)),
              description = CASE WHEN length(EXCLUDED.description) > length(jobs.description) THEN EXCLUDED.description ELSE jobs.description END,
              url = CASE WHEN jobs.url = '' THEN EXCLUDED.url ELSE jobs.url END,
              state = COALESCE(jobs.state, EXCLUDED.state)""",
            {"key": key, "title": j["title"], "company": j["company"], "city": city, "state": state,
             "remote": bool(j.get("remote")), "type": j.get("job_type") or "", "url": j.get("url") or "",
             "desc": desc, "posted": posted, "day": run.day, "src": source})
        n += 1
    return n


def enrich(run: Run) -> int:
    """German level, ad language and named tools for jobs seen today. Embeddings come with scoring."""
    rows = run.conn.execute("SELECT key, title, description FROM jobs WHERE last_seen = %s", (run.day,)).fetchall()
    for key, title, desc in rows:
        text = f"{title}\n{desc}"
        run.conn.execute("UPDATE jobs SET german_level = %s, ad_language = %s, skills = %s WHERE key = %s",
                         (required_german_level(text), ad_language(text), sorted(_mentioned(text)), key))
    return len(rows)


def aggregate(run: Run, window_days: int = 30) -> int:
    """Per state and per city counts for the map. Open means seen in the last window_days."""
    since = run.day - timedelta(days=window_days)
    run.conn.execute("DELETE FROM region_stats WHERE day = %s", (run.day,))
    cur = run.conn.execute("""
        INSERT INTO region_stats (day, state, city, open_jobs, new_jobs, no_german, english_ads)
        SELECT %(day)s, state, COALESCE(city, ''), count(*),
               count(*) FILTER (WHERE first_seen = %(day)s),
               count(*) FILTER (WHERE german_level IS NULL),
               count(*) FILTER (WHERE ad_language = 'en')
        FROM jobs WHERE state IS NOT NULL AND last_seen >= %(since)s
        GROUP BY GROUPING SETS ((state, city), (state))
        ON CONFLICT DO NOTHING""", {"day": run.day, "since": since})
    return cur.rowcount


def check(run: Run, fetchers: dict) -> int:
    """Alerts for sources that broke or shrank, and for data that lost its city or text."""
    before = run.day - timedelta(days=7)
    for name in fetchers:
        row = run.conn.execute("SELECT jobs, errors, last_error FROM source_health WHERE run_id = %s AND source = %s",
                               (run.id, name)).fetchone()
        if not row:
            continue
        jobs, errors, last = row
        avg = run.conn.execute("SELECT avg(jobs) FROM source_health WHERE source = %s AND day >= %s AND day < %s",
                               (name, before, run.day)).fetchone()[0]
        if errors and not jobs:
            run.alert("error", "source_failed", f"{name} failed for every city: {last}")
        elif not jobs:
            run.alert("error", "source_empty", f"{name} returned 0 jobs")
        elif avg and jobs < float(avg) * DROP_ALERT:
            run.alert("warn", "source_drop", f"{name} returned {jobs} jobs, the 7 day average is {float(avg):.0f}")
    total, no_state, no_text = run.conn.execute(
        "SELECT count(*), count(*) FILTER (WHERE state IS NULL AND city IS DISTINCT FROM 'Remote'), "
        "count(*) FILTER (WHERE length(description) < 200) FROM jobs WHERE last_seen = %s", (run.day,)).fetchone()
    if total and no_state / total > QUALITY_LIMIT:
        run.alert("warn", "quality", f"{no_state} of {total} jobs today have no known city or state")
    if total and no_text / total > QUALITY_LIMIT:
        run.alert("warn", "quality", f"{no_text} of {total} jobs today have almost no description")
    return run.conn.execute("SELECT count(*) FROM alerts WHERE run_id = %s", (run.id,)).fetchone()[0]


def run(conn, fetchers: dict | None = None, plan: dict = PLAN, day: date | None = None, sleep=time.sleep) -> int:
    """One full run. Returns the run id; its status is ok, partial (alerts) or failed (a stage broke)."""
    fetchers = fetchers if fetchers is not None else {n: sources.REGISTRY[n].fetch for n in SOURCES}
    r = Run(conn, day or date.today())
    r.stage("fetch", lambda: fetch(r, fetchers, plan, sleep))
    r.stage("clean", lambda: clean(r))
    r.stage("enrich", lambda: enrich(r))
    r.stage("aggregate", lambda: aggregate(r))
    alerts = r.stage("check", lambda: check(r, fetchers))
    status = "failed" if r.failed else "partial" if alerts else "ok"
    conn.execute("UPDATE pipeline_runs SET finished_at = now(), status = %s WHERE id = %s", (status, r.id))
    log.info("run %s finished: %s", r.id, status)
    return r.id


def main() -> None:
    ap = argparse.ArgumentParser(description="Run the hosted job pipeline once.")
    ap.add_argument("--dsn", default=os.environ.get("STELLENPILOT_DSN"), help="Postgres URL (or STELLENPILOT_DSN)")
    ap.add_argument("--sources", help="comma separated subset, default: all")
    args = ap.parse_args()
    if not args.dsn:
        ap.error("set --dsn or STELLENPILOT_DSN")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    names = args.sources.split(",") if args.sources else SOURCES
    run(connect(args.dsn), {n: sources.REGISTRY[n].fetch for n in names})


if __name__ == "__main__":
    main()
