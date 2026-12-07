"""The constant-product maths: exact inverses, monotonicity, guarded inputs."""

import math
import unittest

from helpers import ROOT  # noqa: F401  (sets sys.path)

from soundings import amm


class ImpactTests(unittest.TestCase):
    def test_zero_size_has_zero_impact(self):
        self.assertEqual(amm.impact_for_size(0, 1_000_000), 0.0)

    def test_impact_rises_with_size(self):
        impacts = [amm.impact_for_size(s, 100_000) for s in (100, 1_000, 10_000, 100_000)]
        self.assertEqual(impacts, sorted(impacts))

    def test_impact_bounded_below_one(self):
        self.assertLessEqual(amm.impact_for_size(10**12, 1_000), 1.0)
        self.assertLess(amm.impact_for_size(10**9, 1_000), 1.0)

    def test_selling_the_whole_reserve_is_half_the_effective_price(self):
        # S/Q = 1  ->  execution price is half the mid price
        self.assertAlmostEqual(amm.impact_for_size(1_000, 1_000), 0.5)

    def test_impact_is_the_discount_against_the_mid_price(self):
        # v6: Jupiter's priceImpactPct is the execution price's shortfall against
        # the mid price, not the price drop after the trade (which is ~2x).
        self.assertAlmostEqual(amm.impact_for_size(5_263, 100_000), 0.05, places=4)

    def test_impact_scales_with_relative_size(self):
        small = amm.impact_for_size(1_000, 100_000)
        large = amm.impact_for_size(10_000, 1_000_000)
        self.assertAlmostEqual(small, large, places=12)

    def test_negative_size_rejected(self):
        with self.assertRaises(ValueError):
            amm.impact_for_size(-1, 1_000)

    def test_zero_reserve_rejected(self):
        with self.assertRaises(ValueError):
            amm.impact_for_size(1, 0)


class InverseTests(unittest.TestCase):
    def test_round_trip(self):
        for target in (0.001, 0.01, 0.05, 0.25, 0.5):
            size = amm.size_for_impact(target, 250_000)
            self.assertAlmostEqual(amm.impact_for_size(size, 250_000), target, places=10)

    def test_size_grows_with_impact(self):
        sizes = [amm.size_for_impact(p, 250_000) for p in (0.01, 0.05, 0.1, 0.5)]
        self.assertEqual(sizes, sorted(sizes))

    def test_size_linear_in_reserve(self):
        one = amm.size_for_impact(0.05, 100_000)
        two = amm.size_for_impact(0.05, 200_000)
        self.assertAlmostEqual(two, 2 * one, places=8)

    def test_impact_of_one_rejected(self):
        with self.assertRaises(ValueError):
            amm.size_for_impact(1.0, 100_000)

    def test_negative_impact_rejected(self):
        with self.assertRaises(ValueError):
            amm.size_for_impact(-0.01, 100_000)


class ReserveTests(unittest.TestCase):
    def test_effective_reserve_inverts(self):
        reserve = 500_000
        size = amm.size_for_impact(0.05, reserve)
        self.assertAlmostEqual(amm.effective_reserve(size, 0.05), reserve, places=6)

    def test_zero_impact_gives_infinite_reserve(self):
        self.assertTrue(math.isinf(amm.effective_reserve(1_000, 0.0)))

    def test_zero_size_rejected(self):
        with self.assertRaises(ValueError):
            amm.effective_reserve(0, 0.01)


class ProceedsTests(unittest.TestCase):
    def test_no_fee_no_impact(self):
        self.assertAlmostEqual(amm.proceeds(1_000, 0.0), 1_000)

    def test_fee_applies(self):
        self.assertAlmostEqual(amm.proceeds(1_000, 0.0, fee_bps=30), 997.0)

    def test_impact_and_fee_compound(self):
        self.assertAlmostEqual(amm.proceeds(1_000, 0.10, fee_bps=100), 1_000 * 0.9 * 0.99)

    def test_bad_fee_rejected(self):
        with self.assertRaises(ValueError):
            amm.proceeds(1_000, 0.0, fee_bps=10_000)


class DepthShareTests(unittest.TestCase):
    def test_five_percent_is_about_2_6_percent_of_balanced_tvl(self):
        share = amm.depth_share_of_tvl(0.05, 0.5)
        self.assertAlmostEqual(share, 0.5 * (0.05 / 0.95), places=12)
        self.assertAlmostEqual(share, 0.02632, places=4)

    def test_full_quote_side_doubles_it(self):
        self.assertAlmostEqual(amm.depth_share_of_tvl(0.05, 1.0), 2 * amm.depth_share_of_tvl(0.05, 0.5))


class ErrorTests(unittest.TestCase):
    def test_model_error_sign(self):
        self.assertGreater(amm.model_error(120, 100), 0)
        self.assertLess(amm.model_error(80, 100), 0)

    def test_model_error_zero_measured(self):
        self.assertEqual(amm.model_error(0, 0), 0.0)
        self.assertTrue(math.isinf(amm.model_error(5, 0)))


if __name__ == "__main__":
    unittest.main()
