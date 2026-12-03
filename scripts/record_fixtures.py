#!/usr/bin/env python3
"""Record real HTTP responses into fixtures/recorded/ for offline replay.

Every file this script writes is a verbatim response body wrapped with the
request that produced it (url, status, fetched_at).  Nothing is invented: if a
provider refuses (429/401/404) that refusal is recorded as-is, because the
prototype has to show how it behaves when a source goes away.

Usage
-----
    python3 scripts/record_fixtures.py              # record the curated set
    python3 scripts/record_fixtures.py --only jup   # one group

The script deliberately paces itself: public endpoints (Coingecko without a
key, GeckoTerminal, Jupiter) rate-limit a shared IP, and hammering them is
both rude and useless.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "fixtures" / "recorded"

CG = "https://api.coingecko.com/api/v3"
GT = "https://api.geckoterminal.com/api/v2"
JUP = "https://lite-api.jup.ag"
RPC = "https://api.mainnet-beta.solana.com"

SOL = "So11111111111111111111111111111111111111112"
USDC = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"

# The desk of tokens this first report is built on: the most-traded non-major
# pools seen on Solana at record time (2026-12-03 13:2x HKT).
TOKENS = [
    # symbol, mint, decimals, quote mint, pool address, note
    ("Solve", "DQp7BTxMSEXXfu1tWCWSVXJbXX44dnCT3zBUPL6JDsus", 6, SOL,
     "DQp7BTxMSEXXfu1tWCWSVXJbXX44dnCT3zBUPL6JDsus", "pumpswap, ~$24M daily volume"),
    ("Buffett", "B31XHbSzdex5vTMC9AVNLBq8kjk5bPbPZAkgzUEz6Cf9", 6, SOL,
     "B31XHbSzdex5vTMC9AVNLBq8kjk5bPbPZAkgzUEz6Cf9", "pumpswap, ~$19M daily volume"),
    ("Qern", "6w1ocgzqwa862dmjE4bW3BwMM62QbhUxqayg8weVjkUD", 6, SOL,
     "6w1ocgzqwa862dmjE4bW3BwMM62QbhUxqayg8weVjkUD", "pumpswap, tiny reserve"),
    ("STONK", "6GmAFSYs4gk3FDao5FzzySQpPZaWsa4rUJHacpMpUNgx", 9, SOL,
     "6GmAFSYs4gk3FDao5FzzySQpPZaWsa4rUJHacpMpUNgx", "meteora, mid-cap"),
    ("ANT", "ANTBTZQ1EUuTxUs3tfeampxdqTWPHmwyJmcWj4xoAyNe", 6, USDC,
     "ANTBTZQ1EUuTxUs3tfeampxdqTWPHmwyJmcWj4xoAyNe", "meteora + raydium-clmm, tokenised equity"),
]

LADDER_USD = [1_000, 3_000, 10_000, 30_000, 100_000, 300_000, 1_000_000, 3_000_000]


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def get(url: str, headers: dict | None = None, timeout: int = 30):
    req = urllib.request.Request(url, headers=headers or {"accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", "replace")
    except Exception as exc:  # network trouble is data too
        return -1, json.dumps({"transport_error": repr(exc)})


def save(key: str, url: str, status: int, body: str, note: str | None = None) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    target = OUT / f"{key}.json"
    try:
        payload = json.loads(body)
    except json.JSONDecodeError:
        payload = {"_raw": body}
    wrapped = {
        "meta": {
            "key": key,
            "url": url,
            "status": status,
            "fetched_at": now_iso(),
            "note": note,
        },
        "body": payload,
    }
    target.write_text(json.dumps(wrapped, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"  {key:<42} {status:>4}  {len(body):>7}B  {note or ''}")


def group_geckoterminal() -> None:
    print("geckoterminal")
    for page in (1, 2):
        url = f"{GT}/networks/solana/pools?page={page}&sort=h24_volume_usd_desc"
        status, body = get(url, {"accept": "application/json;version=20230302"})
        save(f"gt.pools.page{page}", url, status, body, "top Solana pools by 24h volume")
        time.sleep(2.5)
    url = f"{GT}/networks/solana/new_pools"
    status, body = get(url, {"accept": "application/json;version=20230302"})
    save("gt.new_pools", url, status, body, "newest Solana pools")
    time.sleep(2.5)
    for sym, mint, _dec, _q, pool, note in TOKENS[:3]:
        url = f"{GT}/networks/solana/pools/{pool}"
        status, body = get(url, {"accept": "application/json;version=20230302"})
        save(f"gt.pool.{sym.lower()}", url, status, body, note)
        time.sleep(2.5)


def group_coingecko() -> None:
    print("coingecko (keyless: expect some 429s, that is the point)")
    url = f"{CG}/onchain/networks/solana/new_pools"
    status, body = get(url)
    save("cg.onchain.new_pools", url, status, body, "universe source A (keyless onchain read)")
    time.sleep(6)
    url = f"{CG}/onchain/networks/solana/pools?page=1&sort=h24_volume_usd_desc"
    status, body = get(url)
    save("cg.onchain.pools.top", url, status, body, "universe source B")
    time.sleep(6)
    ids = "solana,bitcoin"
    url = f"{CG}/coins/markets?vs_currency=usd&ids={ids}&price_change_percentage=24h"
    status, body = get(url)
    save("cg.markets", url, status, body, "token market context")
    time.sleep(6)
    # a deliberate repeat to capture the real throttling response
    url = f"{CG}/coins/categories/list"
    status, body = get(url)
    save("cg.throttled", url, status, body, "recorded rate-limit response")


def group_jupiter() -> None:
    print("jupiter")
    ids = ",".join(t[1] for t in TOKENS)
    url = f"{JUP}/price/v3?ids={ids}"
    status, body = get(url)
    save("jup.price", url, status, body, "prices + reported liquidity for the desk")
    time.sleep(1.5)

    prices = {}
    if status == 200:
        prices = json.loads(body)
    for sym, mint, dec, quote, _pool, note in TOKENS:
        if not prices.get(mint, {}).get("usdPrice"):
            print(f"  ! no price for {sym}, skipping its ladder")
            continue
        if (OUT / f"jup.quote.{sym.lower()}.{LADDER_USD[-1]}.json").exists():
            print(f"  = {sym} ladder already recorded, skipping")
            continue
        price = float(prices[mint]["usdPrice"])
        decimals = int(prices[mint].get("decimals", dec))
        for usd in LADDER_USD:
            amount = int(round(usd / price * (10 ** decimals)))
            url = (f"{JUP}/swap/v1/quote?inputMint={mint}&outputMint={quote}"
                   f"&amount={amount}&slippageBps=500")
            status, body = get(url)
            save(f"jup.quote.{sym.lower()}.{usd}", url, status, body,
                 f"{sym}: sell ${usd:,} worth at record time")
            time.sleep(1.2)
        url = f"{JUP}/tokens/v2/search?query={mint}"
        status, body = get(url)
        save(f"jup.token.{sym.lower()}", url, status, body, "token metadata / holder count")
        time.sleep(1.2)


def group_rpc() -> None:
    print("solana rpc")

    def rpc(method: str, params: list):
        body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
        req = urllib.request.Request(
            RPC, data=body.encode(), headers={"content-type": "application/json"}
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return resp.status, resp.read().decode()
        except urllib.error.HTTPError as exc:
            return exc.code, exc.read().decode()
        except Exception as exc:
            return -1, json.dumps({"transport_error": repr(exc)})

    for sym, mint, *_ in TOKENS[:3]:
        status, body = rpc("getTokenSupply", [mint])
        save(f"rpc.supply.{sym.lower()}", f"{RPC}#getTokenSupply:{mint}", status, body,
             "base mint supply (float share of a pool)")
        time.sleep(1.2)

    # pick a real holder of Solve so "size your own exit" has something to read
    sym, mint = TOKENS[0][0], TOKENS[0][1]
    status, body = rpc("getTokenLargestAccounts", [mint])
    save(f"rpc.largest_accounts.{sym.lower()}", f"{RPC}#getTokenLargestAccounts:{mint}",
         status, body, "largest holders of the base mint")
    owner = None
    if status == 200:
        try:
            accounts = json.loads(body)["result"]["value"]
            if accounts:
                token_account = accounts[0]["address"]
                time.sleep(1.2)
                st, b = rpc("getAccountInfo", [token_account, {"encoding": "base64"}])
                save(f"rpc.account.{sym.lower()}", f"{RPC}#getAccountInfo:{token_account}", st, b,
                     "SPL token account layout -> owner at bytes 32..64")
                if st == 200:
                    import base64
                    data = base64.b64decode(json.loads(b)["result"]["value"]["data"][0])
                    owner = _b58encode(data[32:64])
        except Exception as exc:
            print("  ! largest accounts parse failed:", exc)
    if owner:
        status, body = rpc("getTokenAccountsByOwner", [owner, {"mint": mint}, {"encoding": "jsonParsed"}])
        save(f"rpc.owned.{sym.lower()}", f"{RPC}#getTokenAccountsByOwner:{owner}:{mint}", status, body,
             f"example holder {owner[:6]}... balance of {sym}")
    else:
        print("  ! no holder resolved; wallet fixture skipped")


_B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def _b58encode(data: bytes) -> str:
    num = int.from_bytes(data, "big")
    out = ""
    while num:
        num, rem = divmod(num, 58)
        out = _B58[rem] + out
    pad = len(data) - len(data.lstrip(b"\x00"))
    return "1" * pad + (out or "")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--only", choices=["gt", "cg", "jup", "rpc"], action="append")
    args = ap.parse_args()
    groups = {"gt": group_geckoterminal, "cg": group_coingecko,
              "jup": group_jupiter, "rpc": group_rpc}
    selected = args.only or list(groups)
    for name in selected:
        groups[name]()
    print(f"\nwrote {len(list(OUT.glob('*.json')))} fixtures to {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
