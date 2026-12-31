"""Connector: the Adzuna job search API (needs your own free API keys: https://developer.adzuna.com).

    https://api.adzuna.com/v1/api/jobs/<country>/search/<page>?app_id=...&app_key=...&what=...&where=...

Put ADZUNA_APP_ID and ADZUNA_APP_KEY in your private .env file (never in the code, never in git). <country> is a two-letter code such as gb, de, nl, us, ca, au.
"""
import os
import urllib.parse

from autopilot.agents.search.http import get_json
from autopilot.core.errors import SourceError
from autopilot.core.models import Job

API = "https://api.adzuna.com/v1/api/jobs/{country}/search/{page}"


def parse(payload: dict, country: str) -> list[Job]:
    return [Job(source=f"adzuna:{country}", job_id=str(j.get("id")), title=j.get("title", ""), company=(j.get("company") or {}).get("display_name", ""),
                location=(j.get("location") or {}).get("display_name", ""), url=j.get("redirect_url", ""), description=(j.get("description") or "").strip(),
                posted=j.get("created"), extra={"salary_min": j.get("salary_min"), "salary_max": j.get("salary_max")})
            for j in payload.get("results", [])]


class AdzunaConnector:
    def __init__(self, country: str, what: str = "", where: str = "", results: int = 30, pause_seconds: float = 2.0):
        self.name = f"adzuna:{country}"
        self.country, self.what, self.where, self.results, self.pause = country.lower(), what, where, min(results, 50), pause_seconds

    def fetch(self) -> list[Job]:
        app_id, app_key = os.environ.get("ADZUNA_APP_ID"), os.environ.get("ADZUNA_APP_KEY")
        if not app_id or not app_key:
            raise SourceError("ADZUNA_APP_ID and ADZUNA_APP_KEY are not set in your environment (.env)")
        query = urllib.parse.urlencode({"app_id": app_id, "app_key": app_key, "what": self.what, "where": self.where, "results_per_page": self.results,
                                        "content-type": "application/json"})
        return parse(get_json(API.format(country=self.country, page=1) + "?" + query, self.pause), self.country)
