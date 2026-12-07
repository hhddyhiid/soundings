"""The v6.2 round — every item of the H1…H6 fix list, pinned as a test.

The review is `0-soundings-v62-fixlist.md` (v6.1 → v6.2).  Its six groups are
numbered H1…H6; each class below names the group it closes, so a re-review can
jump from the complaint to the proof and back.

Everything here is offline: a broken, partial, duplicated or empty response is
written into a private copy of the recorded fixture set, never fetched.  Where a
test needs a provider it hands the code a small stub, so no request is made.
"""

from __future__ import annotations

import contextlib
import io as _io
import json
import re
import tempfile
import threading
import unittest
import urllib.request
from argparse import Namespace
from pathlib import Path

from helpers import FIXTURES, demo_result, offline_settings

from test_regressions_95 import STAMP, fixtures_copy, run, write_fixture

from soundings import __version__
from soundings.cli import _settings, main
from soundings.config import Settings
from soundings.depth import cost_at, curve_notes, depth_at
from soundings.errors import SoundingsError
from soundings.format import md, money_floor, pct_floor, size_key
from soundings.http import Response
from soundings.metrics import aggregate, enrich, headline
from soundings.models import Depth, MarketReport, QuotePoint, TokenRef, TokenReport
from soundings.pipeline import (RunResult, _load_universe, _resolve_mints, build_report,
                                token_from_mint)
from soundings.provenance import Ledger
from soundings.providers.base import Fetched
from soundings.providers.jupiter import Jupiter
from soundings.providers.solana_rpc import SolanaRpc, _token_amount
from soundings.report import (_findings, _money_cell, render_card_svg, render_json,
                              render_markdown)

ROOT = Path(__file__).resolve().parent.parent
SOLVE = "DQp7BTxMSEXXfu1tWCWSVXJbXX44dnCT3zBUPL6JDsus"
STONK = "6GmAFSYs4gk3FDao5FzzySQpPZaWsa4rUJHacpMpUNgx"
SOL = "So11111111111111111111111111111111111111112"
FREE_MINT = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"


def _exchange(value: float, impact: float = 0.01) -> QuotePoint:
    return QuotePoint(size_usd=value, impact=impact, proceeds_usd=value * (1 - impact),
                      routes=("x",))


def _token(symbol: str = "A", *, cash=10_000.0, reported=10_000.0, volume=100.0,
           partial=False, complete=True, volume_partial=False, kind="measured",
           depth_usd=1_000.0, safe=500.0) -> TokenReport:
    token = TokenReport(token=TokenRef(symbol=symbol, mint=(symbol.lower() * 32)[:32],
                                       decimals=6, quote_mint=SOL, venue="x"),
                        price_usd=1.0, reported_liquidity_usd=reported,
                        reported_liquidity_basis="test", volume_24h_usd=volume,
                        market_cap_usd=None, supply=None, cash_liquidity_usd=cash,
                        quotes=[QuotePoint(1_000, 0.01, 990, ("x",))],
                        liquidity_partial=partial, reserve_partial=partial,
                        volume_partial=volume_partial, pools_complete=complete)
    if kind == "lower-bound":
        token.depth = Depth(0.05, depth_usd, "above-ladder", _exchange(safe), None,
                            measured_safe_usd=safe, next_rung_usd=safe * 2)
    elif kind == "estimate":
        token.depth = Depth(0.05, depth_usd, "estimated-below", None, _exchange(safe),
                            measured_safe_usd=None, next_rung_usd=safe * 2)
    else:
        token.depth = Depth(0.05, depth_usd, "interpolated", _exchange(safe),
                            _exchange(safe * 2), measured_safe_usd=safe,
                            next_rung_usd=safe * 2)
    return token


def _result(tokens: list[TokenReport]) -> RunResult:
    ledger = Ledger()
    for token in tokens:
        slug = token.token.slug
        for key, value, unit in ((f"liq.{slug}", token.reported_liquidity_usd, "USD"),
                                 (f"cash.{slug}", token.cash_liquidity_usd, "USD"),
                                 (f"vol.{slug}", token.volume_24h_usd, "USD"),
                                 (f"pools.{slug}", token.pool_count, "pools"),
                                 (f"supply.{slug}", 1_000_000.0, "tokens"),
                                 (f"depth.{slug}", token.depth.depth_usd if token.depth else None,
                                  "USD")):
            ledger.add(key=key, label=key, value=value, unit=unit, source="test",
                       endpoint="e", fetched_at=STAMP)
    agg = aggregate(tokens)
    report = MarketReport(generated_at=STAMP, mode="offline", target_impact=0.05,
                          ladder=(1_000, 10_000), tokens=tokens, aggregate=agg, sources=[],
                          headline=headline(agg, 0.05))
    return RunResult(report=report, ledger=ledger)


# --------------------------------------------------------------------------- #
# H1 — bound direction and one kind of thing per ranking.
# --------------------------------------------------------------------------- #
class BoundDirectionTests(unittest.TestCase):
    def test_a_lower_bound_percentage_is_rounded_down(self):
        #: 0.2286 is 22.86%; ``≥22.9%`` excludes the value it claims to bound.
        self.assertEqual(pct_floor(0.2286), "22.8%")
        self.assertEqual(money_floor(100.6), "$100")
        self.assertEqual(money_floor(2_500_000.0), "$2.50M")

    def test_a_lower_bound_yield_in_the_desk_is_truncated(self):
        token = _token("A", cash=10_000.0, depth_usd=2_286.0, kind="lower-bound",
                       safe=2_286.0)
        enrich(token)
        self.assertEqual(token.depth_yield_bound, "lower")
        row = next(line for line in render_markdown(_result([token])).splitlines()
                   if line.startswith("| **A**"))
        self.assertIn("≥22.8%", row)
        self.assertNotIn("≥22.9%", row)

    def test_a_wallet_count_over_unread_pages_is_not_called_a_ceiling(self):
        #: The recorded STONK/ANT lists have a page this fixture set never
        #: recorded, so the sum is over the pools read, not the token's pools.
        text = render_markdown(demo_result())
        self.assertIn("**not a ceiling**", text)
        self.assertIn("STONK and ANT", text)
        self.assertIn("trades and volume per wallet are not bounds either", text)
        complete = render_markdown(demo_result(symbols=["Solve"]))
        self.assertNotIn("**not a ceiling**", complete)
        self.assertIn("**ceiling**", complete)

    def test_an_even_sample_median_is_not_paired_with_one_tokens_brackets(self):
        #: Two tokens, so the median is their average and belongs to neither;
        #: no readable cash TVL, so the headline quotes the median with a claim.
        a = enrich(_token("A", cash=None, depth_usd=1_000.0, safe=400.0))
        b = enrich(_token("B", cash=None, depth_usd=3_000.0, safe=2_000.0))
        agg = aggregate([a, b])
        self.assertIsNone(agg.representative_depth)
        text = headline(agg, 0.05)
        self.assertNotIn("$400", text)
        self.assertNotIn("the largest sale actually quoted inside the target is", text)
        finding = _findings(_result([a, b]).report, _result([a, b]).ledger)[0]
        self.assertIn("median of 2 tokens, each marked in the desk", finding)
        self.assertNotIn("$400", finding)

    def test_cross_token_floor_and_bound_make_the_ratio_directionless(self):
        a = enrich(_token("A", cash=1_000.0, reported=1_000.0, partial=True,
                          depth_usd=100.0, kind="measured"))
        b = enrich(_token("B", cash=2_000.0, reported=2_000.0, depth_usd=500.0,
                          kind="lower-bound", safe=500.0))
        agg = aggregate([a, b])
        self.assertEqual(agg.basis_floor_symbols, ["A"])
        self.assertEqual(sorted(agg.unknown_yield_symbols), ["A", "B"])
        text = headline(agg, 0.05)
        #: v6.3 (V2): directionless is said in words, not drawn as an interval
        #: from the figure to "unknown".
        self.assertIn("direction unknown", text)
        self.assertNotIn("and unknown", text)
        self.assertIn("no direction at all", text)
        self.assertNotIn("true ratio can only be lower", text)

    def test_headline_does_not_say_interpolated_when_every_depth_is_an_estimate(self):
        a = enrich(_token("A", depth_usd=100.0, kind="estimate", safe=100.0))
        b = enrich(_token("B", depth_usd=400.0, kind="estimate", safe=400.0))
        text = headline(aggregate([a, b]), 0.05)
        self.assertNotIn("interpolated", text.lower())
        self.assertIn("estimated", text.lower())


# --------------------------------------------------------------------------- #
# H2 — pool completeness travels by quantity: reserve, volume, pages.
# --------------------------------------------------------------------------- #
def _solve_pool_fixture(fixtures: Path) -> dict:
    return json.loads((fixtures / "gt.token_pools.solve.json").read_text(encoding="utf-8"))


def _write_solve_pools(fixtures: Path, payload: dict) -> None:
    (fixtures / "gt.token_pools.solve.json").write_text(json.dumps(payload), encoding="utf-8")


class PoolCompletenessTests(unittest.TestCase):
    def _copy(self) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        return fixtures_copy(Path(tmp.name))

    def test_a_cash_asset_on_the_base_side_still_counts_as_cash_quoted(self):
        fixtures = self._copy()
        payload = _solve_pool_fixture(fixtures)
        row = payload["body"]["data"][0]
        #: The cash asset on the base side, Solve on the quote side: still an
        #: exit into SOL, and METHOD §4 already said so.
        row["relationships"]["base_token"]["data"]["id"] = f"solana_{SOL}"
        row["relationships"]["quote_token"]["data"]["id"] = f"solana_{SOLVE}"
        row["attributes"]["reserve_in_usd"] = "250000.0"
        _write_solve_pools(fixtures, payload)
        result = build_report(Settings(mode="offline", fixture_dir=fixtures), symbols=["Solve"])
        solve = result.report.tokens[0]
        self.assertEqual(solve.reported_liquidity_usd, 250_000.0)
        self.assertEqual(solve.cash_liquidity_usd, 250_000.0)
        self.assertEqual(solve.off_quote_usd, 0.0)
        self.assertIn("base side", result.ledger.entries["cash.solve"].note)

    def test_an_off_quote_only_list_is_a_measured_zero_not_an_unknown(self):
        """v6.6 (Z1) — the fix list's Z1, pinned here in the fixture that used to
        claim the opposite.

        The list is complete (a short page ends it) and every pool in it quotes
        another token.  The cash-quoted TVL of such a token is **$0**: the read
        succeeded and the answer is none.  Before v6.6 this fixture asserted
        ``cash is None`` — the defect Z1 names, because "the list holds no
        cash-quoted pool" was reported as "the cash basis could not be read",
        which also hid the off-quote share this project exists to show.
        """
        fixtures = self._copy()
        payload = _solve_pool_fixture(fixtures)
        payload["body"]["data"][0]["relationships"]["quote_token"]["data"]["id"] = \
            "solana_B31XHbSzdex5vTMC9AVNLBq8kjk5bPbPZAkgzUEz6Cf9"
        _write_solve_pools(fixtures, payload)
        result = build_report(Settings(mode="offline", fixture_dir=fixtures), symbols=["Solve"])
        solve = result.report.tokens[0]
        self.assertIsNotNone(solve.reported_liquidity_usd)
        self.assertEqual(solve.cash_liquidity_usd, 0.0)
        self.assertEqual(solve.off_quote_usd, solve.reported_liquidity_usd)
        payload_json = json.loads(render_json(result))["tokens"][0]
        self.assertEqual(payload_json["cash_liquidity_usd"], 0.0)
        self.assertIsNotNone(payload_json["off_quote_usd"])
        self.assertIn("a measured zero, not a missing read", result.ledger.entries["cash.solve"].note)
        row = next(line for line in render_markdown(result).splitlines()
                   if line.startswith("| **Solve**"))
        self.assertIn("‡", row)

    def test_the_measured_zero_warning_needs_every_pool_to_have_a_reserve(self):
        fixtures = self._copy()
        payload = _solve_pool_fixture(fixtures)
        first = payload["body"]["data"][0]
        second = json.loads(json.dumps(first))
        second["attributes"]["address"] = "pool-two"
        second["id"] = "solana_pool-two"
        second["attributes"].pop("reserve_in_usd", None)
        first["attributes"]["reserve_in_usd"] = "0.0"
        payload["body"]["data"] = [first, second]
        _write_solve_pools(fixtures, payload)
        result = build_report(Settings(mode="offline", fixture_dir=fixtures), symbols=["Solve"])
        warnings = " ".join(result.report.tokens[0].warnings)
        #: [0.0, None] sums to 0.0 but is not "every pool reports $0".
        self.assertNotIn("measured zero", warnings)
        self.assertIn("reported no reserve", warnings)

    def test_a_missing_volume_does_not_turn_a_complete_tvl_into_a_floor(self):
        fixtures = self._copy()
        payload = _solve_pool_fixture(fixtures)
        #: A second pool, complete reserves, no volume on this one: the TVL is
        #: exact while the volume is a floor.
        first = payload["body"]["data"][0]
        second = json.loads(json.dumps(first))
        second["attributes"]["address"] = "pool-two"
        second["id"] = "solana_pool-two"
        second["attributes"]["volume_usd"].pop("h24")
        payload["body"]["data"].append(second)
        _write_solve_pools(fixtures, payload)
        result = build_report(Settings(mode="offline", fixture_dir=fixtures), symbols=["Solve"])
        solve = result.report.tokens[0]
        self.assertTrue(solve.volume_partial)
        self.assertFalse(solve.reserve_partial)
        self.assertFalse(solve.liquidity_partial)
        self.assertNotEqual(solve.depth_yield_bound, "upper")
        row = next(line for line in render_markdown(result).splitlines()
                   if line.startswith("| **Solve**"))
        cells = [cell.strip() for cell in row.split("|")]
        self.assertNotIn("§", cells[2])  # reported TVL is complete
        self.assertNotIn("§", cells[3])  # cash-quoted TVL is complete
        self.assertIn("§", cells[6])     # the volume is a floor
        self.assertIn("§", cells[7])     # so is the churn built on it

    def test_a_floor_page_marks_churn_concentration_and_the_card(self):
        result = demo_result()
        text = render_markdown(result)
        stonk = next(line for line in text.splitlines() if line.startswith("| **STONK**"))
        self.assertIn("257× §", stonk)
        flow = next(line for line in text.splitlines()
                    if line.startswith("| **STONK** |") and "97.2%" in line)
        #: v6.3 (V3): a share over the pools read is not a floor, so it does not
        #: borrow the § of the sum beside it.
        self.assertIn("97.2% (pools read)", flow)
        self.assertNotIn("97.2% §", flow)
        self.assertIn("Fragility is a ranking score only", text)
        self.assertIn("STONK §", render_card_svg(result.report, result.ledger))

    def test_an_empty_success_page_falls_back_to_the_other_indexer(self):
        fixtures = self._copy()
        write_fixture(fixtures, "cg.token_pools.solve", {"data": []}, status=200,
                      source="coingecko")
        result = build_report(Settings(mode="offline", fixture_dir=fixtures), symbols=["Solve"])
        solve = result.report.tokens[0]
        self.assertIsNotNone(solve.reported_liquidity_usd)
        self.assertEqual(result.ledger.value("pools_cg.solve"), 0)
        self.assertIn("empty", result.ledger.entries["pools_cg.solve"].note)
        self.assertTrue(any("empty list" in warning for warning in solve.warnings))

    def test_the_position_past_the_ladder_is_an_extrapolation_not_a_floor(self):
        result = build_report(offline_settings(), symbols=["Buffett"], position_usd=10_000_000)
        text = render_markdown(result)
        self.assertIn("beyond the ladder; an extrapolation", text)
        self.assertNotIn("a bigger sale can only cost more", text)
        row = next(line for line in text.splitlines() if line.startswith("| **Buffett**"))
        self.assertIn("≈", row)
        limits = text.split("## Limitations")[1]
        self.assertIn("not a proven floor", limits)


# --------------------------------------------------------------------------- #
# H3 — mint identity and precision: stop when unknown, never measure twice.
# --------------------------------------------------------------------------- #
class _FakeGt:
    def __init__(self, info=None, pools=None, status=200, pools_status=None):
        self.info = info or {}
        self.pools = pools or []
        self.status = status
        self.pools_status = status if pools_status is None else pools_status

    def token_info(self, slug, mint):
        return Fetched(data=self.info, source="geckoterminal", url="fixture://gt",
                       status=self.status, fetched_at=STAMP)

    def token_pools(self, slug, mint, page=1):
        return Fetched(data=self.pools if page == 1 else [], source="geckoterminal",
                       url=f"fixture://gt.p{page}", status=self.pools_status,
                       fetched_at=STAMP)


class _FakeJup:
    def __init__(self, row=None, status=200):
        self.row = row
        self.status = status

    def token(self, slug, mint):
        return Fetched(data=self.row, source="jupiter", url="fixture://jup",
                       status=self.status if self.row is not None else 0,
                       fetched_at=STAMP)


class MintIdentityTests(unittest.TestCase):
    def test_an_unknown_decimals_does_not_default_to_six(self):
        ref = token_from_mint(FREE_MINT, _FakeGt(info={"symbol": "XYZ"}),
                              _FakeJup(row={"id": FREE_MINT, "symbol": "XYZ"}))
        self.assertIsNone(ref.decimals)
        self.assertIn("decimals unknown", ref.note)
        self.assertNotIn("resolved from the indexers", ref.note)
        #: And the router refuses to size a rung it cannot express.
        settings = Settings(mode="live", timeout=1.0, pause_scale=0.0)
        fetched = Jupiter(settings).quote("x", FREE_MINT, SOL, 1_000.0, 1.0, None)
        self.assertEqual(fetched.status, 0)
        self.assertIn("decimals unavailable", fetched.error)

    def test_a_search_result_for_another_mint_is_not_accepted(self):
        class Transport:
            def get_json(self, url, source, headers=None, note=""):
                return Response([{"id": "someOtherMint", "symbol": "FAKE", "decimals": 9}],
                                200, url, source, STAMP)

        fetched = Jupiter(Settings(mode="live", pause_scale=0.0),
                          transport=Transport()).token("x", FREE_MINT)
        self.assertEqual(fetched.status, 0)
        self.assertIsNone(fetched.data)
        self.assertIn("no row for this mint", fetched.error)

    def test_symbol_and_mint_for_the_same_token_are_measured_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, _, _ = run(["demo", "--out", tmp, "--fixtures", str(FIXTURES),
                              "--symbol", "Solve", "--mint", SOLVE])
            self.assertEqual(code, 0)
            payload = json.loads((Path(tmp) / "report.json").read_text(encoding="utf-8"))
        self.assertEqual([t["symbol"] for t in payload["tokens"]], ["Solve"])
        self.assertIn("1 duplicate token input(s) removed", payload["notes"])

    def test_position_rejects_nan_and_infinity(self):
        for value in (float("nan"), float("inf"), float("-inf")):
            with self.assertRaises(SoundingsError):
                _settings("offline", Namespace(target=None, position=value, fixtures=None))
            with self.assertRaises(SoundingsError):
                _settings("offline", Namespace(target=value, position=5.0, fixtures=None))

    def test_an_empty_rpc_result_at_200_is_a_failed_read(self):
        class Transport:
            def post_json(self, url, source, body, headers=None, note=""):
                return Response({"jsonrpc": "2.0", "id": 1, "result": None}, 200, url,
                                source, STAMP)

        rpc = SolanaRpc(Settings(mode="live", pause_scale=0.0), transport=Transport())
        fetched = rpc.supply("x", FREE_MINT)
        self.assertEqual(fetched.status, 0)
        self.assertIn("empty result", fetched.error)

    def test_missing_decimals_falls_back_to_ui_amount(self):
        self.assertEqual(_token_amount({"amount": "12345", "uiAmount": 1.2345}), 1.2345)
        self.assertEqual(_token_amount({"amount": "12345", "decimals": 2, "uiAmount": 1.0}),
                         123.45)
        self.assertIsNone(_token_amount({"uiAmount": None}))


# --------------------------------------------------------------------------- #
# H4 — display values bound to the ledger and to the run's interval.
# --------------------------------------------------------------------------- #
class LedgerBindingTests(unittest.TestCase):
    def test_a_measurement_cell_without_a_ledger_key_is_not_printed_as_a_number(self):
        self.assertEqual(_money_cell(Ledger(), "missing", 123), "n/a")

    def test_the_provenance_preamble_matches_what_is_actually_cited(self):
        result = demo_result()
        text = render_markdown(result)
        preamble = text.split("## Provenance")[1].split("| Ref |")[0]
        #: v6.6 (Z5): the promise is narrowed to the cells that carry a figure;
        #: a `not measured` cell has no evidence row to cite.
        self.assertIn("desk-table cell that carries a figure", preamble)
        self.assertIn("a cell with no figure", preamble)
        self.assertNotIn("every table cell", preamble)
        desk = text.split("## The desk")[1].split("### Where each")[0]
        for line in desk.splitlines():
            if line.startswith("| **"):
                self.assertRegex(line, r"\[E\d+\]")
        flow = text.split("## Flow, concentration and supply")[1]
        for line in flow.splitlines():
            if line.startswith("| **"):
                self.assertRegex(line, r"\[E\d+\]")

    def test_the_market_context_names_the_run_interval_not_a_snapshot(self):
        text = render_markdown(demo_result())
        self.assertNotIn("same snapshot", text)
        self.assertRegex(text, r"same recorded run \(requests \d{2}:\d{2}–\d{2}:\d{2}Z\)")

    def test_the_universe_evidence_names_the_page_that_answered(self):
        class Cg:
            def top_pools(self, page=1):
                return Fetched(data=None, source="coingecko", url="fixture://cg",
                               status=401, fetched_at=STAMP, error="needs API key")

        class Gt:
            """Page 1 is refused; page 2 is served."""

            def top_pools(self, page=1):
                if page == 1:
                    return Fetched(data=None, source="geckoterminal",
                                   url="fixture://gt.p1", status=429, fetched_at=STAMP,
                                   error="rate limited")
                return Fetched(data=[object()], source="geckoterminal",
                               url="fixture://gt.p2", status=200, fetched_at=STAMP)

        ledger = Ledger()
        universe = _load_universe(Cg(), Gt(), ledger)
        self.assertEqual(universe.evidence, "source.gt.pools.p2")
        self.assertIn("source.gt.pools.p2", ledger.entries)

    def test_metadata_fallback_leaves_a_ledger_row(self):
        ledger = Ledger()
        refs = _resolve_mints([FREE_MINT], _FakeGt(info={}, pools=[]),
                              _FakeJup(row={"id": FREE_MINT, "symbol": "XYZ", "decimals": 9}),
                              ledger)
        self.assertEqual(refs[0].decimals, 9)
        row = ledger.entries[f"mint.mint-{FREE_MINT.lower()}.meta"]
        self.assertEqual(row.source, "jupiter")
        self.assertIn("Jupiter token search", row.note)
        self.assertEqual(row.status, 200)


# --------------------------------------------------------------------------- #
# H5 — the outward artefacts say the same thing as 0.6.2.
# --------------------------------------------------------------------------- #
class OutwardArtefactTests(unittest.TestCase):
    def test_the_health_endpoint_carries_the_version(self):
        from http.server import ThreadingHTTPServer

        from soundings.report import write_outputs
        from soundings.web import make_handler

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        write_outputs(demo_result(), Path(tmp.name))
        handler = make_handler(Path(tmp.name), None)
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(lambda: (server.shutdown(), server.server_close(),
                                 thread.join(timeout=5)))
        with urllib.request.urlopen(f"http://127.0.0.1:{server.server_port}/health") as resp:
            payload = json.loads(resp.read().decode())
        self.assertEqual(payload["version"], __version__)
        self.assertEqual(__version__, "0.6.10")

    def test_the_demo_video_subtitle_names_the_impact(self):
        script = (ROOT / "scripts" / "make_demo_video.py").read_text(encoding="utf-8")
        self.assertIn("A $2,060 sale is where the router's price impact reaches 5%", script)
        self.assertNotIn("moves its price 5%", script)
        self.assertNotIn("price drop", script)

    def test_readme_matches_the_committed_live_run(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        live = json.loads((ROOT / "live_output" / "report.json").read_text(encoding="utf-8"))
        stamp = str(live.get("generated_at", ""))
        self.assertIn(stamp[:16].replace("T", " ") + "Z", readme)
        self.assertIn(__version__, readme)
        #: The demo table's numbers, which do not move with the live run.
        self.assertIn("4.8% (direction unknown)", readme)
        self.assertIn("98.5%", readme)
        #: Whatever pages answered 429 live must be the pages the README names.
        failed = set()
        for entry in live.get("evidence", []):
            match = re.match(r"pools\.([a-z0-9-]+)\.p(\d+)$", str(entry.get("key", "")))
            if match and entry.get("status") not in (200, -2, None):
                failed.add((match.group(1).upper(), int(match.group(2))))
        named = {(symbol.upper(), int(page))
                 for page, symbol in re.findall(r"page (\d) of ([A-Za-z0-9$]+)'s", readme)}
        self.assertEqual(named, failed)


# --------------------------------------------------------------------------- #
# H6 — documentation and the failure summary.
# --------------------------------------------------------------------------- #
class DocumentationTests(unittest.TestCase):
    def test_judgeqa_claims_match_the_renderers(self):
        raw = (ROOT / "docs" / "JUDGE_QA.md").read_text(encoding="utf-8")
        text = " ".join(raw.split())
        self.assertNotIn("there are no estimated substitutes anywhere", text)
        self.assertIn("No gap is filled silently", text)
        self.assertIn("a depth that is not a measured crossing is printed with the mark its "
                      "kind carries", text)
        self.assertIn("Every offline command runs with no key and no network", text)

    def test_method_explains_the_inverse_function(self):
        raw = (ROOT / "docs" / "METHOD.md").read_text(encoding="utf-8")
        text = " ".join(raw.split())
        self.assertNotIn("both grow super-linearly with size", text)
        self.assertIn("impact rises with size; the inverse (size at a given impact)", text)
        self.assertIn("unknown-direction", text)

    def test_the_depth_module_story_matches_the_estimate_branch(self):
        text = (ROOT / "soundings" / "depth.py").read_text(encoding="utf-8")
        self.assertNotIn("we never invent a number", text)
        self.assertIn("an estimate that is labelled ``~``", text)

    def test_an_estimated_depth_is_not_called_a_bound_in_curve_notes(self):
        quote = QuotePoint(1_000, 0.30, 700, ("x",))
        depth = Depth(0.05, 300.0, "estimated-below", None, quote)
        notes = curve_notes([quote], depth)
        self.assertTrue(any("estimate" in note for note in notes))
        self.assertFalse(any("bound" in note for note in notes))

    def test_a_tiny_target_does_not_raise(self):
        quotes = [QuotePoint(100, 0.0, 100, ("x",)), QuotePoint(1_000, 1e-9, 999.9, ("x",))]
        depth = depth_at(quotes, 5e-12)
        self.assertIsNotNone(depth.depth_usd)
        self.assertIn(depth.kind, ("lower-bound", "interpolated", "estimate"))
        self.assertIsNotNone(cost_at(quotes, 50))

    def test_two_near_identical_ladder_sizes_get_different_keys(self):
        self.assertNotEqual(size_key(100.00001), size_key(100.00002))
        #: Recorded fixture names must keep matching.
        self.assertEqual(size_key(1_000), "1000")
        self.assertEqual(size_key(100.1), "100.1")

    def test_the_missing_depth_summary_names_the_quote_failure(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        fixtures = fixtures_copy(Path(tmp.name))
        for size in (1_000, 3_000, 10_000, 30_000, 100_000, 300_000, 1_000_000, 3_000_000):
            write_fixture(fixtures, f"jup.quote.solve.{size}",
                          {"errorCode": "NO_ROUTES_FOUND", "error": "Failed to get quotes"},
                          status=400, source="jupiter")
        result = build_report(Settings(mode="offline", fixture_dir=fixtures), symbols=["Solve"])
        warnings = " ".join(result.report.tokens[0].warnings)
        self.assertIn("8 of 8 rungs asked failed", warnings)
        self.assertIn("NO_ROUTES_FOUND", warnings)
        self.assertIn("HTTP 400", warnings)
        self.assertIsNone(result.report.tokens[0].depth)

    def test_markdown_escapes_angle_brackets(self):
        self.assertEqual(md("<b>"), "&lt;b&gt;")
        self.assertIn("&lt;", md("a < b"))


if __name__ == "__main__":
    unittest.main()
