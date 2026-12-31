"""Unit tests for the resume, approval, tracking and notification agents."""
import csv
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

from autopilot.agents.approval import ApprovalQueue
from autopilot.agents.notification import build_digest, send_digest
from autopilot.agents.resume import check_parse, parse_cv
from autopilot.agents.resume.cv_parser import parse_roles, split_sections
from autopilot.agents.resume.cv_text import extract_text
from autopilot.agents.tracking import Tracker
from autopilot.core.errors import ApprovalError, ConfigError, ProfileError
from autopilot.core.models import Job, ScoredJob
from tests import FIXTURES


class CvParserTests(unittest.TestCase):
    def setUp(self):
        self.cv = parse_cv((FIXTURES / "cv_sample.txt").read_text(encoding="utf-8"))

    def test_sections_roles_and_skills(self):
        self.assertIn("EXPERIENCE", self.cv["sections"])
        self.assertEqual(len(self.cv["roles"]), 2)
        self.assertEqual(self.cv["skills"], ["Python, SQL, Tableau"])

    def test_role_fields(self):
        r = self.cv["roles"][0]
        self.assertEqual((r["title"], r["start"], r["end"], r["employer"]), ("Data Analyst", "March 2022", "Present", "Example Corp | Remote"))
        self.assertEqual(len(r["bullets"]), 2)

    def test_wrapped_bullet_lines_are_joined(self):
        self.assertIn("automated the monthly report", self.cv["roles"][0]["bullets"][0])

    def test_a_good_cv_has_no_problems(self):
        self.assertEqual(check_parse(self.cv), [])

    def test_unreadable_cv_is_reported_not_hidden(self):
        problems = check_parse(parse_cv("Just some text with no headings"))
        self.assertTrue(any("0 roles" in p for p in problems) and any("skills" in p for p in problems))

    def test_en_dash_dates_and_unusual_bullets(self):
        roles = parse_roles(["Analyst  Jan 2020 – Mar 2021", "Acme", "• Did a thing", "* Did another"])
        self.assertEqual((roles[0]["end"], len(roles[0]["bullets"])), ("Mar 2021", 2))

    def test_split_sections_ignores_blank_lines(self):
        self.assertEqual(split_sections("A NAME\n\nSKILLS\n\nPython\n")["SKILLS"], ["Python"])

    def test_the_parser_never_invents_words(self):
        text = (FIXTURES / "cv_sample.txt").read_text(encoding="utf-8")
        for role in self.cv["roles"]:
            for b in role["bullets"]:
                for word in b.split():
                    self.assertIn(word, text)


class CvTextTests(unittest.TestCase):
    def test_reads_txt_and_md(self):
        d = Path(tempfile.mkdtemp())
        (d / "a.md").write_text("EXPERIENCE\n", encoding="utf-8")
        self.assertEqual(extract_text(d / "a.md"), "EXPERIENCE\n")
        self.assertIn("ALEX EXAMPLE", extract_text(FIXTURES / "cv_sample.txt"))

    def test_missing_and_unsupported_files(self):
        with self.assertRaises(ProfileError):
            extract_text("missing.txt")
        d = Path(tempfile.mkdtemp())
        (d / "a.xyz").write_text("x", encoding="utf-8")
        with self.assertRaises(ProfileError) as ctx:
            extract_text(d / "a.xyz")
        self.assertIn("unsupported", str(ctx.exception))

    def test_docx_and_pdf_need_their_optional_packages(self):
        d = Path(tempfile.mkdtemp())
        for name, mod in (("a.docx", "docx"), ("a.pdf", "pypdf")):
            (d / name).write_bytes(b"not a real file")
            with mock.patch.dict("sys.modules", {mod: None}):
                with self.assertRaises(ProfileError) as ctx:
                    extract_text(d / name)
            self.assertIn("autopilot-starter[docs]", str(ctx.exception))


class ApprovalQueueTests(unittest.TestCase):
    def setUp(self):
        self.q = ApprovalQueue(Path(tempfile.mkdtemp()) / "q.json")

    def test_new_items_are_pending_and_not_approved(self):
        self.assertTrue(self.q.add("k1", "T", "C", "https://example.org", 0.9))
        self.assertEqual((self.q.state_of("k1"), self.q.is_approved("k1")), ("pending", False))

    def test_duplicates_are_ignored(self):
        self.q.add("k1", "T", "C", "u", 0.9)
        self.assertFalse(self.q.add("k1", "T", "C", "u", 0.9))
        self.assertEqual(len(self.q.items()), 1)

    def test_only_an_explicit_approval_counts(self):
        self.q.add("k1", "T", "C", "u", 0.9)
        self.q.set_state("k1", "rejected")
        self.assertFalse(self.q.is_approved("k1"))
        self.q.set_state("k1", "approved", "looks right")
        self.assertTrue(self.q.is_approved("k1"))
        self.assertEqual(self.q.items("approved")[0][1]["note"], "looks right")

    def test_require_approved_is_the_guard(self):
        self.q.add("k1", "T", "C", "u", 0.9)
        with self.assertRaises(ApprovalError) as ctx:
            self.q.require_approved("k1")
        self.assertIn("pending", str(ctx.exception))
        with self.assertRaises(ApprovalError) as ctx:
            self.q.require_approved("never-seen")
        self.assertIn("not in the queue", str(ctx.exception))
        self.q.set_state("k1", "approved")
        self.q.require_approved("k1")                       # no exception

    def test_a_rejection_after_approval_withdraws_it(self):
        self.q.add("k1", "T", "C", "u", 0.9)
        self.q.set_state("k1", "approved")
        self.q.set_state("k1", "rejected")
        with self.assertRaises(ApprovalError):
            self.q.require_approved("k1")

    def test_bad_state_and_unknown_key(self):
        self.q.add("k1", "T", "C", "u", 0.9)
        with self.assertRaises(ValueError):
            self.q.set_state("k1", "maybe")
        with self.assertRaises(KeyError):
            self.q.set_state("missing", "approved")

    def test_stats_and_filtering(self):
        for k in ("a", "b", "c"):
            self.q.add(k, "T", "C", "u", 0.5)
        self.q.set_state("a", "approved")
        self.q.set_state("b", "rejected")
        self.assertEqual(self.q.stats(), {"pending": 1, "approved": 1, "rejected": 1})
        self.assertEqual([k for k, _ in self.q.items("pending")], ["c"])

    def test_the_file_survives_a_new_instance_and_a_corrupt_file_reads_as_empty(self):
        self.q.add("k1", "T", "C", "u", 0.9)
        self.assertEqual(ApprovalQueue(self.q.path).state_of("k1"), "pending")
        self.q.path.write_text("{corrupt", encoding="utf-8")
        self.assertEqual(self.q.items(), [])

    def test_no_temporary_file_is_left_behind(self):
        self.q.add("k1", "T", "C", "u", 0.9)
        self.assertEqual([p.name for p in self.q.path.parent.iterdir()], ["q.json"])


class TrackerTests(unittest.TestCase):
    def setUp(self):
        self.t = Tracker(Path(":memory:"))
        self.addCleanup(self.t.close)

    def test_record_dedupes(self):
        self.assertTrue(self.t.record("k1", "T", "C", "u", 0.8, "queued"))
        self.assertFalse(self.t.record("k1", "T", "C", "u", 0.8))
        self.assertTrue(self.t.is_known("k1"))

    def test_status_changes_notes_and_counts(self):
        self.t.record("k1", "T", "C", "u", 0.8, "queued")
        self.t.record("k2", "T2", "C", "u2", 0.6)
        self.t.set_status("k1", "applied", "applied by hand")
        self.assertEqual(self.t.counts(), {"applied": 1, "seen": 1})
        self.assertEqual(self.t.list_jobs("applied")[0]["note"], "applied by hand")
        self.t.set_status("k1", "interview")                 # a status change without a note keeps the old note
        self.assertEqual(self.t.list_jobs("interview")[0]["note"], "applied by hand")

    def test_unknown_key_and_status(self):
        with self.assertRaises(KeyError):
            self.t.set_status("missing", "applied")
        self.t.record("k1", "T", "C", "u", 0.8)
        with self.assertRaises(ValueError):
            self.t.set_status("k1", "teleported")
        with self.assertRaises(ValueError):
            self.t.record("k9", "T", "C", "u", 0.8, "teleported")

    def test_export_csv(self):
        self.t.record("k1", "Data, Analyst", "C", "u", 0.8, "queued")
        out = Path(tempfile.mkdtemp()) / "jobs.csv"
        self.assertEqual(self.t.export_csv(out), 1)
        rows = list(csv.DictReader(out.open(encoding="utf-8")))
        self.assertEqual((rows[0]["title"], rows[0]["status"]), ("Data, Analyst", "queued"))

    def test_data_persists_in_a_file_and_context_manager_closes(self):
        p = Path(tempfile.mkdtemp()) / "sub" / "t.db"
        with Tracker(p) as a:
            a.record("k1", "T", "C", "u", 0.8)
        with Tracker(p) as b:
            self.assertTrue(b.is_known("k1"))

    def test_list_is_ordered_by_first_seen(self):
        for k in ("a", "b", "c"):
            self.t.record(k, k, "C", "u", 0.5)
        self.assertEqual([j["job_key"] for j in self.t.list_jobs()], ["a", "b", "c"])


class DigestTests(unittest.TestCase):
    def setUp(self):
        self.ranked = [ScoredJob(Job("s", "1", "Data Analyst", "Co", "Remote", "https://example.org/1"), 0.9, ["title matches a target title"])]

    def test_text_says_nothing_was_applied_and_lists_jobs(self):
        subject, body = build_digest(self.ranked, today=date(2026, 12, 31))
        self.assertEqual(subject, "Job matches: 1 new, 31 Dec 2026")
        self.assertIn("Nothing has been applied for", body)
        self.assertIn("https://example.org/1", body)
        self.assertIn("title matches a target title", body)

    def test_empty_location_and_reasons_are_handled(self):
        ranked = [ScoredJob(Job("s", "1", "T", "C", "", "u"), 0.5, [])]
        body = build_digest(ranked)[1]
        self.assertIn("not stated", body)
        self.assertIn("n/a", body)

    def test_sending_without_settings_fails_clearly(self):
        with self.assertRaises(ConfigError):
            send_digest("s", "b", env={})

    def test_sending_uses_the_settings_and_only_the_configured_address(self):
        smtp = mock.MagicMock()
        smtp.return_value.__enter__.return_value = smtp.return_value
        env = {"SMTP_HOST": "smtp.example.org", "SMTP_USER": "me@example.org", "SMTP_PASSWORD": "secret", "DIGEST_TO": "me@example.org", "SMTP_PORT": "2525"}
        send_digest("subject", "body", env=env, smtp_factory=smtp)
        smtp.assert_called_once_with("smtp.example.org", 2525, timeout=30)
        smtp.return_value.login.assert_called_once_with("me@example.org", "secret")
        sent = smtp.return_value.send_message.call_args[0][0]
        self.assertEqual((sent["To"], sent["From"], sent["Subject"]), ("me@example.org", "me@example.org", "subject"))
        self.assertNotIn("secret", str(sent))


if __name__ == "__main__":
    unittest.main()
