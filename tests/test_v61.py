"""The v6.1 round — every item of the v6 fix list, pinned as a test.

The review is `0-soundings-v61-fixlist.md` (v6 → v6.1).  Its six groups are
numbered G1…G6; each class below names the group it closes, so a re-review can
jump from the complaint to the proof and back.

Everything here is offline: a broken, partial or duplicated response is written
into a private copy of the recorded fixture set, never fetched.
"""

from __future__ import annotations

import contextlib
import io as _io
import json
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path
from unittest import mock

from helpers import FIXTURES, demo_result, offline_settings

from test_regressions_95 import STAMP, fixtures_copy, set_fixture_status, write_fixture

from soundings.cli import cmd_verify
from soundings.config import Settings
from soundings.depth import depth_at
from soundings.format import pct, pct_ceil, size_key
from soundings.http import Response
from soundings.metrics import aggregate, enrich, headline
from soundings.models import (Depth, MarketReport, QuotePoint, TokenRef, TokenReport)
from soundings.pipeline import RunResult, build_report
from soundings.providers.base import Fetched
from soundings.providers.jupiter import Jupiter
from soundings.providers.solana_rpc import SolanaRpc, _parse_largest, _parse_owned, _parse_supply
from soundings.provenance import Ledger
from soundings.report import _findings, render_card_svg, render_json, render_markdown

ROOT = Path(__file__).resolve().parent.parent
STONK = "6GmAFSYs4gk3FDao5FzzySQpPZaWsa4rUJHacpMpUNgx"


def _exchange(value: float):
    """A QuotePoint with a matching proceeds figure."""
    return QuotePoint(size_usd=value, impact=0.01, proceeds_usd=value * 0.99, routes=("x",))


def _token(symbol: str = "A", *, cash=10_000.0, reported=10_000.0, volume=100.0,
           partial=False, depth_obj=None) -> TokenReport:
    token = TokenReport(token=TokenRef(symbol=symbol, mint=symbol.lower() * 8, decimals=6,
                                       quote_mint="q", venue="x"),
                        price_usd=1.0, reported_liquidity_usd=reported,
                        reported_liquidity_basis="test", volume_24h_usd=volume,
                        market_cap_usd=None, supply=None, cash_liquidity_usd=cash,
                        quotes=[QuotePoint(1_000, 0.01, 990, ("x",))],
                        liquidity_partial=partial)
    token.depth = depth_obj
    return token


def _result(tokens: list[TokenReport]) -> RunResult:
    ledger = Ledger()
    for token in tokens:
        enrich(token)
        slug = token.token.slug
        for key, value in ((f"liq.{slug}", token.reported_liquidity_usd),
                           (f"cash.{slug}", token.cash_liquidity_usd),
                           (f"vol.{slug}", token.volume_24h_usd),
                           (f"depth.{slug}", token.depth.depth_usd if token.depth else None)):
            ledger.add(key=key, label=key, value=value, unit="USD", source="test",
                       endpoint="e", fetched_at=STAMP)
    agg = aggregate(tokens)
    report = MarketReport(generated_at=STAMP, mode="offline", target_impact=0.05,
                          ladder=(1_000,), tokens=tokens, aggregate=agg, sources=[],
                          headline=headline(agg, 0.05))
    return RunResult(report=report, ledger=ledger)


# --------------------------------------------------------------------------- #
# G1 — an interpolated crossing is not a measured one, and the largest quoted
#      sale inside the target is printed next to it.
# --------------------------------------------------------------------------- #
class InterpolatedIsNotMeasuredTests(unittest.TestCase):
    def test_an_interpolated_crossing_is_not_labelled_measured(self):
        depth = depth_at([QuotePoint(3_000, 0.0364, 2_900, ("x",)),
                          QuotePoint(10_000, 0.0987, 9_000, ("x",))], 0.05)
        self.assertEqual(depth.kind, "interpolated")
        self.assertEqual(depth.method, "interpolated")
        description = depth.describe()
        self.assertIn("$3,000", description)
        self.assertIn("$10,000", description)
        self.assertIn("not quoted", description)
        self.assertNotIn("measured price impact", description)

    def test_the_largest_measured_safe_rung_is_reported_next_to_the_interpolated_depth(self):
        #: The 2026-12-06 live STONK ladder: $100k at 4.36%, $300k at 10.54%.
        #: The crossing ($118,610) was never quoted; $100,000 was, and is inside
        #: the target.
        stonk = depth_at([QuotePoint(30_000, 0.016336, 29_000, ("x",)),
                          QuotePoint(100_000, 0.04359, 94_000, ("x",)),
                          QuotePoint(300_000, 0.105426, 257_000, ("x",))], 0.05)
        self.assertEqual(stonk.measured_safe_usd, 100_000)
        self.assertAlmostEqual(stonk.measured_safe_impact, 0.04359)
        self.assertEqual(stonk.next_rung_usd, 300_000)
        #: ANT in the same run: $300k was still inside the target.
        ant = depth_at([QuotePoint(100_000, 0.004133, 99_000, ("x",)),
                        QuotePoint(300_000, 0.015152, 297_000, ("x",)),
                        QuotePoint(1_000_000, 0.061947, 961_000, ("x",))], 0.05)
        self.assertEqual(ant.measured_safe_usd, 300_000)
        self.assertEqual(ant.next_rung_usd, 1_000_000)

    def test_a_quote_outside_the_target_is_not_called_the_largest_safe_sale(self):
        #: Offline STONK: $100k is 5.48% — past the target — so the largest
        #: *quoted* sale inside it is $30,000, and the headline must say so
        #: rather than name the bracket above.
        depth = depth_at([QuotePoint(30_000, 0.0185, 29_400, ("x",)),
                          QuotePoint(100_000, 0.0548, 94_400, ("x",))], 0.05)
        self.assertEqual(depth.kind, "interpolated")
        self.assertEqual(depth.measured_safe_usd, 30_000)
        self.assertEqual(depth.next_rung_usd, 100_000)

    def test_headline_no_longer_claims_the_size_itself_was_measured(self):
        result = demo_result()
        text = render_markdown(result)
        self.assertNotIn("at a measured price impact of ≤5%", text)
        self.assertIn("a price impact of ≤5%, interpolated between measured quotes", text)
        self.assertIn("largest measured sale inside the target", text)
        #: Every interpolated depth is printed with both quotes it sits between.
        solve = next(t for t in result.report.tokens if t.token.symbol == "Solve")
        self.assertEqual(solve.depth.measured_safe_usd, 3_000)
        self.assertIn("the size itself was not quoted", text)


# --------------------------------------------------------------------------- #
# G2 — a missing measurement serialises as null, never as 0.
# --------------------------------------------------------------------------- #
class UnknownIsNotZeroTests(unittest.TestCase):
    def test_a_report_with_no_measurement_serialises_null_not_zero(self):
        empty = _token("A", cash=None, reported=None, volume=None, depth_obj=None)
        result = _result([empty])
        payload = json.loads(render_json(result))
        agg = payload["aggregate"]
        for key in ("median_depth_usd", "median_depth_yield", "median_churn",
                    "depth_to_cash_yield", "total_reported_liquidity_usd",
                    "total_basis_liquidity_usd", "total_depth_usd",
                    "total_basis_including_unmeasured_usd"):
            self.assertIsNone(agg[key], key)
        self.assertEqual(agg["median_depth_samples"], 0)
        svg = render_card_svg(result.report, result.ledger)
        self.assertNotIn("$0", svg)
        self.assertIn("unknown cash-quoted TVL (not zero)", svg)

    def test_an_empty_intersection_does_not_print_zero_percent(self):
        #: A has a TVL but no ladder; B has a depth but no readable TVL.
        a = _token("A", cash=1_000.0, reported=1_000.0, depth_obj=None)
        b = _token("B", cash=None, reported=None,
                   depth_obj=Depth(0.05, 500.0, "interpolated",
                                   _exchange(300), _exchange(800)))
        text = headline(aggregate([enrich(a), enrich(b)]), 0.05)
        self.assertNotIn("$0", text)
        self.assertNotIn("0.0%", text)
        self.assertIn("no token in this sample has both", text)

    def test_a_floor_denominator_with_a_lower_bound_numerator_is_not_an_upper_bound(self):
        token = _token("A", partial=True,
                       depth_obj=Depth(0.05, 500.0, "above-ladder", _exchange(500)))
        enrich(token)
        self.assertEqual(token.depth_yield_bound, "unknown-direction")
        agg = aggregate([token])
        self.assertEqual(agg.unknown_yield_symbols, ["A"])
        text = headline(agg, 0.05)
        #: v6.3 (V2): the ratio has no direction; it is not an interval whose
        #: other end is "unknown".
        self.assertIn("direction unknown", text)
        self.assertNotIn("and unknown", text)
        self.assertNotIn("true ratio can only be lower", text)
        row = next(line for line in render_markdown(_result([token])).splitlines()
                   if line.startswith("| **A**"))
        self.assertIn("direction unknown", row)
        self.assertNotIn("and unknown", row)

    def test_a_totals_markan_estimate_is_not_a_lower_bound(self):
        result = demo_result(symbols=["Solve"])
        svg = render_card_svg(result.report, result.ledger)
        #: The demo is entirely interpolated now: the total is approximate (~),
        #: never a lower bound (≥).
        self.assertIn("~$", svg)
        self.assertNotIn("≥$", svg)


class CardUnknownTvlTests(unittest.TestCase):
    def test_an_unknown_reported_tvl_card_does_not_say_zero(self):
        result = demo_result(symbols=["Solve"])
        token = result.report.tokens[0]
        token.reported_liquidity_usd = None
        token.cash_liquidity_usd = None
        token.liquidity_partial = True
        result.report.aggregate = aggregate(result.report.tokens)
        svg = render_card_svg(result.report, result.ledger)
        #: v6.10 (N12): with a depth and no readable cash figure on the only
        #: token, the card states the empty intersection instead of dividing an
        #: unknown; either way it never prints a measured $0.
        self.assertIn("no token in this run has both a readable cash-quoted TVL", svg)
        self.assertNotIn("$0", svg)
        self.assertIn("§", svg)
        #: The desk table keeps the § on a row whose TVL is unknown.
        text = render_markdown(result)
        self.assertIn("n/a §", text)


# --------------------------------------------------------------------------- #
# G3 — every successful page is in the evidence, and a repeated pool counts once.
# --------------------------------------------------------------------------- #
def _ant_with_second_page(count: int, distinct: bool):
    tmp = tempfile.TemporaryDirectory()
    fixtures = fixtures_copy(Path(tmp.name))
    first = json.loads((fixtures / "gt.token_pools.ant.json").read_text(encoding="utf-8"))
    second = json.loads(json.dumps(first))
    second["meta"]["key"] = "gt.token_pools.ant.p2"
    second["meta"]["url"] = second["meta"]["url"].replace("page=1", "page=2")
    second["body"]["data"] = second["body"]["data"][:count]
    if distinct:
        for index, row in enumerate(second["body"]["data"]):
            row["attributes"]["address"] = f"p2pool{index}"
    (fixtures / "gt.token_pools.ant.p2.json").write_text(json.dumps(second), encoding="utf-8")
    return fixtures, tmp


class PaginationEvidenceTests(unittest.TestCase):
    def test_every_successful_page_has_an_evidence_row(self):
        fixtures, tmp = _ant_with_second_page(3, distinct=True)
        self.addCleanup(tmp.cleanup)
        result = build_report(Settings(mode="offline", fixture_dir=fixtures), symbols=["ANT"])
        self.assertIn("pools.ant.p1", result.ledger.entries)
        self.assertIn("pools.ant.p2", result.ledger.entries)
        note = result.ledger.entries["pools.ant"].note
        self.assertIn("pages read:", note)
        self.assertIn(result.ledger.ref("pools.ant.p1"), note)
        self.assertIn(result.ledger.ref("pools.ant.p2"), note)

    def test_a_pool_repeated_on_page_two_is_counted_once(self):
        base = tempfile.TemporaryDirectory()
        self.addCleanup(base.cleanup)
        single = build_report(
            Settings(mode="offline", fixture_dir=fixtures_copy(Path(base.name))),
            symbols=["ANT"])
        fixtures, tmp = _ant_with_second_page(3, distinct=False)
        self.addCleanup(tmp.cleanup)
        duplicates = build_report(
            Settings(mode="offline", fixture_dir=fixtures), symbols=["ANT"])
        one = single.report.tokens[0]
        two = duplicates.report.tokens[0]
        self.assertEqual(two.pool_count, one.pool_count)
        self.assertAlmostEqual(two.reported_liquidity_usd, one.reported_liquidity_usd)
        self.assertEqual(two.pools_pages_read, 2)
        self.assertIn("duplicate", duplicates.ledger.entries["pools.ant"].note)

    def test_the_front_page_fallback_sees_a_pool_where_the_token_is_the_quote_side(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        fixtures = fixtures_copy(Path(tmp.name))
        (fixtures / "gt.token_pools.stonk.json").unlink()
        set_fixture_status(fixtures, "cg.onchain.pools.top", 401, source="coingecko")
        page = json.loads((fixtures / "gt.pools.page1.json").read_text(encoding="utf-8"))
        page["body"]["data"].append({
            "id": "solana_QUOTESIDEPOOL",
            "type": "pool",
            "attributes": {"address": "QUOTESIDEPOOL", "name": "OTHER / STONK",
                           "reserve_in_usd": "1234.0"},
            "relationships": {
                "dex": {"data": {"id": "meteora", "type": "dex"}},
                "base_token": {"data": {"id": "solana_OTHERMINT", "type": "token"}},
                "quote_token": {"data": {"id": f"solana_{STONK}", "type": "token"}},
            },
        })
        (fixtures / "gt.pools.page1.json").write_text(json.dumps(page), encoding="utf-8")
        result = build_report(Settings(mode="offline", fixture_dir=fixtures), symbols=["STONK"])
        stonk = result.report.tokens[0]
        self.assertEqual(stonk.pool_count, 1)
        note = result.ledger.entries["pools.stonk"].note
        self.assertIn("quote side", note)

    def test_a_price_row_without_a_usable_price_is_not_called_missing(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        fixtures = fixtures_copy(Path(tmp.name))
        path = fixtures / "jup.price.json"
        wrapped = json.loads(path.read_text(encoding="utf-8"))
        wrapped["body"][STONK]["usdPrice"] = None
        path.write_text(json.dumps(wrapped), encoding="utf-8")
        result = build_report(Settings(mode="offline", fixture_dir=fixtures), symbols=["STONK"])
        warnings = " ".join(result.report.tokens[0].warnings)
        self.assertIn("/price/v3 returned a row without a usable price", warnings)
        self.assertNotIn("had no row", warnings)
        self.assertIn("no usable price", result.ledger.entries["price.stonk"].note)


# --------------------------------------------------------------------------- #
# G4 — a null quantity is not zero, and a JSON-RPC error at HTTP 200 is a failure.
# --------------------------------------------------------------------------- #
class SolanaQuantityTests(unittest.TestCase):
    def test_ui_amount_null_falls_back_to_raw_amount_and_decimals(self):
        supply = _parse_supply({"value": {"amount": "1000000", "decimals": 6,
                                          "uiAmount": None, "uiAmountString": "1"}})
        self.assertEqual(supply["amount"], 1.0)
        largest = _parse_largest({"value": [{"address": "w", "amount": "2000000",
                                             "decimals": 6, "uiAmount": None}]})
        self.assertEqual(largest[0]["amount"], 2.0)
        owned = _parse_owned({"value": [{"account": {"data": {"parsed": {"info": {
            "tokenAmount": {"amount": "3000000", "decimals": 6, "uiAmount": None}}}}}}]})
        self.assertEqual(owned["amount"], 3.0)

    def test_a_missing_quantity_is_none_not_zero(self):
        self.assertIsNone(_parse_supply({"value": {"uiAmount": None}})["amount"])
        owned = _parse_owned({"value": [
            {"account": {"data": {"parsed": {"info": {"tokenAmount": {"uiAmount": 1.0}}}}}},
            {"account": {"data": {"parsed": {"info": {"tokenAmount": {"uiAmount": None}}}}}},
        ]})
        self.assertIsNone(owned["amount"])

    def test_a_json_rpc_error_at_http_200_is_a_failed_read(self):
        class Transport:
            def post_json(self, url, source, payload):
                return Response({"jsonrpc": "2.0", "id": 1,
                                 "error": {"code": -32601, "message": "Method not found"}},
                                200, url, source, STAMP)

        rpc = SolanaRpc(Settings(mode="live", timeout=1.0, pause_scale=0.0),
                        transport=Transport())
        fetched = rpc.supply("solve", "DQp7BTxMSEXXfu1tWCWSVXJbXX44dnCT3zBUPL6JDsus")
        self.assertEqual(fetched.status, 0)
        self.assertFalse(fetched.ok)
        self.assertIn("Method not found", fetched.error)

    def test_verify_exits_non_zero_when_a_chain_read_fails(self):
        class RpcStub:
            def __init__(self, *args, **kwargs):
                pass

            def supply(self, *args, **kwargs):
                return Fetched(data=None, source="solana-rpc", url="https://rpc.test",
                               status=0, fetched_at=STAMP,
                               error='{"code": -32601, "message": "Method not found"}')

        out = _io.StringIO()
        with mock.patch("soundings.providers.solana_rpc.SolanaRpc", RpcStub), \
                contextlib.redirect_stdout(out):
            code = cmd_verify(Namespace(live=False, fixtures=str(FIXTURES)))
        printed = out.getvalue()
        self.assertEqual(code, 1)
        self.assertIn("solana-rpc", printed)
        self.assertNotIn("solana-rpc      ok", printed)


# --------------------------------------------------------------------------- #
# G5 — the size sent is the size labelled, and one bad ladder does not end the desk.
# --------------------------------------------------------------------------- #
class QuoteSizeTests(unittest.TestCase):
    def _jupiter(self, payload, status=200):
        class Transport:
            def get_json(self, url, source, headers=None, note=""):
                return Response(payload, status, url, source, STAMP)

        return Jupiter(Settings(mode="live", timeout=1.0, pause_scale=0.0),
                       transport=Transport())

    def test_the_requested_size_is_the_size_actually_sent(self):
        payload = {"priceImpactPct": "0.001", "swapUsdValue": "299.7", "routePlan": []}
        fetched = self._jupiter(payload).quote("x", "mint", "quote", 200.0, 300.0, 0)
        self.assertEqual(fetched.status, 200)
        self.assertEqual(fetched.data.size_usd, 300.0)
        self.assertIn("requested $200.00", fetched.data.request_note)

    def test_a_size_smaller_than_one_token_is_refused_not_relabelled(self):
        payload = {"priceImpactPct": "0.001", "swapUsdValue": "299.7", "routePlan": []}
        fetched = self._jupiter(payload).quote("x", "mint", "quote", 100.0, 300.0, 0)
        self.assertEqual(fetched.status, 0)
        self.assertIsNone(fetched.data)
        self.assertIn("nothing to send", fetched.error)

    def test_a_token_whose_quotes_are_all_unusable_does_not_kill_the_report(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        fixtures = fixtures_copy(Path(tmp.name))
        for path in fixtures.glob("jup.quote.solve.*.json"):
            wrapped = json.loads(path.read_text(encoding="utf-8"))
            wrapped["body"]["priceImpactPct"] = "1.0"
            path.write_text(json.dumps(wrapped), encoding="utf-8")
        result = build_report(Settings(mode="offline", fixture_dir=fixtures))
        by_symbol = {t.token.symbol: t for t in result.report.tokens}
        self.assertIsNone(by_symbol["Solve"].depth)
        for symbol in ("Buffett", "Qern", "STONK", "ANT"):
            self.assertIsNotNone(by_symbol[symbol].depth, symbol)
        warnings = " ".join(by_symbol["Solve"].warnings)
        self.assertIn("no usable quote rung", warnings)

    def test_fractional_ladder_sizes_do_not_collide_in_the_evidence_ledger(self):
        self.assertNotEqual(size_key(100.1), size_key(100.9))
        settings = Settings(mode="offline", fixture_dir=FIXTURES, ladder=(100.1, 100.9))
        result = build_report(settings, symbols=["Solve"])
        self.assertIn("quote.solve.100.1", result.ledger.entries)
        self.assertIn("quote.solve.100.9", result.ledger.entries)


# --------------------------------------------------------------------------- #
# G6 — the sentence follows the number, and the table survives third-party text.
# --------------------------------------------------------------------------- #
class CopyFollowsNumberTests(unittest.TestCase):
    def test_churn_wording_matches_the_number(self):
        result = demo_result(symbols=["Solve"])
        token = result.report.tokens[0]
        token.churn = 26.0
        text = " ".join(_findings(result.report, result.ledger))
        self.assertNotIn("thousands", text)
        self.assertIn("26× its own depth per day", text)
        token.churn = 9_770.0
        text = " ".join(_findings(result.report, result.ledger))
        self.assertIn("thousands of times", text)

    def test_the_desk_note_is_generated_from_the_snapshot(self):
        result = demo_result(symbols=["Qern"])
        token = result.report.tokens[0]
        token.volume_24h_usd = 0.0
        token.reported_liquidity_usd = 0.5
        enrich(token)
        self.assertNotIn("high volume", token.desk_note.lower())
        self.assertIn("no 24h volume", token.desk_note)
        self.assertIn(token.desk_note, render_markdown(result))

    def test_an_interpolated_yield_over_a_floor_prints_no_direction(self):
        #: ``pct_ceil`` still rounds outward — it is what a `≤` would need — but
        #: the desk no longer claims a direction for an interpolated depth under a
        #: floor denominator (v6.6, Z3; the old assertion here pinned `≤22.9%`).
        self.assertEqual(pct(0.228286), "22.8%")
        self.assertEqual(pct_ceil(0.228286), "22.9%")
        row = next(line for line in render_markdown(demo_result()).splitlines()
                   if line.startswith("| **ANT**"))
        self.assertIn("(direction unknown)", row)
        self.assertNotIn("≤", row)

    def test_a_symbol_or_route_containing_a_pipe_cannot_break_the_table(self):
        token = _token("EV|IL", depth_obj=Depth(0.05, 400.0, "interpolated",
                                                _exchange(300), _exchange(800)))
        token.quotes[0].routes = ("A|B",)
        text = render_markdown(_result([token]))
        self.assertNotIn("EV|IL", text)
        self.assertIn("EV\\|IL", text)
        self.assertIn("A\\|B", text)
        lines = text.splitlines()
        header = next(line for line in lines if line.startswith("| Token | Reported TVL"))
        row = next(line for line in lines if line.startswith("| **EV"))
        self.assertEqual(row.replace("\\|", "").count("|"), header.count("|"))

    def test_findings_keep_the_depth_and_yield_markers(self):
        estimated = _result([_token("A", depth_obj=Depth(
            0.05, 300.0, "estimated-below", None, _exchange(1_000)))])
        text = " ".join(_findings(estimated.report, estimated.ledger))
        self.assertIn("~$300", text)

        lower = _result([_token("A", depth_obj=Depth(
            0.05, 500.0, "above-ladder", _exchange(500)))])
        text = " ".join(_findings(lower.report, lower.ledger))
        self.assertIn("≥$500", text)

        upper = _result([_token("A", partial=True, depth_obj=Depth(
            0.05, 400.0, "interpolated", _exchange(300), _exchange(800)))])
        text = " ".join(_findings(upper.report, upper.ledger))
        #: v6.6 (Z3): an interpolated depth over a floor denominator has no
        #: direction, so the finding says so instead of "at most".
        self.assertIn("with the direction unknown", text)
        self.assertIn("an interpolation between measured quotes", text)
        self.assertNotIn("at most", text)


if __name__ == "__main__":
    unittest.main()
