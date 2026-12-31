"""One polite way to read a public JSON API. Every connector uses it, so the rules are enforced in one place:
  - an honest User-Agent that says what the program is;
  - a size cap on the response;
  - a pause after every request (be kind to the site);
  - a plain error (no secrets, no page contents) when something fails.
It never logs in, never sends cookies and never follows a challenge page. If a site says no (HTTP 401, 403, 429), stop and leave that source alone.
"""
import json
import time
import urllib.error
import urllib.request

USER_AGENT = "autopilot-starter/0.2 (personal job search; reads public job lists only)"
MAX_BYTES = 8_000_000


class SourceError(RuntimeError):
    """A source could not be read. The message is safe to print."""


def get_json(url: str, pause: float = 2.0, timeout: float = 20.0, headers: dict | None = None):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read(MAX_BYTES).decode("utf-8", "replace"))
    except urllib.error.HTTPError as exc:
        raise SourceError(f"the source answered HTTP {exc.code}" + (" (blocked or rate limited: stop and try later)" if exc.code in (401, 403, 429) else "")) from exc
    except (urllib.error.URLError, ValueError, TimeoutError) as exc:
        raise SourceError(f"could not read the source ({type(exc).__name__})") from exc
    finally:
        time.sleep(pause)
