"""End-to-end tests: run the real command line in a subprocess, in a throw-away working folder, using the sample file as the only source."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests import FIXTURES

ROOT = Path(__file__).resolve().parents[2]
PROFILE_TEXT = """name: Test Person
target_titles: [data analyst, machine learning engineer]
skills: [python, sql, statistics]
avoid_title_words: [intern]
preferred_locations: [remote, berlin]
max_years_required: 3
"""


class CliTests(unittest.TestCase):
    def setUp(self):
        self.cwd = Path(tempfile.mkdtemp())
        (self.cwd / "profile.yaml").write_text(PROFILE_TEXT, encoding="utf-8")
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(("AUTOPILOT_", "SMTP_", "ADZUNA_"))}
        self.env["PYTHONPATH"] = str(ROOT / "src")
        self.env["AUTOPILOT_DATA_DIR"] = str(self.cwd / "data")
        self.env["AUTOPILOT_ASSUME_FREE_GB"] = "4"              # tests must not depend on how much RAM the machine has right now
        self.source = f"file:{FIXTURES / 'jobs_local.json'}"

    def cli(self, *args):
        p = subprocess.run([sys.executable, "-m", "autopilot", *args], cwd=self.cwd, env=self.env, capture_output=True, text=True, timeout=60)
        return p.returncode, p.stdout + p.stderr

    def run_source(self, *extra):
        return self.cli("run", "--source", self.source, "--profile", "profile.yaml", *extra)

    def test_version_and_help(self):
        code, out = self.cli("--version")
        self.assertEqual(code, 0)
        self.assertIn("autopilot-starter", out)
        code, out = self.cli("--help")
        self.assertIn("never applies", out)

    def test_dry_run_prints_matches_and_writes_nothing(self):
        code, out = self.run_source("--dry-run")
        self.assertEqual(code, 0, out)
        self.assertIn("Data Analyst", out)
        self.assertIn("Nothing was applied for", out)
        self.assertIn("dry run: nothing saved", out)
        self.assertFalse((self.cwd / "data").exists())

    def test_full_flow_run_queue_approve_track_export(self):
        code, out = self.run_source()
        self.assertEqual(code, 0, out)
        self.assertNotIn("Warehouse Operative", out)
        queue = json.loads((self.cwd / "data" / "approval_queue.json").read_text(encoding="utf-8"))
        self.assertTrue(queue)
        self.assertTrue(all(v["state"] == "pending" for v in queue.values()), "nothing may ever be approved automatically")
        key = next(iter(queue))

        code, out = self.cli("queue", "list", "--state", "pending")
        self.assertIn(key, out)
        code, out = self.cli("queue", "approve", key, "--note", "ok")
        self.assertEqual(code, 0, out)
        code, out = self.cli("queue", "list", "--state", "approved")
        self.assertIn(key, out)

        code, out = self.cli("tracker", "status", key, "applied", "--note", "by hand")
        self.assertEqual(code, 0, out)
        code, out = self.cli("tracker", "summary")
        self.assertIn("applied", out)
        csv_path = self.cwd / "jobs.csv"
        code, out = self.cli("tracker", "export", str(csv_path))
        self.assertEqual(code, 0, out)
        self.assertIn(key, csv_path.read_text(encoding="utf-8"))

    def test_second_run_finds_nothing_new(self):
        self.run_source()
        code, out = self.run_source()
        self.assertEqual(code, 0, out)
        self.assertIn("0 new job(s)", out)

    def test_errors_are_plain_messages_not_tracebacks(self):
        cases = [("run", "--profile", "profile.yaml"), ("run", "--source", "nonsense:x", "--profile", "profile.yaml"),
                 ("run", "--source", self.source, "--profile", "missing.yaml"), ("queue", "approve"), ("queue", "approve", "no-such-key"),
                 ("tracker", "status", "no-such-key", "applied"), ("check-cv", "missing.txt")]
        for args in cases:
            code, out = self.cli(*args)
            self.assertNotEqual(code, 0, args)
            self.assertIn("error", out.lower(), args)
            self.assertNotIn("Traceback", out, args)

    def test_a_failing_source_is_reported_and_the_rest_still_run(self):
        code, out = self.cli("run", "--source", "file:missing.json", "--source", self.source, "--profile", "profile.yaml", "--dry-run")
        self.assertEqual(code, 0, out)
        self.assertIn("skipped", out)
        self.assertIn("Data Analyst", out)

    def test_check_cv(self):
        code, out = self.cli("check-cv", str(FIXTURES / "cv_sample.txt"))
        self.assertEqual(code, 0, out)
        self.assertIn("roles found: 2", out)
        bad = self.cwd / "bad.txt"
        bad.write_text("no headings here", encoding="utf-8")
        code, out = self.cli("check-cv", str(bad))
        self.assertEqual(code, 1)
        self.assertIn("PROBLEM", out)

    def test_doctor(self):
        code, out = self.cli("doctor", "--profile", "profile.yaml")
        self.assertEqual(code, 0, out)
        self.assertIn("memory:", out)
        self.assertIn("profile: profile.yaml", out)

    def test_low_memory_stops_a_run_cleanly(self):
        self.env["AUTOPILOT_ASSUME_FREE_GB"] = "0.2"
        code, out = self.run_source()
        self.assertEqual(code, 0, out)
        self.assertIn("memory is very low", out)
        self.assertFalse((self.cwd / "data" / "approval_queue.json").exists())

    def test_the_politeness_floor_is_enforced_from_the_environment(self):
        self.env["AUTOPILOT_PAUSE_SECONDS"] = "0.1"
        code, out = self.run_source("--dry-run")
        self.assertEqual(code, 1)
        self.assertIn("polite", out)

    def test_env_file_is_read_but_never_overrides_the_real_environment(self):
        (self.cwd / ".env").write_text("AUTOPILOT_LOG_LEVEL=DEBUG\nAUTOPILOT_DATA_DIR=ignored\n", encoding="utf-8")
        code, out = self.run_source()
        self.assertEqual(code, 0, out)
        self.assertTrue((self.cwd / "data").exists())
        self.assertFalse((self.cwd / "ignored").exists())


if __name__ == "__main__":
    unittest.main()
