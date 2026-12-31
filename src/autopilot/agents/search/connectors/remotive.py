"""Connector: the public Remotive remote-jobs feed.

    https://remotive.com/api/remote-jobs?category=<category>

Remotive asks users of its feed to keep requests few (a handful per day) and to link back to the job on remotive.com. This connector makes ONE request per
call: call it rarely, do not loop it, and keep the job URL it returns when you show or share a job.
"""
from urllib.parse import quote

from autopilot.agents.search.connectors._text import clean_html
from autopilot.agents.search.http import get_json
from autopilot.core.models import Job

API = "https://remotive.com/api/remote-jobs"


def parse(payload: dict) -> list[Job]:
    return [Job(source="remotive", job_id=str(j.get("id")), title=j.get("title", ""), company=j.get("company_name", ""),
                location=j.get("candidate_required_location") or "remote", url=j.get("url", ""), description=clean_html(j.get("description")),
                posted=j.get("publication_date"), extra={"category": j.get("category"), "salary": j.get("salary")})
            for j in payload.get("jobs", [])]


class RemotiveConnector:
    def __init__(self, category: str | None = None, pause_seconds: float = 2.0, search: str | None = None):
        self.name = "remotive" + (f":{category}" if category else "") + (f":search={search}" if search else "")
        self.category, self.pause, self.search = category, pause_seconds, search

    def fetch(self) -> list[Job]:
        params = [f"category={quote(self.category)}"] if self.category else []
        if self.search:
            params.append(f"search={quote(self.search)}")
        return parse(get_json(API + ("?" + "&".join(params) if params else ""), self.pause))
