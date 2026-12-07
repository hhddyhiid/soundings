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
    """The id behind a JSON:API relationship, with a chain prefix removed.

    A token id is ``solana_<mint>`` and the prefix is not part of the mint, so
    it is stripped.  A dex id is ``pumpswap`` or ``pump-fun`` — no prefix at
    all — and the old ``split("_", 1)[1]`` raised ``IndexError`` on it and
    returned ``""``, which is why the Fresh launches table had an empty DEX
    column and every token's ``venue`` read ``unknown`` (v6.4, W7).  An id is
    only split when it actually carries a prefix.
    """
    try:
        raw = str(item["relationships"][name]["data"]["id"])
    except (KeyError, TypeError):
        return ""
    return raw.split("_", 1)[1] if "_" in raw else raw


def _txns(h24: dict[str, Any]) -> int | None:
    """Buys + sells, or unknown when either side is missing.

    ``(buys or 0) + (sells or 0)`` quietly halved a pool's trade count when one
    side was absent; the same reasoning as the wallet count (v6, N9).
    """
    buys = as_int(h24.get("buys"))
    sells = as_int(h24.get("sells"))
    if buys is None or sells is None:
        return None
    return buys + sells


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
        txns_24h=_txns(h24_txns),
        source=source,
    )
