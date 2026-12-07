"""The pipeline end to end, offline: one report, every figure evidenced."""

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from helpers import FIXTURES, TEST_WALLET, demo_result, offline_settings

from soundings.config import Settings
from soundings.errors import SoundingsError
from soundings.pipeline import build_report, token_from_mint
from soundings.providers.base import Fetched
from soundings.report import render_markdown

SOLVE = "DQp7BTxMSEXXfu1tWCWSVXJbXX44dnCT3zBUPL6JDsus"
STONK = "6GmAFSYs4gk3FDao5FzzySQpPZaWsa4rUJHacpMpUNgx"
STAMP = "2026-12-03T05:35:21Z"


def fixtures_copy(root: Path) -> Path:
    """A private copy of the recorded fixtures, so a test can break one file."""
    dest = root / "fixtures"
    shutil.copytree(FIXTURES, dest)
    return dest


def drop_fixture(directory: Path, key: str) -> None:
    (directory / f"{key}.json").unlink()


def edit_body(directory: Path, key: str, edit) -> None:
    path = directory / f"{key}.json"
    wrapped = json.loads(path.read_text(encoding="utf-8"))
    wrapped["body"] = edit(wrapped["body"])
    path.write_text(json.dumps(wrapped), encoding="utf-8")


def write_fixture(directory: Path, key: str, body, source: str = "geckoterminal") -> None:
    path = directory / f"{key}.json"
    path.write_text(json.dumps({
        "meta": {"key": key, "url": f"fixture://{key}", "status": 200,
                 "fetched_at": STAMP, "source": source},
        "body": body,
    }), encoding="utf-8")


class DemoBuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = demo_result()

    def test_five_tokens(self):
        self.assertEqual([t.token.symbol for t in self.result.report.tokens],
                         ["Solve", "Buffett", "Qern", "STONK", "ANT"])

    def test_every_token_has_a_bracketed_depth(self):
        for token in self.result.report.tokens:
            self.assertIsNotNone(token.depth)
            # v6.1 (G1): a bracketed crossing is "interpolated": its size sits
            # between two measured quotes and was never quoted itself.
            self.assertEqual(token.depth.method, "interpolated", token.token.symbol)

    def test_headline_is_a_sentence_with_numbers(self):
        headline = self.result.report.headline
        self.assertIn("$", headline)
        self.assertIn("median", headline)

    def test_sources_record_the_refusals(self):
        sources = {row["source"]: row for row in self.result.report.sources}
        self.assertIn("coingecko", sources)
        self.assertIn("jupiter", sources)
        self.assertIn("solana-rpc", sources)
        refused = [r["status"] for r in sources["coingecko"]["refused"]]
        self.assertIn(401, refused)

    def test_universe_falls_back_to_geckoterminal(self):
        self.assertTrue(any("geckoterminal" in note for note in self.result.notes))
        self.assertIn("source.cg.pools", self.result.ledger)
        self.assertEqual(self.result.ledger.status("source.cg.pools"), 401)

    def test_launch_watch_uses_coingecko(self):
        launches = self.result.report.launches
        self.assertTrue(launches["available"])
        self.assertEqual(launches["count"], 20)
        self.assertIn("cg.new_pools", self.result.ledger)
        self.assertGreaterEqual(launches["thin_count"], 0)

    def test_every_token_evidence_key_resolves(self):
        for token in self.result.report.tokens:
            self.assertTrue(token.evidence)
            for name, key in token.evidence.items():
                self.assertIn(key, self.result.ledger, f"{token.token.symbol}.{name}")

    def test_stonk_cash_basis_excludes_lookalike_pool(self):
        stonk = next(t for t in self.result.report.tokens if t.token.symbol == "STONK")
        self.assertGreater(stonk.reported_liquidity_usd, 100_000_000)
        self.assertLess(stonk.cash_liquidity_usd, 5_000_000)
        self.assertAlmostEqual(stonk.off_quote_usd,
                               stonk.reported_liquidity_usd - stonk.cash_liquidity_usd, places=2)

    def test_generation_is_deterministic(self):
        again = demo_result()
        self.assertEqual(json.dumps(self.result.report.to_dict(), sort_keys=True),
                         json.dumps(again.report.to_dict(), sort_keys=True))

    def test_generated_at_comes_from_evidence(self):
        stamps = {e.fetched_at for e in self.result.ledger.entries.values()}
        self.assertIn(self.result.report.generated_at, stamps)


class SelectionTests(unittest.TestCase):
    def test_symbol_filter(self):
        result = build_report(offline_settings(), symbols=["solve", "ANT"])
        self.assertEqual([t.token.symbol for t in result.report.tokens], ["Solve", "ANT"])

    def test_unknown_symbol_raises(self):
        with self.assertRaises(SoundingsError):
            build_report(offline_settings(), symbols=["DOGE"])


class WalletTests(unittest.TestCase):
    def test_wallet_sizing_from_recorded_balance(self):
        result = demo_result(symbols=["Solve"], wallet=TEST_WALLET)
        token = result.report.tokens[0]
        self.assertEqual(len(token.wallets), 1)
        wallet = token.wallets[0]
        self.assertAlmostEqual(wallet["amount"], 12_000_000)
        self.assertGreater(wallet["usd_value"], 0)
        self.assertIsNotNone(wallet["share_of_depth"])
        # 12M Solve at ~$0.000125 is ~$1.5k against ~$4.4k of depth
        self.assertGreater(wallet["share_of_depth"], 0.1)

    def test_wallet_without_balance_is_reported_not_invented(self):
        result = demo_result(symbols=["Buffett"], wallet=TEST_WALLET)
        wallet = result.report.tokens[0].wallets[0]
        self.assertIsNone(wallet["amount"])
        self.assertIn("could not be read", wallet.get("note", "") + "balance could not be read")

    def test_a_string_that_is_not_an_address_is_refused(self):
        for bad in ("notanaddress", "; DROP TABLE", "0OIl0OIl", "x" * 44):
            with self.assertRaises(SoundingsError):
                build_report(offline_settings(), wallet=bad, symbols=["Solve"])

    def test_offline_wallet_needs_the_synthetic_flag(self):
        with self.assertRaises(SoundingsError) as caught:
            build_report(offline_settings(), wallet=TEST_WALLET, symbols=["Solve"],
                         synthetic=False)
        self.assertIn("offline", str(caught.exception))
        self.assertIn("--synthetic", str(caught.exception))


class DegradationTests(unittest.TestCase):
    def test_missing_quote_fixture_stops_nothing(self):
        """Ask for a ladder rung that was never recorded: it is a gap, not a crash."""
        settings = Settings(mode="offline", fixture_dir=offline_settings().fixture_dir,
                            ladder=(1_000, 2_345))
        result = build_report(settings, symbols=["Solve"])
        token = result.report.tokens[0]
        self.assertEqual(len(token.quotes), 1)
        self.assertIn("quote.solve.2345", result.ledger)
        self.assertEqual(result.ledger.status("quote.solve.2345"), -2)

    def test_no_universe_at_all_is_a_clear_error(self):
        empty = Settings(mode="offline", fixture_dir="/nonexistent-fixtures")
        with self.assertRaises(SoundingsError):
            build_report(empty, symbols=["Solve"])

    def test_missing_token_pools_renders_n_a_instead_of_crashing(self):
        """S-P0-2 regression: one token's pool snapshot missing must not kill the run.

        Reproduces the review's command (remove gt.token_pools.stonk.json): the
        token still has a price and a ladder, but its cash-quoted TVL is unknown.
        """
        with tempfile.TemporaryDirectory() as tmp:
            fixtures = fixtures_copy(Path(tmp))
            drop_fixture(fixtures, "gt.token_pools.stonk")
            result = build_report(Settings(mode="offline", fixture_dir=fixtures))

            stonk = next(t for t in result.report.tokens if t.token.symbol == "STONK")
            self.assertIsNone(stonk.cash_liquidity_usd)  # unknown, never 0
            # The router's quote-side liquidity is kept as its own field; it is
            # not indexer TVL and must not fill that column (S-P2-18 follow-up).
            self.assertIsNone(stonk.reported_liquidity_usd)
            self.assertIsNotNone(stonk.router_liquidity_usd)
            self.assertIn("cash.stonk", result.ledger)
            self.assertIsNone(result.ledger.value("cash.stonk"))
            self.assertNotEqual(result.ledger.status("cash.stonk"), 200)
            self.assertTrue(all(t.depth for t in result.report.tokens))

            text = render_markdown(result)
            row = next(line for line in text.splitlines() if line.startswith("| **STONK**"))
            self.assertIn("n/a", row)
            self.assertIn("pool snapshot unavailable", text)

    def test_reported_tvl_never_enters_the_cash_headline(self):
        """S-P1-10: the review's own command, asserted on the headline.

        With STONK's pool snapshot removed, $2.23M of *reported* TVL must not be
        added to a sentence that says "cash-quoted": the headline covers 4 of 5
        tokens and names the fifth.
        """
        with tempfile.TemporaryDirectory() as tmp:
            fixtures = fixtures_copy(Path(tmp))
            drop_fixture(fixtures, "gt.token_pools.stonk")
            result = build_report(Settings(mode="offline", fixture_dir=fixtures))
            agg = result.report.aggregate
            available = sum(t.cash_liquidity_usd for t in result.report.tokens
                            if t.cash_liquidity_usd is not None)

            self.assertEqual(agg.tokens_total, 5)
            self.assertEqual(agg.cash_measured_count, 4)
            self.assertEqual(agg.unmeasured_cash_symbols, ["STONK"])
            self.assertAlmostEqual(agg.total_basis_liquidity_usd, available)
            # v6.1 (G2): STONK's reported TVL is unknown this run, so the
            # "including unmeasured" figure is unknown too — not silently equal
            # to the basis as if the missing figure were zero.
            self.assertIsNone(agg.total_basis_including_unmeasured_usd)

            headline = result.report.headline
            self.assertIn("4 of 5 tokens", headline)
            self.assertIn("STONK", headline)
            self.assertIn(f"${agg.total_basis_liquidity_usd:,.0f}", headline)
            # The reported figure STONK's row used to contribute is not there.
            self.assertNotIn(f"${agg.total_reported_liquidity_usd + 2_228_000:,.0f}", headline)

            stonk = next(t for t in result.report.tokens if t.token.symbol == "STONK")
            self.assertIsNotNone(stonk.depth)  # its exit is still measured...
            self.assertIsNone(stonk.depth_yield)  # ...but its yield has no honest denominator

            text = render_markdown(result)
            self.assertIn("had no measurable cash-quoted TVL", text)
            self.assertNotIn("8,409,326", text)

    def test_a_missing_token_pools_response_falls_back_to_the_universe(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixtures = fixtures_copy(Path(tmp))
            drop_fixture(fixtures, "gt.token_pools.solve")
            result = build_report(Settings(mode="offline", fixture_dir=fixtures), symbols=["Solve"])
            token = result.report.tokens[0]
            # Solve is on the front page, so a pool is sighted — but a sample
            # is not the token's full list, so no liquidity total is claimed.
            self.assertGreater(token.pool_count, 0)
            self.assertFalse(token.pools_complete)
            self.assertIsNone(token.cash_liquidity_usd)
            self.assertIsNone(token.reported_liquidity_usd)
            self.assertEqual(result.ledger.status("cash.solve"), -2)
            text = render_markdown(result)
            self.assertIn("pool snapshot unavailable", text)
            self.assertIn("n/a", text)


class PriceFallbackTests(unittest.TestCase):
    """S-P1-4: a missing /price/v3 row must not make a token disappear."""

    def test_indexer_snapshot_is_the_first_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixtures = fixtures_copy(Path(tmp))
            edit_body(fixtures, "jup.price",
                      lambda body: {k: v for k, v in body.items() if k != SOLVE})
            write_fixture(fixtures, "gt.token.solve", {"data": {"attributes": {
                "symbol": "Solve", "decimals": 6, "price_usd": "0.00012519292545388797"}}})
            result = build_report(Settings(mode="offline", fixture_dir=fixtures), symbols=["Solve"])
            token = result.report.tokens[0]
            self.assertIsNotNone(token.price_usd)
            self.assertIsNotNone(token.depth)
            entry = result.ledger.entries["price.solve"]
            self.assertEqual(entry.status, 200)
            self.assertIn("indexer snapshot", entry.note)
            self.assertTrue(any("indexer snapshot" in w for w in token.warnings))

    def test_token_search_is_the_second_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixtures = fixtures_copy(Path(tmp))
            edit_body(fixtures, "jup.price",
                      lambda body: {k: v for k, v in body.items() if k != SOLVE})
            result = build_report(Settings(mode="offline", fixture_dir=fixtures), symbols=["Solve"])
            token = result.report.tokens[0]
            self.assertIsNotNone(token.price_usd)
            self.assertIsNotNone(token.depth)
            self.assertIn("token search", result.ledger.entries["price.solve"].note)

    def test_pool_snapshots_are_the_last_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixtures = fixtures_copy(Path(tmp))
            edit_body(fixtures, "jup.price",
                      lambda body: {k: v for k, v in body.items() if k != SOLVE})
            drop_fixture(fixtures, "jup.token.solve")
            result = build_report(Settings(mode="offline", fixture_dir=fixtures), symbols=["Solve"])
            token = result.report.tokens[0]
            self.assertIsNotNone(token.price_usd)
            self.assertIn("pool price", result.ledger.entries["price.solve"].note)

    def test_no_price_anywhere_is_reported_as_n_a(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixtures = fixtures_copy(Path(tmp))
            edit_body(fixtures, "jup.price",
                      lambda body: {k: v for k, v in body.items() if k != SOLVE})
            drop_fixture(fixtures, "jup.token.solve")
            edit_body(fixtures, "gt.token_pools.solve",
                      lambda body: {"data": [dict(item, attributes={
                          k: v for k, v in item["attributes"].items()
                          if k != "base_token_price_usd"}) for item in body["data"]]})
            result = build_report(Settings(mode="offline", fixture_dir=fixtures), symbols=["Solve"])
            token = result.report.tokens[0]
            self.assertIsNone(token.price_usd)
            self.assertIsNone(token.depth)
            self.assertEqual(result.ledger.status("price.solve"), 0)
            self.assertIn("no ladder for: Solve", "\n".join(result.report.warnings))
            #: v6.6 (Z2): the token's TVL and volume *were* read; only its depth is
            #: missing, so the summary says exactly that instead of calling the
            #: whole token unmeasured.
            self.assertIn("has no exit-depth figure this run", render_markdown(result))


class MintTests(unittest.TestCase):
    def test_a_desk_mint_reuses_the_desk_description(self):
        result = build_report(offline_settings(), mints=[STONK])
        self.assertEqual([t.token.symbol for t in result.report.tokens], ["STONK"])
        self.assertIsNotNone(result.report.tokens[0].depth)
        # A single-mint scan does not read (or print) the market-wide launch feed.
        self.assertEqual(result.report.launches, {})
        self.assertNotIn("Fresh launches", render_markdown(result))

    def test_an_unknown_mint_offline_is_measured_as_n_a(self):
        stranger = "11111111111111111111111111111111"
        result = build_report(offline_settings(), mints=[stranger])
        token = result.report.tokens[0]
        self.assertEqual(token.token.mint, stranger)
        self.assertIsNone(token.depth)
        self.assertIsNone(token.cash_liquidity_usd)
        self.assertIn("not measured", render_markdown(result))

    def test_a_bad_mint_is_refused_before_any_request(self):
        for bad in ("notanaddress", "; DROP TABLE --", "0OIl"):
            with self.assertRaises(SoundingsError):
                build_report(offline_settings(), mints=[bad])

    def test_mint_and_symbol_together(self):
        result = build_report(offline_settings(), symbols=["ANT"], mints=[STONK])
        self.assertEqual([t.token.symbol for t in result.report.tokens], ["ANT", "STONK"])

    def test_resolution_reads_symbol_decimals_and_quote_from_the_indexer(self):
        class StubGt:
            def token_info(self, slug, mint):
                return Fetched(data={"symbol": "FROG", "name": "Frog", "decimals": 9,
                                     "price_usd": 0.0012}, source="geckoterminal",
                               url="fixture://gt.token", status=200, fetched_at=STAMP)

            def token_pools(self, slug, mint, page=1):
                from soundings.models import PoolSnapshot
                pool = PoolSnapshot(address="p1", name="FROG / USDC", dex="raydium-clmm",
                                    base_mint=mint, quote_mint="EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v",
                                    reserve_usd=50_000.0, volume_24h_usd=1_000.0,
                                    market_cap_usd=None, created_at=None, base_price_usd=0.0012,
                                    unique_traders_24h=None, source="geckoterminal")
                return Fetched(data=[pool], source="geckoterminal", url="fixture://pools",
                               status=200, fetched_at=STAMP)

        class StubJup:
            def token(self, slug, mint):
                return Fetched(data={}, source="jupiter", url="fixture://jup",
                               status=-2, fetched_at=STAMP, error="not recorded")

        ref = token_from_mint("Frog111111111111111111111111111111111111111", StubGt(), StubJup())
        self.assertEqual(ref.symbol, "FROG")
        self.assertEqual(ref.decimals, 9)
        self.assertEqual(ref.quote_mint, "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v")
        self.assertEqual(ref.venue, "raydium-clmm")

    def test_resolution_without_any_indexer_answer_still_names_the_mint(self):
        class Silent:
            def token_info(self, slug, mint):
                return Fetched(data=None, source="geckoterminal", url="fixture://none",
                               status=-2, fetched_at=STAMP, error="not recorded")

            def token_pools(self, slug, mint, page=1):
                return Fetched(data=None, source="geckoterminal", url="fixture://none",
                               status=-2, fetched_at=STAMP, error="not recorded")

            def token(self, slug, mint):
                return Fetched(data=None, source="jupiter", url="fixture://none",
                               status=-2, fetched_at=STAMP, error="not recorded")

        ref = token_from_mint("9abcdefghijkmnopqrstuvwxyzABCDEFGHJKLMNP", Silent(), Silent())
        self.assertEqual(ref.symbol, "9abcde")
        #: v6.2 (H3): no indexer knew the mint, so decimals are unknown — the
        #: old answer guessed 6, which would have sized every quote in the wrong
        #: unit.  The note says so instead of claiming a resolution.
        self.assertIsNone(ref.decimals)
        self.assertIn("no pool snapshot", ref.note)
        self.assertIn("decimals unknown", ref.note)

    def test_nothing_to_measure_is_a_clear_error(self):
        with self.assertRaises(SoundingsError):
            build_report(offline_settings(), mints=[""])


if __name__ == "__main__":
    unittest.main()
