"""Hard filters and de-duplication. Scoring says how good a job is; filters say 'never show me this'. Filters run BEFORE scoring.

Profile keys used (all optional): exclude_words (any word in title or description rejects the job), require_location_words (a location must contain one),
exclude_companies, require_title_phrases (the title must contain every word of at least one phrase: used by broad search), max_age_days (skip jobs posted longer ago than this; jobs with no date are kept).
"""
import re
from datetime import date, datetime

from autopilot.core.models import Job

DROP_REASONS = ("duplicate", "excluded word", "not relevant", "location", "company", "too old")


def age_days(posted: str | None, today: date) -> int | None:
    """Days since the job was posted, or None when the date is missing or unreadable."""
    if not posted:
        return None
    try:
        return (today - datetime.fromisoformat(posted.replace("Z", "+00:00")).date()).days
    except ValueError:
        return None


def title_matches(title: str, phrases: list[str]) -> bool:
    """True when the title contains every whole word of at least one phrase (so 'data analyst' matches 'Senior Data & Analytics Analyst' only if both words are there)."""
    words = set(re.findall(r"[a-z0-9+#]+", title.lower()))
    return any(words >= set(re.findall(r"[a-z0-9+#]+", p.lower())) for p in phrases if p.strip())


def apply_filters(jobs: list[Job], profile: dict, today: date | None = None) -> tuple[list[Job], dict[str, int]]:
    """-> (jobs that pass, counts of why others were dropped). Duplicates (same link, or same title and company) are removed first."""
    today = today or date.today()
    excluded_words = [w.lower() for w in profile.get("exclude_words", [])]
    places = [p.lower() for p in profile.get("require_location_words", [])]
    excluded_companies = [c.lower() for c in profile.get("exclude_companies", [])]
    phrases = [p for p in profile.get("require_title_phrases", []) if str(p).strip()]
    max_age = profile.get("max_age_days")
    kept: list[Job] = []
    dropped = {reason: 0 for reason in DROP_REASONS}
    seen: set[str] = set()
    for j in jobs:
        by_link = j.url or f"{j.title.lower()}|{j.company.lower()}"
        by_name = f"{j.title.lower()}|{j.company.lower()}"
        if by_link in seen or by_name in seen:
            dropped["duplicate"] += 1
            continue
        seen.update({by_link, by_name})
        text = f"{j.title} {j.description}".lower()
        if any(w in text for w in excluded_words):
            dropped["excluded word"] += 1
        elif phrases and not title_matches(j.title, phrases):
            dropped["not relevant"] += 1
        elif places and not any(p in j.location.lower() for p in places):
            dropped["location"] += 1
        elif j.company.lower() in excluded_companies:
            dropped["company"] += 1
        elif max_age is not None and (age_days(j.posted, today) or 0) > max_age:
            dropped["too old"] += 1
        else:
            kept.append(j)
    return kept, dropped
