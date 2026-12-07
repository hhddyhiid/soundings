"""GeckoTerminal — the keyless read path.

Same JSON:API envelope as Coingecko's onchain API (Coingecko owns both), so it
is a drop-in stand-in for pool data when no Coingecko key is configured.  It
throttles politely and publicly: the pipeline records a 429 instead of hiding
the gap.
"""

from __future__ import annotations

from typing import Any

from ..config import Settings
from ..http import Transport
from ..models import PoolSnapshot
from .base import Fetched, as_float, as_int, fixture_response
from .fixtures import Fixtures
from .pools import parse_pool

SOURCE = "geckoterminal"
VERSION_HEADER = {"accept": "application/json;version=20230302"}


class GeckoTerminal:
    def __init__(self, settings: Settings, transport: Transport | None = None,
                 fixtures: Fixtures | None = None) -> None:
        self.settings = settings
        self.transport = transport or Transport(settings.timeout, settings.retries,
                                                     min_interval=settings.pause_for("geckoterminal"))
        self.fixtures = fixtures if fixtures is not None else Fixtures(settings.fixture_dir)
        self._seen: dict[str, Fetched] = {}

    def _fetch(self, key: str, path: str, parser) -> Fetched:
        # The same request can be reached from two places (resolving a mint and
        # measuring it); ask the network once.
        if path in self._seen:
            return self._seen[path]
        if not self.settings.live:
            response = fixture_response(self.fixtures, key)
        else:
            response = self.transport.get_json(f"{self.settings.gt_base}{path}", SOURCE,
                                               VERSION_HEADER)
        data = None
        if response.status == 200:
            try:
                data = parser(response.payload)
            except (ValueError, KeyError, TypeError) as exc:
                response.error = f"unreadable payload: {exc}"
                response.status = 0
        fetched = Fetched.from_response(response, data)
        self._seen[path] = fetched
        return fetched

    def top_pools(self, page: int = 1) -> Fetched:
        return self._fetch(f"gt.pools.page{page}",
                           f"/networks/solana/pools?page={page}&sort=h24_volume_usd_desc",
                           _parse_pool_list)

    def new_pools(self) -> Fetched:
        return self._fetch("gt.new_pools", "/networks/solana/new_pools", _parse_pool_list)

    def pool(self, slug: str, address: str) -> Fetched:
        return self._fetch(f"gt.pool.{slug}", f"/networks/solana/pools/{address}",
                           _parse_single_pool)

    def token_pools(self, slug: str, mint: str, page: int = 1) -> Fetched:
        """One page of the pools GeckoTerminal lists for a token.

        A page is 20 rows; the caller keeps asking until a short page ends the
        list.  One page is not the whole footprint, and this docstring used to
        say it was (v5 ④)."""
        suffix = "" if page == 1 else f".p{page}"
        return self._fetch(f"gt.token_pools.{slug}{suffix}",
                           f"/networks/solana/tokens/{mint}/pools?page={page}",
                           _parse_pool_list)

    def token_info(self, slug: str, mint: str) -> Fetched:
        """Symbol, decimals and the indexer's own price for a mint.

        This is what lets ``--mint`` name a token the desk has never seen, and
        it is the second opinion on price when the router's price table has no
        row for the mint.
        """
        return self._fetch(f"gt.token.{slug}", f"/networks/solana/tokens/{mint}",
                           _parse_token_info)


def _parse_pool_list(payload: Any) -> list[PoolSnapshot]:
    if not isinstance(payload, dict) or "data" not in payload:
        raise ValueError("geckoterminal pool payload has no data[]")
    return [parse_pool(item, SOURCE) for item in payload["data"]]


def _parse_single_pool(payload: Any) -> PoolSnapshot:
    if not isinstance(payload, dict) or "data" not in payload:
        raise ValueError("geckoterminal pool payload has no data")
    return parse_pool(payload["data"], SOURCE)


def _parse_token_info(payload: Any) -> dict[str, Any]:
    if not isinstance(payload, dict) or "data" not in payload:
        raise ValueError("geckoterminal token payload has no data")
    attrs = (payload["data"] or {}).get("attributes") or {}
    return {
        "symbol": attrs.get("symbol") or "",
        "name": attrs.get("name") or "",
        "decimals": as_int(attrs.get("decimals")),
        "price_usd": as_float(attrs.get("price_usd")),
        "market_cap_usd": as_float(attrs.get("market_cap_usd")),
        "reserve_usd": as_float(attrs.get("total_reserve_in_usd")),
    }
