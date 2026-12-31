"""Connector: a company's PUBLIC Lever job board, through Lever's public Postings API.

    https://api.lever.co/v0/postings/<company>?mode=json

<company> is the last part of the public careers URL (jobs.lever.co/<company>). Reads job listings only.
"""
from datetime import datetime, timezone

from autopilot.agents.search.http import get_json
from autopilot.core.models import Job

API = "https://api.lever.co/v0/postings/{company}?mode=json"


def parse(payload: list, company: str) -> list[Job]:
    jobs = []
    for p in payload if isinstance(payload, list) else []:
        cats = p.get("categories") or {}
        created = p.get("createdAt")
        posted = datetime.fromtimestamp(created / 1000, timezone.utc).date().isoformat() if isinstance(created, (int, float)) else None
        jobs.append(Job(source=f"lever:{company}", job_id=str(p.get("id")), title=p.get("text", ""), company=company, location=cats.get("location") or "",
                        url=p.get("hostedUrl", ""), description=(p.get("descriptionPlain") or "").strip(), posted=posted,
                        extra={"team": cats.get("team"), "commitment": cats.get("commitment")}))
    return jobs


class LeverConnector:
    def __init__(self, company: str, pause_seconds: float = 2.0):
        self.name = f"lever:{company}"
        self.company, self.pause = company, pause_seconds

    def fetch(self) -> list[Job]:
        return parse(get_json(API.format(company=self.company), self.pause), self.company)
