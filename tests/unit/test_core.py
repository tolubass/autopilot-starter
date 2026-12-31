"""Unit tests for autopilot.core: models, settings, errors, profile checks, memory tiers and logging."""
import logging
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from autopilot.core import memory, profile
from autopilot.core.config import MIN_PAUSE_SECONDS, Settings
from autopilot.core.errors import ApprovalError, AutopilotError, ConfigError, ProfileError, SourceError
from autopilot.core.logging_setup import setup_logging
from autopilot.core.models import Job, ScoredJob
from tests import FIXTURES


class ModelTests(unittest.TestCase):
    def test_job_key_is_source_and_id(self):
        self.assertEqual(Job("greenhouse:acme", "7", "T", "C", "L", "u").key, "greenhouse:acme:7")

    def test_defaults(self):
        j = Job("s", "1", "T", "C", "L", "u")
        self.assertEqual((j.description, j.posted, j.extra), ("", None, {}))

    def test_extra_dicts_are_not_shared_between_jobs(self):
        a, b = Job("s", "1", "T", "C", "L", "u"), Job("s", "2", "T", "C", "L", "u")
        a.extra["x"] = 1
        self.assertEqual(b.extra, {})

    def test_scored_job_defaults(self):
        self.assertEqual(ScoredJob(Job("s", "1", "T", "C", "L", "u"), 0.5).reasons, [])


class ErrorTests(unittest.TestCase):
    def test_every_error_is_an_autopilot_error(self):
        for exc in (ConfigError, ProfileError, SourceError, ApprovalError):
            self.assertTrue(issubclass(exc, AutopilotError))


class SettingsTests(unittest.TestCase):
    def test_defaults(self):
        s = Settings.from_env({})
        self.assertEqual((s.data_dir, s.pause_seconds, s.timeout_seconds, s.log_level), (Path("data"), 2.0, 20.0, "INFO"))

    def test_paths_derive_from_data_dir(self):
        s = Settings.from_env({"AUTOPILOT_DATA_DIR": "mydata"})
        self.assertEqual((s.tracker_path, s.queue_path), (Path("mydata/tracker.db"), Path("mydata/approval_queue.json")))

    def test_values_are_read_from_the_environment(self):
        s = Settings.from_env({"AUTOPILOT_PAUSE_SECONDS": "3.5", "AUTOPILOT_TIMEOUT_SECONDS": "9", "AUTOPILOT_LOG_LEVEL": "debug"})
        self.assertEqual((s.pause_seconds, s.timeout_seconds, s.log_level), (3.5, 9.0, "DEBUG"))

    def test_politeness_floor_cannot_be_lowered(self):
        with self.assertRaises(ConfigError) as ctx:
            Settings.from_env({"AUTOPILOT_PAUSE_SECONDS": str(MIN_PAUSE_SECONDS - 0.1)})
        self.assertIn("polite", str(ctx.exception))

    def test_bad_numbers_and_levels_are_refused(self):
        for env in ({"AUTOPILOT_PAUSE_SECONDS": "fast"}, {"AUTOPILOT_TIMEOUT_SECONDS": "0"}, {"AUTOPILOT_LOG_LEVEL": "LOUD"}):
            with self.assertRaises(ConfigError):
                Settings.from_env(env)


class ProfileTests(unittest.TestCase):
    def test_loads_a_valid_file(self):
        p = profile.load(FIXTURES / "profile_test.yaml")
        self.assertEqual(p["target_titles"][0], "data analyst")
        self.assertEqual(profile.problems(p), [])

    def test_missing_file(self):
        with self.assertRaises(ProfileError) as ctx:
            profile.load("nope.yaml")
        self.assertIn("profile.example.yaml", str(ctx.exception))

    def test_invalid_yaml_and_wrong_shape(self):
        d = Path(tempfile.mkdtemp())
        (d / "bad.yaml").write_text("a: [unclosed", encoding="utf-8")
        (d / "list.yaml").write_text("- a\n- b\n", encoding="utf-8")
        for name in ("bad.yaml", "list.yaml"):
            with self.assertRaises(ProfileError):
                profile.load(d / name)

    def test_empty_lists_example_name_and_wrong_types_are_reported(self):
        out = profile.problems({"name": "Alex Example", "target_titles": [], "skills": ["python"]})
        self.assertTrue(any("target_titles" in x for x in out) and any("example profile" in x for x in out))
        self.assertTrue(any("must be a list" in x for x in profile.problems({"target_titles": "analyst", "skills": ["x"]})))
        self.assertTrue(any("whole number" in x for x in profile.problems({"target_titles": ["a"], "skills": ["x"], "max_years_required": "three"})))


class MemoryTests(unittest.TestCase):
    def test_tier_boundaries(self):
        cases = [(2.0, "GREEN"), (1.5, "GREEN"), (1.49, "YELLOW"), (0.8, "YELLOW"), (0.79, "ORANGE"), (0.5, "ORANGE"), (0.49, "RED"), (0.0, "RED"), (None, "UNKNOWN")]
        for gb, tier in cases:
            self.assertEqual(memory.tier_of(gb), tier, gb)

    def test_browser_gate_defaults_to_no_when_unknown_or_low(self):
        self.assertFalse(memory.can_start_browser(0.0))
        self.assertFalse(memory.can_start_browser(1.19))
        self.assertTrue(memory.can_start_browser(1.2))
        self.assertTrue(memory.can_start_browser(4.0))

    def test_override_from_the_environment(self):
        with mock.patch.dict(os.environ, {"AUTOPILOT_ASSUME_FREE_GB": "3.25"}):
            self.assertEqual(memory.free_gb(), 3.25)
        with mock.patch.dict(os.environ, {"AUTOPILOT_ASSUME_FREE_GB": "lots"}):      # a bad value is ignored, not trusted
            v = memory.free_gb()
            self.assertTrue(v is None or v > 0)

    def test_free_gb_is_a_number_or_none(self):
        v = memory.free_gb()
        self.assertTrue(v is None or v > 0)


class LoggingTests(unittest.TestCase):
    def test_setup_is_idempotent_and_sets_the_level(self):
        a, b = setup_logging("DEBUG"), setup_logging("WARNING")
        self.assertIs(a, b)
        self.assertEqual(b.level, logging.WARNING)
        self.assertEqual(sum(1 for h in b.handlers if getattr(h, "_autopilot", False)), 1)


if __name__ == "__main__":
    unittest.main()
