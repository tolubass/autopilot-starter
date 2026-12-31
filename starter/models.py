"""Shared data shapes for the starter. Every connector must return Job objects."""
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Job:
    source: str                 # for example "greenhouse:examplecorp"
    job_id: str
    title: str
    company: str
    location: str
    url: str
    description: str = ""
    posted: Optional[str] = None
    extra: dict = field(default_factory=dict)


@dataclass
class ScoredJob:
    job: Job
    score: float                # 0.0 to 1.0
    reasons: list[str] = field(default_factory=list)
