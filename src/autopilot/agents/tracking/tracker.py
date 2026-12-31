"""A small SQLite tracker so the program remembers every job it has seen and what happened to it. This is how you avoid seeing the same job twice and, once
you build the applying step, how you make sure you never apply twice to the same posting.

Statuses (you can add more): seen, queued, applied, skipped, interview, offer, rejected.
"""
import csv
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

STATUSES = ("seen", "queued", "applied", "skipped", "interview", "offer", "rejected")
COLUMNS = ("job_key", "title", "company", "url", "score", "status", "first_seen", "updated", "note")


class Tracker:
    def __init__(self, path: str | Path = Path("data") / "tracker.db"):
        self.path = Path(path)
        if str(self.path) != ":memory:":
            self.path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.path))
        self.conn.execute("""CREATE TABLE IF NOT EXISTS jobs (
            job_key TEXT PRIMARY KEY, title TEXT, company TEXT, url TEXT, score REAL, status TEXT NOT NULL,
            first_seen TEXT NOT NULL, updated TEXT NOT NULL, note TEXT)""")

    def close(self) -> None:
        self.conn.close()

    def __enter__(self) -> "Tracker":
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat(timespec="seconds")

    def is_known(self, job_key: str) -> bool:
        return self.conn.execute("SELECT 1 FROM jobs WHERE job_key = ?", (job_key,)).fetchone() is not None

    def record(self, job_key: str, title: str, company: str, url: str, score: float, status: str = "seen") -> bool:
        """Adds a job. Returns False (and changes nothing) if it is already tracked."""
        if status not in STATUSES:
            raise ValueError(f"status must be one of {STATUSES}")
        if self.is_known(job_key):
            return False
        self.conn.execute("INSERT INTO jobs VALUES (?,?,?,?,?,?,?,?,NULL)", (job_key, title, company, url, score, status, self._now(), self._now()))
        self.conn.commit()
        return True

    def set_status(self, job_key: str, status: str, note: str | None = None) -> None:
        if status not in STATUSES:
            raise ValueError(f"status must be one of {STATUSES}")
        if not self.is_known(job_key):
            raise KeyError(job_key)
        self.conn.execute("UPDATE jobs SET status = ?, updated = ?, note = COALESCE(?, note) WHERE job_key = ?", (status, self._now(), note, job_key))
        self.conn.commit()

    def counts(self) -> dict[str, int]:
        return dict(self.conn.execute("SELECT status, COUNT(*) FROM jobs GROUP BY status").fetchall())

    def list_jobs(self, status: str | None = None) -> list[dict]:
        sql = "SELECT " + ", ".join(COLUMNS) + " FROM jobs" + (" WHERE status = ?" if status else "") + " ORDER BY first_seen"
        rows = self.conn.execute(sql, (status,) if status else ()).fetchall()
        return [dict(zip(COLUMNS, r)) for r in rows]

    def export_csv(self, path: str | Path) -> int:
        """Writes every tracked job to a CSV file you can open in a spreadsheet. Returns the number of rows."""
        rows = self.list_jobs()
        with Path(path).open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=COLUMNS)
            w.writeheader()
            w.writerows(rows)
        return len(rows)
