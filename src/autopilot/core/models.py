"""The data shapes passed between the stages of the pipeline."""
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Job:
    """One job listing, in the common shape every connector must produce."""

    source: str                 # for example "greenhouse:examplecompany"
    job_id: str
    title: str
    company: str
    location: str
    url: str
    description: str = ""
    posted: Optional[str] = None            # ISO date or datetime text when the source gives one
    extra: dict = field(default_factory=dict)

    @property
    def key(self) -> str:
        """A stable identity used by the tracker and the approval queue."""
        return f"{self.source}:{self.job_id}"


@dataclass
class ScoredJob:
    job: Job
    score: float                # 0.0 to 1.0
    reasons: list[str] = field(default_factory=list)
