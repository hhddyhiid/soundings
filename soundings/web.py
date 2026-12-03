"""A one-file dashboard with no build step and no dependencies.

It serves the last report out of the output directory.  The page is rendered
server-side from the same JSON the CLI writes, so what a judge clicks is what
the tests asserted — there is no second code path that can disagree.

The one interaction it offers is the one the product was missing: a mint box
that measures any token, not only the five on the desk.  It is a plain GET
form, so the page needs no JavaScript and the CSP can stay strict.
"""

from __future__ import annotations

import html
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable
from urllib.parse import parse_qs, urlparse

from .errors import SoundingsError
from .report import money, pct

#: Sent on every response, including errors and HEADs.
SECURITY_HEADERS: dict[str, str] = {
    "x-content-type-options": "nosniff",
    "referrer-policy": "no-referrer",
    "x-frame-options": "DENY",
    "content-security-policy": (
        "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
        "frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
    ),
    "permissions-policy": "geolocation=(), microphone=(), camera=()",
}

#: A scan callback takes a mint address and returns the report payload for it.
Scanner = Callable[[str], dict[str, Any]]


def _card(token: dict[str, Any], max_liq: float) -> str:
    depth = token.get("depth") or {}
    depth_usd = depth.get("depth_usd") or 0
    liq = token.get("reported_liquidity_usd") or 0
    width = 100 * (depth_usd / max_liq) if max_liq else 0
    warnings = "".join(f"<li>{html.escape(w)}</li>" for w in token.get("warnings", []))
    routes = sorted({r for q in token.get("quotes", []) for r in q.get("routes", [])})
    return f"""
    <article class="card">
      <header>
        <h2>{html.escape(str(token.get('symbol', '?')))}</h2>
        <span class="venue">{html.escape(str(token.get('venue', '')))}</span>
      </header>
      <p class="big">{html.escape(money(depth_usd))}<span class="unit"> before −5%</span></p>
      <div class="bar"><div class="fill" style="width:{width:.1f}%"></div></div>
      <dl>
        <dt>reported TVL</dt><dd>{html.escape(money(liq))}</dd>
        <dt>cash-quoted TVL</dt><dd>{html.escape(money(token.get('cash_liquidity_usd')))}</dd>
        <dt>depth yield</dt><dd>{html.escape(pct(token.get('depth_yield')))}</dd>
        <dt>24h volume</dt><dd>{html.escape(money(token.get('volume_24h_usd')))}</dd>
        <dt>churn</dt><dd>{'' if token.get('churn') is None else f"{token['churn']:,.0f}×"}</dd>
        <dt>price impact of a $10k exit</dt><dd>{'' if token.get('impact_at_10k_bps') is None else f"{token['impact_at_10k_bps']:,.0f} bps"}</dd>
      </dl>
      <p class="routes">{html.escape(' · '.join(routes)) if routes else 'no route labels'}</p>
      {f'<ul class="warn">{warnings}</ul>' if warnings else ''}
    </article>"""


def _scan_form() -> str:
    return """
  <form class="scan" method="get" action="/scan">
    <label for="mint">Measure any Solana token by mint address</label>
    <div class="row">
      <input id="mint" name="mint" type="text" maxlength="44" required
             autocomplete="off" spellcheck="false" placeholder="e.g. 6GmAFSYs4gk3FDao5FzzySQpPZaWsa4rUJHacpMpUNgx">
      <button type="submit">Measure</button>
    </div>
    <p class="hint">Read-only. The address is validated as base58 and sent to GeckoTerminal, Jupiter and Solana RPC.</p>
  </form>"""


def render_dashboard(payload: dict[str, Any], *, can_scan: bool = False,
                     banner: str = "") -> str:
    tokens = payload.get("tokens", [])
    max_liq = max((t.get("reported_liquidity_usd") or 0) for t in tokens) if tokens else 0
    cards = "".join(_card(t, max_liq) for t in tokens)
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
    unmeasured = [str(t.get("symbol", "?")) for t in tokens if not t.get("depth")]
    unmeasured_note = ""
    if unmeasured:
        unmeasured_note = (f"<p class='warn'>Not measured (shown as n/a, not filled in): "
                           f"{html.escape(', '.join(unmeasured))}</p>")
    banner_html = ""
    if banner:
        banner_html = (f'<p class="banner">{html.escape(banner)} · '
                       f'<a href="/">← back to the desk</a></p>')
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
  .tag {{ color:#8fa3c4; margin:0 0 28px; }}
  .banner {{ color:#9fb2d0; margin:-16px 0 24px; font-size:14px; }}
  .banner a {{ color:#6fd3c7; }}
  .headline {{ background:#111c2f; border:1px solid #1e2d47; border-radius:14px; padding:20px 22px;
               font-size:19px; line-height:1.45; }}
  .chips {{ display:flex; gap:8px; flex-wrap:wrap; margin:18px 0 8px; }}
  .chip {{ font-size:13px; color:#9fb2d0; border:1px solid #223350; border-radius:999px; padding:4px 10px; }}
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
  footer {{ margin-top:36px; color:#65799a; font-size:13px; }}
  ul.notes {{ color:#c8d4e8; font-size:14px; }}
</style></head>
<body><main>
  <h1>Soundings</h1>
  <p class="tag">How deep is Solana's long tail, really? · measured {html.escape(str(payload.get('generated_at', '')))}
     · {html.escape(str(payload.get('mode', '')))} data</p>
  {banner_html}
  <p class="headline">{html.escape(str(payload.get('headline', '')))}</p>
  <div class="chips">{chips}</div>
  {unmeasured_note}
  {launch_note}
  {_scan_form() if can_scan else ''}
  <section class="grid">{cards}</section>
  {f'<h2 style="margin-top:32px;font-size:18px">Caveats</h2><ul class="notes">{warnings}</ul>' if warnings else ''}
  <footer>Every number in the Markdown report carries a citation to the request that produced it.
  Data: Coingecko API, GeckoTerminal, Jupiter, Solana RPC.</footer>
</main></body></html>"""


def render_error(title: str, message: str, *, can_scan: bool = False) -> str:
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
  <p class="hint"><a href="/">← back to the desk</a>{' · paste a mint address in the box on the desk page' if can_scan else ''}</p>
</main></body></html>"""


def make_handler(out_dir: Path, scan: Scanner | None = None):
    class Handler(BaseHTTPRequestHandler):
        server_version = "Soundings/0.4"
        sys_version = ""

        def _send(self, status: int, body: bytes, content_type: str, head: bool = False) -> None:
            self.send_response(status)
            self.send_header("content-type", content_type)
            self.send_header("content-length", str(len(body)))
            for name, value in SECURITY_HEADERS.items():
                self.send_header(name, value)
            self.end_headers()
            if not head:
                self.wfile.write(body)

        def _html(self, status: int, text: str, head: bool) -> None:
            self._send(status, text.encode("utf-8"), "text/html; charset=utf-8", head)

        def do_GET(self) -> None:  # noqa: N802 (http.server API)
            self._route(head=False)

        def do_HEAD(self) -> None:  # noqa: N802 (http.server API)
            self._route(head=True)

        def _route(self, head: bool) -> None:
            parsed = urlparse(self.path)
            path = parsed.path
            if path in ("/", "/index.html"):
                payload = _read_report(out_dir)
                if payload is None:
                    self._send(503, b"report.json not found - run: python -m soundings demo",
                               "text/plain; charset=utf-8", head)
                    return
                self._html(200, render_dashboard(payload, can_scan=scan is not None), head)
                return
            if path == "/api/report":
                payload = _read_report(out_dir)
                if payload is None:
                    self._send(404, b'{"error":"no report"}', "application/json", head)
                    return
                self._send(200, json.dumps(payload).encode("utf-8"), "application/json", head)
                return
            if path == "/health":
                self._send(200, b'{"ok":true}', "application/json", head)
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
            try:
                payload = scan(mint)
            except SoundingsError as exc:
                self._fail(400, "That address could not be measured", str(exc), head, as_json)
                return
            except Exception as exc:  # a broken run must not take the server down
                self._fail(502, "The scan failed", f"{type(exc).__name__}: {exc}", head, as_json)
                return
            if as_json:
                self._send(200, json.dumps(payload).encode("utf-8"), "application/json", head)
                return
            banner = f"Measured mint {mint}"
            self._html(200, render_dashboard(payload, can_scan=True, banner=banner), head)

        def _fail(self, status: int, title: str, message: str, head: bool,
                  as_json: bool) -> None:
            if as_json:
                body = json.dumps({"error": title, "detail": message}).encode("utf-8")
                self._send(status, body, "application/json", head)
                return
            self._html(status, render_error(title, message, can_scan=scan is not None), head)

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
          scan: Scanner | None = None) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer((host, port), make_handler(Path(out_dir), scan))
    return server
