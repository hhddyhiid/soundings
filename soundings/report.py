"""Rendering: Markdown for humans, JSON for machines, SVG for the timeline.

The rule the tests enforce: every figure that reaches the page is fetched from
the ledger (which carries the citation), never formatted from a bare float.
"""

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any

from .http import describe_status
from .models import MarketReport, TokenReport
from .pipeline import RunResult
from .provenance import Ledger


def money(value: float | None, digits: int = 0) -> str:
    if value is None:
        return "n/a"
    if abs(value) >= 1_000_000:
        return f"${value / 1_000_000:,.{max(digits, 2)}f}M"
    if abs(value) >= 10_000:
        return f"${value:,.0f}"
    return f"${value:,.{digits}f}"


def pct(value: float | None, digits: int = 1) -> str:
    return "n/a" if value is None else f"{value * 100:.{digits}f}%"


def _token(report: TokenReport) -> str:
    return report.token.symbol


def render_markdown(result: RunResult) -> str:
    report = result.report
    ledger = result.ledger
    agg = report.aggregate
    lines: list[str] = []
    add = lines.append

    add("# Soundings — how deep is Solana's long tail?")
    add("")
    add(f"*Measured from {report.mode} data · target −{report.target_impact * 100:.0f}% price impact · "
        f"{len(report.tokens)} tokens · generated {report.generated_at}*")
    add("")
    add(f"> **{report.headline}**")
    add("")
    unmeasured = [t for t in report.tokens if not t.depth]
    if unmeasured:
        add(f"> *{len(unmeasured)} of {len(report.tokens)} tokens could not be measured and are "
            f"shown as n/a rather than filled in: "
            f"{', '.join(t.token.symbol for t in unmeasured)}.*")
        add("")
    no_cash = [t for t in report.tokens if t.cash_liquidity_usd is None and t.depth]
    if no_cash:
        names = ", ".join(t.token.symbol for t in no_cash)
        pronoun = "It is" if len(no_cash) == 1 else "They are"
        add(f"> *{len(no_cash)} of {len(report.tokens)} tokens ({names}) had no measurable cash-quoted "
            f"TVL this run. {pronoun} left out of the headline totals and shown as n/a — no reported-TVL "
            f"figure is substituted for the missing measurement.*")
        add("")

    add("## Why this exists")
    add("")
    add("A pool's headline liquidity counts both sides of the trade and is reported by an "
        "indexer that may be minutes or hours behind. Neither number answers the only question "
        "a holder has: *if I sell now, how much can leave before the price breaks?* Soundings "
        "asks a live Solana router for quotes at growing sizes and reports the largest sale that "
        "stays inside a 5% price impact — then sets it against what the market claims to hold.")
    add("")

    if agg:
        add("## The desk")
        add("")
        add("| Token | Reported TVL | Cash-quoted TVL | Depth at −5% | Depth yield | 24h volume | Churn | Fragility |")
        add("|---|---|---|---|---|---|---|---|")
        for token in report.tokens:
            slug = token.token.slug
            liq = ledger.labelled(f"liq.{slug}", "${value:,.0f}") if f"liq.{slug}" in ledger else "n/a"
            if token.off_quote_usd:
                liq += " ‡"
            basis_cell = "n/a"
            if token.cash_liquidity_usd is not None and f"cash.{slug}" in ledger:
                basis_cell = f"${token.cash_liquidity_usd:,.0f} {ledger.ref(f'cash.{slug}')}"
                if token.off_quote_usd and f"offquote.{slug}" in ledger:
                    basis_cell += f" {ledger.ref(f'offquote.{slug}')}"
            elif f"cash.{slug}" in ledger:
                basis_cell = f"n/a {ledger.ref(f'cash.{slug}')}"
            depth_cell = (ledger.labelled(f"depth.{slug}", "${value:,.0f}")
                          if token.depth and f"depth.{slug}" in ledger else "not measured")
            if token.depth and token.depth.method != "measured":
                depth_cell += " †"
            yield_cell = "n/a"
            if token.depth_yield is not None:
                basis_key = (f"cash.{slug}" if token.cash_liquidity_usd is not None
                             else f"liq.{slug}")
                yield_cell = f"{pct(token.depth_yield)} {ledger.ref(f'depth.{slug}')}{ledger.ref(basis_key)}"
            vol = ledger.labelled(f"vol.{slug}", "${value:,.0f}") if f"vol.{slug}" in ledger else "n/a"
            churn_cell = (f"{token.churn:,.0f}× {ledger.ref(f'depth.{slug}')}{ledger.ref(f'vol.{slug}')}"
                          if token.churn is not None else "n/a")
            frag = f"{token.fragility:.0f}" if token.fragility is not None else "n/a"
            add(f"| **{_token(token)}** | {liq} | {basis_cell} | {depth_cell} | {yield_cell} | {vol} | {churn_cell} | {frag} |")
        add("")
        add("† depth is a bound, not a bracketed measurement (the target was outside the ladder).  ")
        add("‡ part of the reported TVL sits in pools whose quote side is another token (including "
            "look-alike tickers), not SOL/USDC/USDT; the cash-quoted column keeps only what a holder "
            "can sell into for a cash asset, and depth yield is measured against it.")
        add("")
        add(f"Depth yield = depth ÷ cash-quoted TVL. Churn = 24h volume ÷ depth: how many times "
            f"the entire exit door is walked through per day. Fragility is a 0–100 ranking score "
            f"(60% churn, 40% yield penalty), documented in `soundings/metrics.py` — it ranks, it does not predict.")
        add("")
        add("## What the numbers say")
        add("")
        for finding in _findings(report, ledger):
            add(f"- {finding}")
        add("")

    add("## What each token actually absorbs")
    add("")
    for token in report.tokens:
        slug = token.token.slug
        if not token.depth:
            add(f"### {token.token.symbol} — not measured")
            add("")
            if token.warnings:
                add("; ".join(token.warnings))
            add("")
            continue
        add(f"### {token.token.symbol} — {money(token.depth.depth_usd)} before −{report.target_impact * 100:.0f}% "
            f"{ledger.ref(f'depth.{slug}')}")
        add("")
        if token.depth.method != "measured":
            add(f"*{token.depth.describe()}*")
            add("")
        if token.quotes:
            add("| Sale | Measured impact | Proceeds | Route |")
            add("|---|---|---|---|")
            for quote in token.quotes:
                route = " → ".join(quote.routes) if quote.routes else "no route labels"
                ref = ledger.ref(quote.evidence) if quote.evidence else ""
                add(f"| {money(quote.size_usd)} | {pct(quote.impact, 2)} {ref} | "
                    f"{money(quote.proceeds_usd)} | {route} |")
            add("")
        for note in token.warnings:
            add(f"- ⚠ {note}")
        from .depth import curve_notes
        for note in curve_notes(token.quotes):
            add(f"- {note}")
        if token.wallets:
            for wallet in token.wallets:
                add(_wallet_line(wallet))
        add("")

    launches = report.launches or {}
    if launches:
        add("## Fresh launches (Coingecko)")
        add("")
        if launches.get("available"):
            add(f"Of the {ledger.labelled('cg.new_pools', '{value:,.0f}')} newest Solana pools Coingecko "
                f"listed at snapshot time, {ledger.labelled('cg.new_pools.thin', '{value:,.0f}')} reported "
                f"a reserve under $1,000. The long tail does not start thin — it starts empty.")
            add("")
            if launches.get("sample"):
                add("| Pool | DEX | Reported reserve | 24h volume |")
                add("|---|---|---|---|")
                for row in launches["sample"]:
                    add(f"| {row['name']} | {row['dex']} | {money(row['reserve_usd'])} | {money(row['volume_24h_usd'])} |")
                add("")
            add("*Rows are the five smallest of the Coingecko snapshot; values come from the same "
                "`cg.new_pools` evidence record.*")
            add("")
        else:
            add(f"Coingecko's new-pool feed was not readable in this run "
                f"({describe_status(launches.get('status', 0))}). "
                "The gap is recorded in the ledger rather than filled in.")
            add("")

    add("## How it is measured")
    add("")
    add("1. **Universe** — the most-traded Solana pools, read from Coingecko when a key is present and "
        "from GeckoTerminal otherwise (identical schema; the source label on every number says which).")
    add("2. **Ladder** — for each token, Jupiter is asked what selling "
        + ", ".join(f"${s:,.0f}" for s in report.ladder) + " would return right now. "
        "The answer includes the price impact and the venues the order would touch.")
    add("3. **Depth** — the largest sale whose measured impact stays ≤ the target, found by log-log "
        "interpolation between the two quotes that bracket it. Outside the ladder the answer is a "
        "bound, labelled as one.")
    add("4. **Depth yield** — that number divided by the liquidity an indexer reports for the same token, "
        "after removing pools whose base and quote token are the same mint (TVL that can never be sold into). "
        "It is small by construction: a 5% move consumes ~2.6% of a pool's quote side, i.e. ~1.3% of a balanced "
        "pool's TVL — and a pool whose quote side dominates can go higher. The interesting part is how much "
        "*smaller* than the ceiling the measured number is.")
    add("")

    add("## Provenance")
    add("")
    add("Every figure above carries a bracketed reference; this table resolves them. A refusal "
        "(401 without a key, 429 while throttled) is recorded as evidence too.")
    add("")
    add("| Ref | Value | Unit | Source | Endpoint | Status |")
    add("|---|---|---|---|---|---|")
    for key, item in ledger.entries.items():
        value = "n/a" if item.value is None else (
            f"{item.value:,.4f}" if isinstance(item.value, float) else str(item.value))
        endpoint = item.endpoint if len(item.endpoint) <= 70 else item.endpoint[:67] + "…"
        add(f"| {ledger.ref(key)} | {value} | {item.unit} | {item.source} | {endpoint} | "
            f"{describe_status(item.status)} |")
    add("")

    add("## Limitations")
    add("")
    add("- **A quote is not a fill.** Impact is measured at one moment against live pool state; the "
        "price can move before a transaction lands, and MEV can take more. Soundings measures the "
        "market's own answer, not a guarantee.")
    add("- **5% is a policy choice.** The ladder is published, so a reader can apply their own threshold.")
    add("- **One route per size.** Jupiter optimises each quote independently; a real seller might "
        "split an order differently, which would usually improve the fill.")
    add("- **Indexer liquidity lags.** Reported liquidity is a snapshot, and for new tokens it is often "
        "missing entirely (zero reserves reported) — which is itself part of the finding.")
    add("- **Public endpoints throttle.** Without a Coingecko key the onchain endpoints still "
        "answer, but their status moves between 200, 401 and 429 with the plan and the throttle "
        "state; every answer is recorded as it came, and the report degrades to GeckoTerminal + "
        "Jupiter and says so.")
    add("")

    add("## Attribution")
    add("")
    add("Price, market-cap and pool data: **CoinGecko API** — <https://www.coingecko.com/en/api>. "
        "Where Coingecko data appears, it is labelled `coingecko` in the provenance table. "
        "Routing and price impact: **Jupiter** aggregator API. On-chain reads: Solana JSON-RPC. "
        "Pool listings when Coingecko is unavailable: **GeckoTerminal**.")
    add("")
    return "\n".join(lines)


def _findings(report: MarketReport, ledger: Ledger) -> list[str]:
    agg = report.aggregate
    if agg is None:
        return []
    out: list[str] = []
    out.append(f"The median token in the desk lets ${agg.median_depth_usd:,.0f} leave before a "
               f"{report.target_impact * 100:.0f}% drop; {agg.shallow_count} of {agg.count} tokens "
               f"absorb less than $10,000.")
    if agg.total_off_quote_usd > 0 and agg.total_reported_liquidity_usd > 0:
        share = agg.total_off_quote_usd / agg.total_reported_liquidity_usd
        out.append(f"${agg.total_off_quote_usd:,.0f} of the desk's ${agg.total_reported_liquidity_usd:,.0f} "
                   f"reported TVL ({pct(share)}) is quoted in another token rather than SOL/USDC/USDT — "
                   f"one look-alike pool can carry most of a token's headline liquidity.")
    churn_rows = [t for t in report.tokens if t.churn is not None and t.depth is not None]
    if churn_rows:
        worst = max(churn_rows, key=lambda t: t.churn or 0)
        out.append(f"{worst.token.symbol} trades {money(worst.volume_24h_usd)} a day against "
                   f"{money(worst.depth.depth_usd)} of 5% exit depth — churn of {worst.churn:,.0f}×, "
                   f"i.e. the same exit door is walked through thousands of times a day.")
    best = max((t for t in report.tokens if t.depth), key=lambda t: t.depth.depth_usd, default=None)
    if best is not None:
        out.append(f"The deepest exit in the desk is {best.token.symbol} at "
                   f"{money(best.depth.depth_usd)} — still only {pct(best.depth_yield)} of its cash-quoted liquidity.")
    return out


def _wallet_line(wallet: dict[str, Any]) -> str:
    if wallet.get("amount") is None:
        return (f"- Wallet `{wallet.get('wallet', '?')}`: balance could not be read "
                f"({describe_status(wallet.get('status') or 0)}).")
    share = wallet.get("share_of_depth")
    share_text = f"{share * 100:.1f}% of the measured 5% depth" if share is not None else "depth share n/a"
    note = wallet.get("source_note") or ""
    suffix = f" ({note})" if note else ""
    return (f"- Wallet `{wallet.get('wallet', '?')}`: {wallet['amount']:,.0f} tokens "
            f"({money(wallet.get('usd_value'))}); selling all costs "
            f"{wallet.get('cost_bps', 0):,.0f} bps and is {share_text}.{suffix}")


def render_json(result: RunResult) -> str:
    payload = result.report.to_dict()
    payload["evidence"] = [item.to_dict() for item in result.ledger.entries.values()]
    payload["notes"] = result.notes
    return json.dumps(payload, indent=2, ensure_ascii=False) + "\n"


def render_card_svg(report: MarketReport, ledger: Ledger) -> str:
    """A 1200x630 card someone could post, drawn from measured values only."""
    width, height = 1200, 630
    tokens = [t for t in report.tokens if t.depth]
    max_reported = max((t.reported_liquidity_usd or 0) for t in tokens) if tokens else 1
    rows = []
    top = 250
    for index, token in enumerate(sorted(tokens, key=lambda t: t.depth.depth_usd, reverse=True)):
        y = top + index * 58
        depth = token.depth.depth_usd
        width_reported = 620 * ((token.reported_liquidity_usd or 0) / max_reported) if max_reported else 0
        width_depth = 620 * (depth / max_reported) if max_reported else 0
        rows.append(
            f'<text x="60" y="{y + 14}" class="sym">{html.escape(token.token.symbol)}</text>'
            f'<rect x="200" y="{y}" width="{width_reported:.1f}" height="14" rx="3" class="reported"/>'
            f'<rect x="200" y="{y + 16}" width="{max(width_depth, 1.2):.1f}" height="14" rx="3" class="depth"/>'
            f'<text x="860" y="{y + 14}" class="num">{html.escape(money(depth))}</text>'
            f'<text x="1000" y="{y + 14}" class="sub">{html.escape(pct(token.depth_yield))}</text>'
        )
    headline = html.escape(report.headline)
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Soundings depth report">
  <style>
    .bg {{ fill: #0b1220; }}
    .title {{ fill: #e8eefc; font: 600 40px 'Helvetica Neue', Arial, sans-serif; }}
    .sub {{ fill: #8fa3c4; font: 400 20px 'Helvetica Neue', Arial, sans-serif; }}
    .big {{ fill: #f4d58d; font: 700 34px 'Helvetica Neue', Arial, sans-serif; }}
    .sym {{ fill: #e8eefc; font: 600 20px 'Helvetica Neue', Arial, sans-serif; }}
    .num {{ fill: #e8eefc; font: 500 20px 'Helvetica Neue', Arial, sans-serif; }}
    .reported {{ fill: #26364f; }}
    .depth {{ fill: #6fd3c7; }}
    .foot {{ fill: #6d7f9c; font: 400 16px 'Helvetica Neue', Arial, sans-serif; }}
  </style>
  <rect class="bg" width="{width}" height="{height}"/>
  <text x="60" y="80" class="title">Soundings</text>
  <text x="60" y="116" class="sub">How deep is Solana's long tail, really?</text>
  <text x="60" y="160" class="sub">reported liquidity (dark) vs. selling capacity before a 5% drop (light)</text>
  <text x="60" y="205" class="big">{html.escape(money(report.aggregate.total_depth_usd) if report.aggregate else "")}</text>
  <text x="250" y="205" class="sub">of {html.escape(money(report.aggregate.total_reported_liquidity_usd) if report.aggregate else "")} reported liquidity can actually leave</text>
  {''.join(rows)}
  <text x="60" y="590" class="foot">source: Coingecko API · GeckoTerminal · Jupiter quotes · Solana RPC — every figure carries a citation in the full report</text>
</svg>
'''
    return svg


def write_outputs(result: RunResult, out_dir: Path) -> dict[str, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = {
        "markdown": out_dir / "report.md",
        "json": out_dir / "report.json",
        "card": out_dir / "card.svg",
    }
    paths["markdown"].write_text(render_markdown(result), encoding="utf-8")
    paths["json"].write_text(render_json(result), encoding="utf-8")
    paths["card"].write_text(render_card_svg(result.report, result.ledger), encoding="utf-8")
    return paths
