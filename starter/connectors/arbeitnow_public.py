"""Connector: the public Arbeitnow job board feed (mostly jobs in Europe).

    https://www.arbeitnow.com/api/job-board-api            (add ?page=2 for more)

This is a job board feed, not an employer page: always open the job on the employer's side and check the real requirements before you rely on it.
"""
import html
import re
from datetime import datetime, timezone

from starter.connectors._http import get_json
from starter.models import Job

API = "https://www.arbeitnow.com/api/job-board-api"


def _plain(text: str) -> str:
    text = html.unescape(html.unescape(text or ""))
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text)).strip()


def parse(payload: dict) -> list[Job]:
    jobs = []
    for j in payload.get("data", []):
        created = j.get("created_at")
        posted = datetime.fromtimestamp(int(created), timezone.utc).date().isoformat() if str(created).isdigit() else None
        jobs.append(Job(source="arbeitnow", job_id=str(j.get("slug")), title=j.get("title", ""), company=j.get("company_name", ""),
                        location=j.get("location") or ("remote" if j.get("remote") else ""), url=j.get("url", ""),
                        description=_plain(j.get("description", "")), posted=posted, extra={"tags": j.get("tags"), "remote": j.get("remote")}))
    return jobs


class ArbeitnowPublic:
    def __init__(self, pages: int = 3, pause_seconds: float = 2.0):
        self.name = "arbeitnow"
        self.pages, self.pause = max(1, pages), pause_seconds

    def fetch(self) -> list[Job]:
        out: list[Job] = []
        for page in range(1, self.pages + 1):
            url = f"{API}?page={page}"
            batch = parse(get_json(url, self.pause))
            if not batch:
                break
            out += batch
        return out
