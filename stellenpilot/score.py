"""Score jobs against the profile: an LLM when configured, keyword overlap otherwise."""
from __future__ import annotations

from .http import friendly_error

import re
from collections import Counter
from datetime import date, timedelta
from functools import lru_cache

from .text import ad_language, german_too_high, required_german_level
from .llm import job_ad

# Tools and skills commonly named in data job ads. Used for keyword scoring and gap tags.
VOCAB = [
    "Python", "SQL", "PySpark", "Spark", "Scala", "Java", "dbt", "Airflow", "Dagster", "Prefect",
    "Kafka", "Flink", "Snowflake", "BigQuery", "Redshift", "Databricks", "Delta Lake", "Iceberg",
    "AWS", "Azure", "GCP", "S3", "Glue", "Athena", "Lambda", "Azure Data Factory", "Synapse", "Fabric",
    "Docker", "Kubernetes", "Terraform", "Git", "CI/CD", "Linux", "Pandas", "NumPy", "scikit-learn",
    "TensorFlow", "PyTorch", "Power BI", "Tableau", "Looker", "Excel", "SAP", "PostgreSQL", "MySQL",
    "MongoDB", "NoSQL", "ETL", "ELT", "Data Modeling", "Machine Learning", "Statistics", "A/B Testing",
]
# Tool names that are also ordinary words ("I excel at", "spark interest") match case sensitively.
CASE_SENSITIVE = {"Excel", "Glue", "Fabric", "Spark", "Lambda", "Git", "Looker", "Statistics", "Athena", "Prefect", "Iceberg", "Flink"}
RE_CACHE = {v: re.compile(rf"(?<![\w/]){re.escape(v)}(?![\w/])", 0 if v in CASE_SENSITIVE else re.I) for v in VOCAB}


def is_learning_group(name: str) -> bool:
    """Skill groups named like 'Learning' (or the German 'Lernen') hold skills you are learning, not experience."""
    return "learn" in name.lower() or "lern" in name.lower()


def learning_items(profile: dict) -> list[str]:
    return [i for g, items in (profile.get("skills") or {}).items() if is_learning_group(g) for i in items]


def profile_text(profile: dict, include_learning: bool = True) -> str:
    """The profile as plain text. With include_learning=False it holds only real experience,
    which is what the truth guard and keyword scoring compare against."""
    p = profile.get("person") or {}
    summary = profile.get("summary") or p.get("summary") or ""
    lines = [f"Name: {p.get('name', '')}", f"Location: {p.get('location', '')}",
             f"Languages: {', '.join(p.get('languages') or [])}", f"Summary: {summary}"]
    for group, items in (profile.get("skills") or {}).items():
        if is_learning_group(group):
            if include_learning:
                lines.append(f"Currently learning, no work experience yet: {', '.join(items)}")
        else:
            lines.append(f"Skills, {group}: {', '.join(items)}")
    for e in (profile.get("experience") or []):
        lines.append(f"Experience: {e.get('title')} at {e.get('company')} ({e.get('dates')}): " + " ".join(e.get("bullets") or []))
    for pr in (profile.get("projects") or []):
        lines.append(f"Project: {pr.get('name')}: " + " ".join(pr.get("bullets") or []))
    for ed in (profile.get("education") or []):
        lines.append(f"Education: {ed.get('degree')}, {ed.get('school')} ({ed.get('dates')})")
    return "\n".join(lines)


def profile_gaps(profile: dict) -> str:
    """Empty if the profile can be scored against, else one sentence saying what is missing.
    A CV whose layout could not be sorted without AI leaves the profile nearly empty, and keyword scoring then compares every ad
    against nothing: all jobs get the same score and nobody is told why."""
    if not profile:
        return ""  # a missing profile has its own message
    skills = [i for g, items in (profile.get("skills") or {}).items() if not is_learning_group(g) for i in items or []]
    work = (profile.get("experience") or []) + (profile.get("projects") or [])
    if not skills and not work:
        return ("Your profile has no skills, jobs or projects yet, so every job gets about the same score. "
                "Fill it in under My CV, or turn on an AI and let it read your CV again.")
    if not work:
        return ("Your profile lists skills but no jobs or projects, so the AI has little to compare and your "
                "tailored CVs will be thin. Add them under My CV, or turn on an AI and let it read your CV again.")
    return ""


@lru_cache(maxsize=4096)  # ponytail: bounded by count, not bytes; a few MB of ad text at most
def _mentioned(text: str) -> frozenset[str]:
    """The VOCAB tools a text names. Cached: /api/state rescores the same ads on every refresh."""
    return frozenset(v for v, rx in RE_CACHE.items() if rx.search(text or ""))


def skill_overlap(job: dict, profile: dict) -> tuple[list[str], list[str]]:
    """The tools the ad names that the profile has, and the ones it does not.

    The count decides the keyword score; the lists are shown in the dashboard, so the
    person can see which tools were counted and which ones they are missing.
    """
    have = _mentioned(profile_text(profile, include_learning=False))
    want = _mentioned(job["title"] + "\n" + job["description"])
    return sorted(want & have), sorted(want - have)


def keyword_score(job: dict, profile: dict) -> dict:
    """No-LLM fallback: share of tools named in the ad that the profile also has."""
    overlap, missing = skill_overlap(job, profile)
    # Ads that name few tools give weak evidence, so divide by at least 3.
    base = 35 + int(45 * len(overlap) / max(len(overlap) + len(missing), 3))
    title = job["title"].lower()
    if any(w in title for w in ("werkstudent", "working student", "junior", "student")):
        base += 10
    if any(w in title for w in ("senior", "lead", "principal")):
        base -= 25
    match = max(0, min(100, base))
    return {
        "match": match,
        "fit": "Strong" if match >= 75 else "Possible" if match >= 55 else "Stretch",
        "why": f"Keyword match: {', '.join(overlap) or 'few tools named'}.",
        "gaps": ", ".join(missing[:5]) or "",
        "gap_tags": missing[:4],
        "skills": overlap,
    }


SYSTEM = """You score job ads for one candidate. Be honest and specific. Never assume skills the candidate does not list.
Read the candidate's skills carefully: a tool listed under Skills or used in Experience or Projects is something they HAVE.
"Currently learning" items are not experience yet. Languages show their level (A1 to C2); A2 German is NOT fluent.
Use the whole scale: 85 to 100 only when almost every requirement is met, 60 to 84 for a good fit with gaps, 40 to 59 for a stretch, below 40 for a poor fit. Most jobs land between 45 and 75.
Return JSON with keys:
match: integer 0 to 100 (skill overlap, seniority fit, location fit, language fit),
fit: "Strong", "Possible" or "Stretch",
why: one sentence on why it fits, starting with "Remote." if the job is remote,
gaps: one honest sentence on what is missing,
gap_tags: up to 4 concrete tool or skill names the ad asks for and the candidate lacks, e.g. ["dbt", "German"]. Never vague words like "cloud" or "tools".
german_fluency_required: true if the ad requires fluent, very good, C1 or native German,
summary_en: if the ad is written in German, 3 short English sentences on what the job is and what it asks for; otherwise ""."""


def llm_score(llm, job: dict, profile: dict, taste: str = "") -> dict:
    user = (f"CANDIDATE\n{profile_text(profile)}\n\n"
            + (f"CANDIDATE TASTE (from their thumbs up and down)\n{taste}\nAdjust match by at most 10 points toward this taste.\n\n" if taste else "")
            + f"JOB\nTitle: {job['title']}\nCompany: {job['company']}\nLocation: {job['location']}\n"
            f"Description:\n{job_ad(job['description'], llm.max_chars)}")
    out = llm.complete_json(SYSTEM, user, max_tokens=600)
    # Local models sometimes answer "85%", "85.0" or "85/100" instead of a bare integer.
    m = re.search(r"\d+(?:\.\d+)?", str(out.get("match") or ""))
    match = round(float(m.group(0))) if m else 0
    # The model counted in its head; the same cheap word matching tells the person which
    # tools were counted, so the dashboard can show them.
    overlap, _ = skill_overlap(job, profile)
    return {
        "match": max(0, min(100, match)),
        "fit": str(out.get("fit", "")),
        "why": str(out.get("why", "")),
        "gaps": str(out.get("gaps", "")),
        "gap_tags": ([out["gap_tags"]] if isinstance(out.get("gap_tags"), str) else [str(t) for t in (out.get("gap_tags") or [])])[:4],
        "skills": overlap,
        "_german": bool(out.get("german_fluency_required")),
        "summary_en": str(out.get("summary_en") or "")[:800],
    }


PASS_REASONS = {"far": "too far away", "german": "asks for more German than I have", "role": "wrong kind of role",
                "pay": "pay too low", "company": "not this company"}


def taste_summary(rated: list[dict]) -> str:
    """Plain list of liked and disliked jobs. The LLM reads patterns from it."""
    likes = [f"{j['title']} at {j['company']} ({j['location']})" for j in rated if j.get("rating") == 1]
    dislikes = [f"{j['title']} at {j['company']} ({j['location']})"
                + (f", because: {PASS_REASONS[j['rating_reason']]}" if j.get("rating_reason") in PASS_REASONS else "")
                for j in rated if j.get("rating") == -1]
    parts = []
    if likes:
        parts.append("Liked: " + "; ".join(likes[:15]))
    if dislikes:
        parts.append("Not for me: " + "; ".join(dislikes[:15]))
    return "\n".join(parts)


SUMMARY_SYSTEM = """Summarize this German job ad in English for someone who does not read German well.
Exactly 3 short sentences: what the job is, the main tasks, and the main requirements (including the German level if stated).
Only use facts from the ad. Plain text, no lists."""


def english_summary(llm, job: dict) -> str:
    """A separate small request: small local models often skip optional fields in a bigger JSON answer."""
    try:
        text = llm.complete(SUMMARY_SYSTEM, f"{job['title']} at {job['company']}\n{job_ad(job['description'], llm.max_chars)}", max_tokens=250)
    except Exception:
        return ""
    return " ".join(text.split())[:800]


def score_job(job: dict, profile: dict, llm=None, taste: str = "", skip_german: bool = True,
              my_german: str = "A2", tolerance: int = 1) -> dict:
    text = job["title"] + "\n" + job["description"]
    level = required_german_level(text)
    if llm and llm.enabled:
        try:
            result = llm_score(llm, job, profile, taste)
        except Exception as e:  # a local model can time out or return broken JSON
            result = keyword_score(job, profile)
            result["why"] = f"{result['why']} (AI scoring failed: {friendly_error(e)[:120]}; keyword score used)"
    else:
        result = keyword_score(job, profile)
    if not level and result.pop("_german", False):
        level = "B2"  # the model saw a fluency requirement the phrase rules missed
    result.pop("_german", None)
    too_high = german_too_high(level, my_german, tolerance)
    result["german_level"] = level or ""
    result["lang"] = "German needed" if too_high else ("English" if ad_language(text) == "en" else "German ad")
    if too_high:
        if "German" not in result["gap_tags"]:
            result["gap_tags"] = ["German", *result["gap_tags"]][:4]
        if skip_german:
            result["status"] = "skipped"
            result["status_note"] = f"Ad asks for German {level}, your level is {my_german.upper()}"
    if result["lang"] != "German ad":
        result["summary_en"] = ""  # the label says "English summary of this German ad"
    elif (llm and llm.enabled and not result.get("summary_en")
            and result.get("status") != "skipped"):
        result["summary_en"] = english_summary(llm, job)
    return result


# ---------------------------------------------------------------- what to learn next

NICE = re.compile(r"nice to have|von vorteil|wünschenswert|idealerweise|\bplus\b|bonus|preferred|wäre schön", re.I)
MUST = re.compile(r"required|\bmust\b|zwingend|setzen\s+\w*\s*voraus|erforderlich|vorausgesetzt|you have|du hast|sie haben|bringst mit|mitbringen", re.I)
MIN_JOBS = 10  # below this there is nothing to rank
STEADY_JOBS = 50  # below this the ranking still moves with every new ad, so the panel says so


def _skill_rx(skill: str):
    if skill == "German":
        return re.compile(r"german|deutsch", re.I)
    return RE_CACHE.get(skill) or re.compile(rf"(?<![\w/]){re.escape(skill)}(?![\w/])", re.I)


def is_must_have(description: str, skill: str) -> bool:
    """True when a sentence naming the skill marks it as required and does not mark it optional."""
    rx = _skill_rx(skill)
    for s in re.split(r"(?<=[.!?\n])", description or ""):
        if rx.search(s) and not NICE.search(s) and MUST.search(s):
            return True
    return False


def _keyword_scored(job: dict) -> bool:
    return str(job.get("why", "")).startswith("Keyword match")


def _with(profile: dict, skill: str) -> dict:
    return {**profile, "skills": {**(profile.get("skills") or {}), "Added": [skill]}}


def lifts(job: dict, profile: dict) -> list[dict]:
    """For one keyword scored job: the score it would get with each missing skill, best first.
    AI scores are a different scale and too slow to redo, so they get none."""
    if not _keyword_scored(job) or not job.get("match"):
        return []
    out = [{"skill": t, "match": keyword_score(job, _with(profile, t))["match"]}
           for t in job.get("gap_tags") or [] if t != "German"]
    return sorted((r for r in out if r["match"] > job["match"]), key=lambda r: -r["match"])


def unlocks(jobs: list[dict], profile: dict, threshold: int = 70, today: date | None = None, days: int = 90) -> dict:
    """Which missing skill would lift the most recent jobs to a good match.

    Keyword scored jobs are rescored with the skill added. AI scores are a different scale and too slow
    to redo, so an AI scored job counts only when the skill is its single gap and it is within 15 points.
    German is a level, not a skill: a job counts for "German B2" when it already scores well and German is what blocks it.
    """
    since = ((today or date.today()) - timedelta(days=days)).isoformat()
    window = [j for j in jobs if (j.get("found_at") or "") >= since and not j.get("closed") and (j.get("match") or 0) > 0]
    if len(window) < MIN_JOBS:
        return {"enough": False, "jobs": len(window), "need": MIN_JOBS, "steady": STEADY_JOBS, "rows": []}
    hits: dict[str, list[dict]] = {}
    for j in window:
        tags = j.get("gap_tags") or []
        if "German" in tags and j.get("german_level") and (
                j["match"] >= threshold or (tags == ["German"] and j["match"] >= threshold - 15)):
            hits.setdefault(f"German {j['german_level']}", []).append(j)
    for skill, _ in Counter(t for j in window for t in j.get("gap_tags") or [] if t != "German").most_common(30):
        boosted = _with(profile, skill)
        for j in window:
            if j["match"] >= threshold or skill not in (j.get("gap_tags") or []):
                continue
            if (keyword_score(j, boosted)["match"] >= threshold if _keyword_scored(j)
                    else j["gap_tags"] == [skill] and j["match"] >= threshold - 15):
                hits.setdefault(skill, []).append(j)
    rows = []
    for skill, js in hits.items():
        bare = skill.split()[0] if skill.startswith("German ") else skill
        must = sum(1 for j in js if is_must_have(j.get("description", ""), bare))
        rows.append({"skill": skill, "jobs": len(js), "must": must,
                     "examples": [f"{j['title']} at {j['company']}" for j in js[:3]]})
    rows.sort(key=lambda r: (r["must"] + 0.5 * (r["jobs"] - r["must"]), r["jobs"]), reverse=True)
    return {"enough": True, "jobs": len(window), "need": MIN_JOBS, "steady": STEADY_JOBS, "rows": rows[:8]}
