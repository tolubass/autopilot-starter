"""Integration test of the HTTP layer against a real local web server (no internet): headers, pausing, error handling, a full connector fetch."""
import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

from autopilot.agents.search import http as search_http
from autopilot.agents.search.connectors import greenhouse
from autopilot.core.errors import SourceError
from tests import FIXTURES

GH = (FIXTURES / "greenhouse.json").read_bytes()
SEEN_HEADERS = []


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        SEEN_HEADERS.append(self.headers.get("User-Agent", ""))
        routes = {"/ok": (200, GH), "/forbidden": (403, b"no"), "/limited": (429, b"slow down"), "/html": (200, b"<html></html>"), "/missing": (404, b"")}
        code, body = routes.get(self.path, (404, b""))
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


class LocalServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), Handler)
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def test_real_request_and_parse(self):
        data = search_http.get_json(f"{self.base}/ok", pause=0)
        self.assertEqual(len(greenhouse.parse(data, "acme")), 3)
        self.assertTrue(any("autopilot-starter" in ua for ua in SEEN_HEADERS))

    def test_blocking_statuses_tell_the_user_to_stop(self):
        for path, code in (("/forbidden", 403), ("/limited", 429)):
            with self.assertRaises(SourceError) as ctx:
                search_http.get_json(f"{self.base}{path}", pause=0)
            self.assertIn(str(code), str(ctx.exception))
            self.assertIn("stop and try later", str(ctx.exception))

    def test_not_found_and_non_json(self):
        for path in ("/missing", "/html"):
            with self.assertRaises(SourceError):
                search_http.get_json(f"{self.base}{path}", pause=0)

    def test_size_cap_on_a_real_response(self):
        with self.assertRaises(SourceError):
            search_http.get_json(f"{self.base}/ok", pause=0, max_bytes=50)


if __name__ == "__main__":
    unittest.main()
