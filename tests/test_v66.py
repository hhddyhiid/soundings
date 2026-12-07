"""The v6.6 round — every item of the Z1…Z7 fix list, pinned as a test.

The review is `soundings-v66-fixlist.md` (v6.5 → v6.6).  Its groups are numbered
Z1…Z7; each class below names the group it closes, so a re-review can jump from
the complaint to the proof and back.

Everything here is offline: the reports are built by hand or replayed from a
private copy of the recorded fixture set, never fetched.
"""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from helpers import demo_result

from test_regressions_95 import STAMP, fixtures_copy

from soundings.config import Settings
from soundings.metrics import aggregate, enrich, headline
from soundings.models import Depth, MarketReport, QuotePoint, TokenRef, TokenReport
from soundings.pipeline import RunResult, build_report
from soundings.provenance import Ledger
from soundings.report import render_json, render_markdown
from soundings.web import render_dashboard

ROOT = Path(__file__).resolve().parent.parent
SOL = "So11111111111111111111111111111111111111112"
#: A well-formed mint that is not SOL, USDC or USDT: the look-alike side.
OTHER = "B31XHbSzdex5vTMC9AVNLBq8kjk5bPbPZAkgzUEz6Cf9"


# --------------------------------------------------------------------------- #
# Builders — a token and a report, with an evidence row for every desk cell.
# --------------------------------------------------------------------------- #
def _quote(size: float, impact: float = 0.01) -> QuotePoint:
    return QuotePoint(size_usd=size, impact=impact, proceeds_usd=size * (1 - impact),
                      routes=("x",))


def _token(symbol: str = "A", *, cash=100_000.0, reported=100_000.0, volume=1_000.0,
           partial=False, kind="measured", depth_usd=10_000.0, safe=5_000.0) -> TokenReport:
    token = TokenReport(token=TokenRef(symbol=symbol, mint=(symbol.lower() * 32)[:32],
                                       decimals=6, quote_mint=SOL, venue="x"),
                        price_usd=1.0, reported_liquidity_usd=reported,
                        reported_liquidity_basis="test", volume_24h_usd=volume,
                        market_cap_usd=None, supply=None, cash_liquidity_usd=cash,
                        quotes=[_quote(1_000), _quote(10_000, 0.06)],
                        liquidity_partial=partial, reserve_partial=partial,
                        pools_complete=True, pools_pages_read=1)
    if kind == "lower-bound":
        token.depth = Depth(0.05, depth_usd, "above-ladder", _quote(safe), None,
                            measured_safe_usd=safe, next_rung_usd=safe * 2)
    elif kind == "estimate":
        token.depth = Depth(0.05, depth_usd, "estimated-below", None, _quote(safe, 0.06),
                            measured_safe_usd=None, next_rung_usd=safe * 2)
    elif kind == "none":
        token.depth = None
    elif kind == "measured-size":
        token.depth = Depth(0.05, depth_usd, "measured", _quote(safe),
                            _quote(safe * 2, 0.06), measured_safe_usd=safe,
                            next_rung_usd=safe * 2)
    else:
        token.depth = Depth(0.05, depth_usd, "interpolated", _quote(safe),
                            _quote(safe * 2, 0.06), measured_safe_usd=safe,
                            next_rung_usd=safe * 2)
    return token


def _result(tokens: list[TokenReport]) -> RunResult:
    ledger = Ledger()
    for token in tokens:
        enrich(token)
        slug = token.token.slug
        rows = ((f"liq.{slug}", token.reported_liquidity_usd, "USD"),
                (f"cash.{slug}", token.cash_liquidity_usd, "USD"),
                (f"vol.{slug}", token.volume_24h_usd, "USD"),
                (f"depth.{slug}", token.depth.depth_usd if token.depth else None, "USD"))
        for key, value, unit in rows:
            ledger.add(key=key, label=key, value=value, unit=unit, source="test",
                       endpoint="e", fetched_at=STAMP)
    agg = aggregate(tokens)
    report = MarketReport(generated_at=STAMP, mode="offline", target_impact=0.05,
                          ladder=(1_000, 10_000), tokens=tokens, aggregate=agg,
                          sources=[], headline=headline(agg, 0.05))
    return RunResult(report=report, ledger=ledger)


def _desk_row(text: str, symbol: str) -> str:
    return next(line for line in text.splitlines() if line.startswith(f"| **{symbol}**"))


def _cli_summary(result: RunResult) -> str:
    from soundings.cli import _print_summary

    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        _print_summary(result)
    return buffer.getvalue()


# --------------------------------------------------------------------------- #
# Z1 — a complete list with no cash pool is a measured $0, not an unknown.
# --------------------------------------------------------------------------- #
class MeasuredZeroTests(unittest.TestCase):
    def _fixtures(self) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        return fixtures_copy(Path(tmp.name))

    def _solve_only_off_quote(self) -> Path:
        """Solve's list read to its end (one short page) with no cash-quoted pool."""
        fixtures = self._fixtures()
        path = fixtures / "gt.token_pools.solve.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        for row in payload["body"]["data"]:
            row["relationships"]["quote_token"]["data"]["id"] = f"solana_{OTHER}"
        path.write_text(json.dumps(payload), encoding="utf-8")
        return fixtures

    def test_a_complete_list_with_no_cash_pool_is_a_measured_zero(self):
        result = build_report(Settings(mode="offline", fixture_dir=self._solve_only_off_quote()),
                              symbols=["Solve"])
        solve = result.report.tokens[0]
        self.assertTrue(solve.pools_complete)
        self.assertEqual(solve.cash_liquidity_usd, 0.0)
        self.assertEqual(solve.off_quote_usd, solve.reported_liquidity_usd)
        payload = json.loads(render_json(result))["tokens"][0]
        self.assertEqual(payload["cash_liquidity_usd"], 0.0)
        self.assertIsNotNone(payload["off_quote_usd"])
        note = result.ledger.entries["cash.solve"].note
        self.assertIn("measured zero", note)
        self.assertNotIn("unknown (not zero)", note)
        #: Dividing by that zero is undefined, so no ratio is claimed.
        self.assertIsNone(solve.depth_yield)

    def test_that_zero_is_not_called_unreadable(self):
        result = build_report(Settings(mode="offline", fixture_dir=self._solve_only_off_quote()),
                              symbols=["Solve"])
        text = render_markdown(result)
        self.assertNotIn("not readable this run", text)
        self.assertNotIn("had no measurable cash-quoted TVL", text)
        self.assertIn("a measured $0", text)
        self.assertIn("no depth-yield ratio is claimed", text)
        row = _desk_row(text, "Solve")
        cells = [cell.strip() for cell in row.split("|")]
        #: Token | reported | cash-quoted | ... — the cash cell is the third.
        self.assertTrue(cells[3].startswith("$0"), row)
        #: The look-alike finding survives: the whole TVL is off-quote.
        self.assertIn("‡", row)

    def test_an_unread_page_still_makes_cash_unknown(self):
        fixtures = self._fixtures()
        path = fixtures / "gt.token_pools.stonk.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        #: Page 1 is full (20 pools), so the list is not complete until page 2 —
        #: which is not recorded.  Every pool read quotes another token.
        self.assertEqual(len(payload["body"]["data"]), 20)
        for row in payload["body"]["data"]:
            row["relationships"]["quote_token"]["data"]["id"] = f"solana_{OTHER}"
        path.write_text(json.dumps(payload), encoding="utf-8")
        result = build_report(Settings(mode="offline", fixture_dir=fixtures), symbols=["STONK"])
        stonk = result.report.tokens[0]
        self.assertFalse(stonk.pools_complete)
        self.assertIsNone(stonk.cash_liquidity_usd)
        note = result.ledger.entries["cash.stonk"].note
        self.assertIn("the list was not read to its end", note)

    def test_a_cash_pool_without_a_reserve_is_still_unknown(self):
        fixtures = self._fixtures()
        path = fixtures / "gt.token_pools.solve.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        #: The pool quotes SOL, so a cash-quoted pool exists — but it reported no
        #: reserve.  That is a missing field, not a measured zero.
        payload["body"]["data"][0]["attributes"].pop("reserve_in_usd", None)
        path.write_text(json.dumps(payload), encoding="utf-8")
        result = build_report(Settings(mode="offline", fixture_dir=fixtures), symbols=["Solve"])
        solve = result.report.tokens[0]
        self.assertIsNone(solve.reported_liquidity_usd)
        self.assertIsNone(solve.cash_liquidity_usd)
        note = result.ledger.entries["cash.solve"].note
        self.assertIn("reported no reserve", note)
        self.assertNotIn("measured zero", note)


# --------------------------------------------------------------------------- #
# Z2 — "no depth" and "nothing readable" are two different gaps.
# --------------------------------------------------------------------------- #
class MissingDepthIsNotUnmeasuredTests(unittest.TestCase):
    def _three(self):
        a = _token("A")
        b = _token("B", cash=0.5, reported=0.5, kind="none")
        c = _token("C", cash=None, reported=None, volume=None, kind="none")
        return _result([a, b, c])

    def test_missing_depth_is_not_called_unmeasured(self):
        text = render_markdown(self._three())
        #: v6.9 (U2): one sentence, and its number is every token without a depth;
        #: the reasons are attached per token inside it.
        self.assertIn("2 of 3 tokens have no exit-depth figure this run: B (its TVL and volume "
                      "are still shown); C (no TVL, volume or exit depth readable this run)", text)
        self.assertNotIn("could not be measured", text)
        #: B's TVL and volume are measured, so its row is not a row of n/a.
        row = _desk_row(text, "B")
        self.assertIn("<$1", row)
        #: With more than one such token the verb and the pronoun are plural.
        many = render_markdown(_result([_token("A"), _token("B", kind="none"),
                                        _token("C", kind="none")]))
        self.assertIn("2 of 3 tokens have no exit-depth figure this run: B, C (their TVL and "
                      "volume are still shown)", many)

    def test_the_ladder_promise_is_scoped_to_tokens_with_a_ladder(self):
        text = render_markdown(self._three())
        self.assertIn("Every token with a measured ladder lists its largest quoted sale inside "
                      "the target under the desk.", text)
        self.assertNotIn("Each token's largest sale", text)
        #: When every token has a depth the stronger sentence is still true.
        full = render_markdown(_result([_token("A"), _token("B")]))
        self.assertIn("Each token's largest sale actually quoted inside the target is listed "
                      "under the desk.", full)
        self.assertNotIn("Every token with a measured ladder", full)


# --------------------------------------------------------------------------- #
# Z3 — an interpolated numerator over a floor denominator has no direction.
# --------------------------------------------------------------------------- #
class RatioDirectionTests(unittest.TestCase):
    def test_an_interpolated_depth_over_a_floor_denominator_has_no_direction(self):
        token = enrich(_token("A", partial=True, kind="interpolated"))
        self.assertEqual(token.depth_yield_bound, "unknown-direction")
        result = _result([_token("A", partial=True, kind="interpolated")])
        text = render_markdown(result)
        self.assertIn("(direction unknown)", _desk_row(text, "A"))
        self.assertNotIn("≤", _desk_row(text, "A"))
        headline_text = headline(aggregate([_token("A", partial=True)]), 0.05)
        self.assertNotIn("can only be lower", headline_text)
        self.assertIn("either side", headline_text)

    def test_a_measured_depth_over_a_floor_is_still_an_upper_bound(self):
        token = enrich(_token("A", partial=True, kind="measured-size"))
        self.assertEqual(token.depth_yield_bound, "upper")
        result = _result([_token("A", partial=True, kind="measured-size")])
        self.assertIn("≤", _desk_row(render_markdown(result), "A"))
        text = headline(aggregate([_token("A", partial=True, kind="measured-size")]), 0.05)
        self.assertIn("can only be lower", text)

    def test_no_generated_sentence_claims_the_true_ratio(self):
        #: The demo's five depths are interpolations; the committed live report
        #: has the same shape.  Neither may claim which side of the printed ratio
        #: the truth is on.
        for text in (render_markdown(demo_result()),
                     (ROOT / "live_output" / "report.md").read_text(encoding="utf-8")):
            self.assertNotIn("true ratio can only be lower", text)
            self.assertNotIn("can only be lower", text)

    def test_the_churn_footnote_names_the_depth_it_divides(self):
        text = render_markdown(_result([_token("A", partial=True)]))
        self.assertIn("an interpolation, not a quoted size", text)
        self.assertIn("the depth itself could be larger or smaller than the interpolation", text)


# --------------------------------------------------------------------------- #
# Z4 — an interpolated size is an estimate, in the same sentence as the number.
# --------------------------------------------------------------------------- #
class EstimatedSizeTests(unittest.TestCase):
    def test_the_headline_calls_the_interpolated_size_an_estimate(self):
        many = headline(aggregate([_token("A"), _token("B")]), 0.05)
        self.assertIn("an estimated $", many)
        self.assertIn("could be sold", many)
        one = headline(aggregate([_token("A")]), 0.05)
        self.assertIn("an estimated $", one)
        self.assertIn("could sell", one)
        #: A headline that mixes in a measured depth still says which figure is
        #: the estimate: the token heading and the ratio clause carry it.
        self.assertNotIn("lets you out with", many)

    def test_the_token_heading_calls_the_size_an_estimate(self):
        text = render_markdown(demo_result(symbols=["Solve"]))
        self.assertIn("### Solve — an estimated $", text)
        self.assertNotIn("lets you out with", text)

    def test_the_median_sentence_names_its_sample(self):
        text = render_markdown(demo_result())
        self.assertIn("median of the 5 tokens with a depth is an estimated $", text)
        two = render_markdown(_result([_token("A"), _token("B", depth_usd=2_000.0)]))
        self.assertIn("median of the 2 tokens with a depth", two)
        one = render_markdown(_result([_token("A")]))
        self.assertIn("median of the 1 token with a depth", one)


# --------------------------------------------------------------------------- #
# Z5 — the citation promise is scoped to the cells that carry a figure.
# --------------------------------------------------------------------------- #
class CitationPromiseTests(unittest.TestCase):
    def test_the_citation_promise_is_scoped_to_cells_with_a_figure(self):
        text = render_markdown(_result([_token("A"), _token("B", kind="none")]))
        preamble = text.split("## Provenance")[1].split("| Ref |")[0]
        self.assertIn("cell that carries a figure", preamble)
        self.assertIn("says why in that token's warnings", preamble)
        self.assertNotIn("Every desk-table cell carries a reference", text)
        #: And the claim that remains is true: the n/a depth cell has no ref.
        row = _desk_row(text, "B")
        self.assertIn("not measured", row)


# --------------------------------------------------------------------------- #
# Z6 — the PNG card explains `§`, and one word is used for a missing depth.
# --------------------------------------------------------------------------- #
class SmallConsistencyTests(unittest.TestCase):
    def test_the_png_card_explains_the_floor_mark(self):
        script = (ROOT / "scripts" / "render_assets.py").read_text(encoding="utf-8")
        self.assertIn("FLOOR_LEGEND", script)
        self.assertTrue((ROOT / "docs" / "assets" / "card.png").exists())
        self.assertTrue((ROOT / "docs" / "assets" / "desk.png").exists())

    def test_the_cli_and_the_page_use_one_word_for_a_missing_depth(self):
        result = _result([_token("A", kind="none")])
        cli = _cli_summary(result)
        self.assertIn("not measured", cli)
        page = render_dashboard(json.loads(render_json(result)))
        self.assertIn("not measured", page)
        #: Neither renderer calls the same gap `n/a` in its depth position.
        row = next(line for line in cli.splitlines() if line.startswith("A "))
        self.assertNotIn("n/a", row.split("$")[0])


if __name__ == "__main__":
    unittest.main()
