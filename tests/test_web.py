"""The dashboard: served from the same JSON, no second source of truth."""

import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from helpers import demo_result

from soundings.errors import SoundingsError
from soundings.report import render_json, write_outputs
from soundings.web import SECURITY_HEADERS, render_dashboard, serve

STONK = "6GmAFSYs4gk3FDao5FzzySQpPZaWsa4rUJHacpMpUNgx"


class RenderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = demo_result()
        cls.payload = json.loads(render_json(cls.result))
        cls.html = render_dashboard(cls.payload)

    def test_contains_headline(self):
        self.assertIn("Soundings", self.html)
        import html as html_module
        self.assertIn(html_module.escape(self.result.report.headline), self.html)

    def test_one_card_per_token(self):
        for token in self.result.report.tokens:
            self.assertIn(token.token.symbol, self.html)

    def test_shows_source_chips(self):
        self.assertIn("coingecko", self.html)

    def test_escapes_html(self):
        payload = dict(self.payload)
        payload["tokens"] = [dict(self.payload["tokens"][0], symbol="<img src=x>")]
        html = render_dashboard(payload)
        self.assertNotIn("<img src=x>", html)

    def test_empty_report_renders(self):
        html = render_dashboard({"headline": "", "tokens": [], "sources": [], "warnings": []})
        self.assertIn("Soundings", html)

    def test_the_mint_box_is_absent_unless_scanning_is_enabled(self):
        self.assertNotIn('name="mint"', self.html)
        enabled = render_dashboard(self.payload, can_scan=True)
        self.assertIn('name="mint"', enabled)
        self.assertIn('action="/scan"', enabled)
        self.assertIn('method="get"', enabled)

    def test_the_box_is_a_plain_form_so_the_csp_can_stay_strict(self):
        enabled = render_dashboard(self.payload, can_scan=True)
        self.assertNotIn("<script", enabled.lower())

    def test_unmeasured_tokens_are_named_not_hidden(self):
        payload = json.loads(render_json(self.result))
        payload["tokens"][0]
        payload["tokens"][0] = dict(payload["tokens"][0], depth=None)
        html = render_dashboard(payload)
        #: v6.7 (W13): the page prints the same two-way summary the Markdown does,
        #: not the old "Not measured (shown as n/a, not filled in)" over a token
        #: whose TVL and volume were read.
        self.assertIn("no exit-depth figure this run", html)
        self.assertNotIn("Not measured (shown as n/a", html)

    def test_banner_is_escaped(self):
        html = render_dashboard(self.payload, banner='<img src=x onerror=alert(1)>')
        self.assertNotIn("<img src=x", html)


def render_json(result):
    from soundings.report import render_json as _render

    return _render(result)


class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        write_outputs(demo_result(), Path(cls.tmp.name))
        cls.server = serve(Path(cls.tmp.name), port=0)
        cls.port = cls.server.server_port
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)
        cls.tmp.cleanup()

    def _get(self, path):
        url = f"http://127.0.0.1:{self.port}{path}"
        try:
            with urllib.request.urlopen(url, timeout=5) as response:
                return response.status, response.read().decode()
        except urllib.error.HTTPError as exc:
            return exc.code, exc.read().decode()

    def test_index_serves_html(self):
        status, body = self._get("/")
        self.assertEqual(status, 200)
        self.assertIn("Soundings", body)

    def test_api_report_is_json(self):
        status, body = self._get("/api/report")
        self.assertEqual(status, 200)
        payload = json.loads(body)
        self.assertEqual(len(payload["tokens"]), 5)

    def test_health(self):
        status, body = self._get("/health")
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(body)["ok"])

    def test_unknown_path_is_404(self):
        status, _ = self._get("/nope")
        self.assertEqual(status, 404)

    def _headers(self, path="/", method="GET"):
        request = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", method=method)
        try:
            with urllib.request.urlopen(request, timeout=5) as response:
                return (response.status,
                        {k.lower(): v for k, v in response.headers.items()},
                        response.read())
        except urllib.error.HTTPError as exc:
            return exc.code, {k.lower(): v for k, v in exc.headers.items()}, exc.read()

    def test_security_headers_on_the_page(self):
        status, headers, _ = self._headers("/")
        self.assertEqual(status, 200)
        for name in SECURITY_HEADERS:
            self.assertIn(name, headers, name)
        self.assertIn("default-src 'self'", headers["content-security-policy"])
        self.assertEqual(headers["x-content-type-options"], "nosniff")

    def test_security_headers_on_errors_too(self):
        status, headers, _ = self._headers("/nope")
        self.assertEqual(status, 404)
        self.assertIn("content-security-policy", headers)
        self.assertEqual(headers["referrer-policy"], "no-referrer")

    def test_head_answers_without_a_body(self):
        status, headers, body = self._headers("/", method="HEAD")
        self.assertEqual(status, 200)
        self.assertEqual(body, b"")
        self.assertGreater(int(headers["content-length"]), 0)
        self.assertIn("content-security-policy", headers)

    def test_head_on_health(self):
        status, _, body = self._headers("/health", method="HEAD")
        self.assertEqual(status, 200)
        self.assertEqual(body, b"")


class EmptyServerTests(unittest.TestCase):
    def test_missing_report_says_what_to_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            server = serve(Path(tmp), port=0)
            port = server.server_port
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                try:
                    with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=5) as response:
                        body = response.read().decode()
                except urllib.error.HTTPError as exc:
                    body = exc.read().decode()
                    self.assertEqual(exc.code, 503)
                self.assertIn("python -m soundings demo", body)
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=5)


class ScanTests(unittest.TestCase):
    """S-P1-3: the dashboard can measure a mint it has never seen."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        write_outputs(demo_result(), Path(cls.tmp.name))

        def scan(mint):
            if mint.startswith("bad"):
                raise SoundingsError("that is not a Solana mint address")
            if mint == "boom":
                raise RuntimeError("kaboom")
            return json.loads(render_json(demo_result(mints=[STONK])))

        cls.server = serve(Path(cls.tmp.name), port=0, scan=scan)
        cls.port = cls.server.server_port
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)
        cls.tmp.cleanup()

    def _get(self, path):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{self.port}{path}", timeout=10) as r:
                return r.status, r.read().decode(), dict(r.headers)
        except urllib.error.HTTPError as exc:
            return exc.code, exc.read().decode(), dict(exc.headers)

    def test_the_desk_page_offers_the_box(self):
        status, body, _ = self._get("/")
        self.assertEqual(status, 200)
        self.assertIn('name="mint"', body)

    def test_a_scan_page_is_rendered_for_the_mint(self):
        status, body, _ = self._get(f"/scan?mint={STONK}")
        self.assertEqual(status, 200)
        self.assertIn("STONK", body)
        self.assertIn(f"Measured mint", body)
        self.assertIn("back to the desk", body)

    def test_a_scan_is_also_json(self):
        status, body, headers = self._get(f"/api/scan?mint={STONK}")
        self.assertEqual(status, 200)
        payload = json.loads(body)
        self.assertEqual(payload["tokens"][0]["symbol"], "STONK")

    def test_a_bad_address_is_a_400_not_a_traceback(self):
        status, body, _ = self._get("/scan?mint=bad")
        self.assertEqual(status, 400)
        self.assertIn("could not be measured", body)
        self.assertNotIn("Traceback", body)

    def test_an_empty_mint_is_a_400(self):
        status, body, _ = self._get("/scan")
        self.assertEqual(status, 400)
        self.assertIn("No mint address", body)

    def test_a_failed_scan_is_a_502_and_the_server_stays_up(self):
        status, body, _ = self._get("/scan?mint=boom")
        self.assertEqual(status, 502)
        self.assertNotIn("Traceback", body)
        self.assertEqual(self._get("/health")[0], 200)


class DisabledScanTests(unittest.TestCase):
    def test_scanning_off_says_so(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_outputs(demo_result(), Path(tmp))
            server = serve(Path(tmp), port=0)
            port = server.server_port
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                try:
                    with urllib.request.urlopen(f"http://127.0.0.1:{port}/scan?mint={STONK}",
                                                timeout=5) as response:
                        status, body = response.status, response.read().decode()
                except urllib.error.HTTPError as exc:
                    status, body = exc.code, exc.read().decode()
                self.assertEqual(status, 501)
                self.assertIn("not enabled", body)
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=5)


if __name__ == "__main__":
    unittest.main()
