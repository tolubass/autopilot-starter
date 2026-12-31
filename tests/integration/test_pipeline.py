"""Integration tests: the real pipeline wired to the real tracker, approval queue and local-file connector (no network)."""
import tempfile
import unittest
from pathlib import Path

from autopilot.agents.approval import ApprovalQueue
from autopilot.agents.search import build
from autopilot.agents.tracking import Tracker
from autopilot.core.errors import ApprovalError, SourceError
from autopilot.core.models import Job
from autopilot.orchestrator import Pipeline
from tests import FIXTURES

PROFILE = {"target_titles": ["data analyst", "machine learning engineer"], "skills": ["python", "sql", "statistics"], "avoid_title_words": ["intern"],
           "preferred_locations": ["remote", "berlin"], "max_years_required": 3}
LOCAL = f"file:{FIXTURES / 'jobs_local.json'}"


class FakeConnector:
    def __init__(self, name, jobs=None, error=None):
        self.name, self._jobs, self._error = name, jobs or [], error

    def fetch(self):
        if self._error:
            raise self._error
        return list(self._jobs)


def make_job(i, title="Data Analyst", desc="python sql"):
    return Job("fake", str(i), title, "Co", "Remote", f"https://example.org/{i}", desc)


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.tracker = Tracker(self.dir / "t.db")
        self.queue = ApprovalQueue(self.dir / "q.json")
        self.addCleanup(self.tracker.close)

    def pipeline(self, connectors, **kw):
        kw.setdefault("free_gb", lambda: 4.0)
        return Pipeline(PROFILE, connectors, self.tracker, self.queue, **kw)

    def test_end_to_end_with_the_sample_file(self):
        report = self.pipeline([build(LOCAL)]).run()
        self.assertEqual((report.jobs_read, report.memory_tier), (4, "GREEN"))
        titles = [s.job.title for s in report.queued]
        self.assertEqual(titles[0], "Data Analyst")
        self.assertNotIn("Data Analyst Intern", titles)
        self.assertNotIn("Warehouse Operative", titles)
        self.assertEqual(self.queue.stats()["pending"], len(report.queued))
        self.assertEqual(self.tracker.counts(), {"queued": len(report.queued)})

    def test_running_twice_never_queues_the_same_job_again(self):
        first = self.pipeline([build(LOCAL)]).run()
        second = self.pipeline([build(LOCAL)]).run()
        self.assertGreater(len(first.queued), 0)
        self.assertEqual((len(second.queued), second.already_seen), (0, len(first.queued)))
        self.assertEqual(len(self.queue.items()), len(first.queued))

    def test_a_dry_run_saves_nothing(self):
        report = Pipeline(PROFILE, [build(LOCAL)], None, None, dry_run=True, free_gb=lambda: 4.0).run()
        self.assertTrue(report.dry_run and report.queued)
        self.assertEqual((self.tracker.counts(), self.queue.items()), ({}, []))

    def test_a_real_run_requires_storage(self):
        with self.assertRaises(ValueError):
            Pipeline(PROFILE, [], None, None)

    def test_one_failing_source_does_not_stop_the_others(self):
        good = FakeConnector("good", [make_job(1)])
        bad = FakeConnector("bad", error=SourceError("bad: HTTP 500"))
        worse = FakeConnector("worse", error=ValueError("bad spec"))
        report = self.pipeline([bad, good, worse]).run()
        self.assertEqual(report.sources_ok, {"good": 1})
        self.assertEqual(set(report.sources_failed), {"bad", "worse"})
        self.assertEqual(len(report.queued), 1)

    def test_red_memory_stops_before_any_work(self):
        c = FakeConnector("c", [make_job(1)])
        report = self.pipeline([c], free_gb=lambda: 0.2).run()
        self.assertTrue(report.stopped_for_memory)
        self.assertEqual((report.jobs_read, self.tracker.counts(), report.sources_ok), (0, {}, {}))

    def test_unknown_memory_does_not_block_work(self):
        report = self.pipeline([FakeConnector("c", [make_job(1)])], free_gb=lambda: None).run()
        self.assertEqual((report.memory_tier, len(report.queued)), ("UNKNOWN", 1))

    def test_top_limits_how_many_are_queued_and_the_rest_come_next_time(self):
        jobs = [make_job(i, desc="python sql statistics") for i in range(5)]
        for j in jobs:
            j.title = f"Data Analyst {j.job_id}"
        self.assertEqual(len(self.pipeline([FakeConnector("c", jobs)], top=2).run().queued), 2)
        self.assertEqual(len(self.pipeline([FakeConnector("c", jobs)], top=2).run().queued), 2)
        self.assertEqual(len(self.queue.items()), 4)

    def test_duplicates_across_sources_are_queued_once(self):
        a, b = FakeConnector("a", [make_job(1)]), FakeConnector("b", [make_job(1)])
        self.assertEqual(len(self.pipeline([a, b]).run().queued), 1)

    def test_queued_jobs_are_never_approved_by_the_pipeline(self):
        report = self.pipeline([build(LOCAL)]).run()
        for s in report.queued:
            self.assertFalse(self.queue.is_approved(s.job.key))
            with self.assertRaises(ApprovalError):
                self.queue.require_approved(s.job.key)

    def test_the_human_decision_flows_through(self):
        key = self.pipeline([build(LOCAL)]).run().queued[0].job.key
        self.queue.set_state(key, "approved", "checked the advert")
        self.tracker.set_status(key, "applied", "applied by hand")
        self.queue.require_approved(key)
        self.assertEqual(self.tracker.counts()["applied"], 1)

    def test_filter_counts_are_reported(self):
        jobs = [make_job(1), make_job(1), Job("fake", "9", "Chef", "Co", "Remote", "https://example.org/9", "needs clearance")]
        prof = dict(PROFILE, exclude_words=["clearance"])
        report = Pipeline(prof, [FakeConnector("c", jobs)], self.tracker, self.queue, free_gb=lambda: 4.0).run()
        self.assertEqual((report.dropped["duplicate"], report.dropped["excluded word"]), (1, 1))


if __name__ == "__main__":
    unittest.main()
