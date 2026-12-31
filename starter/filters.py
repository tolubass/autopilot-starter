"""Hard filters and de-duplication. Scoring says how good a job is; filters say 'never show me this'. Filters run BEFORE scoring.

Profile keys used (all optional): exclude_words (any word in title or description rejects the job), require_location_words (a location must contain one),
exclude_companies, max_age_days (skip jobs posted longer ago than this).
"""
from datetime import date, datetime

from starter.models import Job


def job_key(job: Job) -> str:
    return f"{job.source}:{job.job_id}"


def _age_days(posted: str | None, today: date) -> int | None:
    if not posted:
        return None
    try:
        return (today - datetime.fromisoformat(posted.replace("Z", "+00:00")).date()).days
    except ValueError:
        return None


def apply_filters(jobs: list[Job], profile: dict, today: date | None = None) -> tuple[list[Job], dict[str, int]]:
    """-> (jobs that pass, counts of why others were dropped). Duplicates (same link, or same title and company) are removed."""
    today = today or date.today()
    excl = [w.lower() for w in profile.get("exclude_words", [])]
    places = [p.lower() for p in profile.get("require_location_words", [])]
    bad_cos = [c.lower() for c in profile.get("exclude_companies", [])]
    max_age = profile.get("max_age_days")
    kept, dropped, seen = [], {"duplicate": 0, "excluded word": 0, "location": 0, "company": 0, "too old": 0}, set()
    for j in jobs:
        ident = j.url or f"{j.title.lower()}|{j.company.lower()}"
        alt = f"{j.title.lower()}|{j.company.lower()}"
        if ident in seen or alt in seen:
            dropped["duplicate"] += 1
            continue
        seen.update({ident, alt})
        text = f"{j.title} {j.description}".lower()
        if any(w in text for w in excl):
            dropped["excluded word"] += 1
        elif places and not any(p in j.location.lower() for p in places):
            dropped["location"] += 1
        elif j.company.lower() in bad_cos:
            dropped["company"] += 1
        elif max_age is not None and (_age_days(j.posted, today) or 0) > max_age:
            dropped["too old"] += 1
        else:
            kept.append(j)
    return kept, dropped
