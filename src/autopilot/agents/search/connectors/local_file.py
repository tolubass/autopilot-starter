"""Connector: jobs from a local JSON file. Useful for demos, offline development and end-to-end tests: no network, no rate limits.

    file:<path>      for example  file:tests/fixtures/jobs_local.json

The file must contain a JSON list of objects with at least: id, title, company, location, url. Optional: description, posted.
"""
import json
from pathlib import Path

from autopilot.core.errors import SourceError
from autopilot.core.models import Job

REQUIRED = ("id", "title", "company", "location", "url")


def parse(items: list, label: str = "file") -> list[Job]:
    if not isinstance(items, list):
        raise SourceError("the file must contain a JSON list of jobs")
    jobs = []
    for n, it in enumerate(items, 1):
        missing = [k for k in REQUIRED if k not in it]
        if missing:
            raise SourceError(f"job number {n} is missing: {', '.join(missing)}")
        jobs.append(Job(source=f"file:{label}", job_id=str(it["id"]), title=it["title"], company=it["company"], location=it["location"], url=it["url"],
                        description=it.get("description", ""), posted=it.get("posted")))
    return jobs


class LocalFileConnector:
    def __init__(self, path: str):
        self.path = Path(path)
        self.name = f"file:{self.path.name}"

    def fetch(self) -> list[Job]:
        try:
            return parse(json.loads(self.path.read_text(encoding="utf-8")), self.path.name)
        except (OSError, ValueError) as exc:
            raise SourceError(f"could not read {self.path} ({type(exc).__name__})") from exc
