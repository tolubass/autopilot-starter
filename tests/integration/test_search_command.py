"""Integration test of the broad `search` command: real CLI code, real tracker and queue, fake feeds (no network)."""
import argparse
import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from autopilot import cli
from autopilot.core.config import Settings
from autopilot.core.models import Job


class Feed:
    def __init__(self, name, jobs):
        self.name, self._jobs = name, jobs

    def fetch(self):
        return list(self._jobs)


def j(i, title, loc="Worldwide", src="feed"):
    return Job(src, str(i), title, f"Co{i}", loc, f"https://example.org/{src}/{i}", "python sql")


class SearchCommandTests(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.settings = Settings(data_dir=self.dir / "data", pause_seconds=2.0, timeout_seconds=20.0, log_level="INFO")
        self.feeds = {"arbeitnow": Feed("arbeitnow", [j(1, "Senior Data Analyst", src="a"), j(2, "Data Engineer", src="a"), j(3, "Chef", src="a")]),
                      "remoteok": Feed("remoteok", [j(4, "Data Analyst", "Remote", "r"), j(5, "Data Analyst", "Paris", "r")])}
        patch = mock.patch("autopilot.cli.build", lambda spec, pause=2.0: self.feeds.get(spec, Feed(spec, [])))
        patch.start()
        self.addCleanup(patch.stop)
        mem = mock.patch("autopilot.core.memory.free_gb", lambda: 4.0)
        mem.start()
        self.addCleanup(mem.stop)

    def args(self, **kw):
        base = dict(query=["data analyst"], where=None, country=None, profile=str(self.dir / "none.yaml"), top=10, dry_run=False, digest=False)
        return argparse.Namespace(**{**base, **kw})

    def run_search(self, **kw):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cli.cmd_search(self.args(**kw), self.settings)
        return code, out.getvalue()

    def test_only_relevant_titles_are_queued_and_none_are_approved(self):
        code, out = self.run_search()
        self.assertEqual(code, 0)
        self.assertIn("Senior Data Analyst", out)
        self.assertNotIn("Data Engineer", out)
        self.assertNotIn("Chef", out)
        from autopilot.agents.approval import ApprovalQueue
        q = ApprovalQueue(self.settings.queue_path)
        self.assertEqual(len(q.items()), 3)
        self.assertEqual(q.stats()["pending"], 3)

    def test_where_limits_locations(self):
        code, out = self.run_search(where=["remote"])
        self.assertEqual(code, 0)
        self.assertIn("(Remote)", out)
        self.assertNotIn("Paris", out)

    def test_dry_run_writes_nothing_and_a_second_real_run_finds_nothing_new(self):
        self.run_search(dry_run=True)
        self.assertFalse(self.settings.data_dir.exists())
        self.run_search()
        _, out = self.run_search()
        self.assertIn("0 new job(s)", out)

    def test_it_credits_the_feeds(self):
        self.assertIn("Open each link to see the original listing", self.run_search(dry_run=True)[1])

    def test_a_profile_is_used_for_scoring_when_present(self):
        prof = self.dir / "profile.yaml"
        prof.write_text("target_titles: [nothing]\nskills: [python, sql]\n", encoding="utf-8")
        _, out = self.run_search(profile=str(prof), dry_run=True)
        self.assertIn("skills", out)


if __name__ == "__main__":
    unittest.main()
