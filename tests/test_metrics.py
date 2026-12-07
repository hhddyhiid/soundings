"""The derived ratios, and the aggregate that the headline is built from."""

import unittest

from helpers import demo_result

from soundings import metrics
from soundings.models import QuotePoint, TokenRef, TokenReport


def make_report(symbol="TEST", depth=10_000, reported=1_000_000, cash=800_000,
                volume=500_000, quotes=None, complete=True):
    token = TokenRef(symbol=symbol, mint="mint" + symbol, decimals=6,
                     quote_mint="So11111111111111111111111111111111111111112", venue="test")
    report = TokenReport(token=token, price_usd=1.0, reported_liquidity_usd=reported,
                         reported_liquidity_basis="test", volume_24h_usd=volume,
                         market_cap_usd=None, supply=None, cash_liquidity_usd=cash,
                         quotes=quotes or [QuotePoint(1_000, 0.01, 990, ("x",))],
                         pools_complete=complete)
    report.depth = type("D", (), {"depth_usd": depth, "bounded": True})()
    return report


class RatioTests(unittest.TestCase):
    def test_depth_yield(self):
        self.assertAlmostEqual(metrics.depth_yield(5_000, 100_000), 0.05)

    def test_depth_yield_none_without_basis(self):
        self.assertIsNone(metrics.depth_yield(5_000, None))
        self.assertIsNone(metrics.depth_yield(None, 1_000))

    def test_depth_yield_is_not_capped_at_one(self):
        # v5 ⑤: README §10 says a ratio above 100% is the visible sign that the
        # indexer's pool coverage is partial.  Capping it at 1.0 hid exactly the
        # evidence the README pointed at.
        self.assertEqual(metrics.depth_yield(500_000, 100_000), 5.0)

    def test_churn(self):
        self.assertAlmostEqual(metrics.churn(1_000_000, 10_000), 100.0)

    def test_churn_none_for_zero_depth(self):
        self.assertIsNone(metrics.churn(1_000, 0))

    def test_fragility_rises_with_churn(self):
        low = metrics.fragility(10, 0.05)
        high = metrics.fragility(5_000, 0.05)
        self.assertLess(low, high)

    def test_fragility_rises_as_yield_falls(self):
        deep = metrics.fragility(100, 0.40)
        thin = metrics.fragility(100, 0.01)
        self.assertLess(deep, thin)

    def test_fragility_bounds(self):
        self.assertGreaterEqual(metrics.fragility(0, 1.0), 0)
        self.assertLessEqual(metrics.fragility(10**9, 0.0), 100)


class EnrichTests(unittest.TestCase):
    def test_enrich_uses_cash_basis(self):
        report = metrics.enrich(make_report(depth=8_000, reported=1_000_000, cash=100_000))
        self.assertAlmostEqual(report.depth_yield, 0.08)
        self.assertAlmostEqual(report.depth_share_of_reported, 0.008)

    def test_enrich_fills_every_ratio(self):
        report = metrics.enrich(make_report())
        for field in ("depth_yield", "churn", "fragility", "impact_at_10k_bps"):
            self.assertIsNotNone(getattr(report, field), field)


class AggregateTests(unittest.TestCase):
    def test_totals_and_medians(self):
        reports = [metrics.enrich(make_report("A", depth=1_000, reported=10_000, cash=10_000, volume=100_000)),
                   metrics.enrich(make_report("B", depth=3_000, reported=10_000, cash=8_000, volume=30_000))]
        agg = metrics.aggregate(reports)
        self.assertEqual(agg.count, 2)
        self.assertEqual(agg.total_reported_liquidity_usd, 20_000)
        self.assertEqual(agg.total_basis_liquidity_usd, 18_000)
        self.assertEqual(agg.total_depth_usd, 4_000)
        self.assertEqual(agg.median_depth_usd, 2_000)
        self.assertEqual(agg.shallow_count, 2)

    def test_headline_states_numbers(self):
        agg = metrics.aggregate([metrics.enrich(make_report())])
        text = metrics.headline(agg, 0.05)
        self.assertIn("$", text)
        self.assertIn("5%", text)

    def test_headline_without_data(self):
        self.assertIn("No token", metrics.headline(metrics.aggregate([]), 0.05))


class UnmeasuredCashTests(unittest.TestCase):
    """S-P1-10: a headline never adds reported TVL where cash was not measured.

    Reproduces the review's scenario in miniature: one token has no cash-quoted
    TVL this run, the other was measured.  The total must cover only the one
    that was measured, and the sentence must say so.
    """

    def reports(self):
        return [metrics.enrich(make_report("A", depth=1_000_000, reported=6_000_000, cash=6_000_000)),
                metrics.enrich(make_report("B", depth=90_401, reported=2_230_497, cash=None))]

    def test_total_basis_counts_only_measured_cash(self):
        agg = metrics.aggregate(self.reports())
        self.assertEqual(agg.tokens_total, 2)
        self.assertEqual(agg.cash_measured_count, 1)
        self.assertEqual(agg.unmeasured_cash_symbols, ["B"])
        self.assertEqual(agg.total_basis_liquidity_usd, 6_000_000)
        self.assertEqual(agg.total_depth_on_cash_basis_usd, 1_000_000)

    def test_the_reported_figure_survives_only_as_an_explicit_alternative(self):
        agg = metrics.aggregate(self.reports())
        self.assertAlmostEqual(agg.total_basis_including_unmeasured_usd, 8_230_497)
        self.assertEqual(agg.total_depth_usd, 1_090_401)  # every measured exit is still counted here

    def test_headline_says_how_many_of_how_many(self):
        text = metrics.headline(metrics.aggregate(self.reports()), 0.05)
        self.assertIn("1 of 2 tokens", text)
        self.assertIn("B", text)
        #: v6.6 (Z2): the clause names the quantity that failed to read — only
        #: the cash-quoted TVL — instead of calling the token unmeasurable.
        self.assertIn("The cash-quoted TVL of B could not be read this run", text)
        self.assertIn("excluded from the cash total, not filled in", text)

    def test_headline_never_quotes_the_reported_substitute(self):
        text = metrics.headline(metrics.aggregate(self.reports()), 0.05)
        self.assertNotIn("8,230,497", text)
        self.assertNotIn("2,230,497", text)

    def test_a_fully_measured_desk_keeps_the_plain_sentence(self):
        reports = [metrics.enrich(make_report(symbol, depth=d, reported=r, cash=c))
                   for symbol, d, r, c in (("A", 1_000_000, 6_000_000, 6_000_000),
                                           ("B", 90_401, 1_890_000, 1_890_000))]
        text = metrics.headline(metrics.aggregate(reports), 0.05)
        self.assertTrue(text.startswith("2 of 2 tokens have a readable cash-quoted TVL"))
        self.assertIn("2 of 2 have an exit-depth figure", text)
        self.assertIn("both were read", text)
        self.assertNotIn("not measurable", text)

    def test_depth_yield_is_unknown_without_measured_cash(self):
        report = metrics.enrich(make_report(cash=None))
        self.assertIsNone(report.depth_yield)
        self.assertIsNone(report.fragility)
        self.assertIsNotNone(report.depth_share_of_reported)  # labelled as the reported ratio

    def test_median_yield_ignores_tokens_with_no_cash(self):
        agg = metrics.aggregate(self.reports())
        self.assertAlmostEqual(agg.median_depth_yield, 1_000_000 / 6_000_000)


class RealDemoTests(unittest.TestCase):
    """Numbers from the recorded desk, so a regression in the maths shows up."""

    @classmethod
    def setUpClass(cls):
        cls.result = demo_result()

    def test_every_token_measured(self):
        self.assertEqual(len(self.result.report.tokens), 5)
        for token in self.result.report.tokens:
            self.assertIsNotNone(token.depth, token.token.symbol)
            self.assertGreater(token.depth.depth_usd, 0)

    def test_buffett_is_thinner_than_ant(self):
        by_symbol = {t.token.symbol: t for t in self.result.report.tokens}
        self.assertLess(by_symbol["Buffett"].depth.depth_usd, by_symbol["ANT"].depth.depth_usd)

    def test_stonk_off_quote_share_is_flagged(self):
        stonk = next(t for t in self.result.report.tokens if t.token.symbol == "STONK")
        self.assertGreater(stonk.off_quote_usd, stonk.cash_liquidity_usd * 10)
        self.assertLess(stonk.depth_yield, 0.10)

    def test_aggregate_is_dominated_by_the_deepest_name(self):
        agg = self.result.report.aggregate
        self.assertGreater(agg.volume_weighted_depth_yield, 0.05)
        self.assertLess(agg.median_depth_usd, 10_000)


if __name__ == "__main__":
    unittest.main()
