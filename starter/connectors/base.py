"""The connector contract. To add a job source, write a class with a `fetch()` method that returns a list of Job objects.

Rules every connector must follow (see DOCUMENTATION.md, section "Safety rules"):
  - use the source's public API or public pages only;
  - respect robots.txt and the site's terms;
  - wait between requests, and never try to get around a login, CAPTCHA or rate limit.
"""
from typing import Protocol

from starter.models import Job


class Connector(Protocol):
    name: str

    def fetch(self) -> list[Job]:
        ...
