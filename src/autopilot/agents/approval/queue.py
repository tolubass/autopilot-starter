"""A human-approval queue kept in a plain JSON file. The rule it enforces: NOTHING is applied for unless a person marked it 'approved'.

States: pending, approved, rejected. Code that is about to act on a job (apply, send, fill a form) must call `require_approved(key)` first. It raises
ApprovalError for anything that is not explicitly approved, including keys the queue has never seen.
"""
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from autopilot.core.errors import ApprovalError

STATES = ("pending", "approved", "rejected")


class ApprovalQueue:
    def __init__(self, path: str | Path = Path("data") / "approval_queue.json"):
        self.path = Path(path)

    # ---- storage (atomic: a crash never leaves a half-written file) ----
    def _load(self) -> dict:
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    def _save(self, data: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, self.path)

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat(timespec="seconds")

    # ---- operations ----
    def add(self, key: str, title: str, company: str, url: str, score: float) -> bool:
        """Adds a job as pending. Returns False (and changes nothing) if it is already in the queue in any state."""
        data = self._load()
        if key in data:
            return False
        data[key] = {"title": title, "company": company, "url": url, "score": score, "state": "pending", "added": self._now(), "note": None}
        self._save(data)
        return True

    def set_state(self, key: str, state: str, note: str | None = None) -> None:
        if state not in STATES:
            raise ValueError(f"state must be one of {STATES}")
        data = self._load()
        if key not in data:
            raise KeyError(key)
        data[key].update({"state": state, "decided": self._now(), "note": note if note is not None else data[key].get("note")})
        self._save(data)

    def state_of(self, key: str) -> str | None:
        return self._load().get(key, {}).get("state")

    def is_approved(self, key: str) -> bool:
        return self.state_of(key) == "approved"

    def require_approved(self, key: str) -> None:
        """The guard to call before acting on a job. Raises ApprovalError unless a person approved this exact job."""
        state = self.state_of(key)
        if state != "approved":
            raise ApprovalError(f"'{key}' is {'not in the queue' if state is None else state}: a person must approve it first")

    def items(self, state: str | None = None) -> list[tuple[str, dict]]:
        return [(k, v) for k, v in self._load().items() if state is None or v["state"] == state]

    def stats(self) -> dict[str, int]:
        out = {s: 0 for s in STATES}
        for _, v in self.items():
            out[v["state"]] += 1
        return out
