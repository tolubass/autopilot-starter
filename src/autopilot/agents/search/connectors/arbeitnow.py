"""Connector: the public Arbeitnow job board feed (mostly jobs in Europe).

    https://www.arbeitnow.com/api/job-board-api            (add ?page=2 for more)

This is a job board feed, not an employer page: always open the job on the employer's side and check the real requirements before you rely on it.
"""
from datetime import datetime, timezone

from autopilot.agents.search.connectors._text import clean_html
from autopilot.agents.search.http import get_json
from autopilot.core.models import Job

API = "https://www.arbeitnow.com/api/job-board-api"


def parse(payload: dict) -> list[Job]:
    jobs = []
    for j in payload.get("data", []):
        created = j.get("created_at")
        posted = datetime.fromtimestamp(int(created), timezone.utc).date().isoformat() if str(created).isdigit() else None
        jobs.append(Job(source="arbeitnow", job_id=str(j.get("slug")), title=j.get("title", ""), company=j.get("company_name", ""),
                        location=j.get("location") or ("remote" if j.get("remote") else ""), url=j.get("url", ""), description=clean_html(j.get("description")),
                        posted=posted, extra={"tags": j.get("tags"), "remote": j.get("remote")}))
    return jobs


class ArbeitnowConnector:
    def __init__(self, pages: int = 3, pause_seconds: float = 2.0):
        self.name = "arbeitnow"
        self.pages, self.pause = max(1, pages), pause_seconds

    def fetch(self) -> list[Job]:
        out: list[Job] = []
        for page in range(1, self.pages + 1):
            batch = parse(get_json(f"{API}?page={page}", self.pause))
            if not batch:
                break
            out += batch
        return out
