"""Connector: the public Himalayas remote-jobs API (no key needed).

    https://himalayas.app/jobs/api/search?q=<keyword>      (or /jobs/api for the latest jobs)

Himalayas asks that you credit it as the source and link to the job. Job.url is the link to the listing: keep it when you show or share a job.
"""
from datetime import datetime, timezone
from urllib.parse import quote

from autopilot.agents.search.http import get_json
from autopilot.agents.search.connectors._text import clean_html
from autopilot.core.models import Job

API = "https://himalayas.app/jobs/api"


def _iso(epoch) -> str | None:
    try:
        return datetime.fromtimestamp(int(epoch), tz=timezone.utc).strftime("%Y-%m-%d")
    except (TypeError, ValueError, OverflowError, OSError):
        return None


def parse(payload: dict) -> list[Job]:
    jobs = []
    for j in payload.get("jobs", []):
        where = j.get("locationRestrictions")
        link = j.get("applicationLink") or j.get("guid") or ""
        jobs.append(Job(source="himalayas", job_id=str(j.get("guid") or link), title=j.get("title", ""), company=j.get("companyName", ""),
                        location=", ".join(where) if isinstance(where, list) and where else "remote", url=link,
                        description=clean_html(j.get("description") or j.get("excerpt")), posted=_iso(j.get("pubDate")),
                        extra={"seniority": j.get("seniority"), "employment_type": j.get("employmentType")}))
    return jobs


class HimalayasConnector:
    def __init__(self, query: str | None = None, pause_seconds: float = 2.0):
        self.name = "himalayas" + (f":{query}" if query else "")
        self.query, self.pause = query, pause_seconds

    def fetch(self) -> list[Job]:
        url = f"{API}/search?q={quote(self.query)}&limit=50" if self.query else f"{API}?limit=50"
        return parse(get_json(url, self.pause))
