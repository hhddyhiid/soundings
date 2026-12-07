"""Depth interpolation: brackets, bounds, and the refusal to invent numbers."""

import unittest

from helpers import cpmm_ladder

from soundings.depth import cost_at, curve_notes, depth_at, impact_at, interpolate_loglog
from soundings.errors import NoQuote
from soundings.models import QuotePoint


class InterpolationTests(unittest.TestCase):
    def test_loglog_endpoints(self):
        self.assertAlmostEqual(interpolate_loglog(10, 1, 1000, 100, 10), 1)
        self.assertAlmostEqual(interpolate_loglog(10, 1, 1000, 100, 1000), 100)

    def test_loglog_midpoint_is_geometric(self):
        self.assertAlmostEqual(interpolate_loglog(1, 1, 100, 100, 10), 10)

    def test_loglog_rejects_zero(self):
        with self.assertRaises(ValueError):
            interpolate_loglog(0, 1, 10, 10, 5)


class DepthTests(unittest.TestCase):
    def test_recovers_the_true_depth_on_a_cpmm_curve(self):
        # reserve chosen so 5% lands between the 3k and 10k rungs
        reserve = 120_000
        quotes = cpmm_ladder(reserve)
        depth = depth_at(quotes, 0.05)
        from soundings.amm import size_for_impact

        true = size_for_impact(0.05, reserve)
        # v6.1 (G1): the crossing size was interpolated, never quoted, so the
        # method names the interpolation rather than a measurement.
        self.assertEqual(depth.method, "interpolated")
        self.assertEqual(depth.kind, "interpolated")
        self.assertLess(abs(depth.depth_usd - true) / true, 0.05)

    def test_below_smallest_quote_is_labelled_an_estimate(self):
        # v5 ⑦: this figure rests on a constant-product shape assumption, so it
        # is an *estimate* — never presented as a bound or a measurement.
        quotes = [QuotePoint(1_000, 0.30, 700, ("x",)), QuotePoint(10_000, 0.80, 2_000, ("x",))]
        depth = depth_at(quotes, 0.05)
        self.assertEqual(depth.method, "estimated-below")
        self.assertEqual(depth.kind, "estimate")
        self.assertLessEqual(depth.depth_usd, 1_000)
        self.assertIn("estimate", depth.describe())
        self.assertNotIn("bound", depth.describe())

    def test_above_largest_quote_is_a_bound(self):
        quotes = [QuotePoint(1_000, 0.001, 999, ("x",)), QuotePoint(10_000, 0.01, 9_900, ("x",))]
        depth = depth_at(quotes, 0.05)
        self.assertEqual(depth.method, "above-ladder")
        self.assertEqual(depth.kind, "lower-bound")
        self.assertEqual(depth.depth_usd, 10_000)
        self.assertFalse(depth.bounded)
        self.assertIn("lower bound", depth.describe())
        self.assertIn("at least", depth.describe())

    def test_single_quote_is_a_bound(self):
        depth = depth_at([QuotePoint(1_000, 0.01, 990, ("x",))], 0.05)
        self.assertEqual(depth.method, "above-ladder")

    def test_no_quotes_raises(self):
        with self.assertRaises(NoQuote):
            depth_at([], 0.05)

    def test_invalid_quotes_ignored(self):
        quotes = [QuotePoint(0, 0.0, 0, ("x",)), QuotePoint(1_000, 0.01, 990, ("x",)),
                  QuotePoint(10_000, 1.5, 0, ("x",))]
        depth = depth_at(quotes, 0.05)
        self.assertEqual(depth.method, "above-ladder")
        self.assertEqual(depth.depth_usd, 1_000)

    def test_depth_monotonic_in_target(self):
        quotes = cpmm_ladder(80_000)
        values = [depth_at(quotes, p).depth_usd for p in (0.01, 0.05, 0.1, 0.3)]
        self.assertEqual(values, sorted(values))

    def test_bad_target_rejected(self):
        with self.assertRaises(ValueError):
            depth_at(cpmm_ladder(1_000), 1.0)

    def test_describe_mentions_the_method(self):
        depth = depth_at(cpmm_ladder(80_000), 0.05)
        # v6.1 (G1): the description names the interpolation, both bracketing
        # quotes and the fact that the size itself was never quoted.
        self.assertIn("interpolated between measured quotes", depth.describe())
        self.assertIn("the size itself was not quoted", depth.describe())
        self.assertIn("$", depth.describe())


class ReferenceSizeTests(unittest.TestCase):
    def test_impact_at_is_between_brackets(self):
        quotes = cpmm_ladder(80_000)
        value = impact_at(quotes, 20_000)
        self.assertGreater(value, quotes[2].impact)
        self.assertLess(value, quotes[3].impact)

    def test_impact_at_clamps_to_ends(self):
        quotes = cpmm_ladder(80_000)
        self.assertEqual(impact_at(quotes, 10), quotes[0].impact)
        self.assertEqual(impact_at(quotes, 10**9), quotes[-1].impact)

    def test_cost_at_tracks_impact_when_fees_are_zero(self):
        quotes = cpmm_ladder(80_000)
        self.assertAlmostEqual(cost_at(quotes, 5_000), impact_at(quotes, 5_000), places=4)


class CurveNoteTests(unittest.TestCase):
    def test_detects_impact_inversion(self):
        quotes = [QuotePoint(1_000, 0.05, 950, ("x",)), QuotePoint(3_000, 0.02, 2_940, ("x",))]
        notes = curve_notes(quotes)
        self.assertTrue(any("routing artefact" in n for n in notes))

    def test_flags_unsellable_largest_quote(self):
        quotes = [QuotePoint(1_000, 0.01, 990, ("x",)), QuotePoint(10_000, 0.95, 500, ("x",))]
        self.assertTrue(any("unsellable" in n for n in curve_notes(quotes)))

    def test_single_quote_note(self):
        self.assertTrue(curve_notes([QuotePoint(1_000, 0.01, 990, ("x",))]))


if __name__ == "__main__":
    unittest.main()
