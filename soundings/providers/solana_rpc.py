"""Solana JSON-RPC — three reads that make the report about *this* chain.

1. ``getTokenSupply``          how many tokens exist, so the share of supply
                               sitting in one pool can be computed.
2. ``getTokenLargestAccounts`` who holds the float (used to pick a real example
                               holder for the "size your own exit" demo).
3. ``getTokenAccountsByOwner`` what a given wallet holds, so the depth ladder
                               can be read as *your* exit, not an abstract one.

No wallet is ever signed for and no transaction is ever sent: these are all
read-only calls on a public RPC endpoint.
"""

from __future__ import annotations

import base64
import json
from typing import Any

from ..config import Settings
from ..http import Transport
from .base import Fetched, fixture_response
from .fixtures import Fixtures

SOURCE = "solana-rpc"
B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


class SolanaRpc:
    def __init__(self, settings: Settings, transport: Transport | None = None,
                 fixtures: Fixtures | None = None) -> None:
        self.settings = settings
        self.transport = transport or Transport(settings.timeout, settings.retries,
                                                     min_interval=settings.pause_for("solana-rpc"))
        self.fixtures = fixtures if fixtures is not None else Fixtures(settings.fixture_dir)

    def _call(self, key: str, method: str, params: list, parser) -> Fetched:
        if not self.settings.live:
            response = fixture_response(self.fixtures, key)
        else:
            response = self.transport.post_json(
                self.settings.rpc_url, SOURCE,
                {"jsonrpc": "2.0", "id": 1, "method": method, "params": params},
            )
        data = None
        if response.status == 200 and isinstance(response.payload, dict):
            if "error" in response.payload:
                #: v6.1 (G4): a JSON-RPC error delivered with HTTP 200 used to
                #: keep ``status == 200`` and ``data is None``, so ``verify``
                #: counted the failed chain read as ok and exit 0, and the
                #: provenance table showed "200 ok" beside an empty value.
                #: The transport succeeded; the read did not.
                response.status = 0
                response.error = json.dumps(response.payload["error"])[:200]
                response.payload = None
                return Fetched.from_response(response, None)
            result = response.payload.get("result")
            if result is None or result == {} or result == []:
                #: v6.2 (H3): HTTP 200 with ``result: null`` (or an empty object
                #: or list) is a chain read that came back with nothing.  It used
                #: to stay ``status=200``, so ``verify`` counted it as a success.
                response.status = 0
                response.error = "empty result"
                return Fetched.from_response(response, None)
            try:
                data = parser(result)
            except (ValueError, KeyError, TypeError) as exc:
                response.error = f"unreadable payload: {exc}"
                response.status = 0
        return Fetched.from_response(response, data)

    def supply(self, slug: str, mint: str) -> Fetched:
        return self._call(f"rpc.supply.{slug}", "getTokenSupply", [mint], _parse_supply)

    def largest_accounts(self, slug: str, mint: str) -> Fetched:
        return self._call(f"rpc.largest_accounts.{slug}", "getTokenLargestAccounts", [mint],
                          _parse_largest)

    def wallet_balance(self, slug: str, owner: str, mint: str) -> Fetched:
        return self._call(f"rpc.owned.{slug}", "getTokenAccountsByOwner",
                          [owner, {"mint": mint}, {"encoding": "jsonParsed"}],
                          _parse_owned)


def _token_amount(value: Any) -> float | None:
    """A token amount from ``amount``/``decimals``, falling back to ``uiAmount``.

    v6.1 (G4): Solana returns ``uiAmount: null`` when the quantity is outside
    what a JS float can hold, and gives ``amount`` (an integer string) plus
    ``decimals`` at the same time.  ``float(uiAmount or 0.0)`` turned that into
    a confident zero — a supply read as 0, which deleted every ratio that
    divides by it.  ``None`` here means "the chain did not give a usable
    quantity", never "zero".
    """
    if not isinstance(value, dict):
        return None
    raw = value.get("amount")
    decimals = value.get("decimals")
    if raw not in (None, "") and decimals is not None:
        #: Without ``decimals`` the raw integer amount is in base units of an
        #: unknown scale: dividing by 10**0 would understate it by orders of
        #: magnitude, so the fallback to ``uiAmount`` is the honest route (v6.2,
        #: H3).
        try:
            return float(raw) / (10 ** int(decimals))
        except (TypeError, ValueError, OverflowError):
            pass
    ui = value.get("uiAmount")
    if ui is not None and ui != "":
        try:
            return float(ui)
        except (TypeError, ValueError):
            return None
    return None


def _parse_supply(result: Any) -> dict[str, Any] | None:
    if not result or "value" not in result:
        return None
    value = result["value"]
    return {"amount": _token_amount(value),
            "decimals": int((value or {}).get("decimals") or 0)}


def _parse_largest(result: Any) -> list[dict[str, Any]] | None:
    if not result or "value" not in result:
        return None
    return [{"address": row.get("address"), "amount": _token_amount(row)}
            for row in result["value"]]


def _parse_owned(result: Any) -> dict[str, Any] | None:
    if not result or "value" not in result:
        return None
    total = 0.0
    accounts = 0
    known = True
    for row in result["value"]:
        info = (((row or {}).get("account") or {}).get("data") or {}).get("parsed", {}).get("info", {})
        amount = _token_amount(info.get("tokenAmount"))
        if amount is None:
            #: One unreadable account makes the balance unknown: summing the
            #: others would report a smaller holding as if it were the whole.
            known = False
        else:
            total += amount
        accounts += 1
    return {"amount": total if known else None, "accounts": accounts}


def owner_from_token_account(data_b64: str) -> str:
    """SPL token account layout: mint 0..32, owner 32..64."""
    raw = base64.b64decode(data_b64)
    if len(raw) < 64:
        raise ValueError("token account data shorter than 64 bytes")
    return _b58encode(raw[32:64])


def _b58encode(data: bytes) -> str:
    num = int.from_bytes(data, "big")
    out = ""
    while num:
        num, rem = divmod(num, 58)
        out = B58[rem] + out
    pad = len(data) - len(data.lstrip(b"\x00"))
    return "1" * pad + (out or "")
