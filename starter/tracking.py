"""A small SQLite tracker so the program remembers every job it has seen and what happened to it. This is how you avoid seeing the same job twice
and, once you build the applying step, how you make sure you never apply twice to the same posting.

Statuses (you can add more): seen, queued, applied, skipped, interview, offer, rejected.
"""
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_DB = Path("data") / "tracker.db"


def connect(path: Path = DEFAULT_DB) -> sqlite3.Connection:
    path = Path(path)
    if str(path) != ":memory:":
        path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.execute("""CREATE TABLE IF NOT EXISTS jobs (
        job_key TEXT PRIMARY KEY, title TEXT, company TEXT, url TEXT, score REAL, status TEXT NOT NULL,
        first_seen TEXT NOT NULL, updated TEXT NOT NULL, note TEXT)""")
    return conn


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def is_known(conn: sqlite3.Connection, job_key: str) -> bool:
    return conn.execute("SELECT 1 FROM jobs WHERE job_key = ?", (job_key,)).fetchone() is not None


def record(conn: sqlite3.Connection, job_key: str, title: str, company: str, url: str, score: float, status: str = "seen") -> bool:
    """Adds a job. Returns False (and changes nothing) if it is already tracked."""
    if is_known(conn, job_key):
        return False
    conn.execute("INSERT INTO jobs VALUES (?,?,?,?,?,?,?,?,NULL)", (job_key, title, company, url, score, status, _now(), _now()))
    conn.commit()
    return True


def set_status(conn: sqlite3.Connection, job_key: str, status: str, note: str | None = None) -> None:
    if not is_known(conn, job_key):
        raise KeyError(job_key)
    conn.execute("UPDATE jobs SET status = ?, updated = ?, note = COALESCE(?, note) WHERE job_key = ?", (status, _now(), note, job_key))
    conn.commit()


def counts(conn: sqlite3.Connection) -> dict[str, int]:
    return dict(conn.execute("SELECT status, COUNT(*) FROM jobs GROUP BY status").fetchall())
