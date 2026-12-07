"""The v6.4 round — every item of the W0…W8 fix list, pinned as a test.

The review is `0-soundings-v64-fixlist.md` (v6.3 → v6.4).  Its groups are
numbered W0…W8 plus a block of minor items; each class below names the group it
closes, so a re-review can jump from the complaint to the proof and back.

Everything here is offline: the reports are built by hand or replayed from the
recorded fixture set, never fetched.
"""

from __future__ import annotations

import contextlib
import io
import json
import re
import shutil
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

from helpers import FIXTURES

from soundings import __version__
from soundings.format import depth_figure, yield_figure
from soundings.metrics import aggregate, enrich, headline
from soundings.models import Depth, MarketReport, QuotePoint, TokenRef, TokenReport
from soundings.pipeline import RunResult, build_report, token_from_mint
from soundings.providers.base import Fetched
from soundings.providers.pools import parse_pool
from soundings.provenance import Ledger
from soundings.report import _wallet_line, render_card_svg, render_markdown
from soundings.config import Settings

ROOT = Path(__file__).resolve().parent.parent
SOL = "So11111111111111111111111111111111111111112"
QERN = "6w1ocgzqwa862dmjE4bW3BwMM62QbhUxqayg8weVjkUD"
STAMP = "2026-12-06T12:00:00Z"


# --------------------------------------------------------------------------- #
# Builders: a token, and a report around it, with evidence rows for every cell.
# --------------------------------------------------------------------------- #
def _exchange(value: float, impact: float = 0.01) -> QuotePoint:
    return QuotePoint(size_usd=value, impact=impact, proceeds_usd=value * (1 - impact),
                      routes=("x",))


def _token(symbol: str = "A", *, cash=100_000.0, reported=100_000.0, volume=1_000.0,
           partial=False, kind="measured", depth_usd=10_000.0, safe=5_000.0,
           volume_partial=False) -> TokenReport:
    token = TokenReport(token=TokenRef(symbol=symbol, mint=(symbol.lower() * 32)[:32],
                                       decimals=6, quote_mint=SOL, venue="x"),
                        price_usd=1.0, reported_liquidity_usd=reported,
                        reported_liquidity_basis="test", volume_24h_usd=volume,
                        market_cap_usd=None, supply=None,
                        cash_liquidity_usd=cash,
                        quotes=[_exchange(1_000), _exchange(10_000)],
                        liquidity_partial=partial, reserve_partial=partial,
                        volume_partial=volume_partial,
                        pools_complete=True, pools_pages_read=1)
    if kind == "lower-bound":
        token.depth = Depth(0.05, depth_usd, "above-ladder", _exchange(safe), None,
                            measured_safe_usd=safe, next_rung_usd=safe * 2)
    elif kind == "estimate":
        token.depth = Depth(0.05, depth_usd, "estimated-below", None, _exchange(safe),
                            measured_safe_usd=None, next_rung_usd=safe * 2)
    elif kind == "none":
        token.depth = None
    elif kind == "measured-bracketed":
        #: A hand-built **measured** crossing (both brackets present), kept for
        #: the upper-bound case a floor denominator still justifies (v6.6, Z3).
        token.depth = Depth(0.05, depth_usd, "measured", _exchange(safe),
                            _exchange(safe * 2), measured_safe_usd=safe,
                            next_rung_usd=safe * 2)
    else:
        token.depth = Depth(0.05, depth_usd, "interpolated", _exchange(safe),
                            _exchange(safe * 2), measured_safe_usd=safe,
                            next_rung_usd=safe * 2)
    return token


def _result(tokens: list[TokenReport], *, position_usd: float | None = None) -> RunResult:
    ledger = Ledger()
    for token in tokens:
        enrich(token, 10_000.0, position_usd)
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
                          ladder=(1_000, 10_000), tokens=tokens, aggregate=agg, sources=[],
                          headline=headline(agg, 0.05), position_usd=position_usd)
    return RunResult(report=report, ledger=ledger)


def fixtures_copy(root: Path) -> Path:
    dest = root / "fixtures"
    shutil.copytree(FIXTURES, dest)
    return dest


def edit_body(directory: Path, key: str, edit) -> None:
    path = directory / f"{key}.json"
    wrapped = json.loads(path.read_text(encoding="utf-8"))
    wrapped["body"] = edit(wrapped["body"])
    path.write_text(json.dumps(wrapped), encoding="utf-8")


# --------------------------------------------------------------------------- #
# W1 — a token with no depth is not told its depth "is still measured".
# --------------------------------------------------------------------------- #
class NoDepthIsNotCalledMeasuredTests(unittest.TestCase):
    def test_a_token_without_depth_is_not_called_measured(self):
        """The live Qern case, replayed: no pool list, no price, no depth.

        The warning used to append "Exit depth is still measured." to every
        token whose pool list was unreadable, including one whose ladder could
        not be sized at all — under a depth cell that says "not measured".
        """
        with tempfile.TemporaryDirectory() as tmp:
            fixtures = fixtures_copy(Path(tmp))
            (fixtures / "gt.token_pools.qern.json").unlink()
            #: No price anywhere: /price/v3 has no row for it, the router's
            #: token search carries `usdPrice: 0.0`, the indexer snapshot is not
            #: recorded and the universe sample does not sight it (so there is
            #: no pool to take a base-token price from either).
            edit_body(fixtures, "jup.price", lambda body: {k: v for k, v in body.items()
                                                           if k != QERN})

            def drop_qern_from_the_sample(body):
                body["data"] = [item for item in body["data"]
                                if f"solana_{QERN}" !=
                                item.get("relationships", {}).get("base_token", {})
                                .get("data", {}).get("id")]
                return body

            def strip_the_usd_price(body):
                return [{k: v for k, v in row.items() if k != "usdPrice"} for row in body]

            edit_body(fixtures, "gt.pools.page1", drop_qern_from_the_sample)
            edit_body(fixtures, "jup.token.qern", strip_the_usd_price)
            result = build_report(Settings(mode="offline", fixture_dir=fixtures),
                                  mints=[QERN])
            token = result.report.tokens[0]
            self.assertIsNone(token.depth)
            text = render_markdown(result)
            self.assertNotIn("Exit depth is still measured", text)
            self.assertIn("No exit depth could be sized for this token either", text)
            self.assertIn("pool snapshot unavailable", text)
            row = next(line for line in text.splitlines() if line.startswith("| **Qern**"))
            self.assertIn("not measured", row)

    def test_a_token_with_pools_unreadable_but_a_ladder_still_says_measured(self):
        """The other half of W1: STONK keeps its measurement and says so."""
        with tempfile.TemporaryDirectory() as tmp:
            fixtures = fixtures_copy(Path(tmp))
            (fixtures / "gt.token_pools.stonk.json").unlink()
            result = build_report(Settings(mode="offline", fixture_dir=fixtures))
            stonk = next(t for t in result.report.tokens if t.token.symbol == "STONK")
            self.assertIsNotNone(stonk.depth)
            self.assertTrue(any("pool snapshot unavailable" in w and "Exit depth is still "
                                "measured." in w for w in stonk.warnings))
            text = render_markdown(result)
            self.assertIn("Exit depth is still measured", text)
            #: And the desk legend no longer promises it unconditionally.
            self.assertNotIn("its exit depth is still measured from the router and shown", text)
            self.assertIn("where they do not, the depth cell says `not measured`", text)


# --------------------------------------------------------------------------- #
# W2 — the churn footnote names the numerator.
# --------------------------------------------------------------------------- #
class ChurnFootnoteTests(unittest.TestCase):
    def test_the_churn_footnote_names_the_numerator(self):
        text = render_markdown(_result([_token("A")]))
        self.assertIn("floor volume", text)
        self.assertNotIn("divides by a floor volume", text)
        #: v6.6 (Z3): the footnote also names what it divides *by* — a depth that
        #: is an interpolation, not a quoted size.
        self.assertIn("divides a **floor volume** by the depth printed in the desk", text)
        self.assertIn("an interpolation, not a quoted size", text)
        #: v6.7 (W8): the mark says the *volume input* is a floor; the churn itself
        #: has no direction (a floor volume over an interpolated depth).
        self.assertIn("the churn's direction is unknown", text)
        self.assertNotIn("lower bound**, not a ceiling", text)


# --------------------------------------------------------------------------- #
# W3 — the sentence under the safe table describes every kind in it.
# --------------------------------------------------------------------------- #
class SafeTableSentenceTests(unittest.TestCase):
    def test_the_safe_table_sentence_covers_every_kind(self):
        text = render_markdown(_result([_token("M", kind="measured"),
                                        _token("L", kind="lower-bound"),
                                        _token("E", kind="estimate")]))
        self.assertNotIn("interpolated between that rung", text)
        self.assertIn("Where the row says `interpolated between two quotes`", text)
        self.assertIn("a row marked `lower bound` is the largest sale", text)
        self.assertIn("a row marked `estimate` is scaled", text)
        #: A report a judge reads does not cite the review's item numbers.
        self.assertNotIn("(v6.4", text)


# --------------------------------------------------------------------------- #
# W4 — the --position desk cell carries a reference.
# --------------------------------------------------------------------------- #
class PositionCitationTests(unittest.TestCase):
    def test_a_position_cell_carries_a_reference(self):
        result = _result([_token("A")], position_usd=5_000.0)
        text = render_markdown(result)
        row = next(line for line in text.splitlines() if line.startswith("| **A**"))
        self.assertIn("bps", row)
        position_cell = row.split("|")[-2]
        self.assertIn("of depth", position_cell)
        self.assertIn("[E", position_cell)


# --------------------------------------------------------------------------- #
# W5 — the CLI keeps the bounds and a measured zero.
# --------------------------------------------------------------------------- #
class CliSummaryTests(unittest.TestCase):
    def _summary(self, result: RunResult) -> str:
        from soundings.cli import _print_summary

        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            _print_summary(result)
        return buffer.getvalue()

    def test_the_cli_keeps_the_bound_marks(self):
        #: A floor denominator with a **measured** depth makes the yield an upper
        #: bound (≤); a lower-bound depth makes it a lower bound (≥); a numerator
        #: that is not a measured size under a floor has no direction (v6.6, Z3:
        #: an interpolated or estimated depth used to print `≤` here).
        upper = _token("UP", partial=True, kind="measured-bracketed")
        lower = _token("LOW", kind="lower-bound")
        unknown = _token("UNK", partial=True, kind="estimate")
        interp = _token("INT", partial=True)
        out = self._summary(_result([upper, lower, unknown, interp]))
        self.assertIn("≤10.0%", out)
        self.assertIn("≥10.0%", out)
        self.assertIn("(direction unknown)", out)
        #: And the depth itself carries its mark in the terminal too.
        self.assertIn("≥$10,000", out)
        self.assertIn("~$10,000", out)

    def test_a_measured_zero_churn_is_not_printed_as_unavailable(self):
        quiet = _token("ZERO", volume=0.0)
        out = self._summary(_result([quiet]))
        row = next(line for line in out.splitlines() if line.startswith("ZERO"))
        self.assertTrue(row.rstrip().endswith("0x"), row)
        self.assertNotIn("n/a", row)

    def test_the_format_helpers_agree_with_the_page(self):
        depth = Depth(0.05, 10_000.0, "above-ladder", _exchange(5_000), None)
        self.assertEqual(depth_figure(depth), "≥$10,000")
        estimate = Depth(0.05, 10_000.0, "estimated-below", None, _exchange(5_000))
        self.assertEqual(depth_figure(estimate), "~$10,000")
        self.assertEqual(yield_figure(0.10, "upper"), "≤10.0%")
        self.assertEqual(yield_figure(0.10, "lower"), "≥10.0%")
        self.assertEqual(yield_figure(0.10, "unknown-direction"),
                         "10.0% (direction unknown)")


# --------------------------------------------------------------------------- #
# W6 — the README's ANT churn carries its § like every other floor.
# --------------------------------------------------------------------------- #
class ReadmeAntChurnTests(unittest.TestCase):
    def test_the_readme_table_marks_every_floor_churn(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        row = next(line for line in readme.splitlines()
                   if re.match(r"^\| ANT \|", line))
        cells = [cell.strip() for cell in row.strip("|").split("|")]
        churn = cells[6]
        self.assertIn("§", churn, row)
        self.assertTrue(churn.startswith("32×"), churn)


# --------------------------------------------------------------------------- #
# W7 — a dex relationship id has no prefix to strip.
# --------------------------------------------------------------------------- #
class DexRelationshipTests(unittest.TestCase):
    def test_a_dex_relationship_without_a_prefix_is_kept(self):
        item = {"relationships": {
            "dex": {"data": {"id": "pump-fun"}},
            "base_token": {"data": {"id": f"solana_{QERN}"}},
            "quote_token": {"data": {"id": f"solana_{SOL}"}},
        }}
        pool = parse_pool(item, "test")
        self.assertEqual(pool.dex, "pump-fun")
        self.assertEqual(pool.base_mint, QERN)
        self.assertEqual(pool.quote_mint, SOL)

    def test_the_fresh_launch_table_has_a_dex_for_every_row(self):
        result = build_report(Settings(mode="offline", fixture_dir=FIXTURES))
        text = render_markdown(result)
        self.assertIn("## Fresh launches", text)
        section = text.split("## Fresh launches", 1)[1].split("## How it is measured", 1)[0]
        rows = [line for line in section.splitlines() if line.startswith("| ")
                and not line.startswith("| Pool ")]
        self.assertGreaterEqual(len(rows), 3, section)
        for row in rows:
            cells = [cell.strip() for cell in row.strip("|").split("|")]
            self.assertNotEqual(cells[1], "", f"no DEX in {row!r}")
        #: And a measured token names the venue it routed through.
        self.assertNotEqual(result.report.tokens[0].token.venue, "unknown")


# --------------------------------------------------------------------------- #
# W8 — the documents state the count the suite actually has.
# --------------------------------------------------------------------------- #
class TestCountTests(unittest.TestCase):
    def test_the_documents_state_the_real_test_count(self):
        methods = 0
        for path in (ROOT / "tests").glob("test_*.py"):
            methods += len(re.findall(r"^\s+def test_",
                                      path.read_text(encoding="utf-8"), re.M))
        self.assertGreaterEqual(methods, 436)
        makefile = (ROOT / "Makefile").read_text(encoding="utf-8")
        self.assertIn(f"({methods} tests", makefile)
        judge = (ROOT / "docs" / "JUDGE_QA.md").read_text(encoding="utf-8")
        self.assertIn(f"{methods} tests", judge)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn(f"{methods} tests", readme)


# --------------------------------------------------------------------------- #
# Minor items — grammar, /health, wallet digits, decimals, card footnote.
# --------------------------------------------------------------------------- #
class SingleTokenHeadlineTests(unittest.TestCase):
    def test_a_single_token_headline_agrees_with_its_verb(self):
        """``1 of 1 have`` is ``1 of 1 has`` — also for ``1 of 2``."""
        only = _token("A", cash=None, reported=None)
        text = headline(aggregate([only]), 0.05)
        self.assertIn("1 of 1 has an exit-depth figure", text)
        self.assertNotIn("1 of 1 have", text)

        pair = aggregate([_token("A"), _token("B", kind="none", cash=1_000.0)])
        text = headline(pair, 0.05)
        self.assertIn("1 of 2 has an exit-depth figure", text)
        self.assertNotIn("1 of 2 have", text)


class HealthTests(unittest.TestCase):
    def test_health_reports_503_when_the_report_is_gone(self):
        """A health check that passes for a dashboard serving nothing is false."""
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            (out / "report.json").write_text(json.dumps({"generated_at": STAMP,
                                                         "mode": "offline"}))
            from soundings.web import make_handler

            server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(out, None))
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            self.addCleanup(lambda: (server.shutdown(), server.server_close(),
                                     thread.join(timeout=5)))
            base = f"http://127.0.0.1:{server.server_port}"
            with urllib.request.urlopen(f"{base}/health", timeout=5) as response:
                self.assertEqual(response.status, 200)
                payload = json.loads(response.read().decode())
            self.assertTrue(payload["ok"])
            self.assertEqual(payload["version"], __version__)

            (out / "report.json").unlink()
            with self.assertRaises(urllib.error.HTTPError) as caught:
                urllib.request.urlopen(f"{base}/health", timeout=5)
            self.assertEqual(caught.exception.code, 503)
            payload = json.loads(caught.exception.read().decode())
            self.assertFalse(payload["ok"])
            self.assertEqual(payload["report"], "missing")


class WalletDigitsTests(unittest.TestCase):
    def test_a_sub_unit_wallet_balance_is_not_printed_as_zero_tokens(self):
        line = _wallet_line({"wallet": "W", "amount": 0.4, "usd_value": 12.0,
                             "share_of_depth": 0.01, "cost_bps": 30})
        self.assertIn("0.4 tokens", line)
        self.assertNotIn("0 tokens", line.replace("0.4 tokens", ""))
        #: Whole balances keep their separators.
        whole = _wallet_line({"wallet": "W", "amount": 1_250.0, "usd_value": 1.0,
                              "share_of_depth": 0.01, "cost_bps": 12})
        self.assertIn("1,250 tokens", whole)
        #: A large balance stays readable rather than switching to 1.235e+06.
        large = _wallet_line({"wallet": "W", "amount": 1_235_000.0, "usd_value": 1.0,
                              "share_of_depth": 0.01, "cost_bps": 12})
        self.assertIn("1.24M tokens", large)


class DecimalsFallbackTests(unittest.TestCase):
    def _gt(self, decimals):
        class StubGt:
            def token_info(self, slug, mint):
                return Fetched(data={"symbol": "FROG", "decimals": decimals},
                               source="geckoterminal", url="fixture://gt.token",
                               status=200, fetched_at=STAMP)

            def token_pools(self, slug, mint, page=1):
                return Fetched(data=[], source="geckoterminal", url="fixture://pools",
                               status=200, fetched_at=STAMP)
        return StubGt()

    def _jup(self, decimals, calls):
        class StubJup:
            def token(self, slug, mint):
                calls.append(mint)
                return Fetched(data={"symbol": "FROG", "decimals": decimals},
                               source="jupiter", url="fixture://jup", status=200,
                               fetched_at=STAMP)
        return StubJup()

    def test_the_decimals_fallback_runs_on_an_out_of_range_value(self):
        calls: list[str] = []
        ledger = Ledger()
        ref = token_from_mint("Frog111111111111111111111111111111111111111",
                              self._gt(25), self._jup(6, calls), ledger)
        self.assertEqual(calls, ["Frog111111111111111111111111111111111111111"])
        self.assertEqual(ref.decimals, 6)
        self.assertIn("Jupiter token search",
                      ledger.entries[f"mint.mint-{ref.mint.lower()}.meta"].note)

    def test_a_plausible_indexer_value_is_not_second_guessed(self):
        calls: list[str] = []
        ref = token_from_mint("Frog111111111111111111111111111111111111111",
                              self._gt(9), self._jup(6, calls))
        self.assertEqual(calls, [])
        self.assertEqual(ref.decimals, 9)

    def test_an_unknown_value_from_both_sources_stays_unknown(self):
        calls: list[str] = []
        ref = token_from_mint("Frog111111111111111111111111111111111111111",
                              self._gt(25), self._jup(25, calls))
        self.assertIsNone(ref.decimals)
        self.assertIn("decimals unknown", ref.note)


class CardFootnoteTests(unittest.TestCase):
    def test_the_card_discloses_the_minimum_bar_width(self):
        result = _result([_token("A"), _token("B", kind="lower-bound")])
        svg = render_card_svg(result.report, result.ledger)
        self.assertIn("minimum width", svg)
        self.assertIn("not to scale", svg)


if __name__ == "__main__":
    unittest.main()
