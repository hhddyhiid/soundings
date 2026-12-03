"""The ledger: citations, refusals as evidence, and no silent overwrites."""

import unittest

from helpers import ROOT  # noqa: F401  (sys.path)

from soundings.provenance import DuplicateEvidence, Ledger


def fresh_ledger() -> Ledger:
    ledger = Ledger()
    ledger.add(key="a", label="A", value=1.0, unit="USD", source="coingecko",
               endpoint="/a", status=200, fetched_at="2026-12-03T00:00:00Z")
    ledger.add(key="b", label="B", value=None, unit="USD", source="coingecko",
               endpoint="/b", status=429, fetched_at="2026-12-03T00:00:00Z", note="throttled")
    return ledger


class ReferenceTests(unittest.TestCase):
    def test_refs_are_stable_and_one_based(self):
        ledger = fresh_ledger()
        self.assertEqual(ledger.ref("a"), "[E1]")
        self.assertEqual(ledger.ref("b"), "[E2]")

    def test_unknown_key_has_no_ref(self):
        with self.assertRaises(KeyError):
            fresh_ledger().ref("nope")

    def test_labelled_includes_value_and_ref(self):
        text = fresh_ledger().labelled("a", "${value:,.0f}")
        self.assertEqual(text, "$1 [E1]")

    def test_labelled_handles_missing_value(self):
        self.assertIn("n/a", fresh_ledger().labelled("b"))

    def test_labelled_handles_text(self):
        ledger = fresh_ledger()
        ledger.add(key="c", label="C", value="unavailable", unit="", source="jupiter",
                   endpoint="/c", status=200, fetched_at="2026-12-03T00:00:00Z")
        self.assertTrue(ledger.labelled("c").startswith("unavailable"))


class MutationTests(unittest.TestCase):
    def test_same_value_is_idempotent(self):
        ledger = fresh_ledger()
        again = ledger.add(key="a", label="A", value=1.0, unit="USD", source="coingecko",
                           endpoint="/a", status=200, fetched_at="2026-12-03T00:00:00Z")
        self.assertEqual(again.value, 1.0)
        self.assertEqual(len(ledger), 2)

    def test_conflicting_value_is_refused(self):
        ledger = fresh_ledger()
        with self.assertRaises(DuplicateEvidence):
            ledger.add(key="a", label="A", value=2.0, unit="USD", source="coingecko",
                       endpoint="/a", status=200, fetched_at="2026-12-03T00:00:00Z")

    def test_replace_is_explicit(self):
        ledger = fresh_ledger()
        ledger.add(key="a", label="A", value=3.0, unit="USD", source="coingecko",
                   endpoint="/a", status=200, fetched_at="2026-12-03T00:00:00Z", replace=True)
        self.assertEqual(ledger.number("a"), 3.0)


class ReportingTests(unittest.TestCase):
    def test_failures_listed(self):
        ledger = fresh_ledger()
        self.assertEqual([e.key for e in ledger.failures()], ["b"])

    def test_source_summary_counts(self):
        summary = {row["source"]: row for row in fresh_ledger().source_summary()}
        self.assertEqual(summary["coingecko"]["requests"], 2)
        self.assertEqual(summary["coingecko"]["ok"], 1)
        self.assertEqual(summary["coingecko"]["refused"][0]["status"], 429)

    def test_cite_many_skips_unknown(self):
        ledger = fresh_ledger()
        self.assertEqual(ledger.cite_many(["a", "zzz"]), "[E1]")

    def test_number_rejects_text(self):
        ledger = fresh_ledger()
        ledger.add(key="t", label="T", value="text", unit="", source="jupiter",
                   endpoint="/t", status=200, fetched_at="2026-12-03T00:00:00Z")
        with self.assertRaises(ValueError):
            ledger.number("t")


if __name__ == "__main__":
    unittest.main()
