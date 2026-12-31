"""A deliberately SIMPLE example scorer. It is a placeholder to show where scoring goes: replace it with your own logic.

It counts how many of your wanted title words and skills appear, and rejects titles you exclude. The weights below are made up for the example.
"""
import re

from starter.models import Job, ScoredJob

TITLE_WEIGHT = 0.5          # example numbers only: tune or replace
SKILL_WEIGHT = 0.4
LOCATION_WEIGHT = 0.1


def _has(text: str, word: str) -> bool:
    return re.search(rf"(?<![a-z0-9]){re.escape(word.lower())}(?![a-z0-9])", text.lower()) is not None


def score_job(job: Job, profile: dict) -> ScoredJob:
    want_titles = [t.lower() for t in profile.get("target_titles", [])]
    skills = [s.lower() for s in profile.get("skills", [])]
    avoid = [a.lower() for a in profile.get("avoid_title_words", [])]
    places = [p.lower() for p in profile.get("preferred_locations", [])]
    reasons: list[str] = []
    if any(_has(job.title, a) for a in avoid):
        return ScoredJob(job, 0.0, ["title contains a word you want to avoid"])
    title_hit = any(t in job.title.lower() for t in want_titles)
    if title_hit:
        reasons.append("title matches a target title")
    matched = [s for s in skills if _has(job.description, s) or _has(job.title, s)]
    if matched:
        reasons.append("mentions your skills: " + ", ".join(matched[:6]))
    place_hit = (not places) or any(p in job.location.lower() for p in places)
    if places and place_hit:
        reasons.append("location matches")
    skill_part = min(len(matched), 5) / 5 if skills else 0.0
    score = TITLE_WEIGHT * (1.0 if title_hit else 0.0) + SKILL_WEIGHT * skill_part + LOCATION_WEIGHT * (1.0 if place_hit else 0.0)
    return ScoredJob(job, round(score, 3), reasons)


def rank(jobs: list[Job], profile: dict, minimum: float = 0.3) -> list[ScoredJob]:
    scored = [score_job(j, profile) for j in jobs]
    return sorted([s for s in scored if s.score >= minimum], key=lambda s: s.score, reverse=True)
