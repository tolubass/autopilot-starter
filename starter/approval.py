"""A human-approval queue kept in a plain JSON file. The rule it teaches: NOTHING is applied for unless a person marked it 'approved'.

States: pending, approved, rejected. Only `approved` items may ever be acted on, and only by code you write that checks `is_approved(...)` first.
"""
import json
import os
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_PATH = Path("data") / "approval_queue.json"
STATES = ("pending", "approved", "rejected")


def _load(path: Path) -> dict:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _save(data: dict, path: Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)                      # atomic: a crash never leaves a half-written file


def add(job_key: str, title: str, company: str, url: str, score: float, path: Path = DEFAULT_PATH) -> bool:
    """Adds a job as pending. Returns False (and changes nothing) if it is already in the queue in any state."""
    data = _load(path)
    if job_key in data:
        return False
    data[job_key] = {"title": title, "company": company, "url": url, "score": score, "state": "pending",
                     "added": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    _save(data, path)
    return True


def set_state(job_key: str, state: str, path: Path = DEFAULT_PATH) -> None:
    if state not in STATES:
        raise ValueError(f"state must be one of {STATES}")
    data = _load(path)
    if job_key not in data:
        raise KeyError(job_key)
    data[job_key]["state"] = state
    data[job_key]["decided"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    _save(data, path)


def is_approved(job_key: str, path: Path = DEFAULT_PATH) -> bool:
    return _load(path).get(job_key, {}).get("state") == "approved"


def list_items(state: str | None = None, path: Path = DEFAULT_PATH) -> list[tuple[str, dict]]:
    return [(k, v) for k, v in _load(path).items() if state is None or v["state"] == state]


def main(argv: list[str] | None = None) -> int:
    import sys
    a = argv if argv is not None else sys.argv[1:]
    if not a or a[0] not in ("list", "approve", "reject"):
        print("usage: python -m starter.approval list [state] | approve <job_key> | reject <job_key>")
        return 1
    if a[0] == "list":
        for k, v in list_items(a[1] if len(a) > 1 else None):
            print(f"{v['state']:9} {v['score']:.2f}  {v['company']} | {v['title']}\n          {v['url']}\n          key: {k}")
        return 0
    set_state(a[1], "approved" if a[0] == "approve" else "rejected")
    print(f"{a[1]}: {'approved' if a[0] == 'approve' else 'rejected'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
