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
        self.transport = transport or Transport(settings.timeout, settings.retries)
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
                return Fetched.from_response(response, None)
            data = parser(response.payload.get("result"))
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


def _parse_supply(result: Any) -> dict[str, Any] | None:
    if not result or "value" not in result:
        return None
    value = result["value"]
    return {"amount": float(value.get("uiAmount") or 0.0),
            "decimals": int(value.get("decimals") or 0)}


def _parse_largest(result: Any) -> list[dict[str, Any]] | None:
    if not result or "value" not in result:
        return None
    return [{"address": row.get("address"), "amount": float(row.get("uiAmount") or 0.0)}
            for row in result["value"]]


def _parse_owned(result: Any) -> dict[str, Any] | None:
    if not result or "value" not in result:
        return None
    total = 0.0
    accounts = 0
    for row in result["value"]:
        info = (((row or {}).get("account") or {}).get("data") or {}).get("parsed", {}).get("info", {})
        total += float((info.get("tokenAmount") or {}).get("uiAmount") or 0.0)
        accounts += 1
    return {"amount": total, "accounts": accounts}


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
