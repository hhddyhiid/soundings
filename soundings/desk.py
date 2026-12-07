"""The five tokens this first report covers, and why they are the desk.

They are not a random sample.  They are the most-traded non-major pools on
Solana at record time (2026-12-03 13:2x HKT), one row per token: what a
trader would actually look at.  The point of the report is that the busiest
pool on the chain can still be the thinnest exit.
"""

from __future__ import annotations

from .models import SOL, USDC, TokenRef

DESK: tuple[TokenRef, ...] = (
    TokenRef(
        symbol="Solve",
        mint="DQp7BTxMSEXXfu1tWCWSVXJbXX44dnCT3zBUPL6JDsus",
        decimals=6,
        quote_mint=SOL,
        venue="pumpswap",
        note="launched hours before the snapshot",
    ),
    TokenRef(
        symbol="Buffett",
        mint="B31XHbSzdex5vTMC9AVNLBq8kjk5bPbPZAkgzUEz6Cf9",
        decimals=6,
        quote_mint=SOL,
        venue="pumpswap",
        note="a memecoin on a single pump.fun pool",
    ),
    TokenRef(
        symbol="Qern",
        mint="6w1ocgzqwa862dmjE4bW3BwMM62QbhUxqayg8weVjkUD",
        decimals=6,
        quote_mint=SOL,
        venue="pumpswap",
        note="picked because its 24h volume was large against a thin reserve at "
             "selection time (a selection reason, not a claim about this snapshot)",
    ),
    TokenRef(
        symbol="STONK",
        mint="6GmAFSYs4gk3FDao5FzzySQpPZaWsa4rUJHacpMpUNgx",
        decimals=9,
        quote_mint=SOL,
        venue="meteora-dlmm",
        note="mid-cap token routed across four venues",
    ),
    TokenRef(
        symbol="ANT",
        mint="ANTBTZQ1EUuTxUs3tfeampxdqTWPHmwyJmcWj4xoAyNe",
        decimals=6,
        quote_mint=USDC,
        venue="meteora + raydium-clmm",
        note="tokenised equity; the deepest of the five",
    ),
)

BY_MINT = {t.mint: t for t in DESK}
BY_SYMBOL = {t.symbol.upper(): t for t in DESK}
