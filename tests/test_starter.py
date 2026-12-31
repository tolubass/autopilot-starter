"""Tests for the starter. Run: python -m unittest discover -s tests -v   (no internet needed)"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from starter import approval, cv_parser, memory_check  # noqa: E402
from starter.connectors import greenhouse_public  # noqa: E402
from starter.models import Job  # noqa: E402
from starter.scoring import rank, score_job  # noqa: E402

PROFILE = {"target_titles": ["data analyst"], "skills": ["python", "sql"], "avoid_title_words": ["intern"], "preferred_locations": ["remote"]}
CV = """ALEX EXAMPLE
alex@example.org
SUMMARY
Analyst with experience in dashboards.
SKILLS
Python, SQL, Tableau
EXPERIENCE
Data Analyst  March 2022 - Present
Example Corp | Remote
- Built weekly dashboards for the sales team and
  automated the monthly report.
- Cleaned survey data with Python.
Junior Analyst  Jan 2020 - Feb 2022
Sample Ltd | Berlin
- Produced monthly sales reports.
"""


def job(title, desc="", loc="Remote"):
    return Job("test", "1", title, "Example Corp", loc, "https://example.org/1", desc)


class ScoringTests(unittest.TestCase):
    def test_good_match_scores_higher_than_poor_match(self):
        good = score_job(job("Data Analyst", "We use Python and SQL daily"), PROFILE)
        poor = score_job(job("Chef", "Cooking"), PROFILE)
        self.assertGreater(good.score, poor.score)

    def test_avoid_word_scores_zero(self):
        self.assertEqual(score_job(job("Data Analyst Intern", "Python SQL"), PROFILE).score, 0.0)

    def test_rank_filters_and_sorts(self):
        ranked = rank([job("Chef"), job("Data Analyst", "python sql")], PROFILE)
        self.assertEqual([r.job.title for r in ranked], ["Data Analyst"])

    def test_skill_match_is_whole_word(self):
        scored = score_job(job("Engineer", "knows pythonic style"), {"skills": ["python"]})
        self.assertFalse(any("skills" in r for r in scored.reasons))      # 'pythonic' must not count as 'python'
        self.assertTrue(any("skills" in r for r in score_job(job("Engineer", "uses Python daily"), {"skills": ["python"]}).reasons))


class CvParserTests(unittest.TestCase):
    def test_roles_skills_and_wrapped_bullets(self):
        cv = cv_parser.parse_cv(CV)
        self.assertEqual(len(cv["roles"]), 2)
        self.assertEqual(cv["roles"][0]["title"], "Data Analyst")
        self.assertEqual(cv["roles"][0]["employer"], "Example Corp | Remote")
        self.assertEqual(len(cv["roles"][0]["bullets"]), 2)
        self.assertIn("automated the monthly report", cv["roles"][0]["bullets"][0])
        self.assertEqual(cv_parser.check_parse(cv), [])

    def test_unreadable_cv_is_reported_not_hidden(self):
        problems = cv_parser.check_parse(cv_parser.parse_cv("Just some text with no headings"))
        self.assertTrue(any("0 roles" in p for p in problems))


class ApprovalTests(unittest.TestCase):
    def setUp(self):
        self.path = Path(tempfile.mkdtemp()) / "queue.json"

    def test_new_items_are_pending_and_not_approved(self):
        self.assertTrue(approval.add("k1", "Title", "Co", "https://example.org", 0.9, self.path))
        self.assertFalse(approval.is_approved("k1", self.path))

    def test_duplicates_are_ignored(self):
        approval.add("k1", "Title", "Co", "https://example.org", 0.9, self.path)
        self.assertFalse(approval.add("k1", "Title", "Co", "https://example.org", 0.9, self.path))

    def test_only_an_explicit_approval_counts(self):
        approval.add("k1", "Title", "Co", "https://example.org", 0.9, self.path)
        approval.set_state("k1", "rejected", self.path)
        self.assertFalse(approval.is_approved("k1", self.path))
        approval.set_state("k1", "approved", self.path)
        self.assertTrue(approval.is_approved("k1", self.path))

    def test_unknown_state_and_key_are_refused(self):
        approval.add("k1", "Title", "Co", "https://example.org", 0.9, self.path)
        with self.assertRaises(ValueError):
            approval.set_state("k1", "maybe", self.path)
        with self.assertRaises(KeyError):
            approval.set_state("missing", "approved", self.path)


class ConnectorTests(unittest.TestCase):
    def test_greenhouse_json_is_turned_into_jobs(self):
        payload = {"jobs": [{"id": 7, "title": "Data Analyst", "absolute_url": "https://example.org/j/7", "location": {"name": "Remote"},
                             "content": "&lt;p&gt;Use &amp;amp; SQL&lt;/p&gt;", "updated_at": "2026-01-01"}]}
        jobs = greenhouse_public.parse(payload, "examplecorp")
        self.assertEqual((jobs[0].job_id, jobs[0].title, jobs[0].location), ("7", "Data Analyst", "Remote"))
        self.assertNotIn("<", jobs[0].description)


class MemoryTests(unittest.TestCase):
    def test_tiers(self):
        self.assertEqual([memory_check.tier_of(x) for x in (2.0, 1.0, 0.6, 0.2, None)], ["GREEN", "YELLOW", "ORANGE", "RED", "UNKNOWN"])

    def test_unknown_memory_never_allows_a_browser(self):
        self.assertFalse(memory_check.can_start_browser(0.0))
        self.assertTrue(memory_check.can_start_browser(2.0))


if __name__ == "__main__":
    unittest.main()
