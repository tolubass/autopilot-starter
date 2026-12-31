"""Tests for filters, tracking, profile checks, the digest and the run pipeline (with a fake source). No internet, no email."""
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from starter import notify, profile, run, tracking  # noqa: E402
from starter.filters import apply_filters, job_key  # noqa: E402
from starter.models import Job, ScoredJob  # noqa: E402


def job(title="Data Analyst", company="Co", loc="Remote", url="https://example.org/1", desc="python sql", posted=None, jid="1"):
    return Job("test", jid, title, company, loc, url, desc, posted)


class FilterTests(unittest.TestCase):
    def test_duplicates_by_link_and_by_title_and_company(self):
        kept, dropped = apply_filters([job(), job(), job(url="https://example.org/2", jid="2")], {})
        self.assertEqual(len(kept), 1)
        self.assertEqual(dropped["duplicate"], 2)

    def test_excluded_word_location_company_and_age(self):
        prof = {"exclude_words": ["clearance"], "require_location_words": ["remote", "berlin"], "exclude_companies": ["Bad Co"], "max_age_days": 30}
        jobs = [job(desc="needs clearance", url="u1", jid="1"), job(loc="Paris", url="u2", jid="2", title="B"), job(company="Bad Co", url="u3", jid="3", title="C"),
                job(posted="2025-01-01", url="u4", jid="4", title="D"), job(title="Good", url="u5", jid="5", posted="2026-12-25")]
        kept, dropped = apply_filters(jobs, prof, today=date(2026, 12, 31))
        self.assertEqual([j.title for j in kept], ["Good"])
        self.assertEqual({k: v for k, v in dropped.items() if v}, {"excluded word": 1, "location": 1, "company": 1, "too old": 1})

    def test_job_key(self):
        self.assertEqual(job_key(job(jid="42")), "test:42")


class TrackingTests(unittest.TestCase):
    def test_record_dedupe_status_and_counts(self):
        conn = tracking.connect(Path(":memory:"))
        self.assertTrue(tracking.record(conn, "k1", "T", "C", "u", 0.8, "queued"))
        self.assertFalse(tracking.record(conn, "k1", "T", "C", "u", 0.8))
        tracking.set_status(conn, "k1", "applied", "applied by hand")
        self.assertEqual(tracking.counts(conn), {"applied": 1})
        with self.assertRaises(KeyError):
            tracking.set_status(conn, "nope", "applied")


class ProfileTests(unittest.TestCase):
    def test_empty_lists_and_example_profile_are_reported(self):
        p = profile.problems({"name": "Alex Example", "target_titles": [], "skills": ["python"]})
        self.assertTrue(any("target_titles" in x for x in p) and any("example profile" in x for x in p))

    def test_good_profile_has_no_problems(self):
        self.assertEqual(profile.problems({"name": "Someone", "target_titles": ["analyst"], "skills": ["sql"]}), [])

    def test_a_list_key_that_is_not_a_list_is_reported(self):
        self.assertTrue(any("must be a list" in x for x in profile.problems({"target_titles": "analyst", "skills": ["x"]})))


class DigestTests(unittest.TestCase):
    def test_digest_text_says_nothing_was_applied_and_lists_jobs(self):
        subject, body = notify.build_digest([ScoredJob(job(), 0.9, ["title matches a target title"])])
        self.assertIn("1 new", subject)
        self.assertIn("Nothing has been applied for", body)
        self.assertIn("https://example.org/1", body)

    def test_sending_without_settings_fails_clearly(self):
        import os
        for k in ("SMTP_HOST", "SMTP_USER", "SMTP_PASSWORD", "DIGEST_TO"):
            os.environ.pop(k, None)
        with self.assertRaises(RuntimeError):
            notify.send_digest("s", "b")


class RunPipelineTests(unittest.TestCase):
    def test_end_to_end_with_a_fake_source_queues_but_never_applies(self):
        tmp = Path(tempfile.mkdtemp())
        prof = tmp / "profile.yaml"
        prof.write_text("name: Someone\ntarget_titles: [data analyst]\nskills: [python, sql]\n", encoding="utf-8")

        class Fake:
            def fetch(self):
                return [job(), job(title="Chef", url="https://example.org/2", jid="2", desc="cooking")]
        real_build, real_queue = run.build, run.approval.DEFAULT_PATH
        run.build = lambda spec: Fake()
        # the approval queue writes to data/approval_queue.json by default: point it at the temp folder for the test
        import starter.approval as ap
        orig_add = ap.add
        ap.add = lambda *a, **k: orig_add(*a, path=tmp / "queue.json", **k)
        try:
            code = run.main(["--source", "fake:x", "--profile", str(prof), "--db", str(tmp / "t.db")])
            code2 = run.main(["--source", "fake:x", "--profile", str(prof), "--db", str(tmp / "t.db")])
        finally:
            run.build, ap.add = real_build, orig_add
        self.assertEqual((code, code2), (0, 0))
        conn = tracking.connect(tmp / "t.db")
        self.assertEqual(tracking.counts(conn), {"queued": 1})                 # the second run adds nothing: the job was already seen
        items = ap.list_items(path=tmp / "queue.json")
        self.assertEqual([v["state"] for _, v in items], ["pending"])           # queued as pending, never approved or applied


if __name__ == "__main__":
    unittest.main()
