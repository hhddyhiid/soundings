"""The v6.5 round — every item of the Y1…Y8 fix list, pinned as a test.

The review is `1-soundings-v65-fixlist.md` (v6.4 → v6.5), written after an
independent re-test and a fifteen-part blind read of the v6.4 tarball.  Its
groups are numbered Y0…Y8 plus a block of minor items; Y0 (deploy, re-capture
the screenshots, re-record the video, fix the three numbers in the entry copy)
belongs to the operator, so this file pins Y1…Y8 and the minor items only.

Everything here is offline: the reports are built by hand or replayed from the
recorded fixture set, never fetched.
"""

from __future__ import annotations

import contextlib
import io
import re
import unittest
from pathlib import Path

from helpers import demo_result

from soundings import __version__
from soundings.metrics import aggregate, enrich, headline
from soundings.models import Depth, MarketReport, QuotePoint, TokenRef, TokenReport
from soundings.pipeline import RunResult
from soundings.provenance import Ledger
from soundings.report import card_cash_basis_text, render_card_svg, render_markdown

ROOT = Path(__file__).resolve().parent.parent
SOL = "So11111111111111111111111111111111111111112"
STAMP = "2026-12-06T12:00:00Z"


# --------------------------------------------------------------------------- #
# Builders: a token, and a report around it, with an evidence row for every cell
# (including one row per ladder rung, so the ladder's citations can be checked).
# --------------------------------------------------------------------------- #
def _quote(size: float, impact: float, evidence: str = "") -> QuotePoint:
    return QuotePoint(size_usd=size, impact=impact, proceeds_usd=size * (1 - impact),
                      routes=("TestPool",), evidence=evidence)


def _token(symbol: str = "A", *, cash=100_000.0, reported=100_000.0, volume=1_000.0,
           partial=False, kind="measured", depth_usd=10_000.0, safe=5_000.0,
           volume_partial=False) -> TokenReport:
    slug = TokenRef(symbol=symbol, mint=(symbol.lower() * 32)[:32], decimals=6,
                    quote_mint=SOL, venue="x")
    quotes = [_quote(1_000, 0.01, f"q.{slug.slug}.1000"),
              _quote(10_000, 0.06, f"q.{slug.slug}.10000")]
    token = TokenReport(token=slug, price_usd=1.0, reported_liquidity_usd=reported,
                        reported_liquidity_basis="test", volume_24h_usd=volume,
                        market_cap_usd=None, supply=None,
                        cash_liquidity_usd=cash, quotes=quotes,
                        liquidity_partial=partial, reserve_partial=partial,
                        volume_partial=volume_partial,
                        pools_complete=True, pools_pages_read=1)
    if kind == "lower-bound":
        token.depth = Depth(0.05, depth_usd, "above-ladder", _quote(safe, 0.02), None,
                            measured_safe_usd=safe, next_rung_usd=safe * 2)
    elif kind == "estimate":
        token.depth = Depth(0.05, depth_usd, "estimated-below", None, _quote(safe, 0.06),
                            measured_safe_usd=None, next_rung_usd=safe * 2)
    elif kind == "none":
        token.depth = None
    else:
        token.depth = Depth(0.05, depth_usd, "interpolated", _quote(safe, 0.02),
                            _quote(safe * 2, 0.06), measured_safe_usd=safe,
                            next_rung_usd=safe * 2)
    return token


def _result(tokens: list[TokenReport]) -> RunResult:
    ledger = Ledger()
    for token in tokens:
        enrich(token, 10_000.0, None)
        slug = token.token.slug
        rows = ((f"liq.{slug}", token.reported_liquidity_usd, "USD"),
                (f"cash.{slug}", token.cash_liquidity_usd, "USD"),
                (f"vol.{slug}", token.volume_24h_usd, "USD"),
                (f"depth.{slug}", token.depth.depth_usd if token.depth else None, "USD"))
        for key, value, unit in rows:
            ledger.add(key=key, label=key, value=value, unit=unit, source="test",
                       endpoint="e", fetched_at=STAMP)
        for quote in token.quotes:
            if quote.evidence:
                ledger.add(key=quote.evidence, label=quote.evidence, value=quote.impact,
                           unit="fraction", source="jupiter",
                           endpoint="https://quote.example/swap", fetched_at=STAMP)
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


# --------------------------------------------------------------------------- #
# Y1 — an interpolated crossing is an estimate, never "can be sold".
# --------------------------------------------------------------------------- #
class NoPromiseOfExecutionTests(unittest.TestCase):
    def test_the_headline_does_not_promise_execution(self):
        """``can be sold`` is a guarantee the interpolation cannot make."""
        many = headline(aggregate([_token("A"), _token("B")]), 0.05)
        self.assertNotIn("can be sold", many)
        self.assertIn("could be sold", many)

        #: The single-token branch is a different sentence; it says it too.
        one = headline(aggregate([_token("A")]), 0.05)
        self.assertNotIn("can be sold", one)
        #: v6.7 (W12): the single-token sentence no longer opens by quoting the
        #: figure a second time ("… is $123,761: that is an estimated $123,761 …").
        self.assertIn("could sell", one)
        self.assertNotIn("exit-depth figure is", one)

    def test_the_card_says_estimated_not_executable(self):
        result = _result([_token("A"), _token("B", partial=True)])
        svg = render_card_svg(result.report, result.ledger)
        self.assertNotIn("can be sold", svg)
        self.assertIn("could be sold", svg)
        self.assertIn("an estimate, not a quote at that size", svg)

    def test_the_repo_copy_does_not_promise_execution(self):
        for name in ("README.md", "docs/METHOD.md", "submission/long-tail-analytics.md"):
            text = (ROOT / name).read_text(encoding="utf-8")
            self.assertNotIn("can be sold", text, name)
        #: METHOD's question and the entry paragraph now ask what *could* be sold.
        self.assertIn("could be sold", (ROOT / "docs" / "METHOD.md").read_text(encoding="utf-8"))
        self.assertIn("could be sold",
                      (ROOT / "submission" / "long-tail-analytics.md").read_text(encoding="utf-8"))

    def test_the_png_card_does_not_promise_execution(self):
        """The README's hero image is drawn by a script; it says it too."""
        script = (ROOT / "scripts" / "render_assets.py").read_text(encoding="utf-8")
        self.assertNotIn("can leave", script)
        #: v6.8 (S2): the PNG's sentence is now the SVG card's sentence, built by
        #: one function, so the script is checked to call it and the sentence is
        #: checked where it lives.
        self.assertIn("card_cash_basis_text", script)
        self.assertIn("could be sold", card_cash_basis_text(8_066_991.0, ""))


# --------------------------------------------------------------------------- #
# Y2 — the provenance promise describes what is actually rendered.
# --------------------------------------------------------------------------- #
class ProvenanceMatchesTheArtefactsTests(unittest.TestCase):
    def test_the_provenance_legend_names_what_is_rendered(self):
        text = render_markdown(_result([_token("A")]))
        self.assertIn("the ladder table under each token", text)
        self.assertNotIn("note of the quote row", text)
        #: The provenance half of the promise is the true half — and as of v6.6
        #: (Z5) it is scoped to the cells that actually carry a figure.
        preamble = text.split("## Provenance")[1].split("| Ref |")[0]
        self.assertIn("desk-table cell that carries a figure", preamble)
        self.assertIn("the ladder table under each token", preamble)

    def test_every_desk_and_ladder_cell_carries_a_reference(self):
        result = _result([_token("A"), _token("B", partial=True)])
        text = render_markdown(result)
        entries = list(result.ledger.entries.values())
        by_ref = {f"[E{index + 1}]": item for index, item in enumerate(entries)}

        desk = text.split("## The desk")[1].split("### Where each")[0]
        for line in desk.splitlines():
            if line.startswith("| **"):
                self.assertRegex(line, r"\[E\d+\]")

        #: Every ladder rung cites the one response its three columns come from,
        #: and that reference resolves to a measured router quote.
        ladder_rows = [line for line in text.splitlines()
                       if line.startswith("| $") and line.count("|") == 5]
        self.assertTrue(ladder_rows)
        for line in ladder_rows:
            ref = re.search(r"\[E(\d+)\]", line)
            self.assertIsNotNone(ref, line)
            item = by_ref[ref.group(0)]
            self.assertEqual(item.unit, "fraction", line)
            self.assertIn("quote", item.endpoint, line)

    def test_the_headline_names_the_rows_its_totals_come_from(self):
        """The one paragraph a judge reads first carried no reference at all."""
        text = render_markdown(_result([_token("A"), _token("B")]))
        head = text.split("## Why this exists")[0]
        self.assertIn("Components of that sentence", head)
        self.assertRegex(head, r"cash-quoted TVL \[E\d+\]")
        self.assertRegex(head, r"exit depth \[E\d+\]")


# --------------------------------------------------------------------------- #
# Y3 — the CLI carries the same `§` the page does.
# --------------------------------------------------------------------------- #
class CliFloorMarkTests(unittest.TestCase):
    def test_the_cli_marks_a_floor_tvl_like_the_page(self):
        floored = _token("STONK", partial=True, volume_partial=True)
        out = _cli_summary(_result([floored]))
        row = next(line for line in out.splitlines() if line.startswith("STONK"))
        #: The four marked figures are reported TVL, cash-quoted TVL, 24h volume
        #: and churn; the terminal used to mark only the churn.
        self.assertEqual(row.count("§"), 4, row)
        self.assertEqual(row.count("$100,000 §"), 2, row)
        self.assertIn("$1,000 §", row)
        self.assertIn("0x §", row)
        #: And the legend that explains the mark is printed with it.
        self.assertIn("§ = floor", out)

    def test_the_cli_and_the_page_agree_on_every_mark(self):
        result = _result([_token("LOW", partial=True, volume_partial=True,
                                 kind="lower-bound")])
        cli_row = next(line for line in _cli_summary(result).splitlines()
                       if line.startswith("LOW"))
        page_row = _desk_row(render_markdown(result), "LOW")
        #: `§` marks a floor cell; `≥` marks a lower-bound depth and its yield.
        for mark in ("§", "≥", "≤", "~"):
            self.assertEqual(cli_row.count(mark), page_row.count(mark), (mark, cli_row, page_row))
        self.assertEqual(cli_row.count("§"), 4, cli_row)
        self.assertIn("≥", cli_row)


# --------------------------------------------------------------------------- #
# Y4 — the drawn card's scale is the one its footnote describes.
# --------------------------------------------------------------------------- #
class DrawnCardScaleTests(unittest.TestCase):
    def test_the_card_images_share_one_scale_rule(self):
        """One scale — the widest **reported** TVL — so no two bars tie at the edge."""
        result = demo_result()
        tokens = [t for t in result.report.tokens if t.reported_liquidity_usd is not None]
        scale = max(t.reported_liquidity_usd for t in tokens)
        widths = {t.token.symbol: 600 * t.reported_liquidity_usd / scale for t in tokens}
        at_the_edge = [symbol for symbol, width in widths.items() if width >= 600]
        self.assertEqual(at_the_edge, ["STONK"], widths)
        self.assertGreater(widths["STONK"], widths["ANT"])

    def test_the_card_footnote_matches_the_scale_it_uses(self):
        script = (ROOT / "scripts" / "render_assets.py").read_text(encoding="utf-8")
        scale_line = next(line for line in script.splitlines()
                          if line.strip().startswith("scale = "))
        self.assertIn("reported_liquidity_usd", scale_line)
        self.assertNotIn("cash_liquidity_usd", scale_line)
        self.assertIn("widest reported TVL", script)
        #: A bar that is cut at the edge is disclosed, never silently clipped.
        self.assertIn("bars longer than the chart are cut at its edge", script)


# --------------------------------------------------------------------------- #
# Y5 — a depth bar cannot leave the SVG canvas.
# --------------------------------------------------------------------------- #
class CardCanvasTests(unittest.TestCase):
    def test_a_depth_above_the_reported_tvl_stays_inside_the_card(self):
        token = _token("DEEP", reported=100_000.0, cash=100_000.0, depth_usd=250_000.0)
        svg = render_card_svg(_result([token]).report, _result([token]).ledger)
        widths = [float(value) for value in
                  re.findall(r'<rect x="200" y="\d+" width="([\d.]+)" height="14" rx="3" '
                             r'class="depth"/>', svg)]
        self.assertEqual(len(widths), 1, svg)
        self.assertLessEqual(widths[0], 620.0)
        self.assertLessEqual(200 + widths[0], 1200)
        self.assertIn("cut at its edge", svg)

    def test_a_normal_card_does_not_claim_a_cut(self):
        result = _result([_token("A", reported=100_000.0, depth_usd=10_000.0)])
        svg = render_card_svg(result.report, result.ledger)
        self.assertNotIn("cut at its edge", svg)


# --------------------------------------------------------------------------- #
# Y6 — the floor sentence agrees with its two subjects.
# --------------------------------------------------------------------------- #
class FloorSentenceGrammarTests(unittest.TestCase):
    def test_the_floor_sentence_agrees_with_its_two_subjects(self):
        #: v6.7 (W4): "TVL and volume" is only said when both are floors; the
        #: tokens here carry both flags, so the two-subject sentence still applies.
        one = headline(aggregate([_token("ANT", partial=True, volume_partial=True)]), 0.05)
        sentence = one.split("The TVL and volume of ")[1].split(".")[0]
        self.assertIn("are floors", sentence)
        self.assertNotIn("is a floor", sentence)
        self.assertTrue(sentence.startswith("ANT are floors"), sentence)

        two = headline(aggregate([_token("ANT", partial=True, volume_partial=True),
                                  _token("STONK", partial=True, volume_partial=True)]),
                       0.05)
        self.assertIn("The TVL and volume of ANT and STONK are floors", two)


# --------------------------------------------------------------------------- #
# Y7 — the Q&A counts the live commands it lists.
# --------------------------------------------------------------------------- #
class JudgeQaCountTests(unittest.TestCase):
    def test_the_judge_qa_counts_its_live_commands(self):
        text = (ROOT / "docs" / "JUDGE_QA.md").read_text(encoding="utf-8")
        commands = [line for line in text.splitlines()
                    if line.strip().startswith("python3 -m soundings") and "--live" in line]
        self.assertEqual(len(commands), 4, commands)
        sentence = next(line for line in text.splitlines() if "`--live` commands" in line)
        self.assertIn("four", sentence)
        self.assertIsNone(re.search(r"\btwo\b", sentence), sentence)


# --------------------------------------------------------------------------- #
# Y8 — the README does not diagnose the market.
# --------------------------------------------------------------------------- #
class ReadmeClaimsTests(unittest.TestCase):
    def test_the_readme_does_not_diagnose_the_pools(self):
        text = " ".join((ROOT / "README.md").read_text(encoding="utf-8").split())
        self.assertNotIn("dead pools", text)
        self.assertIn("every rung answered NO_ROUTES_FOUND", text)
        self.assertIn("not proof the pool is gone", text)

    def test_the_readme_keeps_its_flow_disclaimer_consistent(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        flow = next(line for line in text.splitlines() if "Flow is not identity" in line)
        self.assertIn("do not establish", flow)
        self.assertIn("not a wash-trading verdict", flow)
        #: And no promise that a different split does better than the ladder.
        self.assertNotIn("usually do better", text)
        self.assertIn("not a bound in either direction", text)


# --------------------------------------------------------------------------- #
# The round itself.
# --------------------------------------------------------------------------- #
class VersionTests(unittest.TestCase):
    def test_the_tree_is_the_version_the_report_prints(self):
        self.assertEqual(__version__, "0.6.10")
        text = render_markdown(_result([_token("A")]))
        self.assertIn("Soundings 0.6.10", text)


if __name__ == "__main__":
    unittest.main()
