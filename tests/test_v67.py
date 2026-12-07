"""The v6.7 round — every item of the W1…W13 fix list, pinned as a test.

The review is `soundings-v67-fixlist.md` (v6.6 → v6.7).  Its groups are numbered
W1…W13 and each class below names the group it closes, so a re-review can jump
from the complaint to the proof and back.

Everything here is offline: reports are built by hand or replayed from a private
copy of the recorded fixture set, never fetched.
"""

from __future__ import annotations

import contextlib
import io
import math
import json
import re
import tempfile
import unittest
from pathlib import Path

from helpers import demo_result

from test_regressions_95 import STAMP, fixtures_copy, set_fixture_status

from soundings.config import Settings
from soundings.depth import depth_at
from soundings.format import price_value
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
# Builders — one token, one report, with an evidence row for every desk cell.
# --------------------------------------------------------------------------- #
def _quote(size: float, impact: float = 0.01) -> QuotePoint:
    return QuotePoint(size_usd=size, impact=impact, proceeds_usd=size * (1 - impact),
                      routes=("x",))


def _token(symbol: str = "A", *, cash=100_000.0, reported=100_000.0, volume=1_000.0,
           partial=False, volume_partial=False, kind="measured", depth_usd=10_000.0,
           safe=5_000.0, cash_zero_reason=None) -> TokenReport:
    token = TokenReport(token=TokenRef(symbol=symbol, mint=(symbol.lower() * 32)[:32],
                                       decimals=6, quote_mint=SOL, venue="x"),
                        price_usd=1.0, reported_liquidity_usd=reported,
                        reported_liquidity_basis="test", volume_24h_usd=volume,
                        market_cap_usd=None, supply=None, cash_liquidity_usd=cash,
                        cash_zero_reason=cash_zero_reason,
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


def _card_html(page: str, symbol: str) -> str:
    """The `<article>` for one token, so a check cannot pass on another card."""
    start = page.index(f"<h2>{symbol}</h2>")
    start = page.rindex("<article", 0, start)
    return page[start:page.index("</article>", start)]


def _dl_html(card: str) -> str:
    """Only the definition list: cells, not the note under them."""
    return card[card.index("<dl>"):card.index("</dl>")]


class _Fixtures(unittest.TestCase):
    def fixtures(self) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        return fixtures_copy(Path(tmp.name))


# --------------------------------------------------------------------------- #
# W13 — the page layer: missing-depth summary, the card's method, churn's §.
# --------------------------------------------------------------------------- #
class DashboardGapTests(_Fixtures):
    def test_the_dashboard_reports_depth_only_and_nothing_readable_separately(self):
        result = _result([_token("A"),
                          _token("B", kind="none"),
                          _token("C", cash=None, reported=None, volume=None, kind="none")])
        page = render_dashboard(json.loads(render_json(result)))
        #: v6.9 (U2): the page and the Markdown share one sentence, its number is
        #: every token without a depth, and each token keeps its own reason.
        self.assertIn("2 of 3 tokens have no exit-depth figure this run: B (its TVL and volume "
                      "are still shown); C (no TVL, volume or exit depth readable this run)",
                      page)
        self.assertNotIn("Not measured (shown as n/a", page)

    def test_a_card_for_a_depth_less_token_does_not_describe_an_interpolation(self):
        page = render_dashboard(json.loads(render_json(_result([_token("A", kind="none")]))))
        self.assertNotIn("interpolated between measured quotes", page)
        card = _card_html(page, "A")
        self.assertIn("not measured", card)
        #: v6.7 (W13): a missing ladder is `n/a` in the cells, never an empty one.
        dl = _dl_html(card)
        self.assertNotIn("<dd></dd>", dl)
        self.assertGreaterEqual(dl.count("<dd>n/a</dd>"), 3, dl)

    def test_a_floor_marked_churn_is_not_rounded_up(self):
        #: Live STONK: 23.9011 printed `24× §`, a floor outside its own bound.
        result = _result([_token("A", volume=23_901.1, volume_partial=True,
                                 depth_usd=1_000.0, safe=500.0)])
        self.assertAlmostEqual(result.report.tokens[0].churn, 23.9011, places=4)
        page = render_dashboard(json.loads(render_json(result)))
        self.assertIn("23×", _dl_html(_card_html(page, "A")))
        self.assertNotIn("24×", _dl_html(_card_html(page, "A")))
        cli_row = next(line for line in _cli_summary(result).splitlines()
                       if line.startswith("A "))
        self.assertIn("23x", cli_row)
        self.assertNotIn("24x", cli_row)
        desk = _desk_row(render_markdown(result), "A")
        self.assertIn("23×", desk)
        self.assertNotIn("24×", desk)

    def test_the_page_and_the_markdown_agree_on_floor_marks(self):
        result = _result([_token("A", partial=True, volume_partial=True)])
        page = render_dashboard(json.loads(render_json(result)))
        page_cells = re.findall(r"<dd>(.*?)</dd>", _dl_html(_card_html(page, "A")))
        desk_cells = [cell.strip() for cell in
                      _desk_row(render_markdown(result), "A").strip("|").split("|")]
        cli_cells = next(line for line in _cli_summary(result).splitlines()
                         if line.startswith("A ")).split()
        #: v6.8 (S10): the old test compared *counts* of `§` — a mark on the wrong
        #: cell still passed as long as the total matched.  Each quantity is now
        #: checked in its own position: reported TVL, cash-quoted TVL, 24h volume
        #: and churn carry it; the depth and the yield do not.
        self.assertTrue(page_cells[0].endswith("§"), page_cells)
        self.assertTrue(page_cells[1].endswith("§"), page_cells)
        self.assertFalse(page_cells[3].endswith("§"), page_cells)   # depth yield
        self.assertTrue(page_cells[4].endswith("§"), page_cells)
        self.assertTrue(page_cells[5].endswith("§"), page_cells)
        #: Desk: token, reported, cash, depth, yield, volume, churn, fragility.
        for column in (1, 2, 5, 6):
            self.assertIn("§", desk_cells[column], desk_cells)
        for column in (3, 4, 7):
            self.assertNotIn("§", desk_cells[column], desk_cells)
        #: CLI: the mark follows the figure in its own column — reported, cash,
        #: volume and churn — and no other cell carries one.
        reported_pos = cli_cells.index("$100,000")
        self.assertEqual(cli_cells[reported_pos + 1], "§", cli_cells)
        cash_pos = cli_cells.index("$100,000", reported_pos + 1)
        self.assertEqual(cli_cells[cash_pos + 1], "§", cli_cells)
        volume_pos = cli_cells.index("$1,000")
        self.assertEqual(cli_cells[volume_pos + 1], "§", cli_cells)
        churn_pos = cli_cells.index("0x")
        self.assertEqual(cli_cells[churn_pos + 1], "§", cli_cells)
        self.assertEqual(cli_cells.count("§"), 4, cli_cells)


# --------------------------------------------------------------------------- #
# W1 — a measured $0 gets the reason it actually has.
# --------------------------------------------------------------------------- #
class ZeroReasonTests(_Fixtures):
    def _zero_reserve_list(self) -> Path:
        """Solve's short list: one cash-quoted pool at $0, one look-alike pool."""
        fixtures = self.fixtures()
        path = fixtures / "gt.token_pools.solve.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        rows = payload["body"]["data"]
        cash_row = rows[0]
        cash_row["attributes"]["reserve_in_usd"] = 0.0
        look_alike = json.loads(json.dumps(cash_row))
        look_alike["attributes"]["address"] = "LookAlikePool111111111111111111111111111111"
        look_alike["attributes"]["name"] = "SOLVE / OTHER"
        look_alike["attributes"]["reserve_in_usd"] = 5_000.0
        look_alike["relationships"]["quote_token"]["data"]["id"] = f"solana_{OTHER}"
        payload["body"]["data"] = [cash_row, look_alike]
        path.write_text(json.dumps(payload), encoding="utf-8")
        return fixtures

    def test_a_zero_reserve_cash_pool_is_not_called_an_absent_pool(self):
        result = build_report(Settings(mode="offline", fixture_dir=self._zero_reserve_list()),
                              symbols=["Solve"])
        solve = result.report.tokens[0]
        self.assertTrue(solve.pools_complete)
        self.assertEqual(solve.cash_liquidity_usd, 0.0)
        self.assertEqual(solve.cash_zero_reason, "zero_reserve_cash_pool")
        text = render_markdown(result)
        self.assertIn("report a $0 reserve", text)
        self.assertNotIn("no pool in it is quoted", text)
        self.assertIn("a measured $0", text)

    def test_the_zero_headline_only_claims_completeness_when_known(self):
        #: STONK's page 1 is full, its page 2 is not recorded: the list was not
        #: read to its end, and the one cash-quoted pool in what was read reports
        #: $0.  v6.10 (N1): that is not a measured zero for the token — an unread
        #: page may hold a cash-quoted pool — so the value is unknown and the
        #: headline may not say "read to the end" or call it a measured $0.
        fixtures = self.fixtures()
        path = fixtures / "gt.token_pools.stonk.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        rows = payload["body"]["data"]
        rows[0]["attributes"]["reserve_in_usd"] = 0.0
        for row in rows[1:]:
            row["relationships"]["quote_token"]["data"]["id"] = f"solana_{OTHER}"
        path.write_text(json.dumps(payload), encoding="utf-8")
        result = build_report(Settings(mode="offline", fixture_dir=fixtures),
                              symbols=["STONK"])
        stonk = result.report.tokens[0]
        self.assertFalse(stonk.pools_complete)
        self.assertIsNone(stonk.cash_liquidity_usd)
        self.assertIsNone(stonk.cash_zero_reason)
        self.assertIn("unknown (not zero)", result.ledger.entries["cash.stonk"].note)
        self.assertNotIn("read to the end", result.report.headline)
        self.assertNotIn("measured $0", result.report.headline)

    def test_the_cash_note_explains_a_zero_reserve_pool(self):
        result = build_report(Settings(mode="offline", fixture_dir=self._zero_reserve_list()),
                              symbols=["Solve"])
        note = result.ledger.entries["cash.solve"].note
        self.assertIn("report a $0 reserve", note)
        self.assertIn("measured zero", note)
        self.assertNotIn("no pool in this list is quoted", note)


# --------------------------------------------------------------------------- #
# W2 — an interpolation on a complete denominator has no bound.
# --------------------------------------------------------------------------- #
class BoundIsNotMeasuredTests(unittest.TestCase):
    def test_an_interpolated_ratio_on_a_complete_denominator_has_no_bound(self):
        token = enrich(_token("A", partial=False, kind="interpolated"))
        self.assertIsNone(token.depth_yield_bound)
        payload = json.loads(render_json(_result([_token("A")])))["tokens"][0]
        self.assertIsNone(payload["depth_yield_bound"])

    def test_a_measured_size_still_reports_upper_over_a_floor(self):
        token = enrich(_token("A", partial=True, kind="measured-size"))
        self.assertEqual(token.depth_yield_bound, "upper")

    def test_no_token_ships_the_word_measured_as_a_bound(self):
        allowed = {None, "upper", "lower", "estimate", "unknown-direction"}
        for path in (ROOT / "demo_output" / "report.json",
                     ROOT / "live_output" / "report.json"):
            payload = json.loads(path.read_text(encoding="utf-8"))
            for token in payload["tokens"]:
                self.assertIn(token.get("depth_yield_bound"), allowed, (path.name, token["symbol"]))


# --------------------------------------------------------------------------- #
# W3 — the sentence names the quantity the denominator error moves.
# --------------------------------------------------------------------------- #
class TrueRatioTests(unittest.TestCase):
    def test_the_denominator_sentence_names_the_quantity_it_moves(self):
        text = render_markdown(demo_result())
        self.assertIn("the denominator error pushes the true ratio down", text)
        self.assertIn("the true ratio", headline(
            aggregate([_token("A", partial=True)]), 0.05))
        for name in ("README.md", "docs/METHOD.md", "docs/JUDGE_QA.md"):
            document = (ROOT / name).read_text(encoding="utf-8")
            self.assertNotIn("pushes the ratio down", document, name)
            self.assertIn("true ratio", document, name)
        for source in (ROOT / "soundings").glob("*.py"):
            self.assertNotIn("pushes the ratio down", source.read_text(encoding="utf-8"),
                             source.name)


# --------------------------------------------------------------------------- #
# W4 — TVL floors and volume floors are said apart.
# --------------------------------------------------------------------------- #
class SplitFloorTests(unittest.TestCase):
    def test_a_missing_reserve_does_not_make_a_complete_volume_a_floor(self):
        text = headline(aggregate([_token("STONK", partial=True, volume=1_000.0)]), 0.05)
        self.assertIn("The TVL of STONK is a floor", text)
        self.assertNotIn("TVL and volume of", text)

    def test_a_missing_volume_does_not_make_a_complete_tvl_a_floor(self):
        text = headline(aggregate([_token("STONK", volume_partial=True)]), 0.05)
        self.assertIn("The 24h volume of STONK is a floor", text)
        self.assertNotIn("TVL and volume of", text)
        self.assertNotIn("The TVL of", text)


# --------------------------------------------------------------------------- #
# W5 — a failed pool list is not reported as "0 pools".
# --------------------------------------------------------------------------- #
class FailedPoolListTests(_Fixtures):
    def test_a_failed_pool_list_is_not_reported_as_zero_pools(self):
        fixtures = self.fixtures()
        set_fixture_status(fixtures, "gt.token_pools.solve", 429)
        result = build_report(Settings(mode="offline", fixture_dir=fixtures),
                              symbols=["Solve"])
        row = result.ledger.entries["pools.solve"]
        self.assertIsNone(row.value)
        self.assertIn("sighted in the", row.note)
        self.assertIn("sample", row.note)

    def test_a_read_pool_list_still_reports_its_count(self):
        result = build_report(Settings(mode="offline", fixture_dir=self.fixtures()),
                              symbols=["Solve"])
        self.assertEqual(result.ledger.entries["pools.solve"].value, 1)


# --------------------------------------------------------------------------- #
# W6 — "no row for this mint" and "a row without a usable price" are split.
# --------------------------------------------------------------------------- #
class PriceWarningTests(_Fixtures):
    def _without_row(self) -> Path:
        fixtures = self.fixtures()
        path = fixtures / "jup.price.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        payload["body"].pop(next(key for key in payload["body"] if key.startswith("DQp7")), None)
        path.write_text(json.dumps(payload), encoding="utf-8")
        return fixtures

    def test_a_missing_price_row_is_not_called_an_unusable_row(self):
        result = build_report(Settings(mode="offline", fixture_dir=self._without_row()),
                              symbols=["Solve"])
        warnings = " ".join(result.report.tokens[0].warnings)
        self.assertIn("/price/v3 has no row for this mint", warnings)
        self.assertNotIn("without a usable price", warnings)

    def test_an_unusable_price_row_is_named_as_such(self):
        fixtures = self.fixtures()
        path = fixtures / "jup.price.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        key = next(key for key in payload["body"] if key.startswith("DQp7"))
        payload["body"][key]["usdPrice"] = None
        path.write_text(json.dumps(payload), encoding="utf-8")
        result = build_report(Settings(mode="offline", fixture_dir=fixtures),
                              symbols=["Solve"])
        warnings = " ".join(result.report.tokens[0].warnings)
        self.assertIn("/price/v3 returned a row without a usable price", warnings)
        self.assertNotIn("has no row for this mint", warnings)


# --------------------------------------------------------------------------- #
# W7 — the off-quote / cash note points at the quantity that is missing.
# --------------------------------------------------------------------------- #
class MissingQuantityTests(_Fixtures):
    def test_off_quote_unknown_blames_the_reserves_that_are_missing(self):
        #: Complete list, every pool quoted in another token, no reserve at all:
        #: what is missing is the pools' reserves — not "a cash-quoted reserve".
        fixtures = self.fixtures()
        path = fixtures / "gt.token_pools.solve.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        row = payload["body"]["data"][0]
        row["relationships"]["quote_token"]["data"]["id"] = f"solana_{OTHER}"
        row["attributes"].pop("reserve_in_usd", None)
        path.write_text(json.dumps(payload), encoding="utf-8")
        result = build_report(Settings(mode="offline", fixture_dir=fixtures),
                              symbols=["Solve"])
        note = next(item.note for key, item in result.ledger.entries.items()
                    if key == "liq.solve")
        self.assertIn("the pools' reserves were not readable", note)
        self.assertNotIn("no cash-quoted reserve was readable", note)

    def test_a_complete_cash_total_is_not_called_a_floor_for_a_noncash_gap(self):
        #: A look-alike pool without a reserve makes the reported TVL a floor; the
        #: cash-quoted sum (over the cash pool, which did answer) is complete.
        fixtures = self.fixtures()
        path = fixtures / "gt.token_pools.solve.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        rows = payload["body"]["data"]
        look_alike = json.loads(json.dumps(rows[0]))
        look_alike["attributes"]["address"] = "LookAlikePool222222222222222222222222222222"
        look_alike["attributes"].pop("reserve_in_usd", None)
        look_alike["relationships"]["quote_token"]["data"]["id"] = f"solana_{OTHER}"
        payload["body"]["data"] = rows + [look_alike]
        path.write_text(json.dumps(payload), encoding="utf-8")
        result = build_report(Settings(mode="offline", fixture_dir=fixtures),
                              symbols=["Solve"])
        solve = result.report.tokens[0]
        self.assertIsNotNone(solve.cash_liquidity_usd)
        self.assertTrue(solve.reserve_partial)
        note = result.ledger.entries["cash.solve"].note
        self.assertNotIn("a floor", note)


# --------------------------------------------------------------------------- #
# W8 — the churn mark describes its inputs, not its direction.
# --------------------------------------------------------------------------- #
class ChurnMarkTests(unittest.TestCase):
    def test_the_churn_mark_describes_its_inputs_not_its_direction(self):
        result = _result([_token("A", volume_partial=True, kind="interpolated")])
        cli = _cli_summary(result)
        cli_row = next(line for line in cli.splitlines() if line.startswith("A "))
        desk = _desk_row(render_markdown(result), "A")
        #: v6.8 (S10): the old assertion built an empty list and compared it with
        #: `["§"]`, so it passed on every output — and would have failed on a
        #: correct `10x§`.  The churn cell is now pinned where it is: the number,
        #: then the mark as its own cell, in the last column.
        cells = cli_row.split()
        churn = f"{math.floor(result.report.tokens[0].churn):,.0f}x"
        self.assertIn(churn, cells, cli_row)
        self.assertEqual(cells[cells.index(churn) + 1], "§", cli_row)
        self.assertEqual(cells.index(churn), len(cells) - 2, cli_row)
        #: Both interfaces mark the churn's volume input, in the same cell.
        self.assertEqual(cli_row, cli_row.rstrip())  # no trailing cell
        self.assertEqual(desk.count("§"), 2, desk)  # volume and churn
        self.assertIn("floor input", cli)
        self.assertIn("its volume input is a floor", render_markdown(result))

    def test_the_churn_assertion_notices_a_rounded_up_cell(self):
        """The repaired W8 assertion must be able to fail.

        `:,.0f` rounds 23.9011 to `24x`, a floor printed outside its own bound.
        The check below is the same one as above, run against that rendering, so
        the test proves it is not vacuous (v6.8, S10).
        """
        result = _result([_token("A", volume=23_901.1, volume_partial=True,
                                 depth_usd=1_000.0, safe=500.0)])
        cells = next(line for line in _cli_summary(result).splitlines()
                     if line.startswith("A ")).split()
        self.assertIn("23x", cells)
        self.assertNotIn("24x", cells)
        self.assertEqual(cells[cells.index("23x") + 1], "§")


# --------------------------------------------------------------------------- #
# W9 — judge-facing copy: the count, the internal ids, the captions.
# --------------------------------------------------------------------------- #
class JudgeFacingCopyTests(unittest.TestCase):
    def test_the_counter_audit_count_matches_its_rows(self):
        text = (ROOT / "submission" / "long-tail-analytics.md").read_text(encoding="utf-8")
        section = text.split("## 5. Counter-audit")[1].split("\n## ")[0]
        self.assertIn("the seven ways this could be wrong", section)
        self.assertNotIn("six ways", text)
        rows = [line for line in section.splitlines()
                if line.startswith("|") and not line.startswith("|---")
                and "Risk" not in line]
        self.assertEqual(len(rows), 7, rows)

    def test_no_internal_review_id_in_judge_facing_files(self):
        files = [ROOT / "README.md", ROOT / "docs" / "JUDGE_QA.md", ROOT / "docs" / "DEPLOY.md"]
        files += sorted((ROOT / "submission").glob("*.md"))
        for path in files:
            text = path.read_text(encoding="utf-8")
            self.assertIsNone(re.search(r"S-P\d", text), path.name)
            self.assertIsNone(re.search(r"v6\.\d, [A-Z]\d", text), path.name)

    def test_the_caption_calls_the_depth_an_estimate(self):
        #: Y0, 2026-12-07: the caption quotes the mint-box measurement captured
        #: on the 0.6.10 deployment (docs/assets/live-scan.png), so the pinned
        #: figure is that capture's, not the older 0.6.3-era one.
        text = (ROOT / "submission" / "long-tail-analytics.md").read_text(encoding="utf-8")
        self.assertIn("An estimated $90,401 of exit depth", text)
        self.assertIn("an estimated $78,165 at ≤5% price impact", text)
        self.assertIn("97.2% of the TVL its read pools report", text)
        self.assertNotIn("Measured depth:", text)
        self.assertIn("from one page load", text)


# --------------------------------------------------------------------------- #
# W10 — the `measured` depth is documented as a hand-built crossing only.
# --------------------------------------------------------------------------- #
class MeasuredDepthDocumentationTests(unittest.TestCase):
    def test_the_upper_bound_path_is_only_documented_for_a_hand_built_crossing(self):
        method = (ROOT / "docs" / "METHOD.md").read_text(encoding="utf-8")
        text = " ".join(method.split())
        self.assertIn("A live ladder does not produce that kind", text)
        self.assertIn("`depth_at()` returns an interpolation between two quotes", text)
        kinds = set()
        rungs = [_quote(1_000, 0.01), _quote(10_000, 0.09)]
        kinds.add(depth_at(rungs, 0.05).kind)          # interpolated
        kinds.add(depth_at(rungs, 0.005).kind)         # below the first rung: estimate
        kinds.add(depth_at(rungs, 0.5).kind)           # above the last rung: lower bound
        self.assertEqual(kinds, {"interpolated", "estimate", "lower-bound"})
        self.assertNotIn("measured", kinds)


# --------------------------------------------------------------------------- #
# W11 — the attribution names what ran, and a price keeps its digits.
# --------------------------------------------------------------------------- #
class AttributionTests(unittest.TestCase):
    def test_the_attribution_names_the_source_the_run_actually_used(self):
        text = render_markdown(demo_result())
        section = text.split("## Attribution")[1]
        self.assertIn("CoinGecko** when a key answers, otherwise **GeckoTerminal", section)
        self.assertIn("Price fallbacks and routing: **Jupiter**", section)
        self.assertNotIn("Price, market-cap and pool data: **CoinGecko API**", section)

    def test_the_provenance_price_keeps_its_significant_digits(self):
        result = demo_result()
        text = render_markdown(result)
        price_rows = [item for item in result.ledger.entries.values()
                      if item.key.startswith("price.") and item.value is not None
                      and 0 < item.value < 1]
        self.assertTrue(price_rows, "the demo has a sub-dollar price to check")
        for item in price_rows:
            line = next(line for line in text.splitlines()
                        if line.startswith(f"| {result.ledger.ref(item.key)} |"))
            self.assertNotIn("<$1", line)
            #: v6.8 (S10): the expected cell is the formatter's own output, not a
            #: search for `$0.` or `e-` — the old check passed for `$0.0` too.
            cell = [part.strip() for part in line.strip("|").split("|")][1]
            self.assertEqual(cell, price_value(item.value), (item.key, line))
            self.assertIn(str(item.value)[:4], cell)


# --------------------------------------------------------------------------- #
# W12 — the single-token headline does not repeat its figure.
# --------------------------------------------------------------------------- #
class SingleTokenHeadlineTests(unittest.TestCase):
    def test_the_single_token_headline_does_not_repeat_its_figure(self):
        text = headline(aggregate([_token("A")]), 0.05)
        self.assertNotIn("exit-depth figure is", text)
        self.assertEqual(text.count("$10,000"), 1, text)
        self.assertIn("an estimated $10,000 of its $100,000 cash-quoted liquidity", text)


if __name__ == "__main__":
    unittest.main()
