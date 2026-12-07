"""Coingecko — the sponsor's API, and the primary source wherever it will talk.

Endpoints used
--------------
GET /onchain/networks/solana/new_pools              newest Solana pools
GET /onchain/networks/solana/pools                  top Solana pools by 24h volume
GET /onchain/networks/solana/tokens/{address}/pools one token's pool list, paged
GET /coins/markets                                  price / market cap / volume

v5 ⑧: the per-token snapshot endpoint this module used to expose
(``/tokens/{address}``) was never called by the pipeline while the README
advertised it.  It is gone; every endpoint listed here is one the product
actually reads.

Without a key the onchain endpoints answer 401 ("Requests without API key are
not allowed") and the keyless tier throttles at 429 within a few calls.  Both
refusals are recorded and surfaced; the pipeline then falls back to
GeckoTerminal for pool data and Jupiter for prices, labelling every number
with the source that actually produced it.
"""

from __future__ import annotations

from typing import Any

from ..config import Settings
from ..http import Transport
from ..models import PoolSnapshot
from .base import Fetched, as_float, fixture_response
from .fixtures import Fixtures
from .pools import parse_pool

SOURCE = "coingecko"
KEY = "CG_API_KEY"


class CoinGecko:
    def __init__(self, settings: Settings, transport: Transport | None = None,
                 fixtures: Fixtures | None = None) -> None:
        self.settings = settings
        self.transport = transport or Transport(settings.timeout, settings.retries,
                                                     min_interval=settings.pause_for("coingecko"))
        self.fixtures = fixtures if fixtures is not None else Fixtures(settings.fixture_dir)

    # -- plumbing ---------------------------------------------------------
    def _headers(self) -> dict[str, str]:
        headers = {"accept": "application/json"}
        if self.settings.cg_api_key:
            headers["x-cg-demo-api-key"] = self.settings.cg_api_key
        return headers

    def _fetch(self, key: str, path: str, parser) -> Fetched:
        if not self.settings.live:
            response = fixture_response(self.fixtures, key)
        else:
            response = self.transport.get_json(f"{self.settings.cg_base}{path}", SOURCE,
                                               self._headers())
        data = None
        if response.status == 200:
            try:
                data = parser(response.payload)
            except (ValueError, KeyError, TypeError) as exc:
                #: v6 (N13): an HTTP 200 whose body is not the JSON we expect
                #: (an HTML error page from a proxy, a changed schema) used to
                #: raise ValueError through the CLI as a traceback.  It is a
                #: failed read, so it is recorded as one.
                response.error = f"unreadable payload: {exc}"
                response.status = 0
                response.payload = None
        return Fetched.from_response(response, data)

    # -- endpoints --------------------------------------------------------
    def new_pools(self) -> Fetched:
        return self._fetch("cg.onchain.new_pools", "/onchain/networks/solana/new_pools",
                           _parse_pool_list)

    def top_pools(self, page: int = 1) -> Fetched:
        key = "cg.onchain.pools.top" if page == 1 else f"cg.onchain.pools.top.p{page}"
        path = f"/onchain/networks/solana/pools?page={page}&sort=h24_volume_usd_desc"
        return self._fetch(key, path, _parse_pool_list)

    def token_pools(self, slug: str, mint: str, page: int = 1) -> Fetched:
        """One page of the pools Coingecko lists for a token.

        This is the sponsor's own footprint endpoint, the counterpart of
        GeckoTerminal's ``/tokens/{mint}/pools``.  The pipeline asks for it
        first whether or not a key is set (the endpoint sometimes answers
        without one), pages through it, and records the refusal when there is
        none; GeckoTerminal is the fallback, not the default.
        """
        suffix = "" if page == 1 else f".p{page}"
        return self._fetch(f"cg.token_pools.{slug}{suffix}",
                           f"/onchain/networks/solana/tokens/{mint}/pools?page={page}",
                           _parse_pool_list)

    def markets(self, ids: str) -> Fetched:
        return self._fetch("cg.markets", f"/coins/markets?vs_currency=usd&ids={ids}",
                           _parse_markets)


def _parse_pool_list(payload: Any) -> list[PoolSnapshot]:
    if not isinstance(payload, dict) or "data" not in payload:
        raise ValueError("coingecko pool payload has no data[]")
    return [parse_pool(item, SOURCE) for item in payload["data"]]


def _parse_markets(payload: Any) -> dict[str, dict[str, Any]]:
    if not isinstance(payload, list):
        raise ValueError("coingecko markets payload is not a list")
    out = {}
    for row in payload:
        out[row.get("id", "")] = {
            "price_usd": as_float(row.get("current_price")),
            "market_cap_usd": as_float(row.get("market_cap")),
            "volume_usd_24h": as_float(row.get("total_volume")),
            "change_24h": as_float(row.get("price_change_percentage_24h")),
        }
    return out
