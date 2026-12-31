"""Connector: the public Remotive remote-jobs feed.

    https://remotive.com/api/remote-jobs?category=<category>

Remotive asks users of its feed to keep requests few (a handful per day) and to link back to the job on remotive.com. This connector makes ONE request per call:
call it rarely, do not loop it, and keep the job URL it returns when you show or share a job.
"""
import html
import re

from starter.connectors._http import get_json
from starter.models import Job

API = "https://remotive.com/api/remote-jobs"


def _plain(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(text or ""))).strip()


def parse(payload: dict) -> list[Job]:
    return [Job(source="remotive", job_id=str(j.get("id")), title=j.get("title", ""), company=j.get("company_name", ""),
                location=j.get("candidate_required_location") or "remote", url=j.get("url", ""), description=_plain(j.get("description", "")),
                posted=j.get("publication_date"), extra={"category": j.get("category"), "salary": j.get("salary")})
            for j in payload.get("jobs", [])]


class RemotivePublic:
    def __init__(self, category: str | None = None, pause_seconds: float = 2.0):
        self.name = "remotive" + (f":{category}" if category else "")
        self.category, self.pause = category, pause_seconds

    def fetch(self) -> list[Job]:
        url = API + (f"?category={self.category}" if self.category else "")
        return parse(get_json(url, self.pause))
