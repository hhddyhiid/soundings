# Soundings — how deep is Solana's long tail?

*Measured from live data · target −5% price impact · 5 tokens · generated 2026-12-03T05:42:01Z*

> **4 of Solana's most-traded long-tail tokens hold $8,028,352 of cash-quoted liquidity, but only $1,412,780 of it can leave before a 5% drop (17.6%); the median token lets you out with $47,520.**

## Why this exists

A pool's headline liquidity counts both sides of the trade and is reported by an indexer that may be minutes or hours behind. Neither number answers the only question a holder has: *if I sell now, how much can leave before the price breaks?* Soundings asks a live Solana router for quotes at growing sizes and reports the largest sale that stays inside a 5% price impact — then sets it against what the market claims to hold.

## The desk

| Token | Reported TVL | Cash-quoted TVL | Depth at −5% | Depth yield | 24h volume | Churn | Fragility |
|---|---|---|---|---|---|---|---|
| **Solve** | $206,249 [E4] | $206,249 [E5] | not measured | n/a | $25,192,904 [E6] | n/a | n/a |
| **Buffett** | $122,328 [E9] | $122,328 [E10] | $2,004 [E21] | 1.6% [E21][E10] | $20,609,635 [E11] | 10,285× [E21][E11] | 97 |
| **Qern** | $197,762 [E23] | $197,762 [E24] | $3,677 [E35] | 1.9% [E35][E24] | $20,891,291 [E25] | 5,682× [E35][E25] | 96 |
| **STONK** | $122,607,442 [E37] ‡ | $1,864,490 [E38] [E39] | $91,363 [E51] | 4.9% [E51][E38] | $23,379,730 [E40] | 256× [E51][E40] | 78 |
| **ANT** | $6,438,419 [E53] ‡ | $5,637,524 [E54] [E55] | $1,315,737 [E66] | 23.3% [E66][E54] | $41,961,010 [E56] | 32× [E66][E56] | 30 |

† depth is a bound, not a bracketed measurement (the target was outside the ladder).  
‡ part of the reported TVL sits in pools whose quote side is another token (including look-alike tickers), not SOL/USDC/USDT; the cash-quoted column keeps only what a holder can sell into for a cash asset, and depth yield is measured against it.

Depth yield = depth ÷ cash-quoted TVL. Churn = 24h volume ÷ depth: how many times the entire exit door is walked through per day. Fragility is a 0–100 ranking score (60% churn, 40% yield penalty), documented in `soundings/metrics.py` — it ranks, it does not predict.

## What the numbers say

- The median token in the desk lets $47,520 leave before a 5% drop; 2 of 4 tokens absorb less than $10,000.
- $121,543,846 of the desk's $129,572,199 reported TVL (93.8%) is quoted in another token rather than SOL/USDC/USDT — one look-alike pool can carry most of a token's headline liquidity.
- Buffett trades $20.61M a day against $2,004 of 5% exit depth — churn of 10,285×, i.e. the same exit door is walked through thousands of times a day.
- The deepest exit in the desk is ANT at $1.32M — still only 23.3% of its sellable basis.

## What each token actually absorbs

### Solve — not measured

no price: ladder skipped

### Buffett — $2,004 before −5% [E21]

| Sale | Measured impact | Proceeds | Route |
|---|---|---|---|
| $1,000 | 3.34% [E13] | $966 | Pump.fun Amm |
| $3,000 | 6.32% [E14] | $2,808 | Pump.fun Amm |
| $10,000 | 15.46% [E15] | $8,447 | Pump.fun Amm |
| $30,000 | 33.94% [E16] | $19,817 | Pump.fun Amm |
| $100,000 | 62.52% [E17] | $37,472 | Pump.fun Amm |
| $300,000 | 83.24% [E18] | $50,266 | Pump.fun Amm |
| $1.00M | 94.29% [E19] | $57,088 | Pump.fun Amm |
| $3.00M | 98.02% [E20] | $59,391 | Pump.fun Amm |

- largest quote is above 90% impact: effectively unsellable at that size

### Qern — $3,677 before −5% [E35]

| Sale | Measured impact | Proceeds | Route |
|---|---|---|---|
| $1,000 | 2.40% [E27] | $976 | Pump.fun Amm |
| $3,000 | 4.31% [E28] | $2,869 | Pump.fun Amm |
| $10,000 | 10.43% [E29] | $8,952 | Pump.fun Amm |
| $30,000 | 24.28% [E30] | $22,705 | Pump.fun Amm |
| $100,000 | 50.86% [E31] | $49,113 | Pump.fun Amm |
| $300,000 | 75.47% [E32] | $73,553 | Pump.fun Amm |
| $1.00M | 91.09% [E33] | $89,065 | Pump.fun Amm |
| $3.00M | 96.84% [E34] | $94,776 | Pump.fun Amm |

- largest quote is above 90% impact: effectively unsellable at that size

### STONK — $91,363 before −5% [E51]

| Sale | Measured impact | Proceeds | Route |
|---|---|---|---|
| $1,000 | 0.29% [E43] | $997 | Meteora DLMM |
| $3,000 | 0.26% [E44] | $2,991 | Meteora DLMM → Whirlpool → Raydium CLMM |
| $10,000 | 0.67% [E45] | $9,928 | Meteora DLMM → Whirlpool |
| $30,000 | 1.91% [E46] | $29,457 | Whirlpool → Meteora DLMM → BisonFi |
| $100,000 | 5.41% [E47] | $94,694 | Meteora DLMM → BisonFi → Whirlpool |
| $300,000 | 13.75% [E48] | $259,036 | Whirlpool → Meteora DLMM → BisonFi |
| $1.00M | 62.52% [E49] | $375,150 | Meteora DLMM → Manifest → Whirlpool |
| $3.00M | 99.74% [E50] | $7,757 | Manifest |

- ⚠ 98% of reported TVL sits in pools quoted in another token, not in SOL/USDC/USDT
- 1 size step(s) where a bigger sale showed lower impact (routing artefact); the curve is used as measured, not smoothed
- largest quote is above 90% impact: effectively unsellable at that size

### ANT — $1.32M before −5% [E66]

| Sale | Measured impact | Proceeds | Route |
|---|---|---|---|
| $1,000 | 0.00% [E58] | $999 | Meteora DLMM |
| $3,000 | 0.00% [E59] | $2,997 | Meteora DLMM → GoonFi V2 |
| $10,000 | 0.00% [E60] | $9,989 | GoonFi V2 → Meteora DLMM |
| $30,000 | 0.00% [E61] | $29,951 | Meteora DLMM → GoonFi V2 |
| $100,000 | 0.12% [E62] | $99,669 | Raydium CLMM → Meteora DLMM → GoonFi V2 |
| $300,000 | 0.64% [E63] | $297,450 | Meteora DLMM → GoonFi V2 → Raydium CLMM |
| $1.00M | 3.62% [E64] | $961,788 | Meteora DLMM → Raydium CLMM |
| $3.00M | 13.20% [E65] | $2.60M | Meteora DLMM → Raydium CLMM |

- impact jumps more than 5x across one ladder step: depth is sensitive to size

## Fresh launches (Coingecko)

Of the 20 [E67] newest Solana pools Coingecko listed at snapshot time, 4 [E68] reported a reserve under $1,000. The long tail does not start thin — it starts empty.

| Pool | DEX | Reported reserve | 24h volume |
|---|---|---|---|
| MONY / SOL |  | n/a | $17 |
| QTC / SOL |  | n/a | $2,050 |
| BOUNTY / SOL |  | n/a | $207 |
| GLV / SOL |  | n/a | $136 |
| CRASH / SOL |  | n/a | $1 |

*Rows are the five smallest of the Coingecko snapshot; values come from the same `cg.new_pools` evidence record.*

## How it is measured

1. **Universe** — the most-traded Solana pools, read from Coingecko when a key is present and from GeckoTerminal otherwise (identical schema; the source label on every number says which).
2. **Ladder** — for each token, Jupiter is asked what selling $1,000, $3,000, $10,000, $30,000, $100,000, $300,000, $1,000,000, $3,000,000 would return right now. The answer includes the price impact and the venues the order would touch.
3. **Depth** — the largest sale whose measured impact stays ≤ the target, found by log-log interpolation between the two quotes that bracket it. Outside the ladder the answer is a bound, labelled as one.
4. **Depth yield** — that number divided by the liquidity an indexer reports for the same token, after removing pools whose base and quote token are the same mint (TVL that can never be sold into). It is small by construction: a 5% move consumes ~2.6% of a pool's quote side, i.e. ~1.3% of a balanced pool's TVL — and a pool whose quote side dominates can go higher. The interesting part is how much *smaller* than the ceiling the measured number is.

## Provenance

Every figure above carries a bracketed reference; this table resolves them. A refusal (401 without a key, 429 while throttled) is recorded as evidence too.

| Ref | Value | Unit | Source | Endpoint | Status |
|---|---|---|---|---|---|
| [E1] | 20 | pools | coingecko | https://api.coingecko.com/api/v3/onchain/networks/solana/pools?page… | 200 |
| [E2] | 5 | tokens | jupiter | https://lite-api.jup.ag/price/v3?ids=DQp7BTxMSEXXfu1tWCWSVXJbXX44dn… | 200 |
| [E3] | n/a | USD | jupiter | /price/v3 | 0 |
| [E4] | 206,248.6122 | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/DQp7BTx… | 200 |
| [E5] | 206,248.6122 | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/DQp7BTx… | 200 |
| [E6] | 25,192,904.3143 | USD | geckoterminal | pool volume_usd.h24 | 200 |
| [E7] | 1,000,000,000.0000 | tokens | solana-rpc | getTokenSupply | 200 |
| [E8] | 0.0001 | USD | jupiter | /price/v3 | 200 |
| [E9] | 122,327.5164 | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/B31XHbS… | 200 |
| [E10] | 122,327.5164 | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/B31XHbS… | 200 |
| [E11] | 20,609,635.1223 | USD | geckoterminal | pool volume_usd.h24 | 200 |
| [E12] | 1,000,000,000.0000 | tokens | solana-rpc | getTokenSupply | 200 |
| [E13] | 0.0334 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=B31XHbSzdex5vTMC9AV… | 200 |
| [E14] | 0.0632 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=B31XHbSzdex5vTMC9AV… | 200 |
| [E15] | 0.1546 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=B31XHbSzdex5vTMC9AV… | 200 |
| [E16] | 0.3394 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=B31XHbSzdex5vTMC9AV… | 200 |
| [E17] | 0.6252 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=B31XHbSzdex5vTMC9AV… | 200 |
| [E18] | 0.8324 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=B31XHbSzdex5vTMC9AV… | 200 |
| [E19] | 0.9429 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=B31XHbSzdex5vTMC9AV… | 200 |
| [E20] | 0.9802 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=B31XHbSzdex5vTMC9AV… | 200 |
| [E21] | 2,003.7862 | USD | jupiter | derived from measured quotes | 200 |
| [E22] | 0.0002 | USD | jupiter | /price/v3 | 200 |
| [E23] | 197,761.8961 | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/6w1ocgz… | 200 |
| [E24] | 197,761.8961 | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/6w1ocgz… | 200 |
| [E25] | 20,891,291.3442 | USD | geckoterminal | pool volume_usd.h24 | 200 |
| [E26] | 999,999,970.8719 | tokens | solana-rpc | getTokenSupply | 200 |
| [E27] | 0.0240 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6w1ocgzqwa862dmjE4b… | 200 |
| [E28] | 0.0431 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6w1ocgzqwa862dmjE4b… | 200 |
| [E29] | 0.1043 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6w1ocgzqwa862dmjE4b… | 200 |
| [E30] | 0.2428 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6w1ocgzqwa862dmjE4b… | 200 |
| [E31] | 0.5086 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6w1ocgzqwa862dmjE4b… | 200 |
| [E32] | 0.7547 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6w1ocgzqwa862dmjE4b… | 200 |
| [E33] | 0.9109 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6w1ocgzqwa862dmjE4b… | 200 |
| [E34] | 0.9684 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6w1ocgzqwa862dmjE4b… | 200 |
| [E35] | 3,677.0098 | USD | jupiter | derived from measured quotes | 200 |
| [E36] | 0.0621 | USD | jupiter | /price/v3 | 200 |
| [E37] | 122,607,441.6912 | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/6GmAFSY… | 200 |
| [E38] | 1,864,490.1402 | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/6GmAFSY… | 200 |
| [E39] | 120,742,951.5510 | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/6GmAFSY… | 200 |
| [E40] | 23,379,730.4307 | USD | geckoterminal | pool volume_usd.h24 | 200 |
| [E41] | 47,665,942.6508 | USD | geckoterminal | pool market_cap_usd | 200 |
| [E42] | 763,430,672.1890 | tokens | solana-rpc | getTokenSupply | 200 |
| [E43] | 0.0029 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6GmAFSYs4gk3FDao5Fz… | 200 |
| [E44] | 0.0026 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6GmAFSYs4gk3FDao5Fz… | 200 |
| [E45] | 0.0067 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6GmAFSYs4gk3FDao5Fz… | 200 |
| [E46] | 0.0191 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6GmAFSYs4gk3FDao5Fz… | 200 |
| [E47] | 0.0541 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6GmAFSYs4gk3FDao5Fz… | 200 |
| [E48] | 0.1375 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6GmAFSYs4gk3FDao5Fz… | 200 |
| [E49] | 0.6252 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6GmAFSYs4gk3FDao5Fz… | 200 |
| [E50] | 0.9974 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6GmAFSYs4gk3FDao5Fz… | 200 |
| [E51] | 91,362.9816 | USD | jupiter | derived from measured quotes | 200 |
| [E52] | 112.8454 | USD | jupiter | /price/v3 | 200 |
| [E53] | 6,438,418.8008 | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/ANTBTZQ… | 200 |
| [E54] | 5,637,523.9003 | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/ANTBTZQ… | 200 |
| [E55] | 800,894.9005 | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/ANTBTZQ… | 200 |
| [E56] | 41,961,009.7202 | USD | geckoterminal | pool volume_usd.h24 | 200 |
| [E57] | 39,409.0757 | tokens | solana-rpc | getTokenSupply | 200 |
| [E58] | 0.0000 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=ANTBTZQ1EUuTxUs3tfe… | 200 |
| [E59] | 0.0000 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=ANTBTZQ1EUuTxUs3tfe… | 200 |
| [E60] | 0.0000 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=ANTBTZQ1EUuTxUs3tfe… | 200 |
| [E61] | 0.0000 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=ANTBTZQ1EUuTxUs3tfe… | 200 |
| [E62] | 0.0012 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=ANTBTZQ1EUuTxUs3tfe… | 200 |
| [E63] | 0.0064 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=ANTBTZQ1EUuTxUs3tfe… | 200 |
| [E64] | 0.0362 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=ANTBTZQ1EUuTxUs3tfe… | 200 |
| [E65] | 0.1320 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=ANTBTZQ1EUuTxUs3tfe… | 200 |
| [E66] | 1,315,736.6035 | USD | jupiter | derived from measured quotes | 200 |
| [E67] | 20 | pools | coingecko | https://api.coingecko.com/api/v3/onchain/networks/solana/new_pools | 200 |
| [E68] | 4 | pools | coingecko | https://api.coingecko.com/api/v3/onchain/networks/solana/new_pools | 200 |

## Limitations

- **A quote is not a fill.** Impact is measured at one moment against live pool state; the price can move before a transaction lands, and MEV can take more. Soundings measures the market's own answer, not a guarantee.
- **5% is a policy choice.** The ladder is published, so a reader can apply their own threshold.
- **One route per size.** Jupiter optimises each quote independently; a real seller might split an order differently, which would usually improve the fill.
- **Indexer liquidity lags.** Reported liquidity is a snapshot, and for new tokens it is often missing entirely (zero reserves reported) — which is itself part of the finding.
- **Public endpoints throttle.** Without a Coingecko key the onchain endpoints answer 401, and the public RPC throttles holder lookups; the report degrades to GeckoTerminal + Jupiter and says so.

## Attribution

Price, market-cap and pool data: **CoinGecko API** — <https://www.coingecko.com/en/api>. Where Coingecko data appears, it is labelled `coingecko` in the provenance table. Routing and price impact: **Jupiter** aggregator API. On-chain reads: Solana JSON-RPC. Pool listings when Coingecko is unavailable: **GeckoTerminal**.
