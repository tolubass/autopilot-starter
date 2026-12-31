"""A deliberately SIMPLE example scorer. It is a placeholder to show where scoring goes: replace it with your own logic.

It counts how many of your wanted title words and skills appear, rejects titles you exclude, and can lower the score of jobs that ask for more years than you
have. The weights below are made up for the example.
"""
import re

from autopilot.agents.matching.advert_facts import extract
from autopilot.core.models import Job, ScoredJob

TITLE_WEIGHT = 0.5          # example numbers only: tune or replace
SKILL_WEIGHT = 0.4
LOCATION_WEIGHT = 0.1
EXPERIENCE_PENALTY = 0.2    # taken off when the advert asks for more years than profile['max_years_required']
MAX_SKILLS_COUNTED = 5


def contains_word(text: str, word: str) -> bool:
    """Whole-word match, case-insensitive: 'python' matches 'Python 3' but not 'pythonic'."""
    return re.search(rf"(?<![a-z0-9]){re.escape(word.lower())}(?![a-z0-9])", text.lower()) is not None


def score_job(job: Job, profile: dict) -> ScoredJob:
    want_titles = [t.lower() for t in profile.get("target_titles", [])]
    skills = [s.lower() for s in profile.get("skills", [])]
    avoid = [a.lower() for a in profile.get("avoid_title_words", [])]
    places = [p.lower() for p in profile.get("preferred_locations", [])]
    reasons: list[str] = []
    if any(contains_word(job.title, a) for a in avoid):
        return ScoredJob(job, 0.0, ["title contains a word you want to avoid"])
    title_hit = any(t in job.title.lower() for t in want_titles)
    if title_hit:
        reasons.append("title matches a target title")
    matched = [s for s in skills if contains_word(job.description, s) or contains_word(job.title, s)]
    if matched:
        reasons.append("mentions your skills: " + ", ".join(matched[:6]))
    place_hit = (not places) or any(p in job.location.lower() for p in places)
    if places and place_hit:
        reasons.append("location matches")
    skill_part = min(len(matched), MAX_SKILLS_COUNTED) / MAX_SKILLS_COUNTED if skills else 0.0
    score = TITLE_WEIGHT * (1.0 if title_hit else 0.0) + SKILL_WEIGHT * skill_part + LOCATION_WEIGHT * (1.0 if place_hit else 0.0)
    max_years = profile.get("max_years_required")
    if isinstance(max_years, int):
        asked = extract(job.description).years_required
        if asked is not None and asked > max_years:
            score = max(0.0, score - EXPERIENCE_PENALTY)
            reasons.append(f"asks for {asked} years, more than your {max_years}")
    return ScoredJob(job, round(score, 3), reasons)


def rank(jobs: list[Job], profile: dict, minimum: float = 0.3) -> list[ScoredJob]:
    """Scores every job and returns those at or above `minimum`, best first (ties keep the original order)."""
    scored = [score_job(j, profile) for j in jobs]
    return sorted([s for s in scored if s.score >= minimum], key=lambda s: s.score, reverse=True)
