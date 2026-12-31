"""Connector tests with small made-up payloads in each API's documented shape. No internet needed."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from starter.connectors import adzuna_api, arbeitnow_public, ashby_public, greenhouse_public, lever_public, registry, remotive_public, workable_public  # noqa: E402


class ConnectorParseTests(unittest.TestCase):
    def test_lever(self):
        jobs = lever_public.parse([{"id": "a1", "text": "Data Analyst", "categories": {"location": "Berlin", "team": "Data"}, "hostedUrl": "https://example.org/a1",
                                    "descriptionPlain": "Use SQL.", "createdAt": 1767225600000}], "examplecompany")
        self.assertEqual((jobs[0].title, jobs[0].location, jobs[0].posted, jobs[0].source), ("Data Analyst", "Berlin", "2026-01-01", "lever:examplecompany"))

    def test_lever_ignores_a_bad_payload(self):
        self.assertEqual(lever_public.parse({"error": "nope"}, "x"), [])

    def test_ashby_skips_unlisted_jobs(self):
        jobs = ashby_public.parse({"jobs": [{"id": "1", "title": "Analyst", "location": "Remote", "jobUrl": "https://example.org/1", "isListed": True},
                                            {"id": "2", "title": "Hidden", "isListed": False}]}, "board")
        self.assertEqual([j.title for j in jobs], ["Analyst"])

    def test_workable_joins_place_and_marks_remote(self):
        jobs = workable_public.parse({"name": "Example Org", "jobs": [{"shortcode": "ABC", "title": "Officer", "city": "Lisbon", "country": "Portugal", "telecommuting": True,
                                                                       "url": "https://example.org/j/ABC", "description": "<p>Do <b>data</b> work</p>"}]}, "exampleorg")
        self.assertEqual(jobs[0].location, "Lisbon, Portugal (remote possible)")
        self.assertEqual(jobs[0].company, "Example Org")
        self.assertEqual(jobs[0].description, "Do data work")

    def test_arbeitnow_decodes_html_and_date(self):
        jobs = arbeitnow_public.parse({"data": [{"slug": "s1", "company_name": "Co", "title": "Data Scientist", "description": "&lt;p&gt;Python &amp;amp; SQL&lt;/p&gt;",
                                                 "remote": False, "url": "https://example.org/s1", "location": "Berlin", "created_at": 1767225600, "tags": ["Data"]}]})
        self.assertEqual(jobs[0].description, "Python & SQL")
        self.assertEqual(jobs[0].posted, "2026-01-01")

    def test_remotive(self):
        jobs = remotive_public.parse({"jobs": [{"id": 5, "title": "Analyst", "company_name": "Co", "url": "https://example.org/5", "candidate_required_location": "Worldwide",
                                                "description": "<p>x</p>", "publication_date": "2026-01-01T00:00:00"}]})
        self.assertEqual((jobs[0].location, jobs[0].job_id), ("Worldwide", "5"))

    def test_adzuna(self):
        jobs = adzuna_api.parse({"results": [{"id": "9", "title": "Analyst", "company": {"display_name": "Co"}, "location": {"display_name": "London"},
                                              "redirect_url": "https://example.org/9", "description": "d", "created": "2026-01-01T00:00:00Z"}]}, "gb")
        self.assertEqual((jobs[0].company, jobs[0].location), ("Co", "London"))

    def test_adzuna_without_keys_fails_with_a_plain_message(self):
        import os
        for k in ("ADZUNA_APP_ID", "ADZUNA_APP_KEY"):
            os.environ.pop(k, None)
        with self.assertRaises(Exception) as ctx:
            adzuna_api.AdzunaApi("gb", "analyst").fetch()
        self.assertIn("ADZUNA_APP_ID", str(ctx.exception))

    def test_greenhouse_html_cleaning(self):
        self.assertEqual(greenhouse_public.clean_html("&lt;p&gt;a &amp;amp; b&lt;/p&gt;"), "a & b")


class RegistryTests(unittest.TestCase):
    def test_builds_each_known_type(self):
        for spec, name in [("greenhouse:x", "greenhouse:x"), ("lever:x", "lever:x"), ("ashby:x", "ashby:x"), ("workable:x", "workable:x"),
                           ("arbeitnow", "arbeitnow"), ("remotive", "remotive"), ("remotive:data", "remotive:data"), ("adzuna:gb:analyst:london", "adzuna:gb")]:
            self.assertEqual(registry.build(spec).name, name)

    def test_unknown_type_and_missing_name_are_refused(self):
        with self.assertRaises(ValueError):
            registry.build("linkedin:anything")
        with self.assertRaises(ValueError):
            registry.build("greenhouse")


if __name__ == "__main__":
    unittest.main()
