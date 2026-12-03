"""Providers against the recorded responses: parsing and refusal handling."""

import unittest

from helpers import FIXTURES, offline_settings

from soundings.errors import RateLimited, Unauthorised
from soundings.providers.base import as_float, as_int, ensure_ok, fixture_response
from soundings.providers.coingecko import CoinGecko
from soundings.providers.fixtures import Fixtures, FixtureMissing
from soundings.providers.geckoterminal import GeckoTerminal
from soundings.providers.jupiter import Jupiter
from soundings.providers.pools import parse_pool
from soundings.providers.solana_rpc import SolanaRpc, owner_from_token_account

SOL = "So11111111111111111111111111111111111111112"


class FixtureStoreTests(unittest.TestCase):
    def test_missing_fixture_raises(self):
        with self.assertRaises(FixtureMissing):
            Fixtures(FIXTURES).response("does.not.exist")

    def test_fixture_response_is_a_refusal_not_a_crash(self):
        response = fixture_response(Fixtures(FIXTURES), "does.not.exist")
        self.assertEqual(response.status, -2)

    def test_fixtures_carry_their_status(self):
        response = Fixtures(FIXTURES).response("cg.onchain.pools.top")
        self.assertEqual(response.status, 401)
        self.assertEqual(response.source, "coingecko")


class CoingeckoTests(unittest.TestCase):
    def setUp(self):
        self.cg = CoinGecko(offline_settings(), fixtures=Fixtures(FIXTURES))

    def test_new_pools_parse(self):
        fetched = self.cg.new_pools()
        self.assertTrue(fetched.ok)
        self.assertEqual(len(fetched.data), 20)
        self.assertEqual(fetched.data[0].source, "coingecko")
        self.assertTrue(fetched.data[0].name)

    def test_top_pools_needs_a_key(self):
        fetched = self.cg.top_pools()
        self.assertFalse(fetched.ok)
        self.assertEqual(fetched.status, 401)
        with self.assertRaises(Unauthorised):
            ensure_ok(fetched)

    def test_markets_parse(self):
        fetched = self.cg.markets("solana,bitcoin")
        self.assertTrue(fetched.ok)
        self.assertIn("solana", fetched.data)
        self.assertGreater(fetched.data["solana"]["price_usd"], 0)


class GeckoTerminalTests(unittest.TestCase):
    def setUp(self):
        self.gt = GeckoTerminal(offline_settings(), fixtures=Fixtures(FIXTURES))

    def test_top_pools_parse(self):
        fetched = self.gt.top_pools(1)
        self.assertTrue(fetched.ok)
        self.assertEqual(len(fetched.data), 20)
        self.assertTrue(any(p.reserve_usd for p in fetched.data))

    def test_token_pools_cover_the_whole_footprint(self):
        fetched = self.gt.token_pools("stonk", "6GmAFSYs4gk3FDao5FzzySQpPZaWsa4rUJHacpMpUNgx")
        self.assertTrue(fetched.ok)
        self.assertGreaterEqual(len(fetched.data), 6)
        self.assertTrue(all(p.source == "geckoterminal" for p in fetched.data))

    def test_token_pools_preserve_quote_diversity(self):
        fetched = self.gt.token_pools("stonk", "6GmAFSYs4gk3FDao5FzzySQpPZaWsa4rUJHacpMpUNgx")
        quotes = {p.quote_mint for p in fetched.data}
        self.assertIn(SOL, quotes)

    def test_a_recorded_404_is_a_not_found(self):
        fetched = self.gt.pool("solve", "DQp7BTxMSEXXfu1tWCWSVXJbXX44dnCT3zBUPL6JDsus")
        self.assertEqual(fetched.status, 404)


class JupiterTests(unittest.TestCase):
    def setUp(self):
        self.jup = Jupiter(offline_settings(), fixtures=Fixtures(FIXTURES))

    def test_prices_parse(self):
        fetched = self.jup.prices(["DQp7BTxMSEXXfu1tWCWSVXJbXX44dnCT3zBUPL6JDsus"])
        self.assertTrue(fetched.ok)
        row = fetched.data["DQp7BTxMSEXXfu1tWCWSVXJbXX44dnCT3zBUPL6JDsus"]
        self.assertGreater(row["price_usd"], 0)
        self.assertGreater(row["liquidity_usd"], 0)

    def test_quote_parses_fraction_not_percentage(self):
        fetched = self.jup.quote("solve", "DQp7BTxMSEXXfu1tWCWSVXJbXX44dnCT3zBUPL6JDsus", SOL,
                                 1_000, 0.0001253161, 6)
        self.assertTrue(fetched.ok)
        self.assertAlmostEqual(fetched.data.impact, 0.0202744, places=5)
        self.assertLess(fetched.data.impact, 1)
        self.assertIn("Pump.fun Amm", fetched.data.routes)

    def test_quote_proceeds_are_output_value(self):
        fetched = self.jup.quote("solve", "DQp7BTxMSEXXfu1tWCWSVXJbXX44dnCT3zBUPL6JDsus", SOL,
                                 1_000, 0.0001253161, 6)
        self.assertAlmostEqual(fetched.data.proceeds_usd, 979.84, places=1)

    def test_missing_quote_is_not_recorded(self):
        fetched = self.jup.quote("nope", "nope", SOL, 1_000, 1.0, 6)
        self.assertEqual(fetched.status, -2)

    def test_token_metadata(self):
        fetched = self.jup.token("solve", "DQp7BTxMSEXXfu1tWCWSVXJbXX44dnCT3zBUPL6JDsus")
        self.assertTrue(fetched.ok)
        self.assertEqual(fetched.data["symbol"], "Solve")


class SolanaRpcTests(unittest.TestCase):
    def setUp(self):
        self.rpc = SolanaRpc(offline_settings(), fixtures=Fixtures(FIXTURES))

    def test_supply_parse(self):
        fetched = self.rpc.supply("solve", "DQp7BTxMSEXXfu1tWCWSVXJbXX44dnCT3zBUPL6JDsus")
        self.assertTrue(fetched.ok)
        self.assertGreater(fetched.data["amount"], 0)
        self.assertEqual(fetched.data["decimals"], 6)

    def test_wallet_balance_parse(self):
        fetched = self.rpc.wallet_balance("solve", "Demo", "DQp7BTxMSEXXfu1tWCWSVXJbXX44dnCT3zBUPL6JDsus")
        self.assertTrue(fetched.ok)
        self.assertAlmostEqual(fetched.data["amount"], 12_000_000)

    def test_rate_limit_is_specific(self):
        fetched = self.rpc.largest_accounts("solve", "DQp7BTxMSEXXfu1tWCWSVXJbXX44dnCT3zBUPL6JDsus")
        self.assertEqual(fetched.status, 429)
        with self.assertRaises(RateLimited):
            ensure_ok(fetched)

    def test_owner_parsing(self):
        raw = bytes(range(64))
        import base64
        owner = owner_from_token_account(base64.b64encode(raw).decode())
        self.assertTrue(owner)
        with self.assertRaises(ValueError):
            owner_from_token_account(base64.b64encode(b"short").decode())


class ParserEdgeTests(unittest.TestCase):
    def test_as_float_handles_strings_and_blanks(self):
        self.assertEqual(as_float("1.5"), 1.5)
        self.assertIsNone(as_float(""))
        self.assertIsNone(as_float(None))
        self.assertIsNone(as_float("not a number"))
        self.assertIsNone(as_float("inf"))

    def test_as_int_truncates(self):
        self.assertEqual(as_int("12.9"), 12)
        self.assertIsNone(as_int(None))

    def test_parse_pool_survives_missing_fields(self):
        pool = parse_pool({"attributes": {"address": "abc", "name": "X / Y"}}, "test")
        self.assertEqual(pool.address, "abc")
        self.assertIsNone(pool.reserve_usd)
        self.assertEqual(pool.base_mint, "")


if __name__ == "__main__":
    unittest.main()
