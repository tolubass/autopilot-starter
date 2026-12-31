"""Connector: a company's PUBLIC Workable job list, through Workable's public widget API.

    https://apply.workable.com/api/v1/widget/accounts/<account>?details=true

<account> is the last part of the public careers URL (apply.workable.com/<account>). Reads job listings only.
"""
import re

from starter.connectors._http import get_json
from starter.models import Job

API = "https://apply.workable.com/api/v1/widget/accounts/{account}?details=true"


def _plain(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text or "")).strip()


def parse(payload: dict, account: str) -> list[Job]:
    jobs = []
    for j in payload.get("jobs", []):
        place = ", ".join(x for x in (j.get("city"), j.get("state"), j.get("country")) if x)
        if j.get("telecommuting"):
            place = (place + " (remote possible)").strip()
        jobs.append(Job(source=f"workable:{account}", job_id=str(j.get("shortcode")), title=j.get("title", ""), company=payload.get("name") or account,
                        location=place, url=j.get("url") or j.get("application_url", ""), description=_plain(j.get("description", "")),
                        posted=j.get("published_on"), extra={"department": j.get("department")}))
    return jobs


class WorkablePublic:
    def __init__(self, account: str, pause_seconds: float = 2.0):
        self.name = f"workable:{account}"
        self.account, self.pause = account, pause_seconds

    def fetch(self) -> list[Job]:
        return parse(get_json(API.format(account=self.account), self.pause), self.account)
