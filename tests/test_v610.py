"""The v6.10 round — N1 (required) and N2…N17 of the fix list, pinned as a test.

The list is ``1-soundings-v610-fixlist.md`` (v6.9 → v6.10).  Each class names
the item it closes, so a re-review can jump from the complaint to the proof and
back.  Everything here is offline.  A few tests read a document from the tree
(``README.md``, ``docs/METHOD.md``, ``docs/JUDGE_QA.md``, the submission) to
check the shipped copy, and one reads the committed ``docs/assets/card.png``.
"""

from __future__ import annotations

import inspect
import json
import struct
import tempfile
import unittest
from pathlib import Path

from helpers import demo_result

from test_regressions_95 import fixtures_copy, set_fixture_status

from test_v68 import _pool_list, _quote, _token, _result, OTHER, SOL

from soundings.config import Settings
from soundings.metrics import _ratio_text, aggregate
from soundings.models import Depth
from soundings.pipeline import build_report
from soundings.report import render_card_svg, render_json, render_markdown
from soundings.web import render_dashboard

ROOT = Path(__file__).resolve().parent.parent


def _fixtures(test: unittest.TestCase) -> Path:
    tmp = tempfile.TemporaryDirectory()
    test.addCleanup(tmp.cleanup)
    return fixtures_copy(Path(tmp.name))


def _zero_reserves(directory: Path, slug: str) -> Path:
    """Set every pool in one token's recorded page to a $0 reserve.

    The demo's STONK page 1 is full (20 rows) and page 2 was never recorded, so
    the list is *not* read to its end while every cash-quoted pool that was read
    answers $0 — the exact shape N1 is about.
    """
    path = directory / f"gt.token_pools.{slug}.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    for row in payload["body"]["data"]:
        row["attributes"]["reserve_in_usd"] = 0.0
    path.write_text(json.dumps(payload), encoding="utf-8")
    return directory


def _desk_row(text: str, symbol: str) -> str:
    return next(line for line in text.splitlines() if line.startswith(f"| **{symbol}**"))


def _flow_rows(text: str) -> list[str]:
    body = text.split("## Flow, concentration and supply", 1)[1]
    body = body.split("## Depth yield", 1)[0]
    return [line for line in body.splitlines() if line.startswith("| **")]


# --------------------------------------------------------------------------- #
# N1 — an unread page of the pool list beside a $0 cash pool is unknown, not
# "a measured zero, not a missing read".
# --------------------------------------------------------------------------- #
class UnreadPageBesideZeroCashTests(unittest.TestCase):
    def _demo_with_zero_cash(self):
        fixtures = _zero_reserves(_fixtures(self), "stonk")
        return build_report(Settings(mode="offline", fixture_dir=fixtures))

    def test_an_unread_page_beside_a_zero_reserve_pool_is_not_a_measured_zero(self):
        result = self._demo_with_zero_cash()
        stonk = next(t for t in result.report.tokens if t.token.symbol == "STONK")
        self.assertFalse(stonk.pools_complete)
        self.assertIsNone(stonk.cash_liquidity_usd)
        self.assertIsNone(stonk.cash_zero_reason)
        note = result.ledger.entries["cash.stonk"].note
        self.assertIn("unknown (not zero)", note)
        self.assertIn("were not read", note)
        self.assertNotIn("measured zero", note)
        #: The desk cell is `n/a`, not a `$0` carrying the same `§` that says the
        #: list is incomplete.
        row = _desk_row(render_markdown(result), "STONK")
        cells = [cell.strip() for cell in row.split("|")]
        self.assertEqual(cells[3], "n/a § [E68]")
        self.assertNotIn("$0 § [E68]", row)
        #: The headline's readable count follows the value, and names the token.
        headline = result.report.headline
        self.assertIn("4 of 5 tokens have a readable cash-quoted TVL", headline)
        self.assertIn("STONK", headline)
        self.assertIn("could not be read this run", headline)
        payload = json.loads(render_json(result))
        self.assertEqual(payload["aggregate"]["cash_measured_count"], 4)
        self.assertIn("STONK", payload["aggregate"]["unmeasured_cash_symbols"])

    def test_a_complete_list_of_zero_reserve_cash_pools_is_still_a_measured_zero(self):
        fixtures = _pool_list(_fixtures(self), [(0.0, SOL), (0.0, SOL)],
                              [(5_000.0, OTHER)] * 17)
        result = build_report(Settings(mode="offline", fixture_dir=fixtures), symbols=["Solve"])
        solve = result.report.tokens[0]
        self.assertTrue(solve.pools_complete)
        self.assertEqual(solve.cash_liquidity_usd, 0.0)
        self.assertEqual(solve.cash_zero_reason, "zero_reserve_cash_pool")
        note = result.ledger.entries["cash.solve"].note
        self.assertIn("measured zero, not a missing read", note)
        self.assertNotIn("unknown (not zero)", note)

    def test_a_zero_sum_with_one_unread_reserve_stays_unknown(self):
        #: The S1 case, re-asserted here so N1's change cannot have relaxed it.
        fixtures = _pool_list(_fixtures(self), [(0.0, SOL), (None, SOL)],
                              [(5_000.0, OTHER)] * 17)
        result = build_report(Settings(mode="offline", fixture_dir=fixtures), symbols=["Solve"])
        solve = result.report.tokens[0]
        self.assertIsNone(solve.cash_liquidity_usd)
        self.assertIsNone(solve.cash_zero_reason)
        note = result.ledger.entries["cash.solve"].note
        self.assertIn("1 reported no reserve", note)
        self.assertIn("unknown (not zero)", note)
        self.assertNotIn("measured zero", note)


# --------------------------------------------------------------------------- #
# N2 — a derived depth row has no HTTP status in the JSON either.
# --------------------------------------------------------------------------- #
class DerivedStatusTests(unittest.TestCase):
    def test_a_derived_depth_row_has_no_http_status(self):
        result = demo_result()
        payload = json.loads(render_json(result))
        rows = {row["key"]: row for row in payload["evidence"]}
        self.assertEqual(rows["depth.solve"]["status"], "derived")
        self.assertEqual(rows["depth.stonk"]["status"], "derived")
        self.assertIn("derived", render_markdown(result))
        #: The page reads the same word from the same JSON rows.
        page = render_dashboard(payload)
        self.assertIn("<td>derived</td>", page)

    def test_a_real_request_keeps_its_status(self):
        result = demo_result()
        payload = json.loads(render_json(result))
        rows = {row["key"]: row for row in payload["evidence"]}
        self.assertEqual(rows["price.solve"]["status"], 200)
        self.assertIsInstance(rows["price.solve"]["status"], int)


# --------------------------------------------------------------------------- #
# N3 / N7 / N16 — one statement of "no direction", in JSON, METHOD and the
# submission.
# --------------------------------------------------------------------------- #
class DirectionWordingTests(unittest.TestCase):
    def test_the_json_method_agrees_with_the_footnote(self):
        result = demo_result()
        method = json.loads(render_json(result))["aggregate"]["yield_without_direction_method"]
        self.assertIn("an interpolation or an estimate need not", method)
        self.assertNotIn("point opposite ways", method)

    def test_the_method_doc_matches_the_footnote(self):
        text = (ROOT / "docs" / "METHOD.md").read_text(encoding="utf-8")
        flat = " ".join(text.split())
        self.assertNotIn("a lower bound or an estimate, the two errors point opposite ways", flat)
        self.assertIn("an interpolation or an estimate need not", flat)
        self.assertIn("the direction depends on which effect is larger and is not claimed", flat)

    def test_the_submission_does_not_claim_a_direction(self):
        for name in ("submission/long-tail-analytics.md", "docs/JUDGE_QA.md"):
            text = (ROOT / name).read_text(encoding="utf-8")
            self.assertNotIn("figure is conservative", text, name)
            self.assertNotIn("one route per size is conservative", text, name)
            self.assertIn("not a bound in either direction", text, name)


# --------------------------------------------------------------------------- #
# N4 — every flow row cites the rows its TVL / supply value divides.
# --------------------------------------------------------------------------- #
class FlowCitationTests(unittest.TestCase):
    def test_every_flow_row_cites_the_rows_its_ratio_divides(self):
        result = demo_result()
        text = render_markdown(result)
        rows = {line.split("**")[1]: line for line in _flow_rows(text)}
        for token in result.report.tokens:
            slug = token.token.slug
            row = rows[token.token.symbol]
            for key in (f"vol.{slug}", f"pools.{slug}", f"supply.{slug}",
                        f"liq.{slug}", f"price.{slug}",
                        f"flow.{slug}.trades", f"flow.{slug}.wallets"):
                self.assertIn(result.ledger.ref(key), row, (token.token.symbol, key))


# --------------------------------------------------------------------------- #
# N5 / N6 — a failed pool snapshot follows the depth's own kind, and a token
# without a ladder is not told about its depth.
# --------------------------------------------------------------------------- #
class WarningKindTests(unittest.TestCase):
    def test_a_pool_failure_on_an_estimated_depth_does_not_call_it_measured(self):
        fixtures = _fixtures(self)
        set_fixture_status(fixtures, "gt.token_pools.solve", 500)
        result = build_report(
            Settings(mode="offline", fixture_dir=fixtures, target_impact=0.001),
            symbols=["Solve"])
        solve = result.report.tokens[0]
        self.assertEqual(solve.depth.kind, "estimate")
        text = " ".join(result.report.warnings + solve.warnings)
        self.assertIn("still an estimate from the smallest quote's curve", text)
        self.assertNotIn("Exit depth is still measured", text)
        self.assertIn("not a measurement", text)

    def test_a_token_without_a_ladder_does_not_get_a_sentence_about_its_depth(self):
        fixtures = _fixtures(self)
        #: A token measured by mint (not one of the built-in desk entries): its
        #: only pool is quoted in a look-alike token, so the quote asset is not
        #: SOL/USDC/USDT, and it has no quotes at all, so there is no depth to
        #: describe.
        mint = "B31XHbSzdex5vTMC9AVNLBq8kjk5bPbPZAkgzUEz6Cf8"
        template = json.loads((fixtures / "gt.token_pools.solve.json").read_text(
            encoding="utf-8"))["body"]["data"][0]
        template["attributes"]["address"] = "PoolLookAlike" + "x" * 32
        template["relationships"]["base_token"]["data"]["id"] = f"solana_{mint}"
        template["relationships"]["quote_token"]["data"]["id"] = f"solana_{OTHER}"
        template["attributes"]["reserve_in_usd"] = 5_000.0
        for key, body in (
            (f"gt.token.mint-{mint.lower()}",
             {"data": {"id": f"solana_{mint}",
                       "attributes": {"symbol": "LOOK", "name": "Look-alike",
                                      "decimals": 6}}}),
            (f"gt.token_pools.mint-{mint.lower()}", {"data": [template]}),
        ):
            (fixtures / f"{key}.json").write_text(json.dumps({
                "meta": {"key": key, "url": "fixture://mint", "status": 200,
                         "fetched_at": "2026-12-03T05:35:21Z", "source": "geckoterminal"},
                "body": body,
            }), encoding="utf-8")
        result = build_report(Settings(mode="offline", fixture_dir=fixtures), mints=[mint])
        token = result.report.tokens[0]
        self.assertIsNone(token.depth)
        self.assertNotEqual(token.token.quote_mint, SOL)
        text = " ".join(result.report.warnings + token.warnings)
        self.assertNotIn("this depth is measured", text)
        self.assertIn("no cash-quoted exit exists", text)


# --------------------------------------------------------------------------- #
# N8 / N9 / N10 / N11 / N14 — wording the produced artefacts must not carry.
# --------------------------------------------------------------------------- #
class WordingTests(unittest.TestCase):
    def test_the_readme_describes_the_position_mark_it_prints(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        line = next(line for line in text.splitlines() if "a position past the ladder" in line)
        self.assertIn("≈", line)
        self.assertIn("an extrapolation, not a floor", line)

    def test_the_cli_does_not_promise_a_table_it_does_not_print(self):
        from test_v68 import _cli_summary

        result = demo_result()
        cli = _cli_summary(result)
        self.assertNotIn("under the desk", cli)
        self.assertIn("per-token detail is in the Markdown report", cli)
        self.assertIn("under the desk", render_markdown(result))

    def test_the_report_does_not_call_reported_tvl_a_ceiling(self):
        text = render_markdown(demo_result())
        self.assertNotIn("reported-TVL ceiling", text)
        self.assertIn("a comparison, not a bound", text)

    def test_the_depth_definition_does_not_call_the_interpolated_impact_measured(self):
        text = render_markdown(demo_result())
        line = next(line for line in text.splitlines() if line.startswith("3. **Depth**"))
        self.assertNotIn("measured impact", line)
        self.assertIn("estimated to stay at or below the target price impact", line)

    def test_the_ratio_helpers_docstring_matches_its_branches(self):
        doc = inspect.getdoc(_ratio_text)
        self.assertIn("interpolation over a complete denominator -> the plain figure", doc)
        self.assertNotIn("depth is an estimate -> ``~``", doc)


# --------------------------------------------------------------------------- #
# N12 / N13 — the card and the headline describe the intersection they sum.
# --------------------------------------------------------------------------- #
class IntersectionTests(unittest.TestCase):
    def test_a_card_with_no_intersection_states_it(self):
        #: A has a depth and no cash figure; B has a cash figure and no ladder.
        result = _result([_token("A", cash=None, reported=40_000.0, depth_usd=5_000.0),
                          _token("B", cash=100_000.0, kind="none")])
        svg = render_card_svg(result.report, result.ledger)
        self.assertIn("no token in this run has both a readable cash-quoted TVL", svg)
        self.assertNotIn("$0 cash-quoted", svg)

    def test_the_headline_describes_the_intersection_with_its_own_kinds(self):
        #: A (measured + cash) is the whole ratio; B (interpolated, no cash) is
        #: not part of it and may not label it.
        measured = _token("A", cash=100_000.0, depth_usd=10_000.0)
        #: `_token` treats an unknown kind as interpolated; certify A's crossing
        #: explicitly so the ratio is the all-measured case.
        measured.depth = Depth(0.05, 10_000.0, "measured", _quote(5_000), _quote(10_000, 0.06),
                               measured_safe_usd=5_000, next_rung_usd=10_000)
        result = _result([measured,
                          _token("B", cash=None, reported=40_000.0,
                                 kind="interpolated", depth_usd=5_000.0)])
        text = result.report.headline
        self.assertIn("bracketed by measured quotes", text)
        self.assertNotIn("interpolated between measured quotes", text)
        self.assertIn("only $10,000", text)
        self.assertNotIn("only an estimated", text)


# --------------------------------------------------------------------------- #
# N15 — the committed card really is a PNG of the card's own size.
# --------------------------------------------------------------------------- #
class VideoSlideTests(unittest.TestCase):
    def test_the_refusal_slide_skips_a_derived_row(self):
        #: The slide lists "every failed request"; a derived depth row is neither
        #: failed nor an int, and the old filter put it there and then crashed on
        #: ``int("derived")``.  (A full import of the script needs Pillow, so the
        #: filter is checked where it lives.)
        script = (ROOT / "scripts" / "make_demo_video.py").read_text(encoding="utf-8")
        self.assertIn('entry.get("status") not in (200, "derived")', script)
        self.assertNotIn('int(e.get("status") or 0)', script.split("def gap_rows", 1)[0])


class CardImageTests(unittest.TestCase):
    def test_the_committed_card_is_the_drawn_png(self):
        #: Standard library only: the suite has no dependency beyond it (Pillow
        #: is needed to *draw* the card, not to check the file).
        path = ROOT / "docs" / "assets" / "card.png"
        data = path.read_bytes()
        self.assertGreater(len(data), 20_000)
        self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
        self.assertEqual(data[12:16], b"IHDR")
        width, height = struct.unpack(">II", data[16:24])
        self.assertEqual((width, height), (1200, 630))


if __name__ == "__main__":
    unittest.main()
