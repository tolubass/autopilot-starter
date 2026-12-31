"""Connector: the public Remote OK feed (no key needed).

    https://remoteok.com/api

Remote OK's terms require that you link back to the job on remoteok.com and mention Remote OK as the source. Job.url is that link: keep it when you show
or share a job, and do not use the Remote OK logo.
"""
from autopilot.agents.search.connectors._text import clean_html
from autopilot.agents.search.http import get_json
from autopilot.core.models import Job

API = "https://remoteok.com/api"


def parse(payload) -> list[Job]:
    rows = payload if isinstance(payload, list) else []
    jobs = []
    for j in rows:
        if not isinstance(j, dict) or not j.get("position"):          # the first element of the feed is a legal notice, not a job
            continue
        jobs.append(Job(source="remoteok", job_id=str(j.get("id") or j.get("slug")), title=j.get("position", ""), company=j.get("company", ""),
                        location=j.get("location") or "remote", url=j.get("url") or j.get("apply_url") or "",
                        description=clean_html(j.get("description")), posted=(j.get("date") or "")[:10] or None,
                        extra={"tags": j.get("tags") or []}))
    return jobs


class RemoteOkConnector:
    name = "remoteok"

    def __init__(self, pause_seconds: float = 2.0):
        self.pause = pause_seconds

    def fetch(self) -> list[Job]:
        return parse(get_json(API, self.pause))
