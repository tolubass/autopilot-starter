"""Pulls simple, checkable facts out of an advert's text: years of experience asked for, degree level, remote or on-site wording and a deadline phrase.

Adverts are written in countless ways, so this is deliberately conservative: it returns None when it is not sure, and it keeps the exact words it relied on
(`evidence`) so a person can check. Treat the result as a hint, never as a fact you act on without reading the advert.
"""
import re
from dataclasses import dataclass, field
from typing import Optional

YEARS = re.compile(r"(\d{1,2})\s*\+?\s*(?:or more\s*)?(?:years?|yrs)\b", re.I)
DEGREE_RULES = (("phd", re.compile(r"\bph\.?d\b|\bdoctorate\b|\bdoctoral\b", re.I)), ("master", re.compile(r"\bmaster'?s\b|\bm\.?sc\b|\bmba\b", re.I)),
                ("bachelor", re.compile(r"\bbachelor'?s\b|\bb\.?sc\b|\bundergraduate degree\b|\bdegree\b", re.I)))
REMOTE = re.compile(r"\bfully remote\b|\bremote[- ]first\b|\bremote\b|\bwork from home\b|\bhome[- ]based\b", re.I)
ONSITE = re.compile(r"\bon[- ]?site\b|\bin[- ]office\b|\bin the office\b", re.I)
DEADLINE = re.compile(r"(?:deadline|closing date|closes|apply by|apply before)\s*[:\-]?\s*([^.\n]{4,40})", re.I)
MAX_REASONABLE_YEARS = 25


@dataclass
class AdvertFacts:
    years_required: Optional[int] = None
    degree: Optional[str] = None            # "phd", "master", "bachelor" or None (the highest level mentioned)
    remote: Optional[bool] = None           # True = remote wording found, False = only on-site wording found, None = neither
    deadline_text: Optional[str] = None
    evidence: dict = field(default_factory=dict)


def extract(text: str) -> AdvertFacts:
    text = text or ""
    facts = AdvertFacts()
    years = [int(m.group(1)) for m in YEARS.finditer(text) if 0 < int(m.group(1)) <= MAX_REASONABLE_YEARS]
    if years:
        facts.years_required = min(years)       # the smallest number is usually the real minimum ("3 years required, 5 years preferred")
        facts.evidence["years"] = next(m.group(0) for m in YEARS.finditer(text) if int(m.group(1)) == facts.years_required)
    for level, rx in DEGREE_RULES:
        m = rx.search(text)
        if m:
            facts.degree, facts.evidence["degree"] = level, m.group(0)
            break
    if REMOTE.search(text):
        facts.remote = True
        facts.evidence["remote"] = REMOTE.search(text).group(0)
    elif ONSITE.search(text):
        facts.remote = False
        facts.evidence["remote"] = ONSITE.search(text).group(0)
    m = DEADLINE.search(text)
    if m:
        facts.deadline_text = m.group(1).strip()
    return facts
