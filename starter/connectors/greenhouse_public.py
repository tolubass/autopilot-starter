"""Example connector: reads a company's PUBLIC Greenhouse job board through Greenhouse's documented public Job Board API.

    https://boards-api.greenhouse.io/v1/boards/<board_token>/jobs?content=true

The board token is the last part of a company's public careers URL (for example boards.greenhouse.io/<board_token>). This reads job listings only. It never logs in and never fills a form.
"""
import html
import json
import re
import time
import urllib.error
import urllib.request

from starter.models import Job

API = "https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true"
USER_AGENT = "autopilot-starter/0.1 (personal job search; reads public job lists only)"


def _clean(text: str) -> str:
    text = html.unescape(html.unescape(text or ""))
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text)).strip()


def parse(payload: dict, token: str) -> list[Job]:
    """Turns the API's JSON into Job objects. Separate from fetch() so it can be tested without the internet."""
    jobs = []
    for j in payload.get("jobs", []):
        jobs.append(Job(source=f"greenhouse:{token}", job_id=str(j.get("id")), title=j.get("title", ""), company=token,
                        location=(j.get("location") or {}).get("name", ""), url=j.get("absolute_url", ""),
                        description=_clean(j.get("content", "")), posted=j.get("updated_at")))
    return jobs


class GreenhousePublic:
    def __init__(self, board_token: str, pause_seconds: float = 2.0, timeout: float = 20.0):
        self.name = f"greenhouse:{board_token}"
        self.token, self.pause, self.timeout = board_token, pause_seconds, timeout

    def fetch(self) -> list[Job]:
        req = urllib.request.Request(API.format(token=self.token), headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                payload = json.loads(r.read(8_000_000).decode("utf-8", "replace"))
        except (urllib.error.URLError, ValueError) as exc:
            raise RuntimeError(f"could not read board '{self.token}': {type(exc).__name__}") from exc
        finally:
            time.sleep(self.pause)          # be polite: one request, then wait
        return parse(payload, self.token)
