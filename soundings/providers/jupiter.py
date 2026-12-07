"""Jupiter — the measurement instrument.

The router is the only party that knows what a sale would actually do right
now, because it is the party that would execute it: it splits the order across
every pool it can reach on Solana and returns both a price impact and the
route it used.  Soundings reads that as ground truth.

Two details matter and are easy to get wrong:

* ``priceImpactPct`` is a *fraction* of 1, not a percentage (0.0506 = 5.06%).
* ``swapUsdValue`` is the USD value of the **output**, not the input.  We use it
  to compute total cost (impact + fees) as ``1 - out/in``.
"""

from __future__ import annotations

import json
from typing import Any

from ..config import Settings
from ..errors import NoQuote
from ..format import size_key
from ..http import Transport
from ..models import QuotePoint
from .base import Fetched, as_float, fixture_response
from .fixtures import Fixtures

SOURCE = "jupiter"


class Jupiter:
    def __init__(self, settings: Settings, transport: Transport | None = None,
                 fixtures: Fixtures | None = None) -> None:
        self.settings = settings
        self.transport = transport or Transport(settings.timeout, settings.retries,
                                                     min_interval=settings.pause_for("jupiter"))
        self.fixtures = fixtures if fixtures is not None else Fixtures(settings.fixture_dir)
        self._seen: dict[str, Fetched] = {}

    def prices(self, mints: list[str]) -> Fetched:
        key = "jup.price"
        if not self.settings.live:
            response = fixture_response(self.fixtures, key)
        else:
            response = self.transport.get_json(
                f"{self.settings.jup_base}/price/v3?ids={','.join(mints)}", SOURCE)
        data = None
        if response.status == 200:
            try:
                data = _parse_prices(response.payload)
            except (ValueError, KeyError, TypeError) as exc:
                response.error = f"unreadable payload: {exc}"
                response.status = 0
                response.payload = None
        return Fetched.from_response(response, data)

    def token(self, slug: str, mint: str) -> Fetched:
        key = f"jup.token.{slug}"
        if mint in self._seen:
            return self._seen[mint]
        if not self.settings.live:
            response = fixture_response(self.fixtures, key)
        else:
            response = self.transport.get_json(
                f"{self.settings.jup_base}/tokens/v2/search?query={mint}", SOURCE)
        data = None
        if response.status == 200:
            if isinstance(response.payload, list):
                #: v6.2 (H3): the first row used to be accepted whatever mint it
                #: described — a search for one token could hand back another's
                #: symbol, decimals and price.  The row has to be *this* mint.
                data = next((row for row in response.payload
                             if isinstance(row, dict) and row.get("id") == mint), None)
                if data is None:
                    response.error = ("token search returned no row for this mint"
                                      if response.payload else "token search returned an empty list")
                    response.status = 0
            else:
                response.error = "token search payload is not a list"
                response.status = 0
                response.payload = None
        fetched = Fetched.from_response(response, data)
        self._seen[mint] = fetched
        return fetched

    def quote(self, slug: str, mint: str, quote_mint: str, size_usd: float,
              price_usd: float, decimals: int | None) -> Fetched:
        """Ask what selling ``size_usd`` worth of ``mint`` returns right now.

        The router takes a **token amount**, not a dollar figure, so the size
        ordered is converted with the price and the mint's decimals.  For a
        token quoted above $1 with few decimals that conversion is lossy, and
        the quote that comes back is for the amount actually sent — not for the
        dollars requested.  v6.1 (G5): the label now follows the amount sent.
        """
        key = f"jup.quote.{slug}.{size_key(size_usd)}"
        if decimals is None:
            #: The dollar size cannot be expressed in tokens without decimals,
            #: and a quote for some other amount is not this rung (v6.2, H3).
            return Fetched(data=None, source=SOURCE, url=f"fixture://{key}", status=0,
                           fetched_at="unknown",
                           error="decimals unavailable: the size cannot be expressed in tokens")
        amount = int(round(size_usd / price_usd * (10 ** decimals)))
        #: A request for zero tokens is not a quote of the size asked for; a
        #: ladder rung that cannot be expressed is a missing rung, not a
        #: measurement of $200 at whatever one token costs.
        if amount <= 0:
            return Fetched(data=None, source=SOURCE, url=f"fixture://{key}", status=0,
                           fetched_at="unknown",
                           error=(f"${size_usd:,.2f} is less than one token at "
                                  f"${price_usd:,.2f} with {decimals} decimals: nothing to send"))
        effective_usd = amount / (10 ** decimals) * price_usd
        request_note = ""
        if size_usd > 0 and abs(effective_usd - size_usd) / size_usd > 0.01:
            request_note = (f"requested ${size_usd:,.2f}, sent {amount / 10 ** decimals:,.6g} "
                            f"token(s) = ${effective_usd:,.2f} at the price used")
        if not self.settings.live:
            response = fixture_response(self.fixtures, key)
        else:
            url = (f"{self.settings.jup_base}/swap/v1/quote?inputMint={mint}"
                   f"&outputMint={quote_mint}&amount={amount}&slippageBps=500")
            response = self.transport.get_json(url, SOURCE)
        if response.status != 200:
            #: A router refusal carries its reason in the body
            #: (``errorCode: NO_ROUTES_FOUND``).  Offline replay has no transport
            #: to fill ``error`` in, so the payload is summarised here too — the
            #: failed-rung summary has to be able to name the cause (v6.2, H6).
            if not response.error and response.payload is not None:
                response.error = json.dumps(response.payload)[:200]
            return Fetched.from_response(response, None)
        try:
            point = _parse_quote(response.payload, effective_usd if request_note else size_usd)
        except NoQuote as exc:
            #: A quote whose body is not a quote is a missing rung, not a
            #: crashed run (v6, N13).
            response.error = str(exc)
            response.status = 0
            return Fetched.from_response(response, None)
        point.request_note = request_note
        return Fetched.from_response(response, point)


def _parse_prices(payload: Any) -> dict[str, dict[str, Any]]:
    if not isinstance(payload, dict):
        raise ValueError("jupiter price payload is not an object")
    out: dict[str, dict[str, Any]] = {}
    for mint, row in payload.items():
        if not isinstance(row, dict):
            continue
        out[mint] = {
            "price_usd": as_float(row.get("usdPrice")),
            "liquidity_usd": as_float(row.get("liquidity")),
            "decimals": row.get("decimals"),
            "change_24h": as_float(row.get("priceChange24h")),
            "created_at": row.get("createdAt"),
        }
    return out


def _parse_quote(payload: Any, size_usd: float) -> QuotePoint:
    if not isinstance(payload, dict) or "priceImpactPct" not in payload:
        raise NoQuote("-", size_usd, json.dumps(payload)[:120] if payload else "empty reply")
    impact = as_float(payload.get("priceImpactPct"))
    proceeds = as_float(payload.get("swapUsdValue"))
    if impact is None or proceeds is None:
        raise NoQuote("-", size_usd, "quote lacked priceImpactPct or swapUsdValue")
    routes: list[str] = []
    for step in payload.get("routePlan") or []:
        label = ((step or {}).get("swapInfo") or {}).get("label")
        if label and label not in routes:
            routes.append(label)
    return QuotePoint(size_usd=size_usd, impact=max(0.0, min(impact, 1.0)),
                      proceeds_usd=max(0.0, proceeds), routes=tuple(routes))
