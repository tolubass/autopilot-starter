"""Integration tests for the read-only API (skipped automatically if the optional API extra is not installed)."""
import tempfile
import unittest
from pathlib import Path

from autopilot.agents.approval import ApprovalQueue
from autopilot.agents.tracking import Tracker
from autopilot.core.config import Settings

try:
    from fastapi.testclient import TestClient
    from autopilot.api.app import create_app
    HAVE_API = True
except ImportError:                         # fastapi / httpx not installed
    HAVE_API = False


@unittest.skipUnless(HAVE_API, "install autopilot-starter[api] to run the API tests")
class ApiTests(unittest.TestCase):
    def setUp(self):
        d = Path(tempfile.mkdtemp())
        self.settings = Settings(data_dir=d, pause_seconds=2.0, timeout_seconds=20.0, log_level="INFO")
        q = ApprovalQueue(self.settings.queue_path)
        q.add("k1", "Data Analyst", "Co", "https://example.org/1", 0.9)
        q.add("k2", "Other", "Co", "https://example.org/2", 0.5)
        q.set_state("k2", "rejected")
        with Tracker(self.settings.tracker_path) as t:
            t.record("k1", "Data Analyst", "Co", "https://example.org/1", 0.9, "queued")
        self.client = TestClient(create_app(self.settings))

    def test_health(self):
        r = self.client.get("/health")
        self.assertEqual((r.status_code, r.json()["status"]), (200, "ok"))

    def test_queue_lists_and_filters(self):
        self.assertEqual(len(self.client.get("/queue").json()), 2)
        pending = self.client.get("/queue", params={"state": "pending"}).json()
        self.assertEqual([x["key"] for x in pending], ["k1"])

    def test_bad_state_is_rejected(self):
        self.assertEqual(self.client.get("/queue", params={"state": "bogus"}).status_code, 422)

    def test_tracker_summary(self):
        self.assertEqual(self.client.get("/tracker/summary").json(), {"queued": 1})

    def test_there_are_no_write_endpoints(self):
        for method in ("post", "put", "patch", "delete"):
            for path in ("/queue", "/queue/k1", "/queue/k1/approve", "/tracker/summary"):
                self.assertIn(getattr(self.client, method)(path).status_code, (404, 405), (method, path))
        self.assertEqual(ApprovalQueue(self.settings.queue_path).state_of("k1"), "pending")


if __name__ == "__main__":
    unittest.main()
