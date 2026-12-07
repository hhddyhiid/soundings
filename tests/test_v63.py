"""The v6.3 round — every item of the V0…V8 fix list, pinned as a test.

The review is `0-soundings-v63-fixlist.md` (v6.2 → v6.3).  Its groups are
numbered V0…V8; each class below names the group it closes, so a re-review can
jump from the complaint to the proof and back.

Everything here is offline: the reports are built by hand or replayed from the
recorded fixture set, never fetched.
"""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

from helpers import demo_result

from test_regressions_95 import STAMP

from soundings.format import dollars_floor, money_floor, size_key
from soundings.metrics import aggregate, desk_note, enrich, headline
from soundings.models import Depth, MarketReport, QuotePoint, TokenRef, TokenReport
from soundings.pipeline import RunResult
from soundings.provenance import Ledger
from soundings.report import render_card_svg, render_json, render_markdown

ROOT = Path(__file__).resolve().parent.parent
SOL = "So11111111111111111111111111111111111111112"

#: The wording V0 removes from everything a reader can see: the subtitle, the
#: card and the old page screenshots.  A threshold is a price impact.
OLD_WORDING = ("before a 5% drop", "before −5", "before -5", "moves its price")


def _exchange(value: float, impact: float = 0.01) -> QuotePoint:
    return QuotePoint(size_usd=value, impact=impact, proceeds_usd=value * (1 - impact),
                      routes=("x",))


def _token(symbol: str = "A", *, cash=10_000.0, reported=10_000.0, volume=100.0,
           partial=False, complete=True, kind="measured", depth_usd=1_000.0,
           safe=500.0, off_quote=None, trades=1_000, traders=100,
           top_pool_share=None) -> TokenReport:
    token = TokenReport(token=TokenRef(symbol=symbol, mint=(symbol.lower() * 32)[:32],
                                       decimals=6, quote_mint=SOL, venue="x"),
                        price_usd=1.0, reported_liquidity_usd=reported,
                        reported_liquidity_basis="test", volume_24h_usd=volume,
                        market_cap_usd=None, supply=None, off_quote_usd=off_quote,
                        cash_liquidity_usd=cash,
                        quotes=[QuotePoint(1_000, 0.01, 990, ("x",))],
                        trades_24h=trades, unique_traders_24h=traders,
                        top_pool_share=top_pool_share,
                        liquidity_partial=partial, reserve_partial=partial,
                        pools_complete=complete, pools_pages_read=1)
    if kind == "lower-bound":
        token.depth = Depth(0.05, depth_usd, "above-ladder", _exchange(safe), None,
                            measured_safe_usd=safe, next_rung_usd=safe * 2)
    elif kind == "estimate":
        token.depth = Depth(0.05, depth_usd, "estimated-below", None, _exchange(safe),
                            measured_safe_usd=None, next_rung_usd=safe * 2)
    elif kind == "zero":
        token.depth = Depth(0.05, 0.0, "interpolated", _exchange(0.0),
                            _exchange(safe), measured_safe_usd=0.0, next_rung_usd=safe)
    else:
        token.depth = Depth(0.05, depth_usd, "interpolated", _exchange(safe),
                            _exchange(safe * 2), measured_safe_usd=safe,
                            next_rung_usd=safe * 2)
    return token


def _result(tokens: list[TokenReport]) -> RunResult:
    ledger = Ledger()
    for token in tokens:
        slug = token.token.slug
        rows = ((f"liq.{slug}", token.reported_liquidity_usd, "USD"),
                (f"cash.{slug}", token.cash_liquidity_usd, "USD"),
                (f"vol.{slug}", token.volume_24h_usd, "USD"),
                (f"pools.{slug}", token.pool_count, "pools"),
                (f"supply.{slug}", 1_000_000.0, "tokens"),
                (f"flow.{slug}.trades", token.trades_24h, "trades"),
                (f"flow.{slug}.wallets", token.unique_traders_24h, "wallets"),
                (f"depth.{slug}", token.depth.depth_usd if token.depth else None, "USD"))
        for key, value, unit in rows:
            ledger.add(key=key, label=key, value=value, unit=unit, source="test",
                       endpoint="e", fetched_at=STAMP)
    agg = aggregate(tokens)
    report = MarketReport(generated_at=STAMP, mode="offline", target_impact=0.05,
                          ladder=(1_000, 10_000), tokens=tokens, aggregate=agg, sources=[],
                          headline=headline(agg, 0.05))
    return RunResult(report=report, ledger=ledger)


# --------------------------------------------------------------------------- #
# V0 — the old threshold wording is gone from every produced artefact.
# --------------------------------------------------------------------------- #
class OldThresholdWordingTests(unittest.TestCase):
    def test_no_produced_artefact_still_says_before_a_five_percent_drop(self):
        #: The subtitle/card code, the docs and both output directories.  A
        #: screenshot of an older deployment is replaced by re-capturing it after
        #: the 0.6.3 deploy (scripts/make_demo_video.py reads it by path); this
        #: test cannot inspect pixels, so it pins the text that reaches them.
        targets: list[Path] = [ROOT / "scripts" / "make_demo_video.py",
                               ROOT / "scripts" / "render_assets.py"]
        for folder in ("docs", "demo_output", "live_output"):
            targets.extend(path for path in (ROOT / folder).rglob("*")
                           if path.is_file() and path.suffix in (".md", ".json", ".svg",
                                                                 ".html", ".txt"))
        self.assertTrue(len(targets) > 5, "the scan found nothing to scan")
        for path in targets:
            text = path.read_text(encoding="utf-8", errors="ignore")
            for phrase in OLD_WORDING:
                self.assertNotIn(phrase, text, f"{path.relative_to(ROOT)} still says {phrase!r}")


# --------------------------------------------------------------------------- #
# V1 — the reported-vs-cash factor is computed from the snapshot.
# --------------------------------------------------------------------------- #
class LiquidityComparisonTests(unittest.TestCase):
    def test_the_liquidity_comparison_is_computed_from_the_snapshot(self):
        #: The recorded desk: $122.65M reported against $1.89M cash-quoted.
        wide = _result([_token("STONK", reported=122_650_000.0, cash=1_890_000.0)])
        text = render_markdown(wide)
        self.assertIn("for STONK the two differ by 65×", text)
        self.assertNotIn("factor of sixty", text)
        #: The live desk's STONK: $2.99M against $1.62M — 1.85×, not "sixty".
        narrow = _result([_token("STONK", reported=2_990_000.0, cash=1_620_000.0)])
        live = render_markdown(narrow)
        self.assertIn("for STONK the two differ by 1.85×", live)
        self.assertNotIn("factor of sixty", live)

    def test_the_measured_section_has_no_missing_space_typo(self):
        text = render_markdown(_result([_token("A")]))
        self.assertIn("*smaller than*", text)
        self.assertNotIn("*smallerthan", text)


# --------------------------------------------------------------------------- #
# V2 — bound language: round outward, never dress "no direction" as an interval.
# --------------------------------------------------------------------------- #
class BoundLanguageTests(unittest.TestCase):
    def test_a_ratio_upper_bound_rounds_up(self):
        #: $2,284.3 against a floor denominator of $10,000 is 22.843%; ``≤22.8%``
        #: excludes the truth, so the bound is rounded outward.  v6.6 (Z3): the
        #: bound holds for a **measured** depth; an interpolated one would sit on
        #: either side of the printed figure and get no direction at all.
        token = _token("A", cash=10_000.0, reported=10_000.0, partial=True,
                       depth_usd=2_284.3)
        token.depth = Depth(0.05, 2_284.3, "measured", _exchange(2_000.0),
                            _exchange(3_000.0), measured_safe_usd=2_000.0,
                            next_rung_usd=3_000.0)
        enrich(token)
        self.assertEqual(token.depth_yield_bound, "upper")
        text = headline(aggregate([token]), 0.05)
        self.assertIn("at most 22.9%", text)
        self.assertNotIn("at most 22.8%", text)

    def test_an_interpolated_ratio_over_a_floor_has_no_direction(self):
        #: The same numbers with the depth the desk actually prints (an
        #: interpolation between two quotes): a floor denominator and a numerator
        #: that can sit either side of the printed size cancel, so the ratio gets
        #: `(direction unknown)` instead of `≤` (v6.6, Z3).
        token = enrich(_token("A", cash=10_000.0, reported=10_000.0, partial=True,
                              depth_usd=2_284.3))
        self.assertEqual(token.depth_yield_bound, "unknown-direction")
        text = headline(aggregate([token]), 0.05)
        self.assertNotIn("at most 22.9%", text)
        self.assertNotIn("can only be lower", text)

    def test_a_directionless_ratio_is_not_an_interval(self):
        token = _token("A", cash=10_000.0, reported=10_000.0, partial=True,
                       depth_usd=500.0, kind="lower-bound", safe=500.0)
        enrich(token)
        self.assertEqual(token.depth_yield_bound, "unknown-direction")
        result = _result([token])
        text = render_markdown(result)
        card = render_card_svg(result.report, result.ledger)
        for rendered in (text, card):
            self.assertNotIn("and unknown", rendered)
            self.assertNotIn("between 5.0% and", rendered)
            self.assertIn("direction unknown", rendered)

    def test_a_lower_bound_ratio_carries_a_lower_bound_mark(self):
        token = enrich(_token("A", cash=10_000.0, reported=10_000.0,
                              depth_usd=2_286.0, kind="lower-bound", safe=2_286.0))
        self.assertEqual(token.depth_yield_bound, "lower")
        text = headline(aggregate([token]), 0.05)
        self.assertIn("at least 22.8%", text)
        self.assertNotIn("22.9%", text)

    def test_leaves_uses_only_the_ratio_intersection(self):
        #: A's depth is a lower bound, but A has no cash TVL, so A is not in the
        #: ratio; the summed numerator has no bound in it and must not be called
        #: "at least".
        outside = _token("A", cash=None, reported=None, depth_usd=500.0,
                         kind="lower-bound", safe=500.0)
        inside = _token("B", cash=20_000.0, reported=20_000.0, depth_usd=3_000.0)
        agg = aggregate([enrich(outside), enrich(inside)])
        self.assertEqual(agg.ratio_depth_kinds, ["interpolated"])
        text = headline(agg, 0.05)
        #: v6.6 (Z4): the interpolated size is called an estimate in the same
        #: sentence as the number it describes.
        self.assertIn("only an estimated $3,000", text)
        self.assertNotIn("at least $3,000", text)

    def test_a_sub_dollar_lower_bound_is_not_printed_as_less_than_one(self):
        #: "at least <$1" bounds nothing: the figure is truncated to a visible
        #: decimal instead.
        self.assertEqual(money_floor(0.4), "$0.4")
        self.assertEqual(money_floor(0.46), "$0.4")
        self.assertEqual(dollars_floor(0.4), "$0.4")
        self.assertNotIn("<", dollars_floor(0.004))
        self.assertEqual(money_floor(0.0), "$0")


# --------------------------------------------------------------------------- #
# V3 — a share over the pools read is not a floor.
# --------------------------------------------------------------------------- #
class ShareOverReadPoolsTests(unittest.TestCase):
    def test_a_share_over_read_pools_is_not_called_a_floor(self):
        token = _token("STONK", reported=122_650_000.0, cash=1_890_000.0,
                       partial=True, complete=False, off_quote=120_000_000.0,
                       top_pool_share=0.972)
        text = render_markdown(_result([token]))
        flow = next(line for line in text.splitlines()
                    if line.startswith("| **STONK**") and "97.2%" in line)
        self.assertIn("97.2% (pools read)", flow)
        self.assertNotIn("97.2% §", flow)
        self.assertNotIn("is a floor too", text)
        self.assertIn("full-list share can be higher or lower", text)
        self.assertIn("it is not a floor", text)


# --------------------------------------------------------------------------- #
# V4 — every desk cell with a number, and the flow row, carries its records.
# --------------------------------------------------------------------------- #
class ReferenceCoverageTests(unittest.TestCase):
    def test_every_desk_cell_with_a_number_carries_a_reference(self):
        text = render_markdown(demo_result())
        desk = text.split("## The desk")[1].split("### Where each")[0]
        checked = 0
        for line in desk.splitlines():
            if not line.startswith("| **"):
                continue
            for cell in line.strip().strip("|").split("|"):
                cell = cell.strip()
                if not re.search(r"\d", cell) or cell.startswith("n/a"):
                    continue
                checked += 1
                self.assertRegex(cell, r"\[E\d+\]",
                                 f"desk cell without a reference: {cell!r}")
        self.assertGreater(checked, 20)

    def test_a_flow_row_cites_its_trades_and_wallet_rows(self):
        result = demo_result(symbols=["Solve"])
        for key in ("flow.solve.trades", "flow.solve.wallets"):
            self.assertIn(key, result.ledger.entries)
        token = result.report.tokens[0]
        self.assertEqual(result.ledger.value("flow.solve.trades"), token.trades_24h)
        self.assertEqual(result.ledger.value("flow.solve.wallets"),
                         token.unique_traders_24h)
        row = next(line for line in render_markdown(result).splitlines()
                   if line.startswith("| **Solve** |") and "46,649" in line)
        self.assertIn(result.ledger.ref("flow.solve.trades"), row)
        self.assertIn(result.ledger.ref("flow.solve.wallets"), row)


# --------------------------------------------------------------------------- #
# V5 — an unknown aggregate is null, never a measured zero.
# --------------------------------------------------------------------------- #
class NullAggregateTests(unittest.TestCase):
    def test_an_all_unknown_off_quote_is_null_in_json(self):
        tokens = [enrich(_token("A", off_quote=None)), enrich(_token("B", off_quote=None))]
        payload = json.loads(render_json(_result(tokens)))
        self.assertIsNone(payload["aggregate"]["total_off_quote_usd"])

    def test_an_empty_intersection_is_null_not_zero(self):
        #: Both tokens have a cash TVL and neither has a depth, so the ratio's
        #: intersection is empty — and the two sums over it are unknown.
        a = _token("A", cash=10_000.0)
        b = _token("B", cash=20_000.0)
        for token in (a, b):
            token.depth = None
        payload = json.loads(render_json(_result([a, b])))["aggregate"]
        self.assertIsNone(payload["total_basis_with_depth_usd"])
        self.assertIsNone(payload["total_depth_on_cash_basis_usd"])
        self.assertIsNone(payload["depth_to_cash_yield"])


# --------------------------------------------------------------------------- #
# V6 — name the reason a depth is missing; label the card's denominator.
# --------------------------------------------------------------------------- #
class MissingDepthAndCardBasisTests(unittest.TestCase):
    def test_a_non_router_depth_failure_is_not_called_a_missing_route(self):
        token = _token("A", cash=10_000.0)
        token.depth = None
        token.warnings = ["decimals unavailable; the ladder could not be sized"]
        text = headline(aggregate([token]), 0.05)
        self.assertIn("No exit-depth figure this run", text)
        self.assertIn("see each token's warnings", text)
        self.assertNotIn("router route", text)

    def test_the_card_labels_the_percentage_basis(self):
        svg = render_card_svg(_result([_token("A")]).report, _result([_token("A")]).ledger)
        self.assertIn("cash basis", svg)
        self.assertIn("the percentage column is depth ÷ cash-quoted TVL", svg)

    def test_the_card_marks_a_total_that_includes_a_floor(self):
        result = _result([_token("A", reported=1_000_000.0, cash=500_000.0, partial=True)])
        svg = render_card_svg(result.report, result.ledger)
        self.assertIn("§ cash-quoted liquidity", svg)
        self.assertIn("a total containing one", svg)


# --------------------------------------------------------------------------- #
# V7 — documents, notes and the size key.
# --------------------------------------------------------------------------- #
class DocumentAndFormatTests(unittest.TestCase):
    def test_method_no_longer_says_it_never_estimates(self):
        text = (ROOT / "docs" / "METHOD.md").read_text(encoding="utf-8")
        flat = re.sub(r"\s+", " ", text)
        self.assertNotIn("it does not fill a gap with an estimate", text)
        self.assertIn("A shape assumption is used in exactly two places", flat)
        self.assertIn("capped at the smallest measured quote", flat)

    def test_deploy_writes_live_output_not_the_demo_baseline(self):
        text = (ROOT / "docs" / "DEPLOY.md").read_text(encoding="utf-8")
        flat = re.sub(r"\s+", " ", text)
        self.assertIn("python3 -m soundings scan --live --out live_output", flat)
        self.assertNotIn("--live --out demo_output", flat)
        self.assertIn("demo_output/` holds only what `./run.sh demo` produces", flat)

    def test_a_measured_zero_depth_is_not_called_missing(self):
        token = _token("A", volume=1_000.0, kind="zero", depth_usd=0.0)
        note = desk_note(token)
        self.assertIn("$0 of exit depth", note)
        self.assertIn("a measured zero", note)
        self.assertNotIn("no exit-depth figure", note)

    def test_two_sizes_that_differ_at_the_ninth_decimal_get_different_keys(self):
        self.assertNotEqual(size_key(100.000000001), size_key(100.000000002))
        #: The recorded fixture names are whole dollars and must not move.
        self.assertEqual(size_key(1_000), "1000")
        self.assertEqual(size_key(3_000_000), "3000000")
        self.assertEqual(size_key(100.1), "100.1")


# --------------------------------------------------------------------------- #
# V8 — no self-score on any public surface.
# --------------------------------------------------------------------------- #
class SelfScoreTests(unittest.TestCase):
    SCORES = ("86→95", "83/100", "88.5/100", "90/100", "94+", "/100 HOLD")

    def test_no_self_score_is_published(self):
        #: The red line is "no file": README and CHANGELOG are the public
        #: surface, and the audit stays in the tree for internal handover — so
        #: it is cleaned too, not only appendix E (V8).
        for name in ("README.md", "CHANGELOG.md", "AUDIT_UPGRADE_95.md"):
            text = (ROOT / name).read_text(encoding="utf-8")
            for score in self.SCORES:
                self.assertNotIn(score, text, f"{name} still carries {score!r}")
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("AUDIT_UPGRADE_95.md", readme)
        audit = (ROOT / "AUDIT_UPGRADE_95.md").read_text(encoding="utf-8")
        self.assertIn("附录 E", audit)
        self.assertIn("V0–V8", audit)


if __name__ == "__main__":
    unittest.main()
