"""Statuses a reader can understand: -1 is not "HTTP -1"."""

import unittest

from helpers import ROOT  # noqa: F401  (sys.path)

from soundings.http import STATUS_TEXT, Response, describe_status


class StatusTextTests(unittest.TestCase):
    def test_transport_failures_have_words(self):
        self.assertEqual(describe_status(-1), "network error")
        self.assertEqual(describe_status(-2), "not recorded")
        self.assertEqual(describe_status(0), "no data")

    def test_http_codes_keep_their_number_and_gain_a_phrase(self):
        self.assertEqual(describe_status(401), "401 needs API key")
        self.assertEqual(describe_status(429), "429 rate limited")
        self.assertEqual(describe_status(404), "404 not found")
        self.assertEqual(describe_status(200), "200 ok")

    def test_unknown_codes_are_still_honest(self):
        self.assertEqual(describe_status(418), "HTTP 418")
        self.assertEqual(describe_status(503), "HTTP 503")

    def test_every_mapped_status_has_a_phrase(self):
        for status, phrase in STATUS_TEXT.items():
            self.assertTrue(phrase)
            self.assertNotIn("HTTP", phrase)

    def test_a_response_describes_itself(self):
        failed = Response(None, -1, "https://example.test/x", "jupiter", "unknown",
                          error="timeout")
        self.assertIn("network error", failed.describe())
        self.assertNotIn("-1", failed.describe().replace("127.0.0.1", ""))


if __name__ == "__main__":
    unittest.main()
