"""Command line entry point: ``python -m soundings <command>``."""

from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import replace
from pathlib import Path

from . import __version__
from .config import Settings
from .errors import SoundingsError
from .format import FLOOR_LEGEND, depth_figure, floor_mark, target_pct, yield_figure
from .http import describe_status
from .metrics import for_cli
from .pipeline import build_report
from .report import money, render_json, render_markdown, write_outputs


def _print_summary(result) -> None:
    report = result.report
    print(f"\nSoundings · {report.generated_at} · {report.mode} data · "
          f"target ≤{target_pct(report.target_impact)} price impact")
    print("=" * 78)
    #: v6.10 (N9): the terminal has no "where each depth sits" table, so the
    #: sentence points at the Markdown instead of promising one under the desk.
    print(for_cli(report.headline))
    print("-" * 78)
    depth_label = f"depth@≤{target_pct(report.target_impact)}"
    #: v6.5 (Y3): reported TVL, cash-quoted TVL and 24h volume are floors when
    #: the pool list or one of its fields was incomplete, and the page has always
    #: printed the `§` that says so — the terminal printed the bare number, so
    #: one run described the same token two ways.  The mark comes from
    #: ``format.floor_mark``, the function the Markdown table uses.
    headers = ["token", "reported", "cash-quoted", depth_label, "yield", "24h vol", "churn"]
    body: list[list[str]] = []
    floored = False
    for token in report.tokens:
        #: v6.4 (W5): the summary used to print a lower-bound depth as a plain
        #: number, an upper-bound yield as a bare percentage (live STONK: `9.7%`
        #: here, `at most 9.7%` on the page) and a measured churn of 0 as `n/a`.
        #: The depth/yield marks now come from the same ``format`` helpers the
        #: Markdown table and the card use, and a churn is `n/a` only when it is
        #: unknown — a measured 0 is printed `0x`, because a zero the run
        #: measured is a result, not a missing value.
        depth = depth_figure(token.depth)
        if token.depth is None:
            #: v6.6 (Z6): the page has always said `not measured` where the
            #: terminal said `n/a`; the same gap now has one word in both.
            depth = "not measured"
        yield_text = yield_figure(token.depth_yield, token.depth_yield_bound)
        reported = money(token.reported_liquidity_usd) + floor_mark(token.liquidity_partial)
        cash = money(token.cash_liquidity_usd) + floor_mark(token.liquidity_partial)
        volume = money(token.volume_24h_usd) + floor_mark(token.volume_partial)
        floored = floored or bool(token.liquidity_partial or token.volume_partial)
        #: v6.7 (W13): a floor is truncated, never rounded to nearest — the live
        #: STONK churn 23.9011 printed `24x §`, i.e. a floor outside its own
        #: bound.  Same defect on the page and in the Markdown desk.
        churn = (f"{math.floor(token.churn):,.0f}x{floor_mark(token.volume_partial)}"
                 if token.churn is not None else "n/a")
        body.append([token.token.symbol, reported, cash, depth, yield_text, volume, churn])
    #: v6.6 (Z3): `(direction unknown)` is longer than the old fixed 8-character
    #: yield column, and a widened cell used to push every later column out of
    #: line.  The widths are measured from the cells that will be printed.
    widths = [max([len(headers[column])] + [len(row[column]) for row in body])
              for column in range(len(headers))]
    print("  ".join(f"{headers[column]:<{widths[column]}}" if column == 0
                     else f"{headers[column]:>{widths[column]}}" for column in range(len(headers))))
    for row in body:
        print("  ".join(f"{row[column]:<{widths[column]}}" if column == 0
                        else f"{row[column]:>{widths[column]}}" for column in range(len(row))))
    print("-" * 78)
    if floored:
        #: v6.7 (W8): `§` marks the floor **input**, which is what it means on a
        #: churn (a floor volume divided by an interpolated depth has no
        #: direction of its own), so the legend no longer calls every marked
        #: figure a floor.
        #: v6.9 (U11/T17): the same constant the two cards print, so one mark has
        #: one definition across the CLI, the SVG and the PNG.
        print(FLOOR_LEGEND)
    for warning in report.warnings[:6]:
        print(f"! {warning}")
    if result.notes:
        print(f"· {result.notes[0]}")


def _display(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(Path.cwd()))
    except ValueError:
        return str(path)


def _settings(mode: str, args: argparse.Namespace) -> Settings:
    """Resolve the run's settings, including the two policy knobs.

    ``--target`` turns "5% is a policy choice" into a command: the ladder is
    the same, only the threshold moves.  ``--position`` asks what one specific
    size would cost, rather than making the reader interpolate by eye.
    """
    settings = Settings.from_env(mode=mode, fixture_dir=args.fixtures)
    if getattr(args, "target", None) is not None:
        target = float(args.target)
        #: ``nan < x`` is false and ``inf < 100`` is false, so the old interval
        #: check let both through; ``--position nan`` then produced a ladder with
        #: NaN sizes.  A threshold has to be a finite percentage (v6.2, H3).
        if not math.isfinite(target) or not (0 < target < 100):
            raise SoundingsError("--target must be a percentage between 0 and 100 (e.g. 2.5)")
        settings = replace(settings, target_impact=target / 100.0)
    if getattr(args, "position", None) is not None:
        position = float(args.position)
        if not math.isfinite(position) or position <= 0:
            raise SoundingsError("--position must be a finite, positive number of dollars")
    return settings


def _strict_exit(result, strict: bool) -> int:
    """Exit 3 when a run is degraded and the caller asked to know.

    A judge running `scan --live` should not get a failure just because one
    public endpoint throttled; a scheduled job should be able to tell, so the
    signal exists behind --strict instead of being always on.
    """
    if not strict:
        return 0
    #: v6 (N19): a report with no tokens at all is the loudest degradation
    #: there is; it used to exit 0 because the list comprehension below was
    #: empty.
    if not result.report.tokens:
        print("soundings: degraded run — the report contains no tokens", file=sys.stderr)
        return 3
    degraded = [t.token.symbol for t in result.report.tokens
                if t.depth is None or not t.pools_complete]
    if degraded:
        print(f"soundings: degraded run — not fully measured: {', '.join(degraded)}",
              file=sys.stderr)
        return 3
    return 0


def _missing_offline_records(mints: list[str], fixture_dir: Path | str) -> list[str]:
    """Mints this fixture set has no recording of at all.

    Only well-formed addresses are considered: a malformed one is refused by
    the pipeline with its own message (exit 1), not reported as a missing
    recording.
    """
    from .address import is_address
    from .desk import BY_MINT
    from .providers.fixtures import Fixtures

    fixtures = Fixtures(fixture_dir)
    missing: list[str] = []
    for raw in mints:
        mint = (raw or "").strip()
        if not mint or mint in BY_MINT or not is_address(mint):
            continue
        slug = f"mint-{mint.lower()}"
        if not (fixtures.has(f"gt.token_pools.{slug}") or fixtures.has(f"gt.token.{slug}")):
            missing.append(mint)
    return missing


def _refuse_offline_mints(mints: list[str] | None, fixture_dir: Path | str) -> int | None:
    """S-P1-12: an offline `--mint` with no recording is a refusal, not an empty report.

    Printing "No token could be measured" and exiting 0 looks like a finished
    scan of a token that holds nothing.  The honest answer is that this mode
    has no data for that mint, plus the one command that does.
    """
    if not mints:
        return None
    missing = _missing_offline_records(mints, fixture_dir)
    if not missing:
        return None
    print(
        "soundings: offline mode has no recorded data for " + ", ".join(missing) + ".\n"
        "  fixtures/recorded covers the five desk tokens only, so this run would produce an\n"
        "  empty report that looks like a measured zero. Refusing instead.\n"
        f"  Try: python3 -m soundings scan --live --mint {missing[0]}",
        file=sys.stderr,
    )
    return 2


def cmd_demo(args: argparse.Namespace) -> int:
    settings = _settings("offline", args)
    blocked = _refuse_offline_mints(args.mint, settings.fixture_dir)
    if blocked is not None:
        return blocked
    result = build_report(settings, wallet=args.wallet, symbols=args.symbol,
                          mints=args.mint, synthetic=args.synthetic,
                          position_usd=args.position)
    paths = write_outputs(result, Path(args.out))
    _print_summary(result)
    for path in paths.values():
        print(f"wrote {_display(path)}")
    if args.print_markdown:
        print("\n" + render_markdown(result))
    return _strict_exit(result, args.strict)


def cmd_scan(args: argparse.Namespace) -> int:
    mode = "live" if args.live else "offline"
    settings = _settings(mode, args)
    if not settings.live:
        blocked = _refuse_offline_mints(args.mint, settings.fixture_dir)
        if blocked is not None:
            return blocked
    result = build_report(settings, wallet=args.wallet, symbols=args.symbol,
                          mints=args.mint, synthetic=args.synthetic,
                          position_usd=args.position)
    paths = write_outputs(result, Path(args.out))
    _print_summary(result)
    print(f"\nwrote {_display(paths['markdown'])}")
    return _strict_exit(result, args.strict)


def cmd_serve(args: argparse.Namespace) -> int:
    from .web import serve

    out = Path(args.out)
    if not (out / "report.json").exists():
        print(f"no report in {out}; run `python -m soundings demo` first", file=sys.stderr)
        return 2
    scan = None
    mode = "offline" if args.offline_scan else "live"
    settings = Settings.from_env(mode=mode, fixture_dir=args.fixtures)
    if not args.no_scan:
        def scan(mint: str) -> dict:
            return json.loads(render_json(build_report(settings, mints=[mint])))

    port = args.port if args.port is not None else settings.port
    base_path = args.base_path if args.base_path is not None else settings.base_path
    server = serve(out, port=port, host=args.host, scan=scan, base_path=base_path)
    box = "mint box: off" if scan is None else f"mint box: {mode}"
    suffix = f"{base_path}/" if base_path else ""
    print(f"Soundings dashboard on http://{args.host}:{server.server_port}{suffix}  ({box}; ctrl-c to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")
    finally:
        server.server_close()
    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    """Ping each source once and report what it says. Read-only, no writes."""
    settings = Settings.from_env(mode="live" if args.live else "offline", fixture_dir=args.fixtures)
    from .providers.coingecko import CoinGecko
    from .providers.geckoterminal import GeckoTerminal
    from .providers.fixtures import Fixtures
    from .providers.jupiter import Jupiter
    from .providers.solana_rpc import SolanaRpc

    fixtures = Fixtures(settings.fixture_dir)
    checks = [
        ("coingecko onchain", lambda: CoinGecko(settings, fixtures=fixtures).new_pools()),
        ("coingecko markets", lambda: CoinGecko(settings, fixtures=fixtures).markets(
            "solana,bitcoin")),
        ("geckoterminal", lambda: GeckoTerminal(settings, fixtures=fixtures).top_pools(1)),
        ("jupiter", lambda: Jupiter(settings, fixtures=fixtures).prices(
            ["DQp7BTxMSEXXfu1tWCWSVXJbXX44dnCT3zBUPL6JDsus"])),
        ("solana-rpc", lambda: SolanaRpc(settings, fixtures=fixtures).supply(
            "solve", "DQp7BTxMSEXXfu1tWCWSVXJbXX44dnCT3zBUPL6JDsus")),
    ]
    print(f"Soundings {__version__} · mode={settings.mode} · key={'yes' if settings.cg_api_key else 'no'}")
    failures = 0
    for name, check in checks:
        try:
            fetched = check()
            #: v6.1 (G4): a JSON-RPC error at HTTP 200 is a failed **read**, so
            #: the exit code follows the read (status 200), not the transport.
            state = "ok" if fetched.status == 200 else describe_status(fetched.status)
            print(f"  {name:<14} {state:<10} {fetched.url[:90]}")
            if fetched.error:
                print(f"  {'':<14} {fetched.error[:120]}")
            failures += 0 if fetched.status == 200 else 1
        except Exception as exc:  # a refusal is a result, not a crash
            print(f"  {name:<14} refused    {exc}")
            failures += 1
    return 0 if failures == 0 else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="soundings",
        description="Measure how much a Solana token absorbs at a stated price impact, "
                    "from live router quotes.",
    )
    parser.add_argument("--version", action="version", version=f"soundings {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    def common(p: argparse.ArgumentParser) -> None:
        p.add_argument("--out", default="demo_output", help="output directory (default: demo_output)")
        p.add_argument("--fixtures", default=None, help="fixture directory (offline mode)")
        p.add_argument("--symbol", action="append", help="restrict to a desk token symbol (repeatable)")
        p.add_argument("--mint", action="append", metavar="ADDRESS",
                       help="measure any Solana token by mint address (repeatable); "
                            "without --symbol this replaces the desk")
        p.add_argument("--wallet", default=None,
                       help="Solana wallet address to size the exit for (base58, 32 bytes)")
        p.add_argument("--target", type=float, default=None, metavar="PERCENT",
                       help="price-impact threshold in percent (default 5)")
        p.add_argument("--position", type=float, default=None, metavar="USD",
                       help="also price one specific exit size, in dollars")
        p.add_argument("--strict", action="store_true",
                       help="exit 3 when any token could not be fully measured (for automation)")
        p.add_argument("--synthetic", action="store_true",
                       help="offline only: replay the recorded demo wallet balance instead of reading the chain")

    demo = sub.add_parser("demo", help="run offline from recorded responses (no network, no key)")
    common(demo)
    demo.add_argument("--print-markdown", action="store_true", help="print the full report to stdout")
    demo.set_defaults(func=cmd_demo)

    scan = sub.add_parser("scan", help="measure the desk now (add --live for the network)")
    common(scan)
    scan.add_argument("--live", action="store_true", help="make live requests instead of replaying fixtures")
    scan.set_defaults(func=cmd_scan)

    serve = sub.add_parser("serve", help="serve the last report as a local dashboard")
    serve.add_argument("--out", default="demo_output")
    serve.add_argument("--port", type=int, default=None,
                       help="port (default: $PORT, $SOUNDINGS_PORT, else 8000)")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--base-path", default=None,
                       help="URL prefix when behind a reverse proxy, e.g. /soundings")
    serve.add_argument("--fixtures", default=None, help="fixtures for the mint box when it is offline")
    serve.add_argument("--offline-scan", action="store_true",
                       help="the mint box replays fixtures instead of querying the network")
    serve.add_argument("--no-scan", action="store_true",
                       help="serve the report only, without the mint box")
    serve.set_defaults(func=cmd_serve)

    diff = sub.add_parser("diff", help="compare two saved report.json files")
    diff.add_argument("before", help="older report.json")
    diff.add_argument("after", help="newer report.json")
    diff.add_argument("--json", action="store_true", help="print the comparison as JSON")
    diff.add_argument("--allow-different-targets", action="store_true",
                      help="compare reports measured at different impact thresholds "
                           "(off by default: that is not a time change)")
    diff.set_defaults(func=cmd_diff)

    verify = sub.add_parser("verify", help="check every data source and print its answer")
    verify.add_argument("--live", action="store_true")
    verify.add_argument("--fixtures", default=None)
    verify.set_defaults(func=cmd_verify)
    return parser


def cmd_diff(args: argparse.Namespace) -> int:
    """Week-over-week deltas from two reports: the roadmap's daily run, without
    needing a database.  Both files are the JSON this tool already writes.

    Rows are matched by **mint**, not by ticker.  Two tokens can share a symbol
    (look-alike tickers are a documented feature of this market), and joining on
    the symbol alone would compare one token's depth against another's and call
    the difference a week-over-week change (v5 ⑭).

    v6: two reports measured against different impact thresholds are not a time
    series — a depth of $4,400 at 5% and $1,594 at 2.5% is the same market read
    two ways.  ``diff`` refuses that comparison unless told to.  Rows that carry
    no mint fall back to the symbol, and the output says which join it used.
    """
    try:
        before = json.loads(Path(args.before).read_text(encoding="utf-8"))
        after = json.loads(Path(args.after).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"soundings: cannot read a report: {exc}", file=sys.stderr)
        return 1
    old_target = before.get("target_impact")
    new_target = after.get("target_impact")
    mismatched = (old_target is not None and new_target is not None
                  and abs(float(old_target) - float(new_target)) > 1e-9)
    if mismatched and not getattr(args, "allow_different_targets", False):
        print(
            "soundings: these reports used different impact thresholds "
            f"({target_pct(float(old_target))} vs {target_pct(float(new_target))}); "
            "a depth change between them is not a time change.\n"
            "  Re-run one report with the other's --target, or pass "
            "--allow-different-targets to compare anyway (every change is labelled).",
            file=sys.stderr,
        )
        return 1
    old_tokens = list(before.get("tokens", []))
    new_tokens = list(after.get("tokens", []))
    old, old_ambiguous = _index(old_tokens)
    new, new_ambiguous = _index(new_tokens)
    ambiguous = old_ambiguous | new_ambiguous
    symbols = [str(t.get("symbol")) for t in old_tokens + new_tokens]
    duplicated = {symbol for symbol in symbols if symbols.count(symbol) > 1}
    rows = []
    for identity in sorted(set(old) | set(new)):
        a, b = old.get(identity) or {}, new.get(identity) or {}
        mint = str(a.get("mint") or b.get("mint") or "")
        symbol = str(a.get("symbol") or b.get("symbol") or mint[:6] or "?")
        label = f"{symbol} {mint[:6]}" if symbol in duplicated and mint else symbol
        depth_a = ((a.get("depth") or {}).get("depth_usd"))
        depth_b = ((b.get("depth") or {}).get("depth_usd"))
        change = None
        if identity not in ambiguous and depth_a and depth_b is not None:
            change = (depth_b - depth_a) / depth_a
        matched_on = identity[0]
        if identity in ambiguous:
            matched_on = "ambiguous-symbol"
        elif mismatched:
            matched_on += " (different thresholds)"
        rows.append({
            "symbol": symbol,
            "label": label,
            "mint": mint or None,
            "matched_on": matched_on,
            "depth_before_usd": depth_a,
            "depth_after_usd": depth_b,
            "depth_change": None if change is None else round(change, 4),
            "cash_before_usd": a.get("cash_liquidity_usd"),
            "cash_after_usd": b.get("cash_liquidity_usd"),
            "volume_before_usd": a.get("volume_24h_usd"),
            "volume_after_usd": b.get("volume_24h_usd"),
            "measured_before": a.get("depth") is not None,
            "measured_after": b.get("depth") is not None,
        })
    joins = {row["matched_on"] for row in rows}
    if not rows or joins == {"mint"}:
        join_text = "mint"
    elif all(join.startswith("mint") for join in joins):
        join_text = "mint (rows without a mint fell back to their symbol)"
    else:
        join_text = "mint where available, symbol otherwise; ambiguous symbols are not joined"
    payload = {
        "before": {"generated_at": before.get("generated_at"),
                   "mode": before.get("mode"),
                   "target_impact": old_target},
        "after": {"generated_at": after.get("generated_at"),
                  "mode": after.get("mode"),
                  "target_impact": new_target},
        "matched_on": join_text,
        "same_target": not mismatched,
        "tokens": rows,
    }
    if args.json:
        print(json.dumps(payload, indent=2))
        return 0
    print(f"Soundings diff · {before.get('generated_at', '?')}  ->  {after.get('generated_at', '?')}")
    print(f"matched on: {join_text}" + ("  · different thresholds" if mismatched else ""))
    print(f"{'token':<18}{'depth before':>15}{'depth after':>15}{'change':>10}")
    for row in rows:
        change = row["depth_change"]
        change_text = "n/a" if change is None else f"{change * 100:+.1f}%"
        print(f"{row['label']:<18}{money(row['depth_before_usd']):>15}"
              f"{money(row['depth_after_usd']):>15}{change_text:>10}")
    return 0


def _index(tokens: list[dict]) -> tuple[dict[tuple[str, str], dict], set[tuple[str, str]]]:
    """Identity -> token, plus the identities that collided on one side."""
    out: dict[tuple[str, str], dict] = {}
    ambiguous: set[tuple[str, str]] = set()
    for token in tokens:
        identity = _identity(token)
        if identity in out:
            ambiguous.add(identity)
        out[identity] = token
    return out, ambiguous


def _identity(token: dict) -> tuple[str, str]:
    """A diff row's identity: the mint when the report carries one."""
    mint = str(token.get("mint") or "").strip()
    if mint:
        return ("mint", mint)
    return ("symbol", str(token.get("symbol") or "").strip().upper())


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except SoundingsError as exc:
        print(f"soundings: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
