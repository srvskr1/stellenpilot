"""The daily run: collect, score, tailor, sync Gmail. Writes live progress for the dashboard."""
from __future__ import annotations

import http.client
import logging
import re
import urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, timedelta
import urllib.parse
import urllib.request

from . import progress, sources
from .http import friendly_error
from .db import DB, today
from .llm import LLM, job_ad
from .score import profile_text, score_job, taste_summary
from .tailor import tailor_job, unsupported_claims
from .text import dedupe_key, title_excluded

log = logging.getLogger("stellenpilot")
# Sources with full descriptions first, so duplicates keep the richer copy.
ORDER = ["watchlist", "arbeitsagentur", "theirstack", "arbeitnow", "workingstudentjobs", "adzuna", "jobicy", "remotive"]


def repost_since(settings) -> str | None:
    """First day that still counts for duplicates. A company plus title seen before this day is treated
    as a new posting (companies repost the same Werkstudent role every semester). None: never repost."""
    try:
        days = int(settings["search"].get("repost_after_days", 45))
    except (TypeError, ValueError):
        days = 45
    return (date.today() - timedelta(days=days)).isoformat() if days > 0 else None


def collect(settings, db: DB) -> tuple[list[dict], list[str]]:
    enabled = [n for n in ORDER if settings["sources"].get(n) or (n == "watchlist" and (settings["watch"].get("companies") or settings["watch"].get("starter_list")))]
    since = repost_since(settings)
    known_ids, known_keys = db.job_ids(), db.dedupe_keys(since)
    excl = settings["search"].get("exclude_title_words", [])
    new, problems = [], []
    country = settings["search"]["country"].lower()
    todo = []
    for name in enabled:
        covered = getattr(sources.REGISTRY[name], "COUNTRIES", None)
        if covered and country not in covered:
            problems.append(f"{name} skipped: it does not cover country '{country}'")
        else:
            todo.append(name)
    # Every source is a different site, so all are asked at once and the run takes as long as the slowest.
    # Results are then handled one by one in ORDER, so the same copy of a duplicate wins as before
    # and only this thread writes to the database.
    futures = {}
    if todo:
        db.stage("collect", f"Searching {len(todo)} sources")
        with ThreadPoolExecutor(len(todo)) as pool:
            progress.emit("start", sources=todo)
            futures = {n: pool.submit(sources.REGISTRY[n].fetch, settings) for n in todo}
            names = {f: n for n, f in futures.items()}
            for done, f in enumerate(as_completed(futures.values()), 1):
                db.stage("collect", f"Searching {len(todo)} sources, {done} done")
                err = f.exception()
                progress.emit("source", name=names[f], count=0 if err else len(f.result()), error=friendly_error(err) if err else "")
    for name in todo:
        try:
            found = futures[name].result()
        except Exception as e:  # one broken source must not stop the run
            problems.append(f"{name}: {friendly_error(e)}")
            log.warning("source %s failed: %s", name, e)
            continue
        log.info("%s returned %d jobs", name, len(found))
        problems += [f"{name}: {p}" for p in getattr(sources.REGISTRY[name], "PROBLEMS", [])]
        for job in found:
            key = dedupe_key(job["company"], job["title"])
            if job["id"] in known_ids or key in known_keys or title_excluded(job["title"], excl):
                continue
            known_ids.add(job["id"])
            known_keys.add(key)
            job["dedupe_key"] = key
            prev = db.last_seen(key) if since else None
            if isinstance(prev, dict):
                job["status_note"] = f"Posted again. You first saw this role on {prev['found_at']} (status then: {prev['status']})."
            new.append(job)
    offline = [p for p in problems if "no internet" in p]
    if not new and len(offline) >= 2:  # every reachable source failed the same way: say it once
        problems = [p for p in problems if "no internet" not in p] + [
            "No source could be reached: your computer could not look up any website address. "
            "Check your internet connection, VPN or proxy, then run the search again."]
    return new, problems


def my_german_level(settings) -> str:
    """From config, else from the profile's languages ("German (A2)", "Deutsch: Muttersprache"), else A2."""
    import re
    from .text import normalize_level
    lvl = normalize_level(settings["language"].get("my_german_level"))
    if lvl:
        return lvl
    for entry in (settings.profile.get("person") or {}).get("languages") or []:
        if re.search(r"(?i)\b(german|deutsch)", str(entry)):
            lvl = normalize_level(re.sub(r"(?i)\b(german|deutsch)\w*", "", str(entry)))
            if lvl:
                return lvl
    return "A2"


def check_closed(db: DB, limit: int = 15) -> int:
    """Mark jobs whose posting now returns 404 or 410. Other errors are ignored (could be temporary)."""
    import random
    from .manual import NO_FETCH, AddError, FetchError, open_public
    closed = 0
    open_jobs = db.jobs("status IN ('new', 'ready') AND closed = 0 AND url != ''")
    # A different sample each run, so every posting gets checked over time, not only the top matches.
    for job in random.sample(open_jobs, min(limit, len(open_jobs))):
        host = (urllib.parse.urlsplit(job["url"]).hostname or "").lower()
        if any(b in host for b in NO_FETCH):
            continue  # sites that forbid automated access are never fetched, not even to check
        try:
            open_public(job["url"], max_bytes=1, timeout=15)  # public pages only, checked on every redirect
        except FetchError as e:
            if e.status in (404, 410):
                db.update_job(job["id"], {"closed": 1, "closed_at": today()})
                closed += 1
        except (AddError, OSError, http.client.HTTPException):
            pass  # refused, offline or a broken server: try again another day
    return closed


PREP_SYSTEM = """Write an interview prep pack for the candidate. Plain text, each heading on its own line starting with "## ", bullets starting with "- ".
Headings: "## About <company>" (2 to 4 lines, only what the ad says, no outside facts), "## What they will test", "## Likely questions" (6 to 8),
"## Your stories" (3 to 5 STAR stories built ONLY from the candidate's real experience, one bullet each), "## Your gaps and how to answer", "## Questions to ask them" (3 to 4).
Under 3500 characters. Do not use hyphens or dashes as punctuation inside sentences.
Return JSON: {"prep": "..."}"""


def basic_prep(job: dict, profile: dict) -> str:
    """Prep pack without AI: built only from the ad and the tools the CV has or lacks."""
    from .score import skill_overlap
    have, missing = skill_overlap(job, profile) if profile else ([], [])
    missing = list(dict.fromkeys(list(job.get("gap_tags") or []) + missing))[:4]
    company = job.get("company") or "the company"
    ad = re.sub(r"\s+", " ", job.get("description") or "").strip()
    about = " ".join(re.split(r"(?<=[.!?])\s+", ad)[:2])[:400] or "The ad says little about them. Look at their website."
    qs = ["Tell us about yourself and why this role.", f"Why do you want to work at {company}?"]
    qs += [f"Tell us about a project where you used {s}." for s in have[:3]]
    qs += [f"How would you get up to speed with {g}?" for g in missing[:2]]
    out = [f"## About {company}", about, "## Likely questions", *[f"- {q}" for q in qs], "## Your gaps and how to answer"]
    out += [f"- {g}: say honestly it is new to you, name the closest tool you know, and how you would learn it." for g in missing] \
        or ["- The ad names nothing that is missing from your CV."]
    out += ["## Questions to ask them", "- What would my first three months look like?",
            "- How does the team work together day to day?", "- What are the next steps after this interview?"]
    return "\n".join(out)


def make_prep(job: dict, profile: dict, llm) -> str:
    if not getattr(llm, "enabled", False):
        return basic_prep(job, profile)
    user = f"CANDIDATE\n{profile_text(profile)}\n\nJOB\n{job['title']} at {job['company']}\n{job_ad(job.get('description', ''), llm.max_chars)}"
    text = str(llm.complete_json(PREP_SYSTEM, user, max_tokens=1800).get("prep") or "")
    # Stories must be true: drop story lines the truth guard rejects.
    out, in_stories, dropped = [], False, 0
    for line in text.splitlines():
        if line.startswith("## "):
            in_stories = "stor" in line.lower()
        elif in_stories and line.strip() and unsupported_claims(line, profile, job):
            dropped += 1
            continue
        out.append(line)
    if dropped:
        out.append(f"(Removed {dropped} story line(s) that mentioned things not in your experience.)")
    return "\n".join(out)[:4000]


MOCK_SYSTEM = """You are a kind but honest interview coach. The candidate just answered one interview question out loud, in writing.
Rate the answer: 0 = needs work, 1 = good, 2 = strong. Judge only this answer, not their whole CV.
Give at most two short "worked" points (what was good) and at most two short "improve" points (what to add or change).
Base everything on the answer and the candidate's real background. Never invent experience they do not have.
Keep each point under 18 words. Do not use hyphens or dashes as punctuation inside sentences.
Return JSON: {"rating": 0, "worked": ["..."], "improve": ["..."]}"""

STRONGER_SYSTEM = """Rewrite the candidate's interview answer as a stronger version they could say out loud.
Use ONLY their real experience and the job ad. Keep it to 3 or 4 sentences, first person, concrete, no buzzwords.
Do not claim any tool or result that is not in their background. Do not use hyphens or dashes as punctuation inside sentences.
Return JSON: {"stronger": "..."}"""


def _mock_user(job: dict, profile: dict, question: str, answer: str, llm) -> str:
    return (f"CANDIDATE\n{profile_text(profile)}\n\nJOB\n{job['title']} at {job['company']}\n"
            f"{job_ad(job.get('description', ''), llm.max_chars)}\n\nQUESTION\n{question}\n\nTHEIR ANSWER\n{answer}")


def grade_answer(job: dict, profile: dict, question: str, answer: str, llm) -> dict:
    """Rate one spoken answer. Needs AI; the caller checks llm.enabled first and self-rates without it."""
    r = llm.complete_json(MOCK_SYSTEM, _mock_user(job, profile, question, answer, llm), max_tokens=400)
    rating = r.get("rating")
    rating = int(rating) if isinstance(rating, (int, float)) else 1
    clean = lambda xs: [str(x).strip() for x in (xs or []) if str(x).strip()][:2]
    return {"rating": max(0, min(2, rating)), "worked": clean(r.get("worked")), "improve": clean(r.get("improve"))}


def stronger_answer(job: dict, profile: dict, question: str, answer: str, llm) -> str:
    """A model answer, built only from the candidate's real background. Truth guarded like the CV."""
    text = str(llm.complete_json(STRONGER_SYSTEM, _mock_user(job, profile, question, answer, llm), max_tokens=500).get("stronger") or "").strip()
    # Drop any sentence that claims something the candidate's experience does not support.
    kept = [s for s in re.split(r"(?<=[.!?])\s+", text) if s and not unsupported_claims(s, profile, job)]
    return " ".join(kept)[:900]


def run(settings, *, tailor: bool = True) -> dict:
    db = DB(settings.db_path)
    try:
        db.clear_events()
        with progress.events_to(db.event):
            return _run(settings, db, tailor)
    finally:
        db.conn.close()
        if settings["llm"].get("provider") == "builtin":
            from . import builtin
            builtin.stop()  # free the memory right away; it starts again in seconds when needed


def _run(settings, db: DB, tailor: bool) -> dict:
    profile = settings.profile
    if not profile:
        raise RuntimeError("profile.toml is missing. Run `stellenpilot init` and fill it in.")
    llm = LLM(settings)
    day = today()
    db.run_update(day, notes="")
    db.stage("collect", "Starting the daily search")

    new, problems = collect(settings, db)
    from .score import profile_gaps
    if gaps := profile_gaps(profile):
        problems.insert(0, gaps)

    db.stage("score", f"Scoring {len(new)} new jobs against your CV")
    min_match = settings["tailor"]["min_match"]
    taste = taste_summary(db.jobs("rating IS NOT NULL"))
    added = 0
    lang_cfg = settings["language"]
    skip_de = lang_cfg.get("skip_if_german_too_high", lang_cfg.get("skip_if_fluent_german_required", True))
    my_de, tol = my_german_level(settings), int(lang_cfg.get("german_tolerance", 1))
    ai_ids = None
    if llm.enabled and llm.ai_job_limit and len(new) > llm.ai_job_limit:
        from .score import keyword_score
        ranked = sorted(new, key=lambda j: keyword_score(j, profile)["match"], reverse=True)
        ai_ids = {j["id"] for j in ranked[:llm.ai_job_limit]}
        db.stage("score", f"Scoring {len(new)} new jobs; the AI reads the {llm.ai_job_limit} most promising")
    for i, job in enumerate(new, 1):
        use = llm if ai_ids is None or job["id"] in ai_ids else None
        if use and llm.local and i % 5 == 0:
            db.stage("score", f"Scoring new jobs with the AI on this computer ({i} of {len(new)})")
        card = {k: job.get(k, "") for k in ("id", "title", "company", "location", "source")}
        if use and llm.enabled:  # the AI takes a while per ad, so the live view shows which one it is reading
            progress.emit("reading", **card)
        try:
            job.update(score_job(job, profile, use, taste, skip_de, my_de, tol))
        except Exception as e:
            problems.append(f"scoring {job['id']}: {friendly_error(e)}")
            continue
        progress.emit("job", **card, match=job.get("match") or 0, have=list(job.get("skills") or [])[:5],
                      miss=list(job.get("gap_tags") or [])[:4],
                      shortlisted=(job.get("match") or 0) >= min_match and job.get("lang") != "German needed" and job.get("status") != "skipped")
        if db.insert_job(job):
            added += 1
        else:
            problems.append(f"could not store {job['id']}")

    docs = 0
    if tailor:
        t = settings["tailor"]
        todo = [j for j in db.jobs("status = 'new' AND folder = '' AND closed = 0 AND match >= ?", (t["min_match"],))
                if j["lang"] != "German needed" and (j["lang"] == "English" or not t.get("only_english_ads", True))][: t["max_per_run"]]
        out_root = (settings.home / t["output_dir"]).resolve()
        for i, job in enumerate(todo, 1):
            db.stage("tailor", f"Tailoring CV {i} of {len(todo)}: {job['company']}")
            progress.emit("writing", id=job["id"], title=job["title"], company=job["company"], i=i, n=len(todo))
            try:
                res = tailor_job(job, profile, out_root, llm, t.get("make_pdf", True), t.get("letter_language", "auto"), my_de,
                                 t.get("cv_style", "modern"))
            except Exception as e:
                problems.append(f"tailoring {job['id']}: {friendly_error(e)}")
                continue
            db.mark_ready(job["id"], res["folder"], f"Your experience shows {res['coverage']}% of the tools the ad names", res["cv_style"])
            docs += len(res["files"])
            progress.emit("docs", id=job["id"], title=job["title"], company=job["company"])

    db.stage("score", "Checking if open postings are still online")
    closed = check_closed(db)

    if llm.enabled:
        for job in db.jobs("status = 'interview' AND prep = ''")[:3]:
            db.stage("gmail", f"Preparing your {job['company']} interview")
            try:
                db.update_job(job["id"], {"prep": make_prep(job, profile, llm)})
            except Exception as e:
                problems.append(f"prep {job['id']}: {friendly_error(e)}")

    gmail_changes = []
    if settings["gmail"].get("enabled"):
        db.stage("gmail", "Reading your email for replies")
        try:
            from .gmail_sync import sync
            gmail_changes = sync(db, settings.home, settings["gmail"].get("lookback_days", 3), settings=settings)
        except Exception as e:
            problems.append(f"gmail: {friendly_error(e)}")

    for c in gmail_changes:
        progress.emit("mail", company=c.get("company", ""), to=c.get("to", ""))
    shortlisted = sum(1 for j in new if (j.get("match") or 0) >= settings["tailor"]["min_match"] and j.get("lang") != "German needed")
    from .notify import send_digest
    problems += send_digest(settings, db, {"new": added, "shortlisted": shortlisted, "gmail": gmail_changes,
                                           "problems": problems}, day)
    summary = dict(found=len(new), added=added, shortlisted=shortlisted, docs_made=docs,
                   gmail_updates=len(gmail_changes), notes="; ".join(problems)[:500])
    db.run_update(day, **summary)
    db.log_run(day, **summary)
    progress.emit("done", found=len(new), shortlisted=shortlisted, docs=docs, problems=len(problems))
    db.stage("done", f"Done: {len(new)} new jobs, {shortlisted} shortlisted")
    return {"new": added, "shortlisted": shortlisted, "docs": docs, "closed": closed,
            "gmail": gmail_changes, "problems": problems}
