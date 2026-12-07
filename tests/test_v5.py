"""The v5 review round (BLIND-3, 90/100 HOLD) — every deduction pinned as a test.

The report under test is ``memory/clones/.../0-out3.md``.  Its items are
numbered ①–⑭; each class below names the item it closes, so a re-review can
jump from the complaint to the proof and back.

Everything here is offline: a broken or partial response is written into a
private copy of the recorded fixture set, never fetched.
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from helpers import FIXTURES, offline_settings

from test_regressions_95 import (STAMP, STONK, fixtures_copy, set_fixture_status,
                                 write_fixture)

from soundings.cli import cmd_diff, main
from soundings.config import Settings
from soundings.depth import depth_at
from soundings.metrics import aggregate, enrich, headline
from soundings.models import MarketReport, QuotePoint, TokenRef, TokenReport
from soundings.pipeline import RunResult, build_report
from soundings.providers.coingecko import CoinGecko
from soundings.report import (_depth_headline, _depth_text, _money_cell, money,
                              render_card_svg, render_markdown)
from soundings.provenance import Ledger
from soundings.web import _client_key, render_dashboard

ROOT = Path(__file__).resolve().parent.parent
ANT = "AntTokenMintPlaceholder1111111111111111111111"


# --------------------------------------------------------------------------- #
# ① A pool field that did not arrive stays missing; the total is a floor.
# --------------------------------------------------------------------------- #
class MissingPoolFieldTests(unittest.TestCase):
    def _fixtures_with_ant_field_removed(self, field: str) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        fixtures = fixtures_copy(Path(tmp.name))
        path = fixtures / "gt.token_pools.ant.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        first = payload["body"]["data"][0]["attributes"]
        if field == "reserve":
            removed = float(first.pop("reserve_in_usd"))
        else:
            removed = float(first["volume_usd"].pop("h24"))
        path.write_text(json.dumps(payload), encoding="utf-8")
        self.removed = removed
        self.attrs = first
        return fixtures

    def test_a_missing_reserve_is_not_summed_as_zero(self):
        fixtures = self._fixtures_with_ant_field_removed("reserve")
        result = build_report(Settings(mode="offline", fixture_dir=fixtures), symbols=["ANT"])
        ant = result.report.tokens[0]
        self.assertTrue(ant.liquidity_partial)
        self.assertIn("floor", " ".join(ant.warnings).lower())
        note = result.ledger.entries["liq.ant"].note
        self.assertIn("floor", note)
        self.assertIn("reported no reserve", note)
        # The total is the sum of the pools that answered — which is strictly
        # greater than a sum that had counted the missing pool as 0 only by
        # accident of the value; what matters is that the missing pool's
        # contribution is absent *and* the total is not called complete.
        full = build_report(offline_settings(), symbols=["ANT"]).report.tokens[0]
        self.assertAlmostEqual(full.reported_liquidity_usd - ant.reported_liquidity_usd,
                               self.removed, places=2)
        # ...and the total is not presented as complete: the evidence says so.
        self.assertIn("floor", result.ledger.entries["liq.ant"].note)

    def test_the_json_carries_the_partial_flag(self):
        fixtures = self._fixtures_with_ant_field_removed("volume")
        result = build_report(Settings(mode="offline", fixture_dir=fixtures), symbols=["ANT"])
        ant = result.report.tokens[0]
        payload = json.loads(json.dumps(result.report.to_dict()))
        self.assertTrue(payload["tokens"][0]["liquidity_partial"])
        self.assertIn("floor", result.ledger.entries["vol.ant"].note)
        self.assertIsNotNone(ant.volume_24h_usd)

    def test_the_table_marks_the_floor_instead_of_claiming_a_total(self):
        fixtures = self._fixtures_with_ant_field_removed("reserve")
        result = build_report(Settings(mode="offline", fixture_dir=fixtures), symbols=["ANT"])
        text = render_markdown(result)
        row = next(line for line in text.splitlines() if line.startswith("| **ANT**"))
        self.assertIn("§", row)
        self.assertIn("floors", text)
        self.assertIn("ANT", result.report.headline)
        self.assertIn("floor", result.report.headline)

    def test_a_pool_list_with_no_volume_at_all_reports_n_a_not_zero(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        fixtures = fixtures_copy(Path(tmp.name))
        path = fixtures / "gt.token_pools.qern.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        payload["body"]["data"][0]["attributes"]["volume_usd"] = {}
        path.write_text(json.dumps(payload), encoding="utf-8")
        result = build_report(Settings(mode="offline", fixture_dir=fixtures), symbols=["Qern"])
        qern = result.report.tokens[0]
        self.assertIsNone(qern.volume_24h_usd)
        self.assertIsNone(qern.churn)
        self.assertIn("unknown, not zero", result.ledger.entries["vol.qern"].note)


# --------------------------------------------------------------------------- #
# ② A wallet balance with no price is a token amount, not $0.
# --------------------------------------------------------------------------- #
class WalletWithoutPriceTests(unittest.TestCase):
    def _report(self, price):
        token = TokenRef(symbol="NOPRICE", mint="m" * 32, decimals=6, quote_mint="q", venue="x")
        report = TokenReport(token=token, price_usd=price, reported_liquidity_usd=None,
                             reported_liquidity_basis="test", volume_24h_usd=None,
                             market_cap_usd=None, supply=None,
                             quotes=[QuotePoint(1_000, 0.01, 990, ("x",))])
        return report

    def test_no_price_gives_n_a_not_zero(self):
        from soundings.pipeline import _size_wallet

        class Rpc:
            class Fetched:
                ok = True
                status = 200
                fetched_at = STAMP
                note = "recorded"
                url = "fixture://wallet"
                data = {"amount": 12_345.0}
            def wallet_balance(self, slug, wallet, mint):
                return self.Fetched()

        ledger = Ledger()
        report = self._report(None)
        wallet = _size_wallet(report, "11111111111111111111111111111111", Rpc(), ledger)
        self.assertIsNone(wallet["usd_value"])
        self.assertIsNone(wallet["cost_bps"])
        self.assertIsNone(wallet["share_of_depth"])
        self.assertEqual(wallet["amount"], 12_345.0)
        self.assertIn("not zero", wallet["note"])

    def test_the_wallet_line_says_n_a_instead_of_zero(self):
        from soundings.report import _wallet_line

        line = _wallet_line({"wallet": "w", "amount": 1_000, "usd_value": None,
                             "cost_bps": None, "share_of_depth": None, "status": 200})
        self.assertIn("n/a", line)
        self.assertIn("not zero", line)
        self.assertNotIn("$0)", line)


# --------------------------------------------------------------------------- #
# ③ Weighted yield: numerator and denominator from one set; headline says both
#    coverages.
# --------------------------------------------------------------------------- #
def _token(symbol, *, depth=None, cash=None, reported=None):
    report = TokenReport(token=TokenRef(symbol=symbol, mint=symbol.lower() * 4, decimals=6,
                                        quote_mint="q", venue="x"),
                         price_usd=1.0, reported_liquidity_usd=reported,
                         reported_liquidity_basis="test", volume_24h_usd=10_000.0,
                         market_cap_usd=None, supply=None, cash_liquidity_usd=cash,
                         quotes=[QuotePoint(1_000, 0.01, 990, ("x",))])
    if depth is not None:
        quote = QuotePoint(depth, 0.05, depth * 0.95, ("x",))
        report.depth = type("D", (), {"depth_usd": depth, "kind": "measured",
                                      "bounded": True, "lower": quote, "upper": quote})()
    return enrich(report)


class WeightedYieldSetTests(unittest.TestCase):
    def setUp(self):
        # A: cash and depth.  B: cash but no depth.  A naive ratio would put B's
        # cash in the denominator while A's depth stayed the numerator.
        self.agg = aggregate([_token("A", depth=100.0, cash=1_000.0, reported=1_000.0),
                              _token("B", depth=None, cash=1_000.0, reported=1_000.0)])

    def test_the_ratio_uses_only_tokens_with_both_figures(self):
        self.assertAlmostEqual(self.agg.volume_weighted_depth_yield, 0.1)
        self.assertEqual(self.agg.basis_with_depth_count, 1)
        self.assertAlmostEqual(self.agg.total_basis_with_depth_usd, 1_000.0)
        self.assertAlmostEqual(self.agg.total_basis_liquidity_usd, 2_000.0)

    def test_the_headline_states_each_coverage_separately(self):
        text = headline(self.agg, 0.05)
        self.assertIn("2 of 2 tokens have a readable cash-quoted TVL", text)
        #: v6.4: "1 of 2 have" is "1 of 2 has" — the verb follows the count.
        self.assertIn("1 of 2 has an exit-depth figure", text)
        self.assertIn("the 1 where both were read", text)
        self.assertIn("1,000", text)  # the intersection's cash, not the 2,000 total
        self.assertNotIn("$2,000 of that", text)


# --------------------------------------------------------------------------- #
# ④ A full page is not the end of a pool list.
# --------------------------------------------------------------------------- #
class PaginationTests(unittest.TestCase):
    def _with_second_page(self, count: int) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        fixtures = fixtures_copy(Path(tmp.name))
        first = json.loads((fixtures / "gt.token_pools.ant.json").read_text(encoding="utf-8"))
        second = json.loads(json.dumps(first))
        second["meta"]["key"] = "gt.token_pools.ant.p2"
        second["meta"]["url"] = second["meta"]["url"].replace("page=1", "page=2")
        second["body"]["data"] = second["body"]["data"][:count]
        #: v6.1 (G3): a pool repeated across pages is now counted once, so a
        #: second page has to carry *different* pools to be a second page.
        for index, row in enumerate(second["body"]["data"]):
            row["attributes"]["address"] = f"page2pool{index}"
        (fixtures / "gt.token_pools.ant.p2.json").write_text(json.dumps(second),
                                                              encoding="utf-8")
        return fixtures

    def test_a_full_first_page_alone_is_not_complete(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        fixtures = fixtures_copy(Path(tmp.name))
        result = build_report(Settings(mode="offline", fixture_dir=fixtures), symbols=["ANT"])
        ant = result.report.tokens[0]
        self.assertFalse(ant.pools_complete)
        self.assertTrue(ant.pools_partial)
        self.assertEqual(ant.pools_pages_read, 1)
        self.assertTrue(ant.liquidity_partial)
        self.assertIsNotNone(ant.reported_liquidity_usd)  # a floor, not n/a

    def test_a_short_second_page_completes_the_list(self):
        fixtures = self._with_second_page(3)
        result = build_report(Settings(mode="offline", fixture_dir=fixtures), symbols=["ANT"])
        ant = result.report.tokens[0]
        self.assertTrue(ant.pools_complete)
        self.assertFalse(ant.pools_partial)
        self.assertEqual(ant.pools_pages_read, 2)
        self.assertEqual(ant.pool_count, 23)
        self.assertFalse(ant.liquidity_partial)
        self.assertIn("read to the end", result.ledger.entries["pools.ant"].note)

    def test_a_single_pool_list_is_complete_on_page_one(self):
        result = build_report(offline_settings(), symbols=["Solve"])
        solve = result.report.tokens[0]
        self.assertTrue(solve.pools_complete)
        self.assertEqual(solve.pools_pages_read, 1)

    def test_the_advertised_footprint_is_partial_when_pagination_stops(self):
        submission = (ROOT / "submission" / "long-tail-analytics.md").read_text(encoding="utf-8")
        self.assertNotIn("whole pool footprint", submission)
        self.assertIn("page by page", submission)


# --------------------------------------------------------------------------- #
# ⑤ Depth yield is not capped; the README says why.
# --------------------------------------------------------------------------- #
class YieldCapTests(unittest.TestCase):
    def test_above_one_is_reported_as_is(self):
        text = _token("A", depth=1_350.0, cash=1_000.0, reported=1_000.0)
        self.assertAlmostEqual(text.depth_yield, 1.35)

    def test_the_readme_no_longer_contradicts_the_code(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("above 100%", readme)
        self.assertIn("not capped", readme)


# --------------------------------------------------------------------------- #
# ⑦ Depth outside the ladder: a lower bound or an estimate, never "a bound".
# --------------------------------------------------------------------------- #
class DepthKindTests(unittest.TestCase):
    def test_above_the_ladder_is_a_lower_bound(self):
        depth = depth_at([QuotePoint(1_000, 0.001, 999, ("x",)),
                          QuotePoint(10_000, 0.01, 9_900, ("x",))], 0.05)
        self.assertEqual(depth.kind, "lower-bound")
        text, mark = _depth_text(depth)
        self.assertTrue(text.startswith("≥"))
        self.assertIn("†", mark)
        self.assertTrue(_depth_headline(type("T", (), {"depth": depth})()).startswith("at least"))

    def test_below_the_ladder_is_an_estimate(self):
        depth = depth_at([QuotePoint(1_000, 0.30, 700, ("x",)),
                          QuotePoint(10_000, 0.80, 2_000, ("x",))], 0.05)
        self.assertEqual(depth.kind, "estimate")
        text, mark = _depth_text(depth)
        self.assertTrue(text.startswith("~"))
        self.assertIn("†", mark)

    def test_a_bracketed_depth_has_no_mark(self):
        depth = depth_at([QuotePoint(1_000, 0.01, 990, ("x",)),
                          QuotePoint(10_000, 0.09, 9_100, ("x",))], 0.05)
        self.assertEqual(depth.kind, "interpolated")
        text, mark = _depth_text(depth)
        self.assertFalse(text.startswith("≥"))
        self.assertEqual(mark, "")

    def test_the_headline_does_not_call_a_lower_bound_a_measurement(self):
        report = _token("A", depth=500.0, cash=1_000.0, reported=1_000.0)
        report.depth.kind = "lower-bound"
        agg = aggregate([report])
        text = headline(agg, 0.05)
        self.assertIn("lower bound, not a measured crossing", text)
        #: v6.7 (W12): the opening that repeated the figure is gone; the bound's
        #: own qualifier carries it now.
        self.assertIn("at least $500", text)
        self.assertNotIn("exit-depth figure is", text)

    def test_the_estimate_headline_is_labelled_too(self):
        report = _token("A", depth=500.0, cash=1_000.0, reported=1_000.0)
        report.depth.kind = "estimate"
        text = headline(aggregate([report]), 0.05)
        self.assertIn("estimate from the smallest quote's own curve", text)


# --------------------------------------------------------------------------- #
# ⑧ / ⑬ The unused endpoint and the untrue supply claim are gone.
# --------------------------------------------------------------------------- #
class AdvertisedOnlyTests(unittest.TestCase):
    def test_the_unused_token_snapshot_endpoint_is_deleted(self):
        self.assertFalse(hasattr(CoinGecko, "token_snapshot"))
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("token_snapshot", readme)

    def test_the_readme_lists_the_pool_endpoint_the_code_uses(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("/tokens/{address}/pools", readme)

    def test_supply_is_not_claimed_to_feed_per_wallet_figures(self):
        for name in ("README.md", "docs/METHOD.md", "CHANGELOG.md"):
            text = (ROOT / name).read_text(encoding="utf-8")
            self.assertNotIn("the flow table's per-wallet figures", text, name)
            self.assertNotIn("per-wallet flow", text, name)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("share of total-supply value", readme)
        method = (ROOT / "docs" / "METHOD.md").read_text(encoding="utf-8")
        self.assertIn("not from supply", method)


# --------------------------------------------------------------------------- #
# ⑨ Coingecko is asked first even without a key.
# --------------------------------------------------------------------------- #
class CoingeckoFirstWithoutKeyTests(unittest.TestCase):
    def test_a_refusal_without_a_key_is_recorded_and_geckoterminal_used(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        fixtures = fixtures_copy(Path(tmp.name))
        write_fixture(fixtures, "cg.token_pools.solve", {"status": {"error_code": 401}},
                      status=401, source="coingecko")
        settings = Settings(mode="offline", fixture_dir=fixtures)  # no key on purpose
        self.assertFalse(settings.cg_api_key)
        result = build_report(settings, symbols=["Solve"])
        solve = result.report.tokens[0]
        self.assertEqual(solve.pool_source, "geckoterminal")
        self.assertEqual(result.ledger.status("pools_cg.solve"), 401)
        self.assertTrue(any("GeckoTerminal used" in w for w in solve.warnings))

    def test_a_missing_recording_is_not_reported_as_a_refusal(self):
        result = build_report(offline_settings(), symbols=["Solve"])
        self.assertNotIn("pools_cg.solve", result.ledger)

    def test_the_readme_says_coingecko_is_tried_first_without_a_key(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("tries it first", readme)
        self.assertIn("whether or not a key is set", readme)


# --------------------------------------------------------------------------- #
# ⑩ The rate limit keys on the visitor behind the proxy.
# --------------------------------------------------------------------------- #
class _FakeHandler:
    def __init__(self, headers=None, address=("127.0.0.1", 5000)):
        self.headers = headers or {}
        self.client_address = address


class ForwardedClientTests(unittest.TestCase):
    def test_cloudflare_header_wins(self):
        key = _client_key(_FakeHandler({"CF-Connecting-IP": "203.0.113.9",
                                        "X-Forwarded-For": "198.51.100.1"}))
        self.assertEqual(key, "203.0.113.9")

    def test_x_forwarded_for_first_hop(self):
        key = _client_key(_FakeHandler({"X-Forwarded-For": "198.51.100.1, 10.0.0.2"}))
        self.assertEqual(key, "198.51.100.1")

    def test_x_real_ip(self):
        self.assertEqual(_client_key(_FakeHandler({"X-Real-IP": "198.51.100.7"})),
                         "198.51.100.7")

    def test_falls_back_to_the_socket(self):
        self.assertEqual(_client_key(_FakeHandler({}, ("192.0.2.5", 1))), "192.0.2.5")

    def test_two_visitors_behind_one_proxy_are_separate(self):
        first = _client_key(_FakeHandler({"CF-Connecting-IP": "203.0.113.9"}))
        second = _client_key(_FakeHandler({"CF-Connecting-IP": "203.0.113.10"}))
        self.assertNotEqual(first, second)


# --------------------------------------------------------------------------- #
# ⑪ / ⑫ The target is dynamic everywhere and table cells go through money().
# --------------------------------------------------------------------------- #
class TargetAndMoneyTests(unittest.TestCase):
    def test_a_two_percent_run_has_no_five_percent_copy(self):
        import contextlib
        import io

        out = Path(tempfile.mkdtemp())
        with contextlib.redirect_stdout(io.StringIO()):
            code = main(["demo", "--out", str(out), "--target", "2", "--fixtures", str(FIXTURES)])
        self.assertEqual(code, 0)
        text = (out / "report.md").read_text(encoding="utf-8")
        self.assertIn("Depth at ≤2% price impact", text)
        self.assertIn("2% is a policy choice", text)
        self.assertIn("≤2% price impact", text)
        self.assertNotIn("−5%", text)
        self.assertNotIn("5% price impact", text)
        self.assertNotIn("5% is a policy choice", text)

    def test_the_card_uses_the_target_too(self):
        result = build_report(offline_settings(), symbols=["Solve"])
        result.report.target_impact = 0.02
        svg = render_card_svg(result.report, result.ledger)
        self.assertIn("price impact of ≤2%", svg)
        self.assertNotIn("before a 5% drop", svg)

    def test_a_sub_dollar_tvl_is_not_printed_as_zero(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        fixtures = fixtures_copy(Path(tmp.name))
        path = fixtures / "gt.token_pools.qern.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        attrs = payload["body"]["data"][0]["attributes"]
        attrs["reserve_in_usd"] = "0.0004"
        attrs["volume_usd"]["h24"] = "0.0004"
        path.write_text(json.dumps(payload), encoding="utf-8")
        result = build_report(Settings(mode="offline", fixture_dir=fixtures), symbols=["Qern"])
        text = render_markdown(result)
        row = next(line for line in text.splitlines() if line.startswith("| **Qern**"))
        self.assertIn("<$1", row)
        self.assertNotIn("$0 ", row)

    def test_money_still_distinguishes_zero_from_a_real_small_number(self):
        self.assertEqual(money(0.0), "$0")
        self.assertEqual(money(0.0004), "<$1")
        self.assertEqual(money(None), "n/a")

    def test_a_money_cell_keeps_its_citation(self):
        ledger = Ledger()
        ledger.add(key="x", label="x", value=1.5, unit="USD", source="s", endpoint="e",
                   fetched_at=STAMP)
        self.assertIn("[E1]", _money_cell(ledger, "x", 1.5))


# --------------------------------------------------------------------------- #
# ⑭ diff matches by mint, not by ticker.
# --------------------------------------------------------------------------- #
class DiffByMintTests(unittest.TestCase):
    def _write(self, path: Path, tokens) -> Path:
        path.write_text(json.dumps({"generated_at": STAMP, "mode": "offline",
                                    "tokens": tokens}), encoding="utf-8")
        return path

    def _token(self, mint, depth, symbol="LOOK"):
        return {"symbol": symbol, "mint": mint, "depth": {"depth_usd": depth}}

    def test_two_tokens_with_one_symbol_are_not_matched(self):
        import contextlib
        import io
        from argparse import Namespace

        tmp = Path(tempfile.mkdtemp())
        a = self._write(tmp / "a.json", [self._token("mintAAAAAAAA", 1_000.0),
                                         self._token("mintBBBBBBBB", 50_000.0)])
        b = self._write(tmp / "b.json", [self._token("mintAAAAAAAA", 2_000.0)])
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cmd_diff(Namespace(before=str(a), after=str(b), json=True))
        self.assertEqual(code, 0)
        payload = json.loads(out.getvalue())
        self.assertEqual(payload["matched_on"], "mint")
        rows = {row["mint"]: row for row in payload["tokens"]}
        self.assertEqual(len(rows), 2)
        self.assertAlmostEqual(rows["mintAAAAAAAA"]["depth_change"], 1.0)
        # The look-alike that vanished must not be reported as a −100% change on
        # the surviving token of the same ticker: it keeps its own row.
        self.assertIsNone(rows["mintBBBBBBBB"]["depth_after_usd"])
        self.assertIsNone(rows["mintBBBBBBBB"]["depth_change"])
        self.assertIn("LOOK mintAA", rows["mintAAAAAAAA"]["label"])


# --------------------------------------------------------------------------- #
# ⑥ / ⑧ / ⑨ / ⑬ documentation truth checks that the review can re-read.
# --------------------------------------------------------------------------- #
class DocumentationTests(unittest.TestCase):
    def test_the_readme_describes_paged_coverage_and_floors(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("page by page", readme)
        self.assertIn("floors", readme)

    def test_the_method_note_drops_the_per_wallet_supply_claim(self):
        method = (ROOT / "docs" / "METHOD.md").read_text(encoding="utf-8")
        self.assertIn("float", method)
        self.assertNotIn("per-wallet flow context", method)


if __name__ == "__main__":
    unittest.main()
