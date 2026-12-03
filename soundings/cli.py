"""Command line entry point: ``python -m soundings <command>``."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .config import Settings
from .errors import SoundingsError
from .http import describe_status
from .pipeline import build_report
from .report import money, pct, render_json, render_markdown, write_outputs


def _print_summary(result) -> None:
    report = result.report
    print(f"\nSoundings · {report.generated_at} · {report.mode} data · target −{report.target_impact*100:.0f}%")
    print("=" * 78)
    print(report.headline)
    print("-" * 78)
    print(f"{'token':<10}{'reported':>13}{'cash-quoted':>13}{'depth@5%':>13}{'yield':>8}{'24h vol':>13}{'churn':>9}")
    for token in report.tokens:
        depth = token.depth.depth_usd if token.depth else None
        print(f"{token.token.symbol:<10}{money(token.reported_liquidity_usd):>13}"
              f"{money(token.cash_liquidity_usd):>13}"
              f"{money(depth):>13}{pct(token.depth_yield):>8}"
              f"{money(token.volume_24h_usd):>13}"
              f"{(f'{token.churn:,.0f}x' if token.churn else 'n/a'):>9}")
    print("-" * 78)
    for warning in report.warnings[:6]:
        print(f"! {warning}")
    if result.notes:
        print(f"· {result.notes[0]}")


def _display(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(Path.cwd()))
    except ValueError:
        return str(path)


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
    settings = Settings.from_env(mode="offline", fixture_dir=args.fixtures)
    blocked = _refuse_offline_mints(args.mint, settings.fixture_dir)
    if blocked is not None:
        return blocked
    result = build_report(settings, wallet=args.wallet, symbols=args.symbol,
                          mints=args.mint, synthetic=args.synthetic)
    paths = write_outputs(result, Path(args.out))
    _print_summary(result)
    for path in paths.values():
        print(f"wrote {_display(path)}")
    if args.print_markdown:
        print("\n" + render_markdown(result))
    return 0


def cmd_scan(args: argparse.Namespace) -> int:
    mode = "live" if args.live else "offline"
    settings = Settings.from_env(mode=mode, fixture_dir=args.fixtures)
    if not settings.live:
        blocked = _refuse_offline_mints(args.mint, settings.fixture_dir)
        if blocked is not None:
            return blocked
    result = build_report(settings, wallet=args.wallet, symbols=args.symbol,
                          mints=args.mint, synthetic=args.synthetic)
    paths = write_outputs(result, Path(args.out))
    _print_summary(result)
    print(f"\nwrote {_display(paths['markdown'])}")
    return 0


def cmd_serve(args: argparse.Namespace) -> int:
    from .web import serve

    out = Path(args.out)
    if not (out / "report.json").exists():
        print(f"no report in {out}; run `python -m soundings demo` first", file=sys.stderr)
        return 2
    scan = None
    mode = "offline" if args.offline_scan else "live"
    if not args.no_scan:
        def scan(mint: str) -> dict:
            settings = Settings.from_env(mode=mode, fixture_dir=args.fixtures)
            return json.loads(render_json(build_report(settings, mints=[mint])))

    server = serve(out, port=args.port, host=args.host, scan=scan)
    box = "mint box: off" if scan is None else f"mint box: {mode}"
    print(f"Soundings dashboard on http://{args.host}:{server.server_port}/  ({box}; ctrl-c to stop)")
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
        ("coingecko", lambda: CoinGecko(settings, fixtures=fixtures).new_pools()),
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
            state = "ok" if fetched.ok else describe_status(fetched.status)
            print(f"  {name:<14} {state:<10} {fetched.url[:90]}")
            failures += 0 if fetched.ok else 1
        except Exception as exc:  # a refusal is a result, not a crash
            print(f"  {name:<14} refused    {exc}")
            failures += 1
    return 0 if failures == 0 else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="soundings",
        description="Measure how much of Solana's long tail can actually be sold before the price breaks.",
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
    serve.add_argument("--port", type=int, default=8000)
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--fixtures", default=None, help="fixtures for the mint box when it is offline")
    serve.add_argument("--offline-scan", action="store_true",
                       help="the mint box replays fixtures instead of querying the network")
    serve.add_argument("--no-scan", action="store_true",
                       help="serve the report only, without the mint box")
    serve.set_defaults(func=cmd_serve)

    verify = sub.add_parser("verify", help="check every data source and print its answer")
    verify.add_argument("--live", action="store_true")
    verify.add_argument("--fixtures", default=None)
    verify.set_defaults(func=cmd_verify)
    return parser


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
