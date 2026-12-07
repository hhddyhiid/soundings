"""The v95 review round: the failures a judge found, pinned as tests.

Each class names the item it closes.  The fixtures are never contacted over the
network: a broken response is written into a private copy of the recorded set.
"""

from __future__ import annotations

import contextlib
import io
import json
import shutil
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

from helpers import FIXTURES, demo_result, offline_settings

from soundings.cli import main
from soundings.config import Settings, _normalise_base_path
from soundings.depth import depth_at, impact_at
from soundings.http import Transport
from soundings.metrics import aggregate, enrich, headline
from soundings.models import QuotePoint, TokenRef, TokenReport
from soundings.pipeline import build_report
from soundings.report import money, render_markdown
from soundings.web import render_dashboard, serve

STAMP = "2026-12-03T05:35:21Z"
STONK = "6GmAFSYs4gk3FDao5FzzySQpPZaWsa4rUJHacpMpUNgx"
SOLVE = "DQp7BTxMSEXXfu1tWCWSVXJbXX44dnCT3zBUPL6JDsus"


def fixtures_copy(root: Path) -> Path:
    dest = root / "fixtures"
    shutil.copytree(FIXTURES, dest)
    return dest


def set_fixture_status(directory: Path, key: str, status: int, source: str = "geckoterminal",
                       note: str = "review simulation") -> None:
    path = directory / f"{key}.json"
    wrapped = json.loads(path.read_text(encoding="utf-8"))
    wrapped["meta"]["status"] = status
    wrapped["meta"]["source"] = source
    wrapped["meta"]["note"] = note
    if status != 200:
        wrapped["body"] = {"status": {"error_code": status, "error_message": note}}
    path.write_text(json.dumps(wrapped), encoding="utf-8")


def write_fixture(directory: Path, key: str, body, status: int = 200,
                  source: str = "geckoterminal") -> None:
    (directory / f"{key}.json").write_text(json.dumps({
        "meta": {"key": key, "url": f"fixture://{key}", "status": status,
                 "fetched_at": STAMP, "source": source},
        "body": body,
    }), encoding="utf-8")


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


class Sp2_18_PoolSnapshotTests(unittest.TestCase):
    """A token whose pool list failed is unknown, not a measured zero."""

    def _build(self, *keys: str):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        fixtures = fixtures_copy(Path(self.tmp.name))
        for key in keys:
            set_fixture_status(fixtures, key, 429)
        return build_report(Settings(mode="offline", fixture_dir=fixtures))

    def test_one_429_token_is_excluded_from_the_cash_total(self):
        result = self._build("gt.token_pools.qern")
        qern = next(t for t in result.report.tokens if t.token.symbol == "Qern")
        self.assertFalse(qern.pools_complete)
        self.assertIsNone(qern.cash_liquidity_usd)
        self.assertIsNone(qern.reported_liquidity_usd)
        self.assertIsNone(qern.depth_yield)
        self.assertIsNotNone(qern.depth)  # the router still answered
        self.assertEqual(result.ledger.status("cash.qern"), 429)
        self.assertEqual(result.ledger.status("liq.qern"), 429)
        self.assertNotEqual(result.ledger.status("vol.qern"), 200)
        self.assertIn("429", qern.reported_liquidity_basis)

    def test_the_headline_does_not_call_a_failed_read_zero(self):
        result = self._build("gt.token_pools.qern")
        self.assertNotIn("$0 in all", result.report.headline)
        self.assertEqual(result.report.aggregate.cash_measured_count, 4)
        self.assertEqual(result.report.aggregate.unmeasured_cash_symbols, ["Qern"])
        row = next(line for line in render_markdown(result).splitlines()
                   if line.startswith("| **Qern**"))
        self.assertIn("n/a", row)
        self.assertNotIn("$0 ", row)

    def test_all_pools_429_says_none_were_measurable(self):
        result = self._build(*(f"gt.token_pools.{slug}"
                               for slug in ("solve", "buffett", "qern", "stonk", "ant")))
        agg = result.report.aggregate
        self.assertEqual(agg.cash_measured_count, 0)
        self.assertEqual(agg.count, 5)
        self.assertIn("none of them had a readable cash-quoted TVL", result.report.headline)
        self.assertNotIn("$0 in all", result.report.headline)
        for token in result.report.tokens:
            self.assertIsNone(token.cash_liquidity_usd)
            self.assertIsNone(token.depth_yield)

    def test_a_sampled_pool_is_never_cited_as_a_200(self):
        result = self._build("gt.token_pools.solve")
        solve = next(t for t in result.report.tokens if t.token.symbol == "Solve")
        self.assertGreater(solve.pool_count, 0)  # sighted on the front page
        self.assertEqual(result.ledger.status("pools.solve"), 429)
        self.assertEqual(result.ledger.status("liq.solve"), 429)
        self.assertNotEqual(result.ledger.status("cash.solve"), 200)

    def test_router_liquidity_is_kept_out_of_the_tvl_column(self):
        result = self._build("gt.token_pools.stonk")
        stonk = next(t for t in result.report.tokens if t.token.symbol == "STONK")
        self.assertIsNone(stonk.reported_liquidity_usd)
        self.assertIsNotNone(stonk.router_liquidity_usd)
        self.assertIn("router_liq.stonk", result.ledger)
        self.assertEqual(result.ledger.status("router_liq.stonk"), 200)
        self.assertIn("Jupiter separately reports",
                      result.ledger.entries["liq.stonk"].note)
        table = render_markdown(result)
        self.assertIn("n/a", table)

    def test_a_genuine_empty_pool_is_still_a_measurement(self):
        # Solve's recorded pool really does hold ~$0; a complete 200 pool list
        # must keep reporting that as a measurement, not hide it as n/a.
        result = build_report(offline_settings(), symbols=["Solve"], mints=[STONK])
        solve = next(t for t in result.report.tokens if t.token.symbol == "Solve")
        self.assertTrue(solve.pools_complete)
        self.assertIsNotNone(solve.cash_liquidity_usd)


class CoingeckoPrimaryTests(unittest.TestCase):
    """With a key, the sponsor's per-token pool endpoint is tried first."""

    def test_token_pools_parse_as_coingecko(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixtures = fixtures_copy(Path(tmp))
            source = json.loads((fixtures / "gt.token_pools.stonk.json").read_text())
            source["meta"]["source"] = "coingecko"
            source["meta"]["url"] = ("https://api.coingecko.com/api/v3/onchain/networks/"
                                     "solana/tokens/x/pools?page=1")
            (fixtures / "cg.token_pools.stonk.json").write_text(json.dumps(source))
            settings = Settings(mode="offline", fixture_dir=fixtures, cg_api_key="test")
            from soundings.providers.coingecko import CoinGecko
            from soundings.providers.fixtures import Fixtures
            fetched = CoinGecko(settings, fixtures=Fixtures(fixtures)).token_pools("stonk", STONK)
            self.assertTrue(fetched.ok)
            self.assertEqual(fetched.data[0].source, "coingecko")
            self.assertGreaterEqual(len(fetched.data), 6)

    def test_a_keyed_run_reads_pools_from_coingecko_first(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixtures = fixtures_copy(Path(tmp))
            for slug in ("solve", "buffett", "qern", "stonk", "ant"):
                source = json.loads((fixtures / f"gt.token_pools.{slug}.json").read_text())
                source["meta"]["source"] = "coingecko"
                source["meta"]["url"] = "https://api.coingecko.com/api/v3/x"
                (fixtures / f"cg.token_pools.{slug}.json").write_text(json.dumps(source))
            settings = Settings(mode="offline", fixture_dir=fixtures, cg_api_key="test")
            result = build_report(settings)
            self.assertTrue(all(t.pool_source == "coingecko" for t in result.report.tokens))
            # v5 ④: a full 20-row page is not proof the list ended.  The single-
            # pool tokens are complete; the 20-pool ones are floors until a
            # second page is read to its own short end.
            stonk = next(t for t in result.report.tokens if t.token.symbol == "STONK")
            solve = next(t for t in result.report.tokens if t.token.symbol == "Solve")
            self.assertTrue(solve.pools_complete)
            self.assertFalse(stonk.pools_complete)
            self.assertTrue(stonk.pools_partial)
            self.assertEqual(stonk.pools_pages_read, 1)

    def test_a_refused_coingecko_pool_list_falls_back_with_a_warning(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixtures = fixtures_copy(Path(tmp))
            path = fixtures / "cg.token_pools.stonk.json"
            path.write_text(json.dumps({"meta": {"key": "cg.token_pools.stonk",
                                                 "url": "https://api.coingecko.com/x",
                                                 "status": 429, "source": "coingecko",
                                                 "fetched_at": STAMP},
                                        "body": {"status": {"error_code": 429}}}))
            settings = Settings(mode="offline", fixture_dir=fixtures, cg_api_key="test")
            result = build_report(settings, symbols=["STONK"])
            stonk = result.report.tokens[0]
            self.assertEqual(stonk.pool_source, "geckoterminal")
            self.assertTrue(any("GeckoTerminal used" in w for w in stonk.warnings))
            self.assertEqual(result.ledger.status("pools_cg.stonk"), 429)


class DepthEdgeTests(unittest.TestCase):
    def test_a_zero_impact_rung_does_not_crash_the_interpolation(self):
        quotes = [QuotePoint(1_000, 0.0, 1_000, ("x",)),
                  QuotePoint(10_000, 0.02, 9_800, ("x",)),
                  QuotePoint(100_000, 0.30, 70_000, ("x",))]
        depth = depth_at(quotes, 0.01)
        self.assertEqual(depth.method, "interpolated")
        self.assertGreaterEqual(depth.depth_usd, 1_000)
        self.assertLessEqual(depth.depth_usd, 10_000)
        self.assertIn("floored", depth.note)

    def test_impact_at_a_zero_rung_is_zero_not_an_error(self):
        quotes = [QuotePoint(1_000, 0.0, 1_000, ("x",)),
                  QuotePoint(10_000, 0.02, 9_800, ("x",))]
        self.assertEqual(impact_at(quotes, 500), 0.0)
        self.assertGreater(impact_at(quotes, 5_000), 0.0)

    def test_constant_product_interpolation_stays_inside_the_bracket(self):
        from helpers import cpmm_ladder
        ladder = cpmm_ladder(1_000_000)
        depth = depth_at(ladder, 0.05)
        lower = [q for q in ladder if q.impact <= 0.05][-1]
        upper = [q for q in ladder if q.impact >= 0.05][0]
        self.assertGreaterEqual(depth.depth_usd, lower.size_usd)
        self.assertLessEqual(depth.depth_usd, upper.size_usd)


class MoneyTests(unittest.TestCase):
    def test_a_real_positive_is_not_rounded_to_zero(self):
        self.assertEqual(money(9.45e-7), "<$1")
        self.assertEqual(money(0.0), "$0")
        self.assertEqual(money(None), "n/a")

    def test_large_values_keep_their_scale(self):
        self.assertEqual(money(122_646_783), "$122.65M")


class PositionAndTargetTests(unittest.TestCase):
    def test_position_fills_a_cost_and_a_share(self):
        result = demo_result()
        sized = build_report(offline_settings(), position_usd=25_000)
        for token in sized.report.tokens:
            self.assertIsNotNone(token.position_cost_bps, token.token.symbol)
            self.assertIsNotNone(token.position_share_of_depth, token.token.symbol)
            self.assertGreater(token.position_cost_bps, 0)
        text = render_markdown(sized)
        self.assertIn("Exit $25,000", text)
        self.assertIn("Position check", text)
        # It did not change the measured depth itself.
        self.assertEqual([t.depth.depth_usd for t in result.report.tokens],
                         [t.depth.depth_usd for t in sized.report.tokens])

    def test_a_position_larger_than_the_ladder_uses_the_top_rung(self):
        sized = build_report(offline_settings(), symbols=["Buffett"], position_usd=10_000_000)
        token = sized.report.tokens[0]
        self.assertGreater(token.position_share_of_depth, 1.0)
        self.assertIsNotNone(token.position_cost_bps)

    def test_the_target_is_a_policy_choice_not_a_constant(self):
        five = build_report(offline_settings(), symbols=["Solve"])
        two = build_report(Settings(mode="offline", fixture_dir=FIXTURES, target_impact=0.02),
                           symbols=["Solve"])
        self.assertLess(two.report.tokens[0].depth.depth_usd,
                        five.report.tokens[0].depth.depth_usd)
        self.assertIn("≤2% price impact", render_markdown(two))

    def test_cli_target_and_position_reach_the_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, out, _ = run(["demo", "--out", tmp, "--fixtures", str(FIXTURES),
                                "--symbol", "Solve", "--target", "2", "--position", "5000"])
            self.assertEqual(code, 0)
            payload = json.loads((Path(tmp) / "report.json").read_text())
            self.assertAlmostEqual(payload["target_impact"], 0.02)
            self.assertEqual(payload["position_usd"], 5000)
            self.assertEqual(payload["tokens"][0]["position_usd"], 5000)

    def test_bad_target_and_position_are_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, _, err = run(["demo", "--out", tmp, "--target", "200"])
            self.assertEqual(code, 1)
            self.assertIn("--target", err)
            code, _, err = run(["demo", "--out", tmp, "--position", "-5"])
            self.assertEqual(code, 1)
            self.assertIn("--position", err)


class DiffTests(unittest.TestCase):
    def _write(self, directory: Path, name: str, depth: float) -> Path:
        payload = json.loads((Path(directory) / "report.json").read_text())
        payload["tokens"][0]["depth"]["depth_usd"] = depth
        path = Path(directory) / name
        path.write_text(json.dumps(payload), encoding="utf-8")
        return path

    def test_diff_reports_a_percentage_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            run(["demo", "--out", tmp, "--fixtures", str(FIXTURES)])
            before = self._write(Path(tmp), "before.json", 4_000.0)
            after = self._write(Path(tmp), "after.json", 2_000.0)
            code, out, _ = run(["diff", str(before), str(after)])
            self.assertEqual(code, 0)
            self.assertIn("-50.0%", out)
            self.assertIn("Solve", out)

    def test_diff_json_is_machine_readable(self):
        with tempfile.TemporaryDirectory() as tmp:
            run(["demo", "--out", tmp, "--fixtures", str(FIXTURES)])
            before = self._write(Path(tmp), "before.json", 4_000.0)
            after = self._write(Path(tmp), "after.json", 5_000.0)
            code, out, _ = run(["diff", str(before), str(after), "--json"])
            self.assertEqual(code, 0)
            payload = json.loads(out)
            solve = next(row for row in payload["tokens"] if row["symbol"] == "Solve")
            self.assertAlmostEqual(solve["depth_change"], 0.25)

    def test_a_missing_report_is_an_error_not_a_traceback(self):
        code, _, err = run(["diff", "/no/such/before.json", "/no/such/after.json"])
        self.assertEqual(code, 1)
        self.assertIn("cannot read a report", err)


class StrictTests(unittest.TestCase):
    def test_a_complete_run_is_exit_zero(self):
        # v5: the recorded fixture set carries one page per token, so STONK and
        # ANT are floors (exit 3 is the honest answer for them).  A run with no
        # partial totals — the four single-pool tokens here — is still a clean 0.
        with tempfile.TemporaryDirectory() as tmp:
            code, _, _ = run(["demo", "--out", tmp, "--fixtures", str(FIXTURES),
                              "--symbol", "Solve", "--symbol", "Buffett",
                              "--symbol", "Qern", "--strict"])
            self.assertEqual(code, 0)

    def test_a_degraded_run_can_signal_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixtures = fixtures_copy(Path(tmp))
            set_fixture_status(fixtures, "gt.token_pools.qern", 429)
            out = Path(tmp) / "out"
            code, _, err = run(["demo", "--out", str(out), "--fixtures", str(fixtures),
                                "--strict"])
            self.assertEqual(code, 3)
            self.assertIn("degraded run", err)
            code, _, _ = run(["demo", "--out", str(out), "--fixtures", str(fixtures)])
            self.assertEqual(code, 0)


class HeadlineTests(unittest.TestCase):
    def _report(self, cash=100_000.0, depth=4_000.0, reported=200_000.0):
        token = TokenRef("T", "mintT", 6, "So11111111111111111111111111111111111111112", "x")
        report = TokenReport(token=token, price_usd=1.0,
                            reported_liquidity_usd=reported,
                            reported_liquidity_basis="test", volume_24h_usd=10_000.0,
                            market_cap_usd=None, supply=None, cash_liquidity_usd=cash,
                            quotes=[QuotePoint(1_000, 0.01, 990, ("x",))],
                            pools_complete=True)
        report.depth = type("D", (), {"depth_usd": depth, "bounded": True})()
        return enrich(report)

    def test_no_depth_at_all_says_so(self):
        report = self._report()
        report.depth = None
        #: v6.3 (V6): the router sentence is only allowed when the router is what
        #: failed — the warning is the evidence for that claim.
        report.warnings = list(report.warnings) + [
            "no usable quote rung: 5 of 5 rungs asked failed — NO_ROUTES_FOUND "
            "(HTTP 400)"]
        text = headline(aggregate([report]), 0.05)
        self.assertIn("No token in this sample produced a usable exit quote", text)
        self.assertIn("Nothing is claimed about their depth", text)
        self.assertIn("router route at any rung", text)

    def test_no_cash_basis_still_reports_the_depth_it_has(self):
        report = self._report(cash=None)
        text = headline(aggregate([report]), 0.05)
        self.assertIn("no depth-yield ratio is claimed", text)
        self.assertIn("$4,000", text)

    def test_a_near_empty_pool_is_not_a_missing_one(self):
        report = self._report(cash=0.2, reported=0.2)
        text = headline(aggregate([report]), 0.05)
        self.assertIn("less than $1", text)
        self.assertNotIn("$0 in all", text)

    def test_the_headline_numbers_are_recomputable_from_the_token_rows(self):
        result = demo_result()
        agg = result.report.aggregate
        text = result.report.headline
        self.assertIn(f"${agg.total_basis_liquidity_usd:,.0f}", text)
        self.assertIn(f"${agg.total_depth_on_cash_basis_usd:,.0f}", text)
        self.assertIn(f"${agg.median_depth_usd:,.0f}", text)


class FlowAndFloatTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = demo_result()

    def test_flow_fields_are_filled_from_pool_transactions(self):
        for token in self.result.report.tokens:
            self.assertIsNotNone(token.trades_24h, token.token.symbol)
            self.assertIsNotNone(token.unique_traders_24h, token.token.symbol)
            self.assertIsNotNone(token.trades_per_trader, token.token.symbol)
            self.assertGreater(token.trades_per_trader, 0)

    def test_supply_is_used_for_a_float_ratio(self):
        solve = self.result.report.tokens[0]
        self.assertIsNotNone(solve.supply)
        self.assertIsNotNone(solve.liquidity_to_float)

    def test_the_report_renders_the_flow_table(self):
        text = render_markdown(self.result)
        self.assertIn("## Flow, concentration and supply", text)
        self.assertIn("Trades / wallet", text)
        self.assertIn("not a count of people", text)

    def test_top_pool_share_is_measured(self):
        stonk = next(t for t in self.result.report.tokens if t.token.symbol == "STONK")
        self.assertIsNotNone(stonk.top_pool_share)
        self.assertGreater(stonk.top_pool_share, 0.5)


class Dashboard95Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = demo_result()
        from soundings.report import render_json
        cls.payload = json.loads(render_json(cls.result))
        cls.html = render_dashboard(cls.payload, can_scan=True)

    def test_attribution_is_a_link_not_just_a_sentence(self):
        for url in ("https://www.coingecko.com/en/api", "https://www.geckoterminal.com/",
                    "https://station.jup.ag/docs/apis/swap-api", "https://solana.com/docs/rpc"):
            self.assertIn(url, self.html)

    def test_the_card_carries_its_evidence(self):
        self.assertIn("Evidence behind this card", self.html)
        self.assertIn("api.geckoterminal.com", self.html)
        self.assertIn("200 ok", self.html)

    def test_the_snapshot_age_is_stated(self):
        later = datetime(2026, 12, 10, tzinfo=timezone.utc)
        html = render_dashboard(self.payload, now=later)
        self.assertIn("days ago", html)
        self.assertIn("not today", html)

    def test_a_live_payload_says_live(self):
        payload = dict(self.payload, mode="live")
        html = render_dashboard(payload, now=datetime(2026, 12, 6, tzinfo=timezone.utc))
        self.assertIn("live measurement", html)

    def test_base_path_moves_the_form_and_the_links(self):
        html = render_dashboard(self.payload, can_scan=True, base_path="/soundings",
                                banner="x")
        self.assertIn('action="/soundings/scan"', html)
        self.assertIn('href="/soundings/"', html)

    def test_a_tiny_value_is_not_shown_as_zero(self):
        payload = json.loads(json.dumps(self.payload))
        payload["tokens"][0]["reported_liquidity_usd"] = 9.45e-7
        self.assertIn("&lt;$1", render_dashboard(payload))

    def test_no_script_tag(self):
        self.assertNotIn("<script", self.html.lower())


class BasePathTests(unittest.TestCase):
    def test_normalisation(self):
        self.assertEqual(_normalise_base_path("/soundings/"), "/soundings")
        self.assertEqual(_normalise_base_path("soundings"), "/soundings")
        self.assertEqual(_normalise_base_path("/"), "")
        self.assertEqual(_normalise_base_path(""), "")


class Server95Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        demo_result()  # warm the fixtures
        from soundings.report import write_outputs
        write_outputs(demo_result(), Path(cls.tmp.name))
        cls.calls = []

        def scan(mint):
            cls.calls.append(mint)
            return json.loads(json.dumps(cls._payload()))

        cls._scan = staticmethod(scan)
        cls.server = serve(Path(cls.tmp.name), port=0, scan=scan,
                           base_path="/soundings", rate_limit=0, cache_ttl=300)
        cls.port = cls.server.server_port
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def _payload(cls):
        from soundings.report import render_json
        return json.loads(render_json(demo_result(mints=[STONK])))

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)
        cls.tmp.cleanup()

    def _get(self, path):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{self.port}{path}", timeout=10) as r:
                return r.status, r.read().decode(), dict(r.headers)
        except urllib.error.HTTPError as exc:
            return exc.code, exc.read().decode(), dict(exc.headers)

    def test_the_prefixed_desk_answers(self):
        status, body, _ = self._get("/soundings/")
        self.assertEqual(status, 200)
        self.assertIn('action="/soundings/scan"', body)

    def test_the_root_still_answers_behind_a_proxy(self):
        status, _, _ = self._get("/")
        self.assertEqual(status, 200)

    def test_a_scan_is_cached_for_the_second_visitor(self):
        before = len(self.calls)
        first = self._get(f"/soundings/scan?mint={STONK}")
        second = self._get(f"/soundings/scan?mint={STONK}")
        self.assertEqual(first[0], 200)
        self.assertEqual(second[0], 200)
        self.assertIn("cached result", second[1])
        self.assertEqual(len(self.calls) - before, 1)

    def test_health_names_the_version_and_snapshot(self):
        status, body, _ = self._get("/soundings/health")
        self.assertEqual(status, 200)
        payload = json.loads(body)
        self.assertTrue(payload["ok"])
        self.assertIn("version", payload)
        self.assertIn("generated_at", payload)


class RateLimitTests(unittest.TestCase):
    def test_a_second_distinct_scan_is_rate_limited(self):
        with tempfile.TemporaryDirectory() as tmp:
            from soundings.report import render_json, write_outputs
            write_outputs(demo_result(), Path(tmp))
            payload = json.loads(render_json(demo_result(mints=[STONK])))

            def scan(mint):
                return payload

            server = serve(Path(tmp), port=0, scan=scan, rate_limit=1, cache_ttl=300)
            port = server.server_port
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                def get(path):
                    try:
                        with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}",
                                                    timeout=10) as r:
                            return r.status, r.read().decode(), dict(r.headers)
                    except urllib.error.HTTPError as exc:
                        return exc.code, exc.read().decode(), dict(exc.headers)

                first = get(f"/scan?mint={SOLVE}")
                second = get(f"/scan?mint={STONK}")
                self.assertEqual(first[0], 200)
                self.assertEqual(second[0], 429)
                self.assertIn("retry-after", {k.lower() for k in second[2]})
                third = get(f"/scan?mint={SOLVE}")  # a cached hit is not a new scan
                self.assertEqual(third[0], 200)
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=5)


class TransportPacingTests(unittest.TestCase):
    def test_the_pause_is_taken_between_calls(self):
        clock = {"now": 100.0}
        sleeps = []

        def sleep(seconds):
            sleeps.append(seconds)
            clock["now"] += seconds

        transport = Transport(min_interval=2.0, sleep=sleep,
                              monotonic=lambda: clock["now"])
        transport._pace()
        transport._pace()
        transport._pace()
        self.assertEqual(len(sleeps), 2)
        self.assertAlmostEqual(sleeps[0], 2.0)
        self.assertAlmostEqual(sleeps[1], 2.0)

    def test_no_pause_means_no_sleep(self):
        sleeps = []
        transport = Transport(min_interval=0.0, sleep=sleeps.append)
        transport._pace()
        transport._pace()
        self.assertEqual(sleeps, [])

    def test_retry_after_is_honoured_with_a_cap(self):
        error = urllib.error.HTTPError("http://x", 429, "slow down", {"Retry-After": "3"}, None)
        self.assertEqual(Transport._retry_wait(error, 1), 3.0)
        error = urllib.error.HTTPError("http://x", 429, "slow down", {"Retry-After": "600"}, None)
        self.assertEqual(Transport._retry_wait(error, 1), 8.0)
        error = urllib.error.HTTPError("http://x", 429, "slow down", {}, None)
        self.assertEqual(Transport._retry_wait(error, 2), 3.0)


class SelfQuotedPoolTests(unittest.TestCase):
    def test_a_pool_quoted_in_its_own_token_is_not_liquidity(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixtures = fixtures_copy(Path(tmp))
            path = fixtures / "gt.token_pools.solve.json"
            wrapped = json.loads(path.read_text())
            pool = json.loads(json.dumps(wrapped["body"]["data"][0]))
            pool["attributes"]["address"] = "selfpool"
            pool["attributes"]["reserve_in_usd"] = "999999999"
            pool["relationships"]["quote_token"]["data"]["id"] = \
                pool["relationships"]["base_token"]["data"]["id"]
            wrapped["body"]["data"].append(pool)
            path.write_text(json.dumps(wrapped))
            result = build_report(Settings(mode="offline", fixture_dir=fixtures),
                                  symbols=["Solve"])
            solve = result.report.tokens[0]
            self.assertLess(solve.reported_liquidity_usd, 999_999_999)
            self.assertTrue(any("self-quoted" in w for w in solve.warnings))


if __name__ == "__main__":
    unittest.main()
