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
from ..http import Transport
from ..models import QuotePoint
from .base import Fetched, as_float, fixture_response
from .fixtures import Fixtures

SOURCE = "jupiter"


class Jupiter:
    def __init__(self, settings: Settings, transport: Transport | None = None,
                 fixtures: Fixtures | None = None) -> None:
        self.settings = settings
        self.transport = transport or Transport(settings.timeout, settings.retries)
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
            except ValueError as exc:
                response.error = str(exc)
                response.status = 0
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
        if response.status == 200 and isinstance(response.payload, list):
            data = response.payload[0] if response.payload else None
        fetched = Fetched.from_response(response, data)
        self._seen[mint] = fetched
        return fetched

    def quote(self, slug: str, mint: str, quote_mint: str, size_usd: float,
              price_usd: float, decimals: int) -> Fetched:
        """Ask what selling ``size_usd`` worth of ``mint`` returns right now."""
        amount = int(round(size_usd / price_usd * (10 ** decimals)))
        key = f"jup.quote.{slug}.{int(size_usd)}"
        if not self.settings.live:
            response = fixture_response(self.fixtures, key)
        else:
            url = (f"{self.settings.jup_base}/swap/v1/quote?inputMint={mint}"
                   f"&outputMint={quote_mint}&amount={amount}&slippageBps=500")
            response = self.transport.get_json(url, SOURCE)
        if response.status != 200:
            return Fetched.from_response(response, None)
        point = _parse_quote(response.payload, size_usd)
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
