"""Connector: the public Jobicy remote-jobs feed (no key needed).

    https://jobicy.com/api/v2/remote-jobs?count=50&tag=<keyword>

Jobicy asks users of its feed to credit Jobicy with a link to the source and to send people to the original job URL. This connector keeps that URL in
Job.url; keep it when you show or share a job.
"""
from urllib.parse import quote

from autopilot.agents.search.connectors._text import clean_html
from autopilot.agents.search.http import get_json
from autopilot.core.models import Job

API = "https://jobicy.com/api/v2/remote-jobs"


def _first(value):
    return ", ".join(value) if isinstance(value, list) else (value or "")


def parse(payload: dict) -> list[Job]:
    return [Job(source="jobicy", job_id=str(j.get("id")), title=j.get("jobTitle", ""), company=j.get("companyName", ""),
                location=_first(j.get("jobGeo")) or "remote", url=j.get("url", ""),
                description=clean_html(j.get("jobDescription") or j.get("jobExcerpt")), posted=j.get("pubDate"),
                extra={"industry": _first(j.get("jobIndustry")), "type": _first(j.get("jobType")), "level": j.get("jobLevel")})
            for j in payload.get("jobs", [])]


class JobicyConnector:
    def __init__(self, tag: str | None = None, pause_seconds: float = 2.0):
        self.name = "jobicy" + (f":{tag}" if tag else "")
        self.tag, self.pause = tag, pause_seconds

    def fetch(self) -> list[Job]:
        url = f"{API}?count=50" + (f"&tag={quote(self.tag)}" if self.tag else "")
        return parse(get_json(url, self.pause))
