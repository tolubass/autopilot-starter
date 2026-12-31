"""Connector: a company's PUBLIC Ashby job board, through Ashby's public job posting API.

    https://api.ashbyhq.com/posting-api/job-board/<board_name>

<board_name> is the last part of the public careers URL (jobs.ashbyhq.com/<board_name>). Reads job listings only.
"""
from autopilot.agents.search.http import get_json
from autopilot.core.models import Job

API = "https://api.ashbyhq.com/posting-api/job-board/{board}"


def parse(payload: dict, board: str) -> list[Job]:
    jobs = []
    for j in payload.get("jobs", []):
        if j.get("isListed") is False:          # a posting the company has unlisted must not be shown
            continue
        jobs.append(Job(source=f"ashby:{board}", job_id=str(j.get("id")), title=j.get("title", ""), company=board, location=j.get("location") or "",
                        url=j.get("jobUrl", ""), description=(j.get("descriptionPlain") or "").strip(), posted=j.get("publishedAt"),
                        extra={"department": j.get("department"), "remote": j.get("isRemote")}))
    return jobs


class AshbyConnector:
    def __init__(self, board: str, pause_seconds: float = 2.0):
        self.name = f"ashby:{board}"
        self.board, self.pause = board, pause_seconds

    def fetch(self) -> list[Job]:
        return parse(get_json(API.format(board=self.board), self.pause), self.board)
