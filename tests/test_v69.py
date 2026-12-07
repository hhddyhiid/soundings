"""The v6.9 round — U1…U11 of the fix list, pinned as a test.

The list is ``1-soundings-v69-fixlist.md`` (v6.8 → v6.9).  Each class names the
item it closes, so a re-review can jump from the complaint to the proof and back.

Everything here is offline: reports are built by hand or replayed from a private
copy of the recorded fixture set, never fetched.  The one file read from the
tree is the committed live run, because U2 is only visible on it.
"""

from __future__ import annotations

import html
import json
import re
import tempfile
import unittest
from pathlib import Path

from helpers import demo_result

from test_regressions_95 import fixtures_copy

from test_v68 import _pool_list, _quote, _result, _token

from soundings.config import Settings
from soundings.format import FLOOR_LEGEND, bps, pct
from soundings.models import Depth
from soundings.pipeline import build_report
from soundings.report import card_cash_basis_text, render_card_svg, render_json, render_markdown
from soundings.web import render_dashboard

ROOT = Path(__file__).resolve().parent.parent


# --------------------------------------------------------------------------- #
# Reading the two cards back — the SVG's own text, not a re-formatted float.
# --------------------------------------------------------------------------- #
def _card_total(svg: str) -> str:
    """The big figure at the top left, with any ``~``/``≥`` mark removed."""
    text = html.unescape(re.search(r'<text x="60" y="205" class="big">(.*?)</text>', svg).group(1))
    return text.lstrip("~≥")


def _card_sentence(svg: str) -> str:
    """The headline sentence, wherever the layout put it.

    Normally beside the big figure; when a token with a depth is excluded the
    sentence carries its own numerator and sits on its own line at 16px.
    """
    match = re.search(r'<text x="\d+" y="\d+" class="sub"(?: style="[^"]*")?>'
                      r'([^<]*\$[^<]*)</text>', svg)
    if match and "cash-quoted" in match.group(1):
        return html.unescape(match.group(1))
    return html.unescape(
        re.search(r'<text x="250" y="205" class="sub">(.*?)</text>', svg).group(1))


def _figure(text: str) -> float:
    return float(text.replace("$", "").replace(",", ""))


def _card_pair(svg: str) -> tuple[float, float]:
    """The numerator and denominator the card's headline sets against each other.

    With every token in the ratio's intersection the numerator is the big figure
    and the sentence opens ``of $Y``; when a token with a depth is excluded the
    sentence carries its own ``$X of $Y``.
    """
    sentence = _card_sentence(svg)
    pair = re.match(r"(\$[\d,]+) of (\$[\d,]+)", sentence)
    if pair:
        return _figure(pair.group(1)), _figure(pair.group(2))
    denominator = re.search(r"of (\$[\d,]+)", sentence)
    return _figure(_card_total(svg)), _figure(denominator.group(1))


def _provenance_row(text: str, key: str, ref: str) -> str:
    return next(line for line in text.splitlines() if line.startswith(f"| {ref} |"))


def text_flow_row(text: str) -> str:
    """The token's row in the flow table (not the legend that explains a mark)."""
    flow = text.split("## Flow, concentration and supply")[1].split("When one pool")[0]
    return next(line for line in flow.splitlines() if line.startswith("| **"))


# --------------------------------------------------------------------------- #
# U1 — the card's headline pairs one numerator with one denominator.
# --------------------------------------------------------------------------- #
class CardNumeratorTests(unittest.TestCase):
    def _mixed(self):
        #: ANT has a ladder but no readable cash-quoted TVL (the live STONK case,
        #: where the card said 61.3% and the desk 6.4%).
        result = _result([_token("ANT", cash=None, reported=1_000_000.0, depth_usd=30_000.0),
                          _token("SLV", cash=100_000.0, depth_usd=10_000.0)])
        return result, render_card_svg(result.report, result.ledger)

    def test_the_card_pairs_one_numerator_with_one_denominator(self):
        result, svg = self._mixed()
        agg = result.report.aggregate
        numerator, denominator = _card_pair(svg)
        self.assertEqual(numerator, round(agg.total_depth_on_cash_basis_usd))
        self.assertNotEqual(numerator, round(agg.total_depth_usd))
        self.assertEqual(denominator, round(agg.total_basis_with_depth_usd))
        #: The total to the left is every token with a depth, and the card says so.
        self.assertEqual(_figure(_card_total(svg)), round(agg.total_depth_usd))
        self.assertIn("not part of this comparison", svg)
        self.assertIn("the depth of ANT", svg)

    def test_the_card_ratio_matches_the_desk_ratio(self):
        samples = [
            #: every token in the intersection
            [_token("A", cash=100_000.0, depth_usd=10_000.0),
             _token("B", cash=50_000.0, depth_usd=5_000.0)],
            #: one token with a depth and no cash figure
            [_token("A", cash=100_000.0, depth_usd=10_000.0),
             _token("B", cash=None, reported=40_000.0, depth_usd=5_000.0)],
            #: one token with a cash figure and no ladder
            [_token("A", cash=100_000.0, depth_usd=10_000.0),
             _token("B", cash=50_000.0, kind="none")],
        ]
        for tokens in samples:
            result = _result(tokens)
            svg = render_card_svg(result.report, result.ledger)
            numerator, denominator = _card_pair(svg)
            desk = result.report.aggregate.depth_to_cash_yield
            self.assertIsNotNone(desk)
            self.assertAlmostEqual(numerator / denominator, desk, delta=0.001)

    def test_the_demo_card_keeps_its_verbatim_pair(self):
        result = demo_result()
        svg = render_card_svg(result.report, result.ledger)
        #: The SVG abbreviates the big figure and prints the denominator in full;
        #: the drawn PNG uses the same function, in full dollars (its bytes are
        #: not opened here — the PNG is checked in test_v610).
        self.assertIn("~$1.39M", svg)
        self.assertIn("of $8,066,991 § cash-quoted liquidity could be sold at that impact", svg)
        self.assertEqual(
            card_cash_basis_text(8_066_991.15, " §"),
            "of $8,066,991 § cash-quoted liquidity could be sold at that impact "
            "(an estimate, not a quote at that size)")
        #: With every token in the intersection there is no note to explain away.
        self.assertNotIn("not part of this comparison", svg)


# --------------------------------------------------------------------------- #
# U2 — the missing-depth count is every token without a depth.
# --------------------------------------------------------------------------- #
class GapCountTests(unittest.TestCase):
    def _three(self):
        return _result([_token("A"),
                        _token("B", kind="none"),
                        _token("C", cash=None, reported=None, volume=None, kind="none")])

    def test_the_gap_count_counts_every_token_without_a_depth(self):
        text = render_markdown(self._three())
        self.assertIn("2 of 3 tokens have no exit-depth figure this run: B (its TVL and "
                      "volume are still shown); C (no TVL, volume or exit depth readable "
                      "this run)", text)

    def test_the_gap_sentence_matches_the_desk(self):
        text = render_markdown(self._three())
        desk = text.split("## The desk")[1].split("### Where each")[0]
        rows = [line for line in desk.splitlines() if line.startswith("| **")]
        depthless = [row for row in rows
                     if row.split("|")[4].strip().startswith(("not measured", "n/a"))]
        sentence = next(line for line in text.splitlines() if "no exit-depth figure" in line)
        self.assertIn(f"{len(depthless)} of {len(rows)} tokens have no exit-depth figure",
                      sentence)

    def test_the_live_page_counts_every_not_measured_row(self):
        payload = json.loads((ROOT / "live_output" / "report.json").read_text(encoding="utf-8"))
        page = render_dashboard(payload)
        depthless = [token["symbol"] for token in payload["tokens"] if not token.get("depth")]
        total = len(payload["tokens"])
        #: The committed 0.6.8 live run has 5 tokens and 3 without a depth, and its
        #: summary said `2 of 5`; the sentence now counts every one of them.
        self.assertIn(f"{len(depthless)} of {total} tokens have no exit-depth figure this run",
                      page)
        self.assertNotIn(f"{len(depthless) - 1} of {total} tokens have no exit-depth figure",
                         page)
        sentence = page.split("no exit-depth figure this run")[1].split("</p>")[0]
        for symbol in depthless:
            self.assertIn(symbol, sentence)


# --------------------------------------------------------------------------- #
# U3 — "nothing readable" names the three liquidity reads it means.
# --------------------------------------------------------------------------- #
class NothingReadableTests(unittest.TestCase):
    def test_the_nothing_readable_sentence_names_what_is_missing(self):
        text = render_markdown(_result([_token("A"),
                                        _token("C", cash=None, reported=None, volume=None,
                                               kind="none")]))
        self.assertIn("no TVL, volume or exit depth readable this run", text)
        self.assertNotIn("nothing readable", text)


# --------------------------------------------------------------------------- #
# U4 — the citation promise matches what the flow table does.
# --------------------------------------------------------------------------- #
class CitationPromiseTests(unittest.TestCase):
    def test_the_citation_promise_matches_the_tables(self):
        text = render_markdown(demo_result())
        flat = re.sub(r"\s+", " ", text)
        self.assertIn("every desk-table cell that carries a figure names the evidence row it "
                      "was read from", flat)
        self.assertIn("each flow-table row cites the rows its figures are taken from", flat)
        self.assertNotIn("every desk- and flow-table cell that carries a figure", flat)
        flow = text.split("## Flow, concentration and supply")[1].split("When one pool")[0]
        rows = [line for line in flow.splitlines() if line.startswith("| **")]
        self.assertTrue(rows)
        for row in rows:
            self.assertIn("[E", row)
        page = render_dashboard(json.loads(render_json(demo_result())))
        flat_page = re.sub(r"\s+", " ", page)
        self.assertIn("Every figure in the desk and flow tables is cited by its row", flat_page)
        self.assertNotIn("Every figure in the Markdown report carries a citation", flat_page)


# --------------------------------------------------------------------------- #
# U5 — `(direction unknown)` does not call a lower bound two-sided.
# --------------------------------------------------------------------------- #
class DirectionUnknownTests(unittest.TestCase):
    def test_the_direction_unknown_note_does_not_call_a_lower_bound_two_sided(self):
        text = render_markdown(_result([_token("A", partial=True, kind="lower-bound")]))
        self.assertIn("(direction unknown)", text)
        self.assertIn("a lower bound sits at or above the printed figure", text)
        self.assertNotIn("either side of the printed figure", text)
        self.assertNotIn("the numerator can sit either side", text)

    def test_the_method_doc_says_the_same_thing(self):
        method = re.sub(r"\s+", " ", (ROOT / "docs" / "METHOD.md").read_text(encoding="utf-8"))
        self.assertIn("the numerator sits at or above the printed figure", method)
        self.assertIn("What is never said of a lower bound", method)


# --------------------------------------------------------------------------- #
# U6 — a derived depth is not dressed as a request status.
# --------------------------------------------------------------------------- #
class DerivedDepthTests(unittest.TestCase):
    def _solve(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        fixtures = fixtures_copy(Path(tmp.name))
        return build_report(Settings(mode="offline", fixture_dir=fixtures), symbols=["Solve"])

    def test_a_derived_depth_row_is_not_shown_as_a_request_status(self):
        result = self._solve()
        text = render_markdown(result)
        ref = result.ledger.ref("depth.solve")
        row = _provenance_row(text, "depth.solve", ref)
        self.assertIn("derived", row)
        self.assertNotIn("200 ok", row)
        self.assertIn("never quoted", text)
        self.assertIn("interpolated between [E", text)
        page = render_dashboard(json.loads(render_json(result)))
        depth_row = next(line for line in page.split("<tr>")
                         if "depth at ≤5% price impact" in line)
        self.assertIn("<td>derived</td>", depth_row)
        self.assertNotIn("200 ok", depth_row)


# --------------------------------------------------------------------------- #
# U7 — every document quotes the headline that is printed now.
# --------------------------------------------------------------------------- #
class HeadlineQuoteTests(unittest.TestCase):
    def test_every_doc_quotes_the_headline_it_prints(self):
        for name in ("JUDGE_QA.md", "METHOD.md", "README.md"):
            text = (ROOT / "docs" / name).read_text(encoding="utf-8") if name != "README.md" \
                else (ROOT / name).read_text(encoding="utf-8")
            flat = re.sub(r"\s+", " ", text)
            self.assertNotIn("measured cash-quoted TVL", flat, name)
            self.assertIn("readable cash-quoted TVL", flat, name)
        judge = re.sub(r"\s+", " ", (ROOT / "docs" / "JUDGE_QA.md").read_text(encoding="utf-8"))
        self.assertIn("The cash-quoted TVL of STONK could not be read this run, so it is "
                      "excluded from the cash total, not filled in.", judge)
        self.assertNotIn("STONK is not measurable in this run", judge)


# --------------------------------------------------------------------------- #
# U8 — `(pools read)` belongs to a list that was not read to its end.
# --------------------------------------------------------------------------- #
class PoolsReadTests(unittest.TestCase):
    def _partial_field(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        fixtures = fixtures_copy(Path(tmp.name))
        #: A short page — the list *is* read to its end — with one cash pool whose
        #: reserve field is missing (so `liquidity_partial` is true) and three
        #: look-alike pools.
        _pool_list(fixtures, [(99_000.0, "So11111111111111111111111111111111111111112"),
                              (None, "So11111111111111111111111111111111111111112")],
                   [(100.0, "B31XHbSzdex5vTMC9AVNLBq8kjk5bPbPZAkgzUEz6Cf9")] * 3)
        return build_report(Settings(mode="offline", fixture_dir=fixtures), symbols=["Solve"])

    def test_pools_read_only_when_the_list_was_not_read_to_its_end(self):
        result = self._partial_field()
        solve = result.report.tokens[0]
        self.assertTrue(solve.pools_complete)
        self.assertTrue(solve.liquidity_partial)
        warnings = "\n".join(result.report.warnings)
        self.assertIn("one pool carries 99.7% of the reported TVL across 5 pools", warnings)
        self.assertNotIn("(pools read)", warnings)
        payload = json.loads(render_json(result))
        self.assertNotIn("(pools read)", render_dashboard(payload))
        #: The flow row carries the same qualifier as the warning; the legend that
        #: explains the words is not a figure and is allowed to keep them.
        flow = text_flow_row(render_markdown(result))
        self.assertIn("99.7%", flow)
        self.assertNotIn("(pools read)", flow)


# --------------------------------------------------------------------------- #
# U9 — the bps and the percentage are the same figure.
# --------------------------------------------------------------------------- #
class BpsTests(unittest.TestCase):
    def test_the_bps_and_the_percentage_agree(self):
        payload = json.loads(render_json(demo_result()))
        page = render_dashboard(payload)
        for token in payload["tokens"]:
            if token.get("impact_at_10k_bps") is None:
                continue
            expected = round(float(f"{token['impact_at_10k_bps'] / 100:.2f}") * 100)
            self.assertIn(f"{expected:,} bps", page, token["symbol"])
        #: Solve: 9.87% on the page's Markdown sibling, not 986 bps.
        solve = next(t for t in payload["tokens"] if t["symbol"] == "Solve")
        self.assertEqual(bps(solve["impact_at_10k_bps"]), "987 bps")
        rung = next(q for q in solve["quotes"] if q["size_usd"] == 10_000)
        self.assertEqual(pct(rung["impact"], 2), "9.87%")
        self.assertEqual(bps(rung["impact"] * 10_000), "987 bps")


# --------------------------------------------------------------------------- #
# U10 — an all-measured numerator is not an estimate.
# --------------------------------------------------------------------------- #
class AllMeasuredTests(unittest.TestCase):
    def test_an_all_measured_numerator_is_not_called_an_estimate(self):
        tokens = [_token("A", depth_usd=30_000.0), _token("B", depth_usd=30_000.0)]
        for token in tokens:
            #: A two-quote bracket the caller certifies as a measured crossing.
            token.depth = Depth(0.05, 30_000.0, "measured", _quote(30_000.0),
                                _quote(60_000.0, 0.06))
        headline = _result(tokens).report.headline
        self.assertIn("bracketed by measured quotes", headline)
        self.assertNotIn("an estimated $", headline)
        self.assertIn("only $60,000", headline)


# --------------------------------------------------------------------------- #
# U11 — the documentation batch that came with the same list.
# --------------------------------------------------------------------------- #
class DocumentBatchTests(unittest.TestCase):
    def test_the_two_shape_assumptions_are_both_named(self):
        method = re.sub(r"\s+", " ", (ROOT / "docs" / "METHOD.md").read_text(encoding="utf-8"))
        self.assertIn("A shape assumption is used in exactly two places", method)
        self.assertIn("log-log interpolation", method)
        self.assertIn("below-ladder estimate", method)

    def test_the_yield_above_100_names_both_populations(self):
        for path in (ROOT / "README.md", ROOT / "docs" / "METHOD.md"):
            flat = re.sub(r"\s+", " ", path.read_text(encoding="utf-8"))
            self.assertIn("the indexer's pool set and the router's routes", flat, path.name)
            self.assertNotIn("the visible sign that the indexer covers fewer pools", flat,
                             path.name)

    def test_the_settings_table_says_what_the_key_adds(self):
        readme = re.sub(r"\s+", " ", (ROOT / "README.md").read_text(encoding="utf-8"))
        self.assertIn("adds the keyed Coingecko path; without it the pool list is still asked "
                      "of Coingecko first, then GeckoTerminal", readme)

    def test_one_definition_of_the_floor_mark(self):
        self.assertIn("§ = floor, a floor input, or a total containing one", FLOOR_LEGEND)
        self.assertIn(FLOOR_LEGEND, render_card_svg(*_result_parts()))
        script = (ROOT / "scripts" / "render_assets.py").read_text(encoding="utf-8")
        self.assertIn("FLOOR_LEGEND", script)
        cli = (ROOT / "soundings" / "cli.py").read_text(encoding="utf-8")
        self.assertIn("FLOOR_LEGEND", cli)

    def test_the_submission_names_one_track_and_exit_depth(self):
        text = (ROOT / "submission" / "long-tail-analytics.md").read_text(encoding="utf-8")
        self.assertIn("Only this track is being entered", text)
        self.assertNotIn("measured depth (not modelled TVL)", text)


def _result_parts():
    result = _result([_token("A", partial=True)])
    return result.report, result.ledger


if __name__ == "__main__":
    unittest.main()
