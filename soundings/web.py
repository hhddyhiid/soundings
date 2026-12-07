"""A one-file dashboard with no build step and no dependencies.

It serves the last report out of the output directory.  The page is rendered
server-side from the same JSON the CLI writes, so what a judge clicks is what
the tests asserted — there is no second code path that can disagree.

The one interaction it offers is the one the product was missing: a mint box
that measures any token, not only the five on the desk.  It is a plain GET
form, so the page needs no JavaScript and the CSP can stay strict.

Operational details that matter on a public URL:

* the form action and links carry ``base_path`` when the app sits behind a
  reverse proxy (the reference deployment lives at ``/soundings/``);
* scans are cached for a few minutes and rate-limited per client address, so
  one visitor cannot turn the owner's IP into a free proxy;
* the page states how old the snapshot is, because a recorded demo served two
  weeks later must not read as today's market.
"""

from __future__ import annotations

import html
import json
import math
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable
from urllib.parse import parse_qs, quote, urlparse

from . import __version__
from .errors import SoundingsError
from .format import bps, floor_mark, money_floor, pct_ceil, pct_floor, price_value, target_pct
from .http import describe_status
from .provenance import is_derived
from .report import gap_sentences, money, pct

#: Sent on every response, including errors and HEADs.
SECURITY_HEADERS: dict[str, str] = {
    "x-content-type-options": "nosniff",
    "referrer-policy": "no-referrer",
    "x-frame-options": "DENY",
    "strict-transport-security": "max-age=31536000",
    "content-security-policy": (
        "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
        "frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
    ),
    "permissions-policy": "geolocation=(), microphone=(), camera=()",
}

#: A scan callback takes a mint address and returns the report payload for it.
Scanner = Callable[[str], dict[str, Any]]

COINGECKO_URL = "https://www.coingecko.com/en/api"
GECKOTERMINAL_URL = "https://www.geckoterminal.com/"
JUPITER_URL = "https://station.jup.ag/docs/apis/swap-api"
SOLANA_RPC_URL = "https://solana.com/docs/rpc"
REPO_URL = "https://github.com/hhddyhiid/soundings"


def _fmt_value(value: Any, unit: str, key: str = "") -> str:
    if value is None:
        return "n/a"
    if unit == "USD" and isinstance(value, (int, float)):
        #: v6.8 (S7): the price a ladder was sized from is not a desk cell.  The
        #: evidence table printed `<$1` for every sub-dollar price, so a reader
        #: could not recompute a rung; it now uses the same ``price_value`` the
        #: Markdown provenance table uses, and the digits are the request's.
        if str(key).startswith("price."):
            return price_value(float(value))
        return money(float(value))
    if unit == "fraction" and isinstance(value, (int, float)):
        return pct(float(value), 2)
    if isinstance(value, float):
        return f"{value:,.6g}"
    return str(value)


def _url_cell(url: Any) -> str:
    text = str(url or "")
    if text.startswith(("https://", "http://")):
        return (f'<a href="{html.escape(text, quote=True)}" rel="noopener noreferrer" '
                f'target="_blank">{html.escape(text[:72])}</a>')
    return html.escape(text)


def _age_text(generated_at: Any, now: datetime) -> str:
    text = str(generated_at or "").strip()
    if not text or text == "unknown":
        return "timestamp unknown"
    try:
        stamp = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return f"recorded {html.escape(text)}"
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    seconds = max(0.0, (now - stamp).total_seconds())
    if seconds < 3600:
        return f"recorded {int(seconds // 60)} min ago"
    if seconds < 86400:
        return f"recorded {seconds / 3600:.1f} h ago"
    days = seconds / 86400
    return f"recorded {days:.1f} days ago"


def _evidence_status(name: str, row: dict[str, Any]) -> str:
    """The status cell of the evidence table.

    v6.9 (U6): a depth row is computed from the quote rows, not read, so no
    request returned its figure (`$4,400` was never quoted).  Printing `200 ok`
    over it credited one call with a size nobody answered; the cell now says
    `derived`, the word the Markdown provenance table uses for the same row.
    """
    if is_derived(name):
        return "derived"
    return describe_status(int(row.get('status') or 0))


def _evidence_details(token: dict[str, Any], index: dict[str, dict[str, Any]],
                      liq_mark: str = "", vol_mark: str = "") -> str:
    refs = token.get("evidence") or {}
    keys = [refs.get(name) for name in ("pools", "price", "liquidity", "cash",
                                        "volume", "depth", "supply")]
    rows = []
    for key in keys:
        row = index.get(str(key)) if key else None
        if not row:
            continue
        #: v6.8 (S7): the evidence table prints the same `§` as the cell above it.
        #: A card said `$6.46M §` and its own evidence row said `$6.46M`, so the
        #: figure and the request behind it disagreed about whether it was a floor.
        name = str(key)
        if name.startswith(("liq.", "cash.")):
            mark = liq_mark
        elif name.startswith("vol."):
            mark = vol_mark
        else:
            mark = ""
        rows.append(
            "<tr>"
            f"<td>{html.escape(str(row.get('label', '')))}</td>"
            f"<td>{html.escape(_fmt_value(row.get('value'), str(row.get('unit', '')), name) + mark)}</td>"
            f"<td>{html.escape(str(row.get('source', '')))}</td>"
            f"<td>{_url_cell(row.get('endpoint'))}</td>"
            f"<td>{html.escape(_evidence_status(name, row))}</td>"
            "</tr>"
        )
    if not rows:
        return ""
    return (
        '<details class="ev"><summary>Evidence behind this card</summary>'
        "<table><thead><tr><th>Figure</th><th>Value</th><th>Source</th>"
        "<th>Request</th><th>Status</th></tr></thead><tbody>"
        + "".join(rows)
        + "</tbody></table></details>"
    )


def _card(token: dict[str, Any], max_depth: float,
          index: dict[str, dict[str, Any]], target: float = 0.05) -> str:
    depth = token.get("depth") or {}
    depth_usd = depth.get("depth_usd") or 0
    width = 100 * (depth_usd / max_depth) if max_depth else 0
    kind = depth.get("kind") or ("measured" if depth.get("bounded") else "")
    if kind == "lower-bound":
        depth_mark = "≥"
    elif kind == "estimate":
        depth_mark = "~"
    else:
        depth_mark = ""
    if token.get("depth_yield_bound") == "upper":
        yield_text = "≤" + pct_ceil(token.get("depth_yield"))
    elif token.get("depth_yield_bound") == "lower":
        #: ``≥`` is truncated: a lower bound rounded up can exclude the truth
        #: (v6.2, H1).
        yield_text = "≥" + pct_floor(token.get("depth_yield"))
    elif token.get("depth_yield_bound") == "unknown-direction":
        #: A floor denominator and a bound numerator cancel; the page says the
        #: direction is unknown instead of drawing a one-ended interval.
        yield_text = f"{pct(token.get('depth_yield'))} (direction unknown)"
    else:
        yield_text = pct(token.get("depth_yield"))
    yield_mark = "~" if token.get("depth_yield_bound") == "estimate" else ""
    safe_usd = depth.get("measured_safe_usd")
    if not token.get("depth"):
        #: v6.6 (Z6): one word for one gap — the CLI and the Markdown desk say
        #: `not measured` for a depth this run did not get, and the card did not.
        depth_line = "not measured"
    elif kind == "lower-bound":
        depth_line = "≥" + money_floor(depth_usd)
    else:
        depth_line = depth_mark + money(depth_usd)
    #: v6.7 (W13): a token with no ladder has no method to describe.  The card
    #: used to fall through to the `else` branch and print "not measured at a
    #: price impact of ≤5%, interpolated between measured quotes" — announcing an
    #: interpolation for a figure that was never computed.
    impact_note = ""
    if token.get("depth"):
        if kind == "lower-bound":
            impact_note = (f" at a price impact of ≤{target_pct(target)}, the largest quoted "
                           f"sale (a lower bound)")
        elif kind == "estimate":
            impact_note = (f" at a price impact of ≤{target_pct(target)}, estimated from the "
                           f"smallest quote's curve")
        else:
            impact_note = (f" at a price impact of ≤{target_pct(target)}, interpolated between "
                           f"measured quotes"
                           + (f"; the largest sale actually quoted inside the target was "
                              f"{money(safe_usd)}" if safe_usd is not None else ""))
    warnings = "".join(f"<li>{html.escape(w)}</li>" for w in token.get("warnings", []))
    routes = sorted({r for q in token.get("quotes", []) for r in q.get("routes", [])})
    complete = token.get("pools_complete", True)
    pool_note = ""
    if not complete and token.get("reported_liquidity_usd") is None:
        pool_note = ("<p class='muted small'>TVL and volume are n/a: the token's pool list could "
                     "not be read this run. These are not measured zeros.</p>")
    elif token.get("liquidity_partial") or token.get("pools_partial") \
            or token.get("volume_partial"):
        #: v6.7 (W13): the mark says which *input* is a floor, the way the CLI
        #: legend does, and TVL and volume stay separately marked (a missing
        #: volume does not make a complete TVL a bound).
        pool_note = ("<p class='muted small'>§ a floor input: the pool list was not read to "
                     "its end, or a pool field was missing — TVL and volume are marked "
                     "separately.</p>")
    flow_bits = []
    if token.get("top_pool_share") is not None:
        #: A share over an incomplete pool list is computed over the pools read;
        #: it can move either way when the rest is read, so it is not a floor.
        read = " (pools read)" if not token.get("pools_complete", True) else ""
        flow_bits.append(f"top pool {pct(token['top_pool_share'])}{read}")
    if token.get("trades_per_trader") is not None:
        flow_bits.append(f"{token['trades_per_trader']:.1f} trades/wallet")
    if token.get("unique_traders_24h") is not None:
        flow_bits.append(f"{token['unique_traders_24h']:,} wallets")
    flow = f"<p class='routes'>{html.escape(' · '.join(flow_bits))}</p>" if flow_bits else ""
    frag = "·" if token.get("fragility") is None else f"{token['fragility']:.0f}/100"
    #: v6.7 (W13): the card marks the same floors the CLI and the Markdown desk
    #: mark, on the cell and not only in a note under it, and a floor figure is
    #: truncated — `24× §` for a churn of 23.9011 is a floor printed outside its
    #: own bound.
    liq_mark = floor_mark(bool(token.get("liquidity_partial")))
    vol_mark = floor_mark(bool(token.get("volume_partial")))
    reported_text = money(token.get("reported_liquidity_usd")) + liq_mark
    cash_text = money(token.get("cash_liquidity_usd")) + liq_mark
    volume_text = money(token.get("volume_24h_usd")) + vol_mark
    if not token.get("depth"):
        safe_text = "n/a"
    elif safe_usd is not None:
        safe_text = money(safe_usd)
    else:
        safe_text = "no quoted sale inside it"
    churn_text = ("n/a" if token.get("churn") is None
                  else f"{math.floor(token['churn']):,.0f}×" + vol_mark)
    impact_text = ("n/a" if token.get("impact_at_10k_bps") is None
                   else bps(token["impact_at_10k_bps"]))
    position = ""
    if token.get("position_usd"):
        if token.get("position_cost_bps") is None:
            position = f"<dt>exit ${token['position_usd']:,.0f}</dt><dd>no ladder</dd>"
        elif token.get("position_cost_kind") == "beyond-ladder":
            position = (f"<dt>exit ${token['position_usd']:,.0f}</dt>"
                        f"<dd>≈{token['position_cost_bps']:,.0f} bps "
                        f"({pct(token.get('position_share_of_depth'))} of depth; extrapolated "
                        f"beyond the ladder)</dd>")
        else:
            position = (f"<dt>exit ${token['position_usd']:,.0f}</dt>"
                        f"<dd>{token['position_cost_bps']:,.0f} bps "
                        f"({pct(token.get('position_share_of_depth'))} of depth)</dd>")
    return f"""
    <article class="card">
      <header>
        <h2>{html.escape(str(token.get('symbol', '?')))}</h2>
        <span class="venue">{html.escape(str(token.get('venue', '')))}</span>
      </header>
      <p class="big">{html.escape(depth_line)}<span class="unit">{html.escape(impact_note)}</span></p>
      <div class="bar"><div class="fill" style="width:{width:.1f}%"></div></div>
      <dl>
        <dt>reported TVL</dt><dd>{html.escape(reported_text)}</dd>
        <dt>cash-quoted TVL</dt><dd>{html.escape(cash_text)}</dd>
        <dt>largest quoted inside the target</dt><dd>{html.escape(safe_text)}</dd>
        <dt>depth yield</dt><dd>{html.escape(yield_mark + yield_text)}</dd>
        <dt>24h volume</dt><dd>{html.escape(volume_text)}</dd>
        <dt>churn</dt><dd>{html.escape(churn_text)}</dd>
        <dt>price impact of a $10k exit</dt><dd>{html.escape(impact_text)}</dd>
        <dt>fragility</dt><dd>{html.escape(frag)}</dd>
        {position}
      </dl>
      {pool_note}
      <p class="routes">{html.escape(' · '.join(routes)) if routes else 'no route labels'}</p>
      {flow}
      {f'<ul class="warn">{warnings}</ul>' if warnings else ''}
      {_evidence_details(token, index, liq_mark, vol_mark)}
    </article>"""


def _scan_form(base_path: str) -> str:
    return f"""
  <form class="scan" method="get" action="{html.escape(base_path, quote=True)}/scan">
    <label for="mint">Measure any Solana token by mint address</label>
    <div class="row">
      <input id="mint" name="mint" type="text" maxlength="44" required
             autocomplete="off" spellcheck="false" placeholder="e.g. 6GmAFSYs4gk3FDao5FzzySQpPZaWsa4rUJHacpMpUNgx">
      <button type="submit">Measure</button>
    </div>
    <p class="hint">Read-only. The address is validated as base58 and sent to GeckoTerminal, Jupiter and Solana RPC.
    Results are cached for a few minutes; the box is rate-limited per visitor.</p>
  </form>"""


def render_dashboard(payload: dict[str, Any], *, can_scan: bool = False,
                     banner: str = "", base_path: str = "",
                     now: datetime | None = None,
                     json_href: str | None = None,
                     json_label: str = "report.json") -> str:
    now = now or datetime.now(timezone.utc)
    tokens = payload.get("tokens", [])
    max_depth = max(((t.get("depth") or {}).get("depth_usd") or 0) for t in tokens) if tokens else 0
    index: dict[str, dict[str, Any]] = {}
    for row in payload.get("evidence", []) or []:
        if isinstance(row, dict) and row.get("key"):
            index[str(row["key"])] = row
    target = float(payload.get("target_impact") or 0.05)
    cards = "".join(_card(t, max_depth, index, target) for t in tokens)
    sources = payload.get("sources", [])
    chips = "".join(
        f"<span class='chip'>{html.escape(str(s['source']))} · {s['ok']}/{s['requests']} ok</span>"
        for s in sources
    )
    warnings = "".join(f"<li>{html.escape(w)}</li>" for w in payload.get("warnings", []))
    launches = payload.get("launches") or {}
    launch_note = ""
    if launches.get("available"):
        launch_note = (f"<p class='muted'>Coingecko listed {launches['count']} new Solana pools at snapshot time; "
                       f"{launches['thin_count']} of them report a reserve under $1,000.</p>")
    context = payload.get("market_context") or {}
    context_note = ""
    if context.get("available"):
        coins = context.get("coins") or {}
        bits = []
        for coin_id in ("solana", "bitcoin"):
            row = coins.get(coin_id) or {}
            if row.get("price_usd") is None:
                continue
            change = row.get("change_24h")
            change_text = "" if change is None else f" ({change:+.1f}% 24h)"
            bits.append(f"{row.get('symbol', coin_id.upper())} ${row['price_usd']:,.2f}{change_text}")
        if bits:
            context_note = f"<p class='muted'>Market context: {' · '.join(bits)} — <span class='small'>Coingecko /coins/markets</span></p>"
    #: v6.7 (W13): the same two sentences the Markdown report prints — the page
    #: used to say "Not measured (shown as n/a, not filled in)" over tokens whose
    #: TVL and volume were measured and only their depth was missing.
    gap_note = "".join(f"<p class='warn'>{html.escape(sentence)}</p>"
                       for sentence in gap_sentences(tokens))
    banner_html = ""
    if banner:
        banner_html = (f'<p class="banner">{html.escape(banner)} · '
                       f'<a href="{html.escape(base_path, quote=True)}/">← back to the desk</a></p>')
    mode = str(payload.get("mode", ""))
    age = _age_text(payload.get("generated_at"), now)
    if mode == "live":
        freshness = f"<span class='chip live'>live measurement · {age}</span>"
    else:
        freshness = (f"<span class='chip snap'>recorded snapshot · {age}</span>"
                     f"<span class='chip'>not today&apos;s market — run <code>make live</code></span>")
    json_link = json_href or f"{html.escape(base_path, quote=True)}/api/report"
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Soundings — Solana long-tail depth</title>
<style>
  :root {{ color-scheme: dark; }}
  body {{ margin:0; background:#0b1220; color:#e8eefc;
         font: 16px/1.5 -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }}
  main {{ max-width: 1100px; margin: 0 auto; padding: 48px 24px 64px; }}
  h1 {{ font-size: 34px; margin: 0 0 4px; letter-spacing: -0.02em; }}
  .tag {{ color:#8fa3c4; margin:0 0 20px; }}
  .banner {{ color:#9fb2d0; margin:-8px 0 24px; font-size:14px; }}
  .banner a {{ color:#6fd3c7; }}
  .headline {{ background:#111c2f; border:1px solid #1e2d47; border-radius:14px; padding:20px 22px;
               font-size:19px; line-height:1.45; }}
  .chips {{ display:flex; gap:8px; flex-wrap:wrap; margin:18px 0 8px; }}
  .chip {{ font-size:13px; color:#9fb2d0; border:1px solid #223350; border-radius:999px; padding:4px 10px; }}
  .chip.live {{ color:#6fd3c7; border-color:#2d5a56; }}
  .chip.snap {{ color:#f4d58d; border-color:#5a4a2d; }}
  .chip code {{ color:#c8d4e8; }}
  .small {{ font-size:12px; color:#7f93b3; }}
  .scan {{ margin:26px 0 6px; background:#0f1a2b; border:1px solid #1e2d47; border-radius:14px; padding:16px 18px; }}
  .scan label {{ display:block; font-size:14px; color:#9fb2d0; margin-bottom:8px; }}
  .scan .row {{ display:flex; gap:10px; flex-wrap:wrap; }}
  .scan input {{ flex:1 1 340px; background:#0b1220; color:#e8eefc; border:1px solid #223350;
                 border-radius:9px; padding:10px 12px; font: 14px/1.2 ui-monospace, SFMono-Regular, Menlo, monospace; }}
  .scan button {{ background:#6fd3c7; color:#08131f; border:0; border-radius:9px; padding:10px 18px;
                  font-weight:600; font-size:14px; cursor:pointer; }}
  .scan .hint {{ color:#65799a; font-size:12px; margin:8px 0 0; }}
  .grid {{ display:grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap:18px; margin-top:24px; }}
  .card {{ background:#0f1a2b; border:1px solid #1e2d47; border-radius:14px; padding:18px 20px; }}
  .card header {{ display:flex; justify-content:space-between; align-items:baseline; }}
  .card h2 {{ margin:0; font-size:22px; }}
  .venue {{ color:#7f93b3; font-size:13px; }}
  .big {{ font-size:26px; font-weight:600; color:#f4d58d; margin:10px 0 6px; }}
  .unit {{ font-size:14px; color:#8fa3c4; font-weight:400; }}
  .bar {{ background:#1a2740; border-radius:6px; height:8px; overflow:hidden; }}
  .fill {{ background:#6fd3c7; height:8px; }}
  dl {{ display:grid; grid-template-columns: 1fr auto; gap:2px 12px; margin:14px 0 6px; font-size:14px; }}
  dt {{ color:#8fa3c4; }} dd {{ margin:0; text-align:right; }}
  .routes {{ color:#6f83a3; font-size:12px; margin:6px 0 0; }}
  .warn {{ color:#e8b4a0; font-size:13px; padding-left:18px; }}
  .muted {{ color:#8fa3c4; font-size:14px; }}
  .error {{ background:#20141a; border:1px solid #4a2733; border-radius:14px; padding:18px 20px; color:#f0c8bb; }}
  .error code {{ color:#f4d58d; }}
  details.ev {{ margin-top:12px; border-top:1px solid #1e2d47; padding-top:10px; }}
  details.ev summary {{ cursor:pointer; color:#9fb2d0; font-size:13px; }}
  details.ev table {{ width:100%; border-collapse:collapse; font-size:12px; margin-top:8px; }}
  details.ev th, details.ev td {{ text-align:left; padding:4px 6px; border-bottom:1px solid #182740; vertical-align:top; }}
  details.ev th {{ color:#8fa3c4; font-weight:500; }}
  details.ev a {{ color:#6fd3c7; text-decoration:none; }}
  footer {{ margin-top:36px; color:#65799a; font-size:13px; }}
  footer a {{ color:#6fd3c7; text-decoration:none; }}
  ul.notes {{ color:#c8d4e8; font-size:14px; }}
</style></head>
<body><main>
  <h1>Soundings</h1>
  <p class="tag">How deep is Solana's long tail, really? · measured {html.escape(str(payload.get('generated_at', '')))}</p>
  {banner_html}
  <p class="headline">{html.escape(str(payload.get('headline', '')))}</p>
  <div class="chips">{chips}{freshness}</div>
  {context_note}
  {gap_note}
  {launch_note}
  {_scan_form(base_path) if can_scan else ''}
  <section class="grid">{cards}</section>
  {f'<h2 style="margin-top:32px;font-size:18px">Caveats</h2><ul class="notes">{warnings}</ul>' if warnings else ''}
  <footer>
    <p>Bars compare each token's exit depth (an estimate wherever it is interpolated) with the deepest exit on the desk. Every figure
    in the desk and flow tables is cited by its row; open
    <a href="{json_link}">{html.escape(json_label)}</a> for the machine-readable version with its evidence ledger.</p>
    <p>Data: <a href="{COINGECKO_URL}" rel="noopener noreferrer" target="_blank">CoinGecko API</a> ·
    <a href="{GECKOTERMINAL_URL}" rel="noopener noreferrer" target="_blank">GeckoTerminal</a> ·
    <a href="{JUPITER_URL}" rel="noopener noreferrer" target="_blank">Jupiter</a> ·
    <a href="{SOLANA_RPC_URL}" rel="noopener noreferrer" target="_blank">Solana RPC</a>.
    Read-only; no wallet is connected and no transaction is signed.</p>
    <p>Soundings {html.escape(__version__)} · <a href="{REPO_URL}" rel="noopener noreferrer" target="_blank">source</a>
    · numbers are the APIs' answers, not a promise about the future.</p>
  </footer>
</main></body></html>"""


def render_error(title: str, message: str, *, can_scan: bool = False,
                 base_path: str = "") -> str:
    back = f"{html.escape(base_path, quote=True)}/"
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Soundings — {html.escape(title)}</title>
<style>
  body {{ margin:0; background:#0b1220; color:#e8eefc;
         font: 16px/1.5 -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }}
  main {{ max-width: 760px; margin: 0 auto; padding: 64px 24px; }}
  h1 {{ font-size: 28px; margin: 0 0 12px; }}
  .error {{ background:#20141a; border:1px solid #4a2733; border-radius:14px; padding:18px 20px; color:#f0c8bb; }}
  .error code {{ color:#f4d58d; }}
  a {{ color:#6fd3c7; }}
  .hint {{ color:#65799a; font-size:14px; }}
</style></head>
<body><main>
  <h1>Soundings</h1>
  <div class="error"><strong>{html.escape(title)}</strong><p>{html.escape(message)}</p></div>
  <p class="hint"><a href="{back}">← back to the desk</a>{' · paste a mint address in the box on the desk page' if can_scan else ''}</p>
</main></body></html>"""


def _client_key(handler) -> str:
    """The visitor's address, not the reverse proxy's.

    v5 ⑩: behind Cloudflare/nginx every request arrives from 127.0.0.1, so a
    limit keyed on ``client_address`` gave every visitor *one shared bucket* —
    a dozen scans and the whole site was locked out for everyone.  The proxy's
    forwarding headers are read first, in the order of trust: Cloudflare's
    single-value header, then X-Real-IP, then the first hop of
    X-Forwarded-For.  A deployment that does not sit behind a proxy that
    overwrites these headers should not expose this port directly; the
    fallback is the socket address.
    """
    headers = getattr(handler, "headers", None)
    if headers is not None:
        for name in ("CF-Connecting-IP", "X-Real-IP"):
            value = (headers.get(name) or "").strip()
            if value:
                return value
        forwarded = (headers.get("X-Forwarded-For") or "").split(",")
        first = forwarded[0].strip() if forwarded else ""
        if first:
            return first
    address = getattr(handler, "client_address", None)
    return address[0] if address else "unknown"


def make_handler(out_dir: Path, scan: Scanner | None = None, *, base_path: str = "",
                 rate_limit: int = 12, cache_ttl: float = 300.0,
                 clock=time.monotonic):
    cache: dict[str, tuple[float, dict[str, Any]]] = {}
    hits: dict[str, list[float]] = {}
    lock = threading.Lock()

    def cached(mint: str) -> dict[str, Any] | None:
        with lock:
            row = cache.get(mint)
            if row and clock() - row[0] < cache_ttl:
                return row[1]
        return None

    def remember(mint: str, payload: dict[str, Any]) -> None:
        with lock:
            cache[mint] = (clock(), payload)

    def within_limit(client: str) -> int | None:
        """None when the scan is allowed, otherwise how long until it is.

        The window is one hour, so the wait is when the oldest hit in the
        bucket falls out of it — not a fixed 600 seconds, which told a visitor
        to come back while the bucket was still full (v6, N12).
        """
        if rate_limit <= 0:
            return None
        now = clock()
        with lock:
            bucket = [t for t in hits.get(client, []) if now - t < 3600]
            if len(bucket) >= rate_limit:
                hits[client] = bucket
                return max(1, int(3600 - (now - bucket[0])) + 1)
            bucket.append(now)
            hits[client] = bucket
            return None

    class Handler(BaseHTTPRequestHandler):
        server_version = f"Soundings/{__version__}"
        sys_version = ""

        def _send(self, status: int, body: bytes, content_type: str, head: bool = False,
                  extra: dict[str, str] | None = None) -> None:
            self.send_response(status)
            self.send_header("content-type", content_type)
            self.send_header("content-length", str(len(body)))
            for name, value in SECURITY_HEADERS.items():
                self.send_header(name, value)
            for name, value in (extra or {}).items():
                self.send_header(name, value)
            self.end_headers()
            if not head:
                self.wfile.write(body)

        def _html(self, status: int, text: str, head: bool,
                  extra: dict[str, str] | None = None) -> None:
            self._send(status, text.encode("utf-8"), "text/html; charset=utf-8", head, extra)

        def do_GET(self) -> None:  # noqa: N802 (http.server API)
            self._route(head=False)

        def do_HEAD(self) -> None:  # noqa: N802 (http.server API)
            self._route(head=True)

        def _route(self, head: bool) -> None:
            parsed = urlparse(self.path)
            path = parsed.path
            if base_path and (path == base_path or path.startswith(base_path + "/")):
                path = path[len(base_path):] or "/"
            if path in ("/", "/index.html"):
                payload = _read_report(out_dir)
                if payload is None:
                    self._send(503, b"report.json not found - run: python -m soundings demo",
                               "text/plain; charset=utf-8", head)
                    return
                self._html(200, render_dashboard(payload, can_scan=scan is not None,
                                                 base_path=base_path), head)
                return
            if path == "/api/report":
                payload = _read_report(out_dir)
                if payload is None:
                    self._send(404, b'{"error":"no report"}', "application/json", head)
                    return
                self._send(200, json.dumps(payload).encode("utf-8"), "application/json", head)
                return
            if path == "/health":
                #: v6.4: a report.json deleted while the server runs used to be
                #: answered with ``{"ok": true}`` and a null timestamp, which is
                #: a health check that passes for a dashboard serving nothing.
                payload = _read_report(out_dir)
                if payload is None:
                    body = json.dumps({"ok": False, "version": __version__,
                                       "report": "missing"}).encode("utf-8")
                    self._send(503, body, "application/json", head)
                    return
                body = json.dumps({"ok": True, "version": __version__,
                                   "generated_at": payload.get("generated_at"),
                                   "mode": payload.get("mode")}).encode("utf-8")
                self._send(200, body, "application/json", head)
                return
            if path in ("/scan", "/api/scan"):
                self._scan(parsed, head, as_json=path == "/api/scan")
                return
            self._send(404, b'{"error":"not found"}', "application/json", head)

        def _scan(self, parsed, head: bool, as_json: bool) -> None:
            mint = (parse_qs(parsed.query).get("mint") or [""])[0].strip()[:64]
            if scan is None:
                self._fail(501, "Scanning is not enabled",
                           "This dashboard serves a recorded report only; start it with "
                           "`python -m soundings serve` to measure a mint from the box.",
                           head, as_json)
                return
            if not mint:
                self._fail(400, "No mint address",
                           "Paste a Solana mint address (base58, 32 bytes) as ?mint=…",
                           head, as_json)
                return
            cached_payload = cached(mint)
            if cached_payload is not None:
                self._deliver(cached_payload, mint, head, as_json, cached=True)
                return
            client = _client_key(self)
            wait = within_limit(client)
            if wait is not None:
                self._fail(429, "Too many scans from this address",
                           "This box is shared and rate-limited. Try again later, or run "
                           "`python -m soundings scan --live --mint <address>` locally.",
                           head, as_json, extra={"retry-after": str(wait)})
                return
            try:
                payload = scan(mint)
            except SoundingsError as exc:
                self._fail(400, "That address could not be measured", str(exc), head, as_json)
                return
            except Exception as exc:  # a broken run must not take the server down
                self._fail(502, "The scan failed", f"{type(exc).__name__}: {exc}", head, as_json)
                return
            remember(mint, payload)
            self._deliver(payload, mint, head, as_json, cached=False)

        def _deliver(self, payload: dict[str, Any], mint: str, head: bool, as_json: bool,
                     cached: bool) -> None:
            if as_json:
                self._send(200, json.dumps(payload).encode("utf-8"), "application/json", head)
                return
            banner = f"Measured mint {mint}" + (" (cached result)" if cached else "")
            #: v6 (N11): the JSON link used to point at /api/report — the desk's
            #: saved report, not the mint this page just measured.  The page now
            #: links the same scan it is showing.
            href = f"{html.escape(base_path, quote=True)}/api/scan?mint={quote(mint)}"
            self._html(200, render_dashboard(payload, can_scan=True, banner=banner,
                                             base_path=base_path, json_href=href,
                                             json_label="this scan's JSON"), head)

        def _fail(self, status: int, title: str, message: str, head: bool,
                  as_json: bool, extra: dict[str, str] | None = None) -> None:
            if as_json:
                body = json.dumps({"error": title, "detail": message}).encode("utf-8")
                self._send(status, body, "application/json", head, extra)
                return
            self._html(status, render_error(title, message, can_scan=scan is not None,
                                            base_path=base_path), head, extra)

        def log_message(self, fmt: str, *args: Any) -> None:  # keep stdout clean
            return

    return Handler


def _read_report(out_dir: Path) -> dict[str, Any] | None:
    path = Path(out_dir) / "report.json"
    if not path.exists():
        return None
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def serve(out_dir: Path, port: int = 8000, host: str = "127.0.0.1",
          scan: Scanner | None = None, *, base_path: str = "",
          rate_limit: int = 12, cache_ttl: float = 300.0) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer((host, port),
                                 make_handler(Path(out_dir), scan, base_path=base_path,
                                              rate_limit=rate_limit, cache_ttl=cache_ttl))
    return server
