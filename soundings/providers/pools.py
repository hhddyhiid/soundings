"""Parsing shared by the two indexers.

Coingecko's onchain API and GeckoTerminal's v2 API return the same JSON:API
envelope with the same attribute names, which is why the same parser can serve
both and why switching between them changes the *source label* on a number but
not its meaning.  That equivalence is asserted in the tests.
"""

from __future__ import annotations

from typing import Any

from ..models import PoolSnapshot
from .base import as_float, as_int


def _rel_id(item: dict[str, Any], name: str) -> str:
    try:
        return item["relationships"][name]["data"]["id"].split("_", 1)[1]
    except (KeyError, IndexError, TypeError):
        return ""


def parse_pool(item: dict[str, Any], source: str) -> PoolSnapshot:
    attrs = item.get("attributes", {})
    volume = attrs.get("volume_usd") or {}
    txns = attrs.get("transactions") or {}
    h24_txns = txns.get("h24") or {}
    return PoolSnapshot(
        address=attrs.get("address") or item.get("id", ""),
        name=attrs.get("name") or "",
        dex=_rel_id(item, "dex"),
        base_mint=_rel_id(item, "base_token"),
        quote_mint=_rel_id(item, "quote_token"),
        reserve_usd=as_float(attrs.get("reserve_in_usd")),
        volume_24h_usd=as_float(volume.get("h24")),
        market_cap_usd=as_float(attrs.get("market_cap_usd")),
        created_at=attrs.get("pool_created_at"),
        base_price_usd=as_float(attrs.get("base_token_price_usd")),
        unique_traders_24h=as_int(h24_txns.get("unique_traders")),
        source=source,
    )
