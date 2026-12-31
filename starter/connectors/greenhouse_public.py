"""Connector: a company's PUBLIC Greenhouse job board, through Greenhouse's documented Job Board API.

    https://boards-api.greenhouse.io/v1/boards/<board_token>/jobs?content=true

The board token is the last part of a company's public careers URL (boards.greenhouse.io/<board_token>). Reads job listings only.
"""
import html
import re

from starter.connectors._http import get_json
from starter.models import Job

API = "https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true"


def clean_html(text: str) -> str:
    text = html.unescape(html.unescape(text or ""))
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text)).strip()


def parse(payload: dict, token: str) -> list[Job]:
    """Turns the API's JSON into Job objects. Kept separate from fetch() so it can be tested without the internet."""
    return [Job(source=f"greenhouse:{token}", job_id=str(j.get("id")), title=j.get("title", ""), company=token,
                location=(j.get("location") or {}).get("name", ""), url=j.get("absolute_url", ""),
                description=clean_html(j.get("content", "")), posted=j.get("updated_at"))
            for j in payload.get("jobs", [])]


class GreenhousePublic:
    def __init__(self, board_token: str, pause_seconds: float = 2.0):
        self.name = f"greenhouse:{board_token}"
        self.token, self.pause = board_token, pause_seconds

    def fetch(self) -> list[Job]:
        return parse(get_json(API.format(token=self.token), self.pause), self.token)
