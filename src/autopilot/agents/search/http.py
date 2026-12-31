"""One polite way to read a public JSON API. Every connector uses it, so the rules are enforced in one place:
  - an honest User-Agent that says what the program is;
  - a size cap on the response;
  - a pause after every request (be kind to the site);
  - a plain error (no secrets, no page contents) when something fails.
It never logs in, never sends cookies and never follows a challenge page. If a site says no (HTTP 401, 403, 429), stop and leave that source alone.
"""
import json
import logging
import time
import urllib.error
import urllib.request

from autopilot import __version__
from autopilot.core.errors import SourceError

log = logging.getLogger("autopilot.http")
USER_AGENT = f"autopilot-starter/{__version__} (personal job search; reads public job lists only)"
MAX_BYTES = 8_000_000
BLOCKED_CODES = (401, 403, 429)


def get_json(url: str, pause: float = 2.0, timeout: float = 20.0, headers: dict | None = None, max_bytes: int = MAX_BYTES):
    """Fetches one URL and returns the parsed JSON. Always waits `pause` seconds afterwards, success or failure."""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read(max_bytes + 1)
        if len(body) > max_bytes:
            raise SourceError(f"the source answered with more than {max_bytes} bytes: refusing to read it")
        return json.loads(body.decode("utf-8", "replace"))
    except urllib.error.HTTPError as exc:
        hint = " (blocked or rate limited: stop and try later)" if exc.code in BLOCKED_CODES else ""
        raise SourceError(f"the source answered HTTP {exc.code}{hint}") from exc
    except (urllib.error.URLError, ValueError, TimeoutError) as exc:
        raise SourceError(f"could not read the source ({type(exc).__name__})") from exc
    finally:
        log.debug("request finished; pausing %.1f seconds", pause)
        time.sleep(pause)
