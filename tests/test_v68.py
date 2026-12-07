"""The v6.8 round — every item of the S1…S13 fix list, pinned as a test.

The review is ``soundings-v68-fixlist.md`` (v6.7 → v6.8).  Each class names the
item it closes, so a re-review can jump from the complaint to the proof and back.

Everything is offline: reports are built by hand or replayed from a private copy
of the recorded fixture set, never fetched.
"""

from __future__ import annotations

import contextlib
import io
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

from helpers import demo_result

from test_regressions_95 import STAMP, fixtures_copy, set_fixture_status

from soundings.config import Settings
from soundings.format import price_value
from soundings.metrics import aggregate, enrich, headline
from soundings.models import Depth, MarketReport, QuotePoint, TokenRef, TokenReport
from soundings.pipeline import RunResult, _collect_warnings, build_report
from soundings.provenance import Ledger

try:  # one test imports scripts/render_assets.py, which draws with Pillow
    import PIL  # noqa: F401
    HAS_PIL = True
except ImportError:  # the suite stays standard-library only without it
    HAS_PIL = False

from soundings.report import card_cash_basis_text, render_card_svg, render_json, render_markdown
from soundings.web import render_dashboard

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "scripts") not in sys.path:
    #: ``render_assets.py`` is a script, not a package module; its title helper is
    #: imported here so the drawn PNG's title is checked by its own function.
    sys.path.insert(0, str(ROOT / "scripts"))
SOL = "So11111111111111111111111111111111111111112"
USDC = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"
#: A well-formed mint that is not SOL, USDC or USDT: the look-alike side.
OTHER = "B31XHbSzdex5vTMC9AVNLBq8kjk5bPbPZAkgzUEz6Cf9"


# --------------------------------------------------------------------------- #
# Builders — one token, one report, with an evidence row for every desk cell.
# --------------------------------------------------------------------------- #
def _quote(size: float, impact: float = 0.01) -> QuotePoint:
    return QuotePoint(size_usd=size, impact=impact, proceeds_usd=size * (1 - impact),
                      routes=("x",))


def _token(symbol: str = "A", *, cash=100_000.0, reported=100_000.0, volume=1_000.0,
           partial=False, volume_partial=False, kind="interpolated",
           depth_usd=10_000.0, safe=5_000.0) -> TokenReport:
    token = TokenReport(token=TokenRef(symbol=symbol, mint=(symbol.lower() * 32)[:32],
                                       decimals=6, quote_mint=SOL, venue="x"),
                        price_usd=1.0, reported_liquidity_usd=reported,
                        reported_liquidity_basis="test", volume_24h_usd=volume,
                        market_cap_usd=None, supply=None, cash_liquidity_usd=cash,
                        quotes=[_quote(1_000), _quote(10_000, 0.06)],
                        liquidity_partial=partial, reserve_partial=partial,
                        volume_partial=volume_partial,
                        pools_complete=not partial, pools_pages_read=1)
    if kind == "lower-bound":
        token.depth = Depth(0.05, depth_usd, "above-ladder", _quote(safe), None,
                            measured_safe_usd=safe, next_rung_usd=safe * 2)
    elif kind == "estimate":
        token.depth = Depth(0.05, depth_usd, "estimated-below", None, _quote(safe, 0.06),
                            measured_safe_usd=None, next_rung_usd=safe * 2)
    elif kind == "none":
        token.depth = None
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
        rows = ((f"pools.{slug}", 1, "pools"),
                (f"price.{slug}", 0.0638587, "USD"),
                (f"liq.{slug}", token.reported_liquidity_usd, "USD"),
                (f"cash.{slug}", token.cash_liquidity_usd, "USD"),
                (f"vol.{slug}", token.volume_24h_usd, "USD"),
                (f"depth.{slug}", token.depth.depth_usd if token.depth else None, "USD"))
        token.evidence = {}
        for key, value, unit in rows:
            ref = ledger.add(key=key, label=key, value=value, unit=unit, source="test",
                             endpoint="e", fetched_at=STAMP)
            token.evidence[key.split(".")[0]] = ref.key
        token.evidence["liquidity"] = token.evidence.pop("liq")
        token.evidence["volume"] = token.evidence.pop("vol")
    agg = aggregate(tokens)
    report = MarketReport(generated_at=STAMP, mode="offline", target_impact=0.05,
                          ladder=(1_000, 10_000), tokens=tokens, aggregate=agg,
                          sources=[], headline=headline(agg, 0.05))
    return RunResult(report=report, ledger=ledger)


def _cli_summary(result: RunResult) -> str:
    from soundings.cli import _print_summary

    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        _print_summary(result)
    return buffer.getvalue()


def _desk_row(text: str, symbol: str) -> str:
    return next(line for line in text.splitlines() if line.startswith(f"| **{symbol}**"))


def _card_html(page: str, symbol: str) -> str:
    start = page.index(f"<h2>{symbol}</h2>")
    start = page.rindex("<article", 0, start)
    return page[start:page.index("</article>", start)]


class _Fixtures(unittest.TestCase):
    def fixtures(self) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        return fixtures_copy(Path(tmp.name))


def _pool_list(fixtures: Path, cash_rows: list[tuple[float | None, str]],
               other_rows: list[tuple[float | None, str]]) -> Path:
    """Rewrite Solve's pool list as a short page of fabricated rows.

    Each row is a clone of the recorded one, so the parser sees the same field
    set it sees live; only the address, the quote mint and the reserve change.
    """
    path = fixtures / "gt.token_pools.solve.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    template = payload["body"]["data"][0]
    rows = []
    for index, (reserve, quote) in enumerate(cash_rows + other_rows):
        row = json.loads(json.dumps(template))
        row["attributes"]["address"] = f"Pool{index:02d}" + "x" * 38
        row["attributes"]["name"] = f"Solve / {'SOL' if quote == SOL else 'OTHER'}"
        row["relationships"]["quote_token"]["data"]["id"] = f"solana_{quote}"
        if reserve is None:
            row["attributes"].pop("reserve_in_usd", None)
        else:
            row["attributes"]["reserve_in_usd"] = reserve
        rows.append(row)
    payload["body"]["data"] = rows
    path.write_text(json.dumps(payload), encoding="utf-8")
    return fixtures


# --------------------------------------------------------------------------- #
# S1 — a cash pool that answered $0 beside one that reported no reserve is
# unknown, not "a measured zero, not a missing read".
# --------------------------------------------------------------------------- #
class PartialCashPoolTests(_Fixtures):
    def _report(self, cash_rows, other_rows):
        fixtures = _pool_list(self.fixtures(), cash_rows, other_rows)
        return build_report(Settings(mode="offline", fixture_dir=fixtures), symbols=["Solve"])

    def _partial(self):
        #: 19 rows on a short page (so the list is complete), one cash pool at $0,
        #: one cash pool with no reserve field, 17 look-alike pools that answered.
        return self._report([(0.0, SOL), (None, SOL)],
                            [(5_000.0, OTHER)] * 17)

    def test_a_zero_sum_with_an_unread_cash_reserve_is_not_a_measured_zero(self):
        result = self._partial()
        solve = result.report.tokens[0]
        self.assertTrue(solve.pools_complete)
        self.assertIsNone(solve.cash_liquidity_usd)
        self.assertIsNone(solve.cash_zero_reason)
        note = result.ledger.entries["cash.solve"].note
        self.assertNotIn("measured zero, not a missing read", note)
        self.assertIn("unknown (not zero)", note)
        self.assertIn("1 reported no reserve", note)
        #: No other note may call this cash total a floor: it is unknown.
        every_note = " ".join(item.note for item in result.ledger.entries.values())
        self.assertNotIn("cash-quoted TVL is a floor", every_note)
        #: The headline may not count this token among the readable cash TTVLs.
        self.assertIn("not readable", result.report.headline)
        self.assertNotIn("1 of 1 has a readable cash-quoted TVL", result.report.headline)
        #: And the JSON agrees with the note.
        payload = json.loads(render_json(result))
        self.assertIsNone(payload["tokens"][0]["cash_liquidity_usd"])

    def test_a_zero_sum_from_pools_that_all_answered_is_still_a_measured_zero(self):
        result = self._report([(0.0, SOL), (0.0, SOL)], [(5_000.0, OTHER)] * 17)
        solve = result.report.tokens[0]
        self.assertTrue(solve.pools_complete)
        self.assertEqual(solve.cash_liquidity_usd, 0.0)
        self.assertEqual(solve.cash_zero_reason, "zero_reserve_cash_pool")
        note = result.ledger.entries["cash.solve"].note
        self.assertIn("measured zero, not a missing read", note)
        self.assertNotIn("unknown (not zero)", note)
        self.assertIn("report a $0 reserve", render_markdown(result))

    def test_an_unread_cash_reserve_beside_a_readable_one_is_a_floor(self):
        result = self._report([(100.0, SOL), (None, SOL)], [(5_000.0, OTHER)])
        solve = result.report.tokens[0]
        self.assertEqual(solve.cash_liquidity_usd, 100.0)
        note = result.ledger.entries["cash.solve"].note
        self.assertIn("a floor, because a cash-quoted pool reported no reserve", note)
        self.assertNotIn("unknown (not zero)", note)


# --------------------------------------------------------------------------- #
# S2 — the two public cards quote one denominator.
# --------------------------------------------------------------------------- #
class CardDenominatorTests(unittest.TestCase):
    def test_the_two_cards_quote_the_same_denominator(self):
        result = demo_result()
        svg = render_card_svg(result.report, result.ledger)
        total = result.report.aggregate.total_basis_with_depth_usd
        sentence = card_cash_basis_text(total, " §" if any(
            t.liquidity_partial for t in result.report.tokens
            if t.depth and t.cash_liquidity_usd is not None) else "")
        self.assertIn("cash-quoted liquidity", sentence)
        self.assertIn(sentence, svg)
        self.assertNotIn("reported liquidity could be sold", svg)
        #: The PNG's sentence is the same function's output (v6.8, S2), not a
        #: second string that can drift.
        script = (ROOT / "scripts" / "render_assets.py").read_text(encoding="utf-8")
        self.assertIn("card_cash_basis_text(", script)
        self.assertNotIn("reported liquidity could be sold", script)
        #: The card says which basis each drawing uses.
        self.assertIn("cash-quoted basis; bars are scaled to reported TVL", svg)

    def test_the_card_headline_denominator_is_the_ratio_denominator(self):
        result = demo_result()
        payload = json.loads(render_json(result))
        svg = render_card_svg(result.report, result.ledger)
        match = re.search(r"of \$([\d,]+)(?: §)? cash-quoted liquidity", svg)
        self.assertIsNotNone(match, svg)
        printed = float(match.group(1).replace(",", ""))
        self.assertEqual(round(printed), round(payload["aggregate"]["total_basis_with_depth_usd"]))
        #: Not the reported TVL — the two numbers are 16× apart on this desk.
        self.assertNotEqual(round(printed),
                            round(payload["aggregate"]["total_reported_liquidity_usd"]))


# --------------------------------------------------------------------------- #
# S3 — nothing calls an interpolated depth "measured".
# --------------------------------------------------------------------------- #
class MeasuredDepthWordingTests(unittest.TestCase):
    def surfaces(self):
        result = demo_result()
        payload = json.loads(render_json(result))
        yield render_markdown(result)
        yield render_json(result)
        yield render_dashboard(payload)
        yield _cli_summary(result)
        yield render_card_svg(result.report, result.ledger)
        for name in ("README.md", "docs/METHOD.md"):
            yield (ROOT / name).read_text(encoding="utf-8")
        for path in sorted((ROOT / "live_output").glob("report.*")):
            yield path.read_text(encoding="utf-8")

    def test_no_interface_calls_an_interpolated_depth_measured(self):
        for text in self.surfaces():
            self.assertNotIn("measured exit depth", text)
            self.assertNotIn("measured exit door", text)

    def test_no_product_file_still_carries_the_phrase(self):
        #: Product and documentation files only — ``tests/`` is allowed to carry
        #: the words as the negative assertion above.
        for pattern in ("soundings/**/*.py", "scripts/*.py"):
            for path in ROOT.glob(pattern):
                text = path.read_text(encoding="utf-8")
                self.assertNotIn("measured exit depth", text, path.name)
                self.assertNotIn("measured exit door", text, path.name)
        for name in ("README.md", "docs/METHOD.md", "submission/long-tail-analytics.md"):
            text = (ROOT / name).read_text(encoding="utf-8")
            self.assertNotIn("measured exit depth", text, name)
            self.assertNotIn("measured exit door", text, name)

    def test_the_json_metric_definition_names_the_interpolation(self):
        result = demo_result()
        definition = json.loads(render_json(result))["aggregate"]["depth_to_cash_yield_definition"]
        self.assertIn("interpolated", definition)
        self.assertIn("exit depth at the target", definition)


# --------------------------------------------------------------------------- #
# S4 — a lower-bound numerator and a median of bounds read as bounds.
# --------------------------------------------------------------------------- #
class BoundPhraseTests(unittest.TestCase):
    def _two(self, kinds=("lower-bound", "lower-bound")):
        return aggregate([enrich(_token("A", kind=kinds[0], depth_usd=15_000.0,
                                        safe=15_000.0)),
                          enrich(_token("B", kind=kinds[1], depth_usd=15_000.0,
                                        safe=15_000.0))])

    def test_a_lower_bound_numerator_never_reads_at_least_an_estimated(self):
        text = headline(self._two(), 0.05)
        self.assertIn("at least $30,000 (a lower bound)", text)
        self.assertNotIn("at least an estimated", text)
        #: And the qualifier's subject and noun agree with the plural sample.
        self.assertIn("The depths for A and B are lower bounds", text)

    def test_the_median_of_lower_bounds_is_at_least(self):
        text = headline(self._two(), 0.05)
        self.assertIn("median of the 2 tokens with a depth is at least $15,000", text)
        self.assertNotIn("is an estimated $15,000", text)

    def test_a_mixed_numerator_still_says_estimated(self):
        text = headline(self._two(("lower-bound", "interpolated")), 0.05)
        self.assertIn("an estimated $30,000", text)
        self.assertNotIn("at least an estimated", text)
        self.assertNotIn("at least $", text)
        #: The desk ratio is not a one-ended bound either when the sum mixes kinds.
        self.assertNotIn("at least 15.0%", text)


# --------------------------------------------------------------------------- #
# The headline's rarer branches, exercised so a desk with no ordinary token still
# has a sentence (behaviour that predates this round, not new code).
# --------------------------------------------------------------------------- #
class HeadlineEdgeTests(unittest.TestCase):
    def test_a_near_empty_desk_is_a_measurement_not_a_gap(self):
        text = headline(aggregate([enrich(_token("A", cash=0.2, reported=0.2)),
                                   enrich(_token("B", cash=0.2, reported=0.2))]), 0.05)
        self.assertIn("hold less than $1 of it", text)
        self.assertIn("A near-empty pool is a measurement, not a missing one", text)

    def test_a_zero_desk_names_both_reasons_when_both_occur(self):
        first = enrich(_token("A", cash=0.0, reported=1_000.0))
        first.cash_zero_reason = "zero_reserve_cash_pool"
        second = enrich(_token("B", cash=0.0, reported=1_000.0))
        second.cash_zero_reason = "no_cash_pool"
        text = headline(aggregate([first, second]), 0.05)
        self.assertIn("report a $0 reserve where one exists, and no pool in the rest is quoted",
                      text)

    def test_a_depthless_threshold_still_names_the_interpolation(self):
        from soundings.metrics import depth_claim

        self.assertEqual(depth_claim(None, 0.05),
                         "a price impact of ≤5% (interpolated between measured quotes)")


# --------------------------------------------------------------------------- #
# Two pool-list answers with nothing in them, and the dashboard's position cell —
# behaviour that predates this round and had no test.
# --------------------------------------------------------------------------- #
class EmptyAndPositionTests(_Fixtures):
    def test_a_pool_list_that_answered_empty_says_what_happened(self):
        fixtures = self.fixtures()
        path = fixtures / "gt.token_pools.solve.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        payload["body"]["data"] = []
        path.write_text(json.dumps(payload), encoding="utf-8")
        result = build_report(Settings(mode="offline", fixture_dir=fixtures),
                              symbols=["Solve"])
        self.assertIn("the token's pool list came back empty",
                      result.ledger.entries["pools.solve"].note)
        self.assertIsNone(result.report.tokens[0].reported_liquidity_usd)

    def test_a_pool_list_that_was_never_recorded_says_that_instead(self):
        fixtures = self.fixtures()
        (fixtures / "gt.token_pools.solve.json").unlink()
        result = build_report(Settings(mode="offline", fixture_dir=fixtures),
                              symbols=["Solve"])
        #: A fixture set that never recorded the request is a gap with a name, not
        #: a silent zero.
        self.assertIn("no pool list could be read",
                      result.ledger.entries["pools.solve"].note)
        self.assertIn("sighted in the geckoterminal front-page sample",
                      result.ledger.entries["pools.solve"].note)

    def test_the_position_cell_prices_the_exit_and_marks_an_extrapolation(self):
        from helpers import offline_settings

        inside = json.loads(render_json(build_report(offline_settings(), symbols=["Buffett"],
                                                     position_usd=1_000.0)))
        page = render_dashboard(inside)
        self.assertIn("exit $1,000", _card_html(page, "Buffett"))
        self.assertNotIn("extrapolated beyond the ladder", _card_html(page, "Buffett"))
        beyond = json.loads(render_json(build_report(offline_settings(), symbols=["Buffett"],
                                                     position_usd=10_000_000.0)))
        page = render_dashboard(beyond)
        self.assertIn("extrapolated beyond the ladder", _card_html(page, "Buffett"))


# --------------------------------------------------------------------------- #
# S5 — the submission and the video script quote the desk's churn.
# --------------------------------------------------------------------------- #
class SubmissionChurnTests(unittest.TestCase):
    def test_the_submission_churn_matches_the_desk(self):
        desk = _desk_row(render_markdown(demo_result()), "Buffett")
        cell = next(part.strip() for part in desk.split("|") if part.strip().startswith("9,"))
        self.assertEqual(cell, "9,769× [E42][E30]")
        for name in ("submission/long-tail-analytics.md", "scripts/make_demo_video.py"):
            text = (ROOT / name).read_text(encoding="utf-8")
            self.assertIn("9,769", text, name)
            self.assertNotIn("9,770", text, name)


# --------------------------------------------------------------------------- #
# S6 — the README does not state an interpolated size as a quoted threshold.
# --------------------------------------------------------------------------- #
class ReadmeClaimTests(unittest.TestCase):
    def test_the_readme_does_not_state_an_interpolated_size_as_a_quoted_threshold(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("a $2,060 sale is where", text)
        self.assertIn("interpolated size at which", text)

    def test_the_readme_range_names_its_subset(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        line = next(line for line in text.splitlines() if "$2,060–$4,400" in line)
        self.assertIn("three of the five", line)
        self.assertNotIn("busiest tokens absorb", line)


# --------------------------------------------------------------------------- #
# S7 — the page's evidence table and caveat follow the card.
# --------------------------------------------------------------------------- #
class PageAgreesWithCardTests(unittest.TestCase):
    def test_the_page_evidence_table_carries_the_floor_mark(self):
        result = _result([_token("A", partial=True, volume_partial=True)])
        page = render_dashboard(json.loads(render_json(result)))
        card = _card_html(page, "A")
        table = card[card.index("Evidence behind this card"):]
        self.assertIn("<td>$100,000 §</td>", table)
        self.assertIn("<td>$1,000 §</td>", table)
        #: The price a ladder was sized from keeps its significant digits here too.
        self.assertIn(f"<td>{price_value(0.0638587)}</td>", table)
        self.assertNotIn("<td>&lt;$1</td>", table)

    def test_the_concentration_warning_names_the_pools_it_read(self):
        token = _token("STONK", reported=122_650_000.0, cash=1_890_000.0, partial=True)
        token.top_pool_share = 0.972
        token.pool_count = 20
        token.pools_complete = False
        warnings = " ".join(_collect_warnings([token], None))
        self.assertIn("one pool carries 97.2% (pools read) of the reported TVL across 20 pools",
                      warnings)

    def test_the_page_and_the_card_agree_on_the_share(self):
        token = _token("STONK", reported=122_650_000.0, cash=1_890_000.0, partial=True)
        token.top_pool_share = 0.972
        token.pool_count = 20
        token.pools_complete = False
        result = _result([token])
        page = render_dashboard(json.loads(render_json(result)))
        self.assertIn("top pool 97.2% (pools read)", _card_html(page, "STONK"))
        self.assertIn("97.2% (pools read)", " ".join(_collect_warnings([token], None)))


# --------------------------------------------------------------------------- #
# S8 — the ladder image's title carries the depth kind.
# --------------------------------------------------------------------------- #
class LadderTitleTests(unittest.TestCase):
    def _title(self, kind: str, depth: float = 2_060.4):
        from render_assets import ladder_title

        return ladder_title({"symbol": "Buffett", "depth": {"kind": kind, "depth_usd": depth}})

    def test_the_ladder_image_title_carries_the_depth_kind(self):
        if not HAS_PIL:
            self.skipTest("Pillow is not installed: scripts/render_assets.py cannot be imported")
        self.assertEqual(self._title("interpolated"),
                         "Buffett — estimated $2,060 at a price impact of ≤5%")
        self.assertEqual(self._title("estimate", 4_400.0),
                         "Buffett — estimated $4,400 at a price impact of ≤5%")
        #: A lower bound is truncated, never rounded up.
        self.assertEqual(self._title("lower-bound", 30_000.9),
                         "Buffett — at least $30,000 at a price impact of ≤5%")
        self.assertEqual(self._title("measured", 90_400.66),
                         "Buffett — $90,401 at a price impact of ≤5%")

    def test_the_ladder_subtitle_names_the_quotes_not_a_measurement(self):
        script = (ROOT / "scripts" / "render_assets.py").read_text(encoding="utf-8")
        self.assertIn("estimated from Jupiter quotes on Solana", script)
        self.assertNotIn("measured on Solana", script)


# --------------------------------------------------------------------------- #
# S9 — the JSON names what its directionless list is.
# --------------------------------------------------------------------------- #
class DirectionlessListTests(unittest.TestCase):
    def test_the_directionless_list_is_not_the_unknown_direction_cells(self):
        payload = json.loads(render_json(demo_result()))
        aggregate_row = payload["aggregate"]
        listed = aggregate_row["yield_without_direction_symbols"]
        self.assertNotIn("unknown_yield_symbols", aggregate_row)
        for token in payload["tokens"]:
            bound = token["depth_yield_bound"]
            if bound == "unknown-direction":
                self.assertIn(token["symbol"], listed)
            if token["symbol"] in listed:
                #: The list is the whole directionless intersection: a floor
                #: denominator with a non-measured numerator.  A token in it may
                #: carry no bound at all (`null`) when its own denominator is
                #: complete, which is why the two lists were never the same.
                self.assertIn(bound, ("unknown-direction", None), token["symbol"])
        #: Both states are written down, in the JSON and in the README.
        method = aggregate_row["yield_without_direction_method"]
        self.assertIn("null", method)
        self.assertIn("unknown-direction", method)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for word in ("`upper`", "`lower`", "`estimate`", "`unknown-direction`", "`null`"):
            self.assertIn(word, readme)
        self.assertIn("yield_without_direction_symbols", readme)

    def test_the_deprecated_attribute_still_answers(self):
        agg = aggregate([enrich(_token("A", partial=True))])
        self.assertEqual(agg.unknown_yield_symbols, agg.yield_without_direction_symbols)


# --------------------------------------------------------------------------- #
# S10 — the repaired assertions (their fixtures live in test_v67.py too).
# --------------------------------------------------------------------------- #
class RepairedAssertionTests(unittest.TestCase):
    def test_the_churn_assertion_is_not_vacuous(self):
        result = _result([_token("A", volume=23_901.1, volume_partial=True,
                                 depth_usd=1_000.0, safe=500.0)])
        cells = next(line for line in _cli_summary(result).splitlines()
                     if line.startswith("A ")).split()
        #: 23.9011 is truncated to 23x; the mark is the cell after it.  A
        #: rounded-up `24x` — the defect the assertion exists to catch — fails
        #: both checks.
        self.assertIn("23x", cells)
        self.assertNotIn("24x", cells)
        self.assertEqual(cells[cells.index("23x") + 1], "§")


# --------------------------------------------------------------------------- #
# S11 — METHOD quotes the headline it prints.
# --------------------------------------------------------------------------- #
class MethodQuotesTheHeadlineTests(unittest.TestCase):
    def test_the_spec_quotes_the_headline_it_prints(self):
        method = (ROOT / "docs" / "METHOD.md").read_text(encoding="utf-8")
        self.assertIn("C of N tokens have a readable cash-quoted TVL", method)
        self.assertNotIn("measured cash-quoted TVL", method)
        #: The multi-token branch is where the spec's phrase is actually printed.
        text = headline(aggregate([enrich(_token("A")), enrich(_token("B"))]), 0.05)
        self.assertIn("2 of 2 tokens have a readable cash-quoted TVL", text)
        self.assertNotIn("measured cash-quoted TVL", text)


# --------------------------------------------------------------------------- #
# S12 — a failed pool list keeps its own request's timestamp.
# --------------------------------------------------------------------------- #
class FailedListTimestampTests(_Fixtures):
    def test_a_failed_pool_list_keeps_its_own_timestamp(self):
        fixtures = self.fixtures()
        own = json.loads((fixtures / "gt.token_pools.solve.json").read_text(
            encoding="utf-8"))["meta"]["fetched_at"]
        universe = json.loads((fixtures / "gt.pools.page1.json").read_text(
            encoding="utf-8"))["meta"]["fetched_at"]
        self.assertNotEqual(own, universe)
        set_fixture_status(fixtures, "gt.token_pools.solve", 429)
        result = build_report(Settings(mode="offline", fixture_dir=fixtures),
                              symbols=["Solve"])
        row = result.ledger.entries["pools.solve"]
        self.assertIsNone(row.value)
        self.assertEqual(row.fetched_at, own)
        self.assertNotEqual(row.fetched_at, universe)


# --------------------------------------------------------------------------- #
# S13 — an off-quote total with a missing reserve is a floor.
# --------------------------------------------------------------------------- #
class OffQuoteFloorTests(_Fixtures):
    def test_an_off_quote_total_with_a_missing_reserve_is_marked(self):
        fixtures = _pool_list(self.fixtures(), [(100.0, SOL)],
                              [(121_284_263.0, OTHER), (None, OTHER)])
        result = build_report(Settings(mode="offline", fixture_dir=fixtures),
                              symbols=["Solve"])
        solve = result.report.tokens[0]
        self.assertTrue(solve.pools_complete)
        self.assertEqual(solve.cash_liquidity_usd, 100.0)
        note = result.ledger.entries["liq.solve"].note
        self.assertIn("pools quoted in another token hold $121,284,263 §", note)

    def test_a_fully_read_off_quote_total_carries_no_mark(self):
        fixtures = _pool_list(self.fixtures(), [(100.0, SOL)], [(121_284_263.0, OTHER)])
        result = build_report(Settings(mode="offline", fixture_dir=fixtures),
                              symbols=["Solve"])
        note = result.ledger.entries["liq.solve"].note
        self.assertIn("pools quoted in another token hold $121,284,263", note)
        self.assertNotIn("$121,284,263 §", note)


if __name__ == "__main__":
    unittest.main()
