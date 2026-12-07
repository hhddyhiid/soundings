"""The v6 round — every item of the v5 review, pinned as a test.

The review is `0-REPORT-v5-review.md` (88.5/100, HOLD).  Its six repair groups
are numbered; each class below names the group and the findings (N1…N23) it
closes, so a re-review can jump from the complaint to the proof and back.

Everything here is offline: a broken or partial response is written into a
private copy of the recorded fixture set, never fetched.
"""

from __future__ import annotations

import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from argparse import Namespace
from pathlib import Path

from helpers import FIXTURES, demo_result, offline_settings

from test_regressions_95 import (STAMP, run, fixtures_copy, set_fixture_status,
                                 write_fixture)

from soundings.cli import _strict_exit, cmd_diff
from soundings.config import Settings
from soundings.depth import cost_at, cost_is_beyond_ladder, depth_at
from soundings.errors import NoQuote
from soundings.http import Response
from soundings.metrics import aggregate, enrich, headline
from soundings.models import (Aggregate, Depth, MarketReport, PoolSnapshot, QuotePoint,
                              TokenRef, TokenReport)
from soundings.pipeline import RunResult, _read_pool_list, build_report
from soundings.providers.base import Fetched
from soundings.providers.coingecko import CoinGecko
from soundings.provenance import Ledger
from soundings.report import money, render_card_svg, render_markdown
from soundings.web import make_handler, render_dashboard

ROOT = Path(__file__).resolve().parent.parent
STONK = "6GmAFSYs4gk3FDao5FzzySQpPZaWsa4rUJHacpMpUNgx"


# --------------------------------------------------------------------------- #
# Group 1 — provenance attribution and pagination failures as their own rows.
# --------------------------------------------------------------------------- #
class _FakeProvider:
    """A pool-list provider that answers page by page from a script."""

    def __init__(self, pages, source="geckoterminal", statuses=None):
        self.pages = pages
        self.source = source
        self.statuses = statuses or {}

    def token_pools(self, slug, mint, page=1):
        status = self.statuses.get(page, 200)
        rows = self.pages[page - 1] if status == 200 and page - 1 < len(self.pages) else []
        return Fetched(data=rows if status == 200 else None, source=self.source,
                       url=f"fixture://{self.source}.p{page}", status=status,
                       fetched_at=STAMP, error="" if status == 200 else "review simulation")


def _twenty(index: int = 0):
    return [PoolSnapshot(address=f"pool{index}-{i}", name="p", dex="x",
                         base_mint="base", quote_mint="quote", reserve_usd=1.0,
                         volume_24h_usd=1.0, market_cap_usd=None, created_at=None,
                         base_price_usd=1.0, unique_traders_24h=1) for i in range(20)]


class PoolListAttributionTests(unittest.TestCase):
    def _token(self, symbol="STONK"):
        return TokenRef(symbol=symbol, mint=STONK, decimals=9, quote_mint="q", venue="x")

    def test_a_geckoterminal_list_is_not_cited_as_a_coingecko_200(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        fixtures = fixtures_copy(Path(tmp.name))
        write_fixture(fixtures, "cg.token_pools.solve", {"status": {"error_code": 401}},
                      status=401, source="coingecko")
        result = build_report(Settings(mode="offline", fixture_dir=fixtures), symbols=["Solve"])
        pools = result.ledger.entries["pools.solve"]
        self.assertEqual(pools.source, "geckoterminal")
        self.assertEqual(pools.status, 200)
        self.assertIn("geckoterminal", pools.endpoint)
        self.assertEqual(result.ledger.status("pools_cg.solve"), 401)
        self.assertEqual(result.ledger.entries["pools_cg.solve"].source, "coingecko")

    def test_the_coingecko_refusal_row_cites_the_request_it_actually_made(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        fixtures = fixtures_copy(Path(tmp.name))
        write_fixture(fixtures, "cg.token_pools.stonk", {"status": {"error_code": 429}},
                      status=429, source="coingecko")
        result = build_report(Settings(mode="offline", fixture_dir=fixtures), symbols=["STONK"])
        row = result.ledger.entries["pools_cg.stonk"]
        self.assertEqual(row.status, 429)
        self.assertEqual(row.source, "coingecko")
        self.assertTrue(row.endpoint)  # the URL that failed, never a made-up status

    def test_a_failed_page_has_its_own_ledger_row(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        fixtures = fixtures_copy(Path(tmp.name))
        second = json.loads((fixtures / "gt.token_pools.ant.json").read_text(encoding="utf-8"))
        second["meta"]["key"] = "gt.token_pools.ant.p2"
        second["meta"]["url"] = second["meta"]["url"].replace("page=1", "page=2")
        second["meta"]["status"] = 429
        (fixtures / "gt.token_pools.ant.p2.json").write_text(json.dumps(second),
                                                            encoding="utf-8")
        result = build_report(Settings(mode="offline", fixture_dir=fixtures), symbols=["ANT"])
        row = result.ledger.entries["pools.ant.p2"]
        self.assertEqual(row.status, 429)
        self.assertIsNone(row.value)
        self.assertIn("page 2", row.label)
        text = render_markdown(result)
        gaps = text.split("## Gaps and refusals")[1]
        self.assertIn("ANT pool list, page 2", gaps)
        self.assertIn("429", gaps)

    def test_the_offline_demo_lists_its_unrecorded_pages_as_gaps(self):
        result = demo_result(symbols=["STONK"])
        row = result.ledger.entries["pools.stonk.p2"]
        self.assertEqual(row.status, -2)
        self.assertIn("page 2", row.label)
        gaps = render_markdown(result).split("## Gaps and refusals")[1]
        self.assertIn("STONK pool list, page 2", gaps)
        self.assertIn("not recorded", gaps)

    def test_both_sources_refusing_page_one_is_not_a_duplicate_key_error(self):
        # Live 2026-12-06: Coingecko answered 401 while GeckoTerminal answered
        # 429 for the same token, and both refusals were written under
        # ``pools_cg.<slug>`` — DuplicateEvidence, and the whole run died.
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        fixtures = fixtures_copy(Path(tmp.name))
        write_fixture(fixtures, "cg.token_pools.solve", {"status": {"error_code": 401}},
                      status=401, source="coingecko")
        set_fixture_status(fixtures, "gt.token_pools.solve", 429)
        result = build_report(Settings(mode="offline", fixture_dir=fixtures), symbols=["Solve"])
        solve = result.report.tokens[0]
        self.assertIsNone(solve.reported_liquidity_usd)
        self.assertEqual(result.ledger.status("pools.solve"), 429)
        self.assertEqual(result.ledger.status("pools_cg.solve"), 401)

    def test_four_full_pages_do_not_claim_the_list_continues(self):
        ledger = Ledger()
        gt = _FakeProvider([_twenty(i) for i in range(4)])
        cg = _FakeProvider([], source="coingecko", statuses={1: 401})
        listed = _read_pool_list(self._token(), cg, gt, ledger)
        self.assertEqual(listed.pages, 4)
        self.assertFalse(listed.complete)
        self.assertTrue(listed.partial)
        self.assertNotIn("continues", listed.gap)
        self.assertIn("not established", listed.gap)


# --------------------------------------------------------------------------- #
# Group 2 — measured / estimated / missing label unification, micro amounts.
# --------------------------------------------------------------------------- #
class MissingReserveTests(unittest.TestCase):
    def _fixtures_without_reserve(self) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        fixtures = fixtures_copy(Path(tmp.name))
        path = fixtures / "gt.token_pools.solve.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        for row in payload["body"]["data"]:
            row["attributes"].pop("reserve_in_usd", None)
        path.write_text(json.dumps(payload), encoding="utf-8")
        return fixtures

    def test_no_reserve_at_all_is_unknown_not_zero(self):
        result = build_report(Settings(mode="offline", fixture_dir=self._fixtures_without_reserve()),
                              symbols=["Solve"])
        solve = result.report.tokens[0]
        self.assertIsNone(solve.reported_liquidity_usd)
        self.assertIsNone(solve.cash_liquidity_usd)
        self.assertIsNone(solve.depth_yield)
        self.assertEqual(result.ledger.value("liq.solve"), None)
        self.assertIn("unknown", result.ledger.entries["liq.solve"].note)
        self.assertEqual(result.report.aggregate.unmeasured_cash_symbols, ["Solve"])

    def test_the_false_zero_sentence_is_gone(self):
        result = build_report(Settings(mode="offline", fixture_dir=self._fixtures_without_reserve()),
                              symbols=["Solve"])
        text = render_markdown(result)
        self.assertNotIn("at $0 reserve", text)
        self.assertNotIn("| $0 ", text)
        self.assertIn("n/a", text)
        self.assertIn("unknown, not zero", result.report.headline)

    def test_a_genuine_zero_reserve_is_still_a_measurement(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        fixtures = fixtures_copy(Path(tmp.name))
        path = fixtures / "gt.token_pools.solve.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        payload["body"]["data"][0]["attributes"]["reserve_in_usd"] = "0.0"
        path.write_text(json.dumps(payload), encoding="utf-8")
        result = build_report(Settings(mode="offline", fixture_dir=fixtures), symbols=["Solve"])
        solve = result.report.tokens[0]
        self.assertEqual(solve.reported_liquidity_usd, 0.0)
        self.assertIn("measured zero", " ".join(solve.warnings))


class LabelAndMicroAmountTests(unittest.TestCase):
    def test_a_measured_depth_must_have_both_brackets(self):
        with self.assertRaises(ValueError):
            Depth(target=0.05, depth_usd=1_000.0, method="measured")

    def test_an_estimate_may_have_only_the_upper_bracket(self):
        point = QuotePoint(1_000, 0.30, 700, ("x",))
        depth = Depth(target=0.05, depth_usd=300.0, method="estimated-below", upper=point)
        self.assertEqual(depth.kind, "estimate")

    def test_the_svg_marks_a_lower_bound_and_stops_claiming_measurement(self):
        result = demo_result(symbols=["Solve"])
        depth = depth_at([QuotePoint(1_000, 0.001, 999, ("x",)),
                          QuotePoint(10_000, 0.01, 9_900, ("x",))], 0.05)
        result.report.tokens[0].depth = depth
        svg = render_card_svg(result.report, result.ledger)
        self.assertIn("≥$10,000", svg)
        self.assertNotIn("measured, not modelled", svg)
        self.assertIn("lower bound", svg)

    def test_the_provenance_table_carries_a_timestamp_column(self):
        result = demo_result(symbols=["Solve"])
        text = render_markdown(result)
        header = next(line for line in text.splitlines()
                      if line.startswith("| Ref | Value | Unit | Source"))
        self.assertIn("Fetched (UTC)", header)
        self.assertIn("2026-12-03T05:27:", text)

    def test_the_provenance_table_does_not_print_a_micro_value_as_zero(self):
        result = demo_result(symbols=["Solve"])
        result.ledger.add(key="micro", label="micro", value=1e-6, unit="fraction",
                          source="test", endpoint="e", fetched_at=STAMP)
        text = render_markdown(result)
        self.assertIn("1e-06", text)
        self.assertNotIn("0.0000", text)

    def test_a_headline_median_of_forty_cents_is_not_zero(self):
        report = TokenReport(token=TokenRef("M", "m" * 32, 6, "q", "x"), price_usd=1.0,
                             reported_liquidity_usd=1_000.0, reported_liquidity_basis="t",
                             volume_24h_usd=None, market_cap_usd=None, supply=None,
                             cash_liquidity_usd=1_000.0,
                             quotes=[QuotePoint(1_000, 0.01, 990, ("x",))])
        report.depth = type("D", (), {"depth_usd": 0.4, "kind": "measured",
                                      "bounded": True})()
        text = headline(aggregate([enrich(report)]), 0.05)
        self.assertIn("<$1", text)
        self.assertNotIn("$0 ", text)

    def test_a_micro_volume_per_wallet_is_not_zero(self):
        text = money(0.000124)
        self.assertEqual(text, "<$1")

    def test_the_flow_table_formats_volume_per_wallet_with_money(self):
        result = demo_result(symbols=["Solve"])
        result.report.tokens[0].volume_per_trader_usd = 0.000124
        text = render_markdown(result)
        self.assertIn("<$1", text)
        self.assertNotIn("| $0 |", text)

    def test_a_wallet_without_a_ladder_says_n_a_not_zero_bps(self):
        from soundings.report import _wallet_line

        line = _wallet_line({"wallet": "w", "amount": 1_000, "usd_value": 10.0,
                             "cost_bps": None, "cost_kind": None,
                             "share_of_depth": None, "status": 200})
        self.assertIn("n/a", line)
        self.assertNotIn("0 bps", line)

    def test_a_wallet_is_rendered_even_when_the_ladder_was_skipped(self):
        result = demo_result(symbols=["Solve"], wallet="11111111111111111111111111111111")
        token = result.report.tokens[0]
        token.depth = None
        token.wallets = [{"wallet": "11111111111111111111111111111111", "status": 200,
                          "amount": 12_000.0, "usd_value": None, "cost_bps": None,
                          "share_of_depth": None, "note": "no price"}]
        text = render_markdown(result)
        self.assertIn("depth not measured", text)
        self.assertIn("12,000 tokens", text)
        self.assertIn("n/a", text)
        self.assertIn("not zero", text)


# --------------------------------------------------------------------------- #
# Group 3 — price impact is not a price drop.
# --------------------------------------------------------------------------- #
class ImpactWordingTests(unittest.TestCase):
    def test_no_rendered_sentence_calls_the_threshold_a_drop(self):
        result = demo_result()
        text = render_markdown(result)
        self.assertNotIn("before a 5% drop", text)
        self.assertNotIn("5% price drop", text)
        # v6.1 (G1): the threshold is no longer called "measured" — the size at
        # which it is crossed is interpolated between measured quotes.
        self.assertIn("a price impact of ≤5%, interpolated between measured quotes", text)
        self.assertNotIn("at a measured price impact of ≤5%", text)

    def test_the_card_does_not_call_it_a_drop(self):
        result = demo_result(symbols=["Solve"])
        svg = render_card_svg(result.report, result.ledger)
        self.assertNotIn("drop", svg)
        self.assertIn("price impact of ≤5%", svg)

    def test_the_findings_follow_the_target(self):
        result = build_report(Settings(mode="offline", fixture_dir=FIXTURES,
                                       target_impact=0.02), symbols=["Solve", "Buffett"])
        text = render_markdown(result)
        self.assertIn("≤2% price impact", text)
        self.assertNotIn("5% exit depth", text)


# --------------------------------------------------------------------------- #
# Group 4 — first crossing, position beyond the ladder, web plumbing.
# --------------------------------------------------------------------------- #
class FirstCrossingTests(unittest.TestCase):
    def test_a_non_monotone_curve_does_not_stop_at_the_first_crossing(self):
        quotes = [QuotePoint(10, 0.01, 9.9, ("x",)),
                  QuotePoint(100, 0.10, 90, ("x",)),
                  QuotePoint(1_000, 0.02, 980, ("x",))]
        depth = depth_at(quotes, 0.05)
        self.assertEqual(depth.depth_usd, 1_000)
        self.assertEqual(depth.kind, "lower-bound")
        self.assertIn("not monotone", depth.note)

    def test_the_largest_bracketed_crossing_wins(self):
        quotes = [QuotePoint(100, 0.01, 99, ("x",)),
                  QuotePoint(1_000, 0.06, 940, ("x",)),
                  QuotePoint(10_000, 0.30, 7_000, ("x",))]
        depth = depth_at(quotes, 0.05)
        self.assertEqual(depth.kind, "interpolated")
        self.assertGreaterEqual(depth.depth_usd, 100)
        self.assertLessEqual(depth.depth_usd, 1_000)


class PositionBeyondLadderTests(unittest.TestCase):
    def test_the_position_column_marks_a_floor_past_the_top_rung(self):
        result = build_report(offline_settings(), symbols=["Buffett"], position_usd=10_000_000)
        token = result.report.tokens[0]
        self.assertEqual(token.position_cost_kind, "beyond-ladder")
        self.assertIsNotNone(token.position_cost_bps)
        text = render_markdown(result)
        self.assertIn("beyond the ladder", text)
        self.assertIn("≥", text)

    def test_cost_is_beyond_ladder_is_false_inside_it(self):
        quotes = [QuotePoint(1_000, 0.01, 990, ("x",)),
                  QuotePoint(10_000, 0.05, 9_500, ("x",))]
        self.assertTrue(cost_is_beyond_ladder(quotes, 20_000))
        self.assertFalse(cost_is_beyond_ladder(quotes, 5_000))
        self.assertIsNotNone(cost_at(quotes, 20_000))


class WebPlumbingTests(unittest.TestCase):
    def _serve(self, tmp: Path, clock=None, rate_limit=12):
        from http.server import ThreadingHTTPServer

        def scan(mint):
            return json.loads(json.dumps(demo_result(mints=[STONK]).report.to_dict()))

        handler = make_handler(tmp, scan, rate_limit=rate_limit, clock=clock or _clock())
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(lambda: (server.shutdown(), server.server_close(),
                                 thread.join(timeout=5)))
        return server.server_port

    def test_a_scan_page_links_the_scan_it_shows(self):
        with tempfile.TemporaryDirectory() as tmp:
            from soundings.report import write_outputs
            write_outputs(demo_result(), Path(tmp))
            port = self._serve(Path(tmp))
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/scan?mint={STONK}") as resp:
                body = resp.read().decode()
        self.assertIn(f"/api/scan?mint={STONK}", body)
        self.assertNotIn('href="/api/report"', body)

    def test_the_retry_after_matches_the_rate_limit_window(self):
        ticks = iter([1_000.0, 1_000.0, 1_010.0, 1_010.0, 1_010.0])
        clock = lambda: next(ticks, 1_010.0)  # noqa: E731
        with tempfile.TemporaryDirectory() as tmp:
            from soundings.report import write_outputs
            write_outputs(demo_result(), Path(tmp))
            port = self._serve(Path(tmp), clock=clock, rate_limit=1)
            url = f"http://127.0.0.1:{port}/scan?mint={STONK}"
            with urllib.request.urlopen(url) as resp:
                self.assertEqual(resp.status, 200)
            other = url.replace("mint=" + STONK, "mint=So11111111111111111111111111111111111111112")
            try:
                urllib.request.urlopen(other)
                self.fail("the second scan should have been rate limited")
            except urllib.error.HTTPError as exc:
                self.assertEqual(exc.code, 429)
                self.assertGreater(int(exc.headers["retry-after"]), 3500)

    def test_a_non_json_200_is_a_failed_read_not_a_traceback(self):
        class Transport:
            def get_json(self, url, source, headers=None, note=""):
                return Response("<html>gateway</html>", 200, url, source, STAMP)

        settings = Settings(mode="live", timeout=1.0, pause_scale=0.0)
        fetched = CoinGecko(settings, transport=Transport()).top_pools()
        self.assertEqual(fetched.status, 0)
        self.assertIn("unreadable payload", fetched.error)


def _clock():
    import time
    return time.monotonic


# --------------------------------------------------------------------------- #
# Group 5 — lower bounds, missing values, missing pages.
# --------------------------------------------------------------------------- #
def _token(symbol, *, depth=1_000.0, cash=10_000.0, partial=False, depth_kind="measured"):
    report = TokenReport(token=TokenRef(symbol=symbol, mint=symbol.lower() * 4, decimals=6,
                                        quote_mint="q", venue="x"),
                         price_usd=1.0, reported_liquidity_usd=cash,
                         reported_liquidity_basis="test", volume_24h_usd=10_000.0,
                         market_cap_usd=None, supply=None, cash_liquidity_usd=cash,
                         quotes=[QuotePoint(1_000, 0.01, 990, ("x",))],
                         liquidity_partial=partial)
    report.depth = type("D", (), {"depth_usd": depth, "kind": depth_kind,
                                  "bounded": depth_kind == "measured"})()
    return enrich(report)


class LowerBoundAndFloorTests(unittest.TestCase):
    def test_a_floor_denominator_marks_the_yield_as_an_upper_bound(self):
        #: v6.6 (Z3): the `upper` direction survives only over a **measured**
        #: depth — the one case where the floor denominator is the only error.
        #: An interpolated numerator over the same floor is `unknown-direction`
        #: (pinned in `tests/test_v66.py`); this assertion is kept as the
        #: measured-depth half of that split, not as a claim about every depth.
        report = _token("A", partial=True)
        self.assertEqual(report.depth_yield_bound, "upper")
        row = next(line for line in render_markdown(
            _result([report])).splitlines() if line.startswith("| **A**"))
        self.assertIn("≤10.0%", row)

    def test_a_lower_bound_depth_marks_the_yield_as_a_floor(self):
        report = _token("A", depth_kind="lower-bound")
        self.assertEqual(report.depth_yield_bound, "lower")

    def test_a_floor_token_keeps_the_headline_ratio_definite(self):
        #: Same split as above: both depths here are measured sizes, so the floor
        #: denominator is the only error and the ratio keeps its direction.
        agg = aggregate([_token("A", partial=True), _token("B")])
        self.assertEqual(agg.basis_floor_symbols, ["A"])
        text = headline(agg, 0.05)
        self.assertIn("at most", text)
        self.assertIn("upper bound", text)

    def test_a_single_token_lower_bound_says_at_least(self):
        report = _token("A", depth=500.0)
        report.depth.kind = "lower-bound"
        text = headline(aggregate([report]), 0.05)
        self.assertIn("at least $500", text)
        self.assertNotIn("only $500", text)

    def test_a_missing_wallet_count_is_not_summed_as_zero(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        fixtures = fixtures_copy(Path(tmp.name))
        path = fixtures / "gt.token_pools.ant.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        payload["body"]["data"][0]["attributes"]["transactions"]["h24"].pop("unique_traders")
        path.write_text(json.dumps(payload), encoding="utf-8")
        result = build_report(Settings(mode="offline", fixture_dir=fixtures), symbols=["ANT"])
        ant = result.report.tokens[0]
        self.assertIsNone(ant.unique_traders_24h)
        self.assertIsNone(ant.trades_per_trader)
        self.assertTrue(any("wallet count" in w for w in ant.warnings))


def _result(reports):
    ledger = Ledger()
    for report in reports:
        slug = report.token.slug
        for key, value, unit in ((f"liq.{slug}", report.reported_liquidity_usd, "USD"),
                                 (f"cash.{slug}", report.cash_liquidity_usd, "USD"),
                                 (f"vol.{slug}", report.volume_24h_usd, "USD"),
                                 (f"depth.{slug}", report.depth.depth_usd, "USD")):
            ledger.add(key=key, label=key, value=value, unit=unit, source="test",
                       endpoint="e", fetched_at=STAMP)
    report = MarketReport(generated_at=STAMP, mode="offline", target_impact=0.05,
                          ladder=(1_000,), tokens=reports, aggregate=aggregate(reports),
                          sources=[], headline=headline(aggregate(reports), 0.05))
    return RunResult(report=report, ledger=ledger)


class DiffTests(unittest.TestCase):
    def _write(self, path: Path, payload: dict) -> Path:
        path.write_text(json.dumps(payload), encoding="utf-8")
        return path

    def test_diff_refuses_two_different_thresholds(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        five = {"target_impact": 0.05, "tokens": [{"symbol": "A", "mint": "m1",
                                                   "depth": {"depth_usd": 1_000}}]}
        two = {"target_impact": 0.02, "tokens": [{"symbol": "A", "mint": "m1",
                                                  "depth": {"depth_usd": 500}}]}
        a = self._write(Path(tmp.name) / "a.json", five)
        b = self._write(Path(tmp.name) / "b.json", two)
        code = cmd_diff(Namespace(before=str(a), after=str(b), json=True,
                                  allow_different_targets=False))
        self.assertEqual(code, 1)

    def test_diff_can_be_told_to_compare_anyway(self):
        import contextlib
        import io

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        five = {"target_impact": 0.05, "tokens": [{"symbol": "A", "mint": "m1",
                                                   "depth": {"depth_usd": 1_000}}]}
        two = {"target_impact": 0.02, "tokens": [{"symbol": "A", "mint": "m1",
                                                  "depth": {"depth_usd": 500}}]}
        a = self._write(Path(tmp.name) / "a.json", five)
        b = self._write(Path(tmp.name) / "b.json", two)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cmd_diff(Namespace(before=str(a), after=str(b), json=True,
                                      allow_different_targets=True))
        payload = json.loads(out.getvalue())
        self.assertEqual(code, 0)
        self.assertFalse(payload["same_target"])
        self.assertIn("different thresholds", payload["tokens"][0]["matched_on"])

    def test_a_report_without_mints_says_it_fell_back_to_the_symbol(self):
        import contextlib
        import io

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        a = self._write(Path(tmp.name) / "a.json",
                        {"tokens": [{"symbol": "LOOK", "depth": {"depth_usd": 1_000}}]})
        b = self._write(Path(tmp.name) / "b.json",
                        {"tokens": [{"symbol": "LOOK", "depth": {"depth_usd": 2_000}}]})
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cmd_diff(Namespace(before=str(a), after=str(b), json=True))
        payload = json.loads(out.getvalue())
        self.assertEqual(code, 0)
        self.assertIn("symbol", payload["matched_on"])
        self.assertEqual(payload["tokens"][0]["matched_on"], "symbol")


# --------------------------------------------------------------------------- #
# Group 6 — threshold rounding, copy, strict exit, deployment.
# --------------------------------------------------------------------------- #
class ThresholdPrecisionTests(unittest.TestCase):
    def test_two_and_a_half_percent_is_printed_as_two_and_a_half(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, _, _ = run(["demo", "--out", tmp, "--fixtures", str(FIXTURES),
                              "--symbol", "Solve", "--target", "2.5"])
            self.assertEqual(code, 0)
            text = (Path(tmp) / "report.md").read_text(encoding="utf-8")
        self.assertIn("≤2.5% price impact", text)
        self.assertNotIn("−2%", text)

    def test_a_third_of_a_percent_is_not_printed_as_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, _, _ = run(["demo", "--out", tmp, "--fixtures", str(FIXTURES),
                              "--symbol", "Solve", "--target", "0.3"])
            self.assertEqual(code, 0)
            text = (Path(tmp) / "report.md").read_text(encoding="utf-8")
        self.assertIn("≤0.3% price impact", text)
        self.assertNotIn("≤0%", text)

    def test_the_dashboard_card_keeps_the_precision(self):
        payload = json.loads(json.dumps({"target_impact": 0.025, "tokens": [
            {"symbol": "X", "depth": {"depth_usd": 1.0, "kind": "measured"}}],
            "sources": [], "warnings": []}))
        html = render_dashboard(payload)
        self.assertIn("≤2.5%", html)


class CopyTests(unittest.TestCase):
    def test_the_report_does_not_claim_to_cover_every_pool(self):
        text = render_markdown(demo_result())
        self.assertNotIn("every pool the indexer will serve", text)

    def test_the_submission_drops_the_unused_endpoint_and_the_word_bound(self):
        submission = (ROOT / "submission" / "long-tail-analytics.md").read_text(encoding="utf-8")
        self.assertNotIn("snapshot uses `/onchain/networks/solana/tokens/{address}`", submission)
        self.assertNotIn("/tokens/{address}` when available", submission)
        self.assertNotIn("every page the indexer will serve", submission)
        self.assertNotIn("as a *bound*", submission)
        self.assertNotIn("before a 5% drop", submission)
        self.assertNotIn("gives float", submission)

    def test_the_readme_and_the_flow_table_agree_on_stonk(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("97.2%", readme)
        self.assertNotIn("98% of STONK", readme)

    def test_the_readme_says_total_supply_not_float(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("total supply", readme)
        self.assertNotIn("getTokenSupply` gives each token's float", readme)

    def test_method_states_the_direction_of_a_floor_denominator(self):
        method = (ROOT / "docs" / "METHOD.md").read_text(encoding="utf-8")
        self.assertIn("The true denominator is at least the sum read", method)
        self.assertIn("carries `≤`", method)

    def test_deploy_overwrites_the_forwarded_header(self):
        deploy = (ROOT / "docs" / "DEPLOY.md").read_text(encoding="utf-8")
        self.assertIn("proxy_set_header X-Forwarded-For $remote_addr;", deploy)
        self.assertNotIn("$proxy_add_x_forwarded_for", deploy)


class StrictExitTests(unittest.TestCase):
    def test_an_empty_report_is_a_degraded_run(self):
        report = MarketReport(generated_at=STAMP, mode="offline", target_impact=0.05,
                              ladder=(1_000,), tokens=[], aggregate=aggregate([]),
                              sources=[])
        self.assertEqual(_strict_exit(RunResult(report=report, ledger=Ledger()), True), 3)

    def test_a_complete_run_passes(self):
        self.assertEqual(_strict_exit(demo_result(symbols=["Solve"]), True), 0)


if __name__ == "__main__":
    unittest.main()
