"""The connector contract. To add a job source, write a class with a `name` and a `fetch()` method that returns a list of Job objects.

Rules every connector must follow (see DOCUMENTATION.md, "Safety and ethics"):
  - use the source's documented public API or public pages only;
  - respect robots.txt and the site's terms;
  - read through autopilot.agents.search.http.get_json, which pauses between requests;
  - never try to get around a login, CAPTCHA, rate limit or bot detection.
"""
from typing import Protocol, runtime_checkable

from autopilot.core.models import Job


@runtime_checkable
class Connector(Protocol):
    name: str

    def fetch(self) -> list[Job]:
        ...
