"""Unit tests for the search agent: every connector's parser (against sample payloads), the registry, the local-file connector and the HTTP helper."""
import json
import os
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

from autopilot.agents.search import KNOWN_TYPES, build
from autopilot.agents.search import http as search_http
from autopilot.agents.search.base import Connector
from autopilot.agents.search.connectors import adzuna, arbeitnow, ashby, greenhouse, lever, local_file, remotive, workable
from autopilot.agents.search.connectors._text import clean_html
from autopilot.core.errors import SourceError
from tests import FIXTURES


def load(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


class TextHelperTests(unittest.TestCase):
    def test_clean_html(self):
        self.assertEqual(clean_html("&lt;p&gt;a &amp;amp; b&lt;/p&gt;"), "a & b")
        self.assertEqual(clean_html("<p>Do <b>data</b>\n work</p>"), "Do data work")
        self.assertEqual(clean_html(None), "")


class ParserTests(unittest.TestCase):
    def test_greenhouse(self):
        jobs = greenhouse.parse(load("greenhouse.json"), "acme")
        self.assertEqual([j.title for j in jobs], ["Data Analyst", "Senior Data Scientist", "Office Chef"])
        self.assertEqual((jobs[0].source, jobs[0].job_id, jobs[0].location), ("greenhouse:acme", "101", "Remote"))
        self.assertIn("Python and SQL", jobs[0].description)
        self.assertNotIn("<", jobs[0].description)

    def test_lever(self):
        jobs = lever.parse(load("lever.json"), "acme")
        self.assertEqual((jobs[0].title, jobs[0].location, jobs[0].posted), ("Data Analyst", "Berlin", "2026-01-01"))
        self.assertEqual(jobs[0].extra["team"], "Data")
        self.assertIsNone(jobs[1].posted)

    def test_lever_ignores_a_bad_payload(self):
        self.assertEqual(lever.parse({"error": "nope"}, "x"), [])

    def test_ashby_skips_unlisted_jobs(self):
        jobs = ashby.parse(load("ashby.json"), "acme")
        self.assertEqual([j.title for j in jobs], ["Machine Learning Engineer"])
        self.assertTrue(jobs[0].extra["remote"])

    def test_workable(self):
        jobs = workable.parse(load("workable.json"), "exampleorg")
        self.assertEqual(jobs[0].location, "Lisbon, Portugal (remote possible)")
        self.assertEqual(jobs[1].location, "Madrid, Spain")
        self.assertEqual((jobs[0].company, jobs[0].description), ("Example Org", "Do data work with Python."))

    def test_arbeitnow(self):
        jobs = arbeitnow.parse(load("arbeitnow.json"))
        self.assertEqual((jobs[0].description, jobs[0].posted), ("Python & SQL", "2026-01-01"))
        self.assertEqual(jobs[1].location, "remote")
        self.assertIsNone(jobs[1].posted)

    def test_remotive(self):
        jobs = remotive.parse(load("remotive.json"))
        self.assertEqual((jobs[0].location, jobs[0].job_id, jobs[0].extra["salary"]), ("Worldwide", "5", "$80k"))
        self.assertEqual(jobs[1].location, "remote")

    def test_adzuna(self):
        jobs = adzuna.parse(load("adzuna.json"), "gb")
        self.assertEqual((jobs[0].company, jobs[0].location, jobs[0].source), ("Example Ltd", "London", "adzuna:gb"))
        self.assertEqual(jobs[0].extra["salary_max"], 55000)

    def test_every_parser_tolerates_an_empty_payload(self):
        self.assertEqual(greenhouse.parse({}, "x") + ashby.parse({}, "x") + workable.parse({}, "x") + arbeitnow.parse({}) + remotive.parse({}) + adzuna.parse({}, "gb"), [])


class AdzunaKeyTests(unittest.TestCase):
    def test_missing_keys_fail_with_a_plain_message(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(SourceError) as ctx:
                adzuna.AdzunaConnector("gb", "analyst").fetch()
        self.assertIn("ADZUNA_APP_ID", str(ctx.exception))


class LocalFileTests(unittest.TestCase):
    def test_reads_the_sample_file(self):
        jobs = local_file.LocalFileConnector(str(FIXTURES / "jobs_local.json")).fetch()
        self.assertEqual(len(jobs), 4)
        self.assertEqual(jobs[0].key, "file:jobs_local.json:L1")

    def test_missing_fields_and_wrong_shapes_are_reported(self):
        with self.assertRaises(SourceError) as ctx:
            local_file.parse([{"id": "1", "title": "T"}])
        self.assertIn("missing", str(ctx.exception))
        with self.assertRaises(SourceError):
            local_file.parse({"not": "a list"})

    def test_unreadable_file(self):
        with self.assertRaises(SourceError):
            local_file.LocalFileConnector("no/such/file.json").fetch()
        bad = Path(tempfile.mkdtemp()) / "bad.json"
        bad.write_text("{oops", encoding="utf-8")
        with self.assertRaises(SourceError):
            local_file.LocalFileConnector(str(bad)).fetch()


class RegistryTests(unittest.TestCase):
    def test_builds_each_known_type_with_the_right_name(self):
        cases = {"greenhouse:x": "greenhouse:x", "lever:x": "lever:x", "ashby:x": "ashby:x", "workable:x": "workable:x", "arbeitnow": "arbeitnow",
                 "remotive": "remotive", "remotive:data": "remotive:data", "adzuna:gb:analyst:london": "adzuna:gb", "file:some/path.json": "file:path.json"}
        for spec, name in cases.items():
            c = build(spec)
            self.assertEqual(c.name, name, spec)
            self.assertIsInstance(c, Connector)

    def test_unknown_type_and_missing_name_are_refused(self):
        for bad in ("linkedin:anything", "greenhouse", "greenhouse:", "file"):
            with self.assertRaises(ValueError):
                build(bad)

    def test_known_types_are_listed(self):
        self.assertIn("greenhouse", KNOWN_TYPES)
        self.assertEqual(list(KNOWN_TYPES), sorted(KNOWN_TYPES))

    def test_pause_is_passed_to_the_connector(self):
        self.assertEqual(build("greenhouse:x", 5.0).pause, 5.0)

    def test_file_paths_with_a_colon_survive(self):
        self.assertEqual(build(r"file:C:\data\jobs.json").path, Path(r"C:\data\jobs.json"))


class _Resp:
    def __init__(self, body: bytes):
        self._b = body

    def read(self, n=-1):
        return self._b if n < 0 else self._b[:n]

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class HttpHelperTests(unittest.TestCase):
    def setUp(self):
        self.sleep = mock.patch("autopilot.agents.search.http.time.sleep").start()
        self.addCleanup(mock.patch.stopall)

    def test_sends_an_honest_user_agent_and_pauses_afterwards(self):
        seen = {}

        def fake_open(req, timeout=None):
            seen["ua"] = req.get_header("User-agent")
            return _Resp(b'{"ok": true}')
        with mock.patch("urllib.request.urlopen", fake_open):
            self.assertEqual(search_http.get_json("https://example.org/x", pause=3.0), {"ok": True})
        self.assertIn("autopilot-starter", seen["ua"])
        self.sleep.assert_called_once_with(3.0)

    def test_http_errors_become_safe_messages(self):
        for code, hint in ((404, False), (403, True), (429, True), (500, False)):
            err = urllib.error.HTTPError("https://example.org", code, "x", {}, None)
            with mock.patch("urllib.request.urlopen", side_effect=err):
                with self.assertRaises(SourceError) as ctx:
                    search_http.get_json("https://example.org/x")
            self.assertIn(f"HTTP {code}", str(ctx.exception))
            self.assertEqual("stop and try later" in str(ctx.exception), hint, code)

    def test_network_and_json_failures(self):
        with mock.patch("urllib.request.urlopen", side_effect=urllib.error.URLError("down")):
            with self.assertRaises(SourceError):
                search_http.get_json("https://example.org/x")
        with mock.patch("urllib.request.urlopen", return_value=_Resp(b"<html>not json</html>")):
            with self.assertRaises(SourceError):
                search_http.get_json("https://example.org/x")

    def test_oversize_responses_are_refused(self):
        with mock.patch("urllib.request.urlopen", return_value=_Resp(b"[" + b"1," * 50 + b"1]")):
            with self.assertRaises(SourceError) as ctx:
                search_http.get_json("https://example.org/x", max_bytes=20)
        self.assertIn("refusing", str(ctx.exception))

    def test_it_pauses_even_when_the_request_fails(self):
        with mock.patch("urllib.request.urlopen", side_effect=urllib.error.URLError("down")):
            with self.assertRaises(SourceError):
                search_http.get_json("https://example.org/x", pause=1.5)
        self.sleep.assert_called_once_with(1.5)


if __name__ == "__main__":
    unittest.main()


class BroadSearchParserTests(unittest.TestCase):
    def test_jobicy(self):
        from autopilot.agents.search.connectors import jobicy
        jobs = jobicy.parse(load("jobicy.json"))
        self.assertEqual((jobs[0].title, jobs[0].description, jobs[0].location), ("Data Analyst", "Python & SQL work.", "Anywhere"))
        self.assertEqual((jobs[1].location, jobs[1].job_id), ("USA, Canada", "12"))
        self.assertEqual(jobicy.parse({}), [])

    def test_himalayas(self):
        from autopilot.agents.search.connectors import himalayas
        jobs = himalayas.parse(load("himalayas.json"))
        self.assertEqual((jobs[0].location, jobs[0].posted, jobs[0].url.endswith("/statistician")), ("Germany, France", "2026-12-31", True))
        self.assertEqual((jobs[1].location, jobs[1].posted, jobs[1].description), ("remote", None, "Design."))

    def test_remoteok_skips_the_legal_notice_and_empty_rows(self):
        from autopilot.agents.search.connectors import remoteok
        jobs = remoteok.parse(load("remoteok.json"))
        self.assertEqual([j.title for j in jobs], ["Data Analyst"])
        self.assertEqual((jobs[0].posted, jobs[0].extra["tags"]), ("2026-12-30", ["analytics"]))
        self.assertEqual(remoteok.parse({"not": "a list"}), [])

    def test_registry_knows_the_new_sources(self):
        for spec, name in (("jobicy", "jobicy"), ("jobicy:data", "jobicy:data"), ("himalayas:data analyst", "himalayas:data analyst"), ("remoteok", "remoteok"),
                           ("remotive-search:data analyst", "remotive:search=data analyst")):
            self.assertEqual(build(spec).name, name)
        with self.assertRaises(ValueError):
            build("remotive-search")

    def test_remotive_search_builds_an_encoded_url(self):
        from autopilot.agents.search.connectors.remotive import RemotiveConnector
        with mock.patch("autopilot.agents.search.connectors.remotive.get_json", return_value={"jobs": []}) as g:
            RemotiveConnector(None, 1.0, search="data analyst").fetch()
        self.assertTrue(g.call_args[0][0].endswith("?search=data%20analyst"))


class DiscoveryTests(unittest.TestCase):
    def test_specs_for_keywords(self):
        from autopilot.agents.search.discover import discovery_specs
        specs = discovery_specs(["data analyst", "statistician"], env={})
        self.assertEqual(specs[:2], ["arbeitnow", "remoteok"])
        self.assertIn("himalayas:statistician", specs)
        self.assertIn("remotive-search:data analyst", specs)
        self.assertFalse(any(s.startswith("adzuna") for s in specs))
        for s in specs:
            build(s)                                                  # every generated spec must be buildable

    def test_adzuna_only_with_keys_and_a_country(self):
        from autopilot.agents.search.discover import discovery_specs
        keys = {"ADZUNA_APP_ID": "x", "ADZUNA_APP_KEY": "y"}
        self.assertIn("adzuna:gb:analyst", discovery_specs(["analyst"], "gb", keys))
        self.assertFalse(any(s.startswith("adzuna") for s in discovery_specs(["analyst"], None, keys)))
        self.assertFalse(any(s.startswith("adzuna") for s in discovery_specs(["analyst"], "gb", {})))

    def test_keyword_cap_and_empty_input(self):
        from autopilot.agents.search.discover import MAX_QUERIES, discovery_specs
        specs = discovery_specs([f"k{i}" for i in range(20)], env={})
        self.assertEqual(sum(s.startswith("himalayas:") for s in specs), MAX_QUERIES)
        for bad in ([], ["  ", ""]):
            with self.assertRaises(ValueError):
                discovery_specs(bad, env={})
