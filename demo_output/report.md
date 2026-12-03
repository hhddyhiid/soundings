# Soundings — how deep is Solana's long tail?

*Measured from offline data · target −5% price impact · 5 tokens · generated 2026-12-03T05:35:21Z*

> **5 of Solana's most-traded long-tail tokens hold $8,066,991 of cash-quoted liquidity, but only $1,392,926 of it can leave before a 5% drop (17.3%); the median token lets you out with $4,400.**

## Why this exists

A pool's headline liquidity counts both sides of the trade and is reported by an indexer that may be minutes or hours behind. Neither number answers the only question a holder has: *if I sell now, how much can leave before the price breaks?* Soundings asks a live Solana router for quotes at growing sizes and reports the largest sale that stays inside a 5% price impact — then sets it against what the market claims to hold.

## The desk

| Token | Reported TVL | Cash-quoted TVL | Depth at −5% | Depth yield | 24h volume | Churn | Fragility |
|---|---|---|---|---|---|---|---|
| **Solve** | $204,602 [E7] | $204,602 [E8] | $4,400 [E19] | 2.2% [E19][E8] | $24,941,610 [E9] | 5,669× [E19][E9] | 96 |
| **Buffett** | $117,588 [E22] | $117,588 [E23] | $2,060 [E34] | 1.8% [E34][E23] | $20,122,377 [E24] | 9,770× [E34][E24] | 96 |
| **Qern** | $196,639 [E37] | $196,639 [E38] | $4,383 [E49] | 2.2% [E49][E38] | $20,257,908 [E39] | 4,622× [E49][E39] | 96 |
| **STONK** | $122,646,783 [E52] ‡ | $1,889,990 [E53] [E54] | $90,401 [E66] | 4.8% [E66][E53] | $23,235,181 [E55] | 257× [E66][E55] | 79 |
| **ANT** | $6,456,336 [E69] ‡ | $5,658,172 [E70] [E71] | $1,291,683 [E82] | 22.8% [E82][E70] | $41,968,547 [E72] | 32× [E82][E72] | 30 |

† depth is a bound, not a bracketed measurement (the target was outside the ladder).  
‡ part of the reported TVL sits in pools whose quote side is another token (including look-alike tickers), not SOL/USDC/USDT; the cash-quoted column keeps only what a holder can sell into for a cash asset, and depth yield is measured against it.

Depth yield = depth ÷ cash-quoted TVL. Churn = 24h volume ÷ depth: how many times the entire exit door is walked through per day. Fragility is a 0–100 ranking score (60% churn, 40% yield penalty), documented in `soundings/metrics.py` — it ranks, it does not predict.

## What the numbers say

- The median token in the desk lets $4,400 leave before a 5% drop; 3 of 5 tokens absorb less than $10,000.
- $121,554,957 of the desk's $129,621,948 reported TVL (93.8%) is quoted in another token rather than SOL/USDC/USDT — one look-alike pool can carry most of a token's headline liquidity.
- Buffett trades $20.12M a day against $2,060 of 5% exit depth — churn of 9,770×, i.e. the same exit door is walked through thousands of times a day.
- The deepest exit in the desk is ANT at $1.29M — still only 22.8% of its cash-quoted liquidity.

## What each token actually absorbs

### Solve — $4,400 before −5% [E19]

| Sale | Measured impact | Proceeds | Route |
|---|---|---|---|
| $1,000 | 2.03% [E11] | $980 | Pump.fun Amm |
| $3,000 | 3.64% [E12] | $2,885 | Pump.fun Amm |
| $10,000 | 9.87% [E13] | $9,016 | Pump.fun Amm |
| $30,000 | 23.50% [E14] | $22,959 | Pump.fun Amm |
| $100,000 | 49.97% [E15] | $50,052 | Pump.fun Amm |
| $300,000 | 74.85% [E16] | $75,501 | Pump.fun Amm |
| $1.00M | 90.83% [E17] | $91,804 | Pump.fun Amm |
| $3.00M | 96.73% [E18] | $97,866 | Pump.fun Amm |

- largest quote is above 90% impact: effectively unsellable at that size

### Buffett — $2,060 before −5% [E34]

| Sale | Measured impact | Proceeds | Route |
|---|---|---|---|
| $1,000 | 3.21% [E26] | $971 | Pump.fun Amm |
| $3,000 | 6.30% [E27] | $2,815 | Pump.fun Amm |
| $10,000 | 16.04% [E28] | $8,407 | Pump.fun Amm |
| $30,000 | 35.32% [E29] | $19,408 | Pump.fun Amm |
| $100,000 | 64.15% [E30] | $35,859 | Pump.fun Amm |
| $300,000 | 84.21% [E31] | $47,326 | Pump.fun Amm |
| $1.00M | 94.67% [E32] | $53,362 | Pump.fun Amm |
| $3.00M | 98.16% [E33] | $55,382 | Pump.fun Amm |

- largest quote is above 90% impact: effectively unsellable at that size

### Qern — $4,383 before −5% [E49]

| Sale | Measured impact | Proceeds | Route |
|---|---|---|---|
| $1,000 | 1.85% [E41] | $969 | Pump.fun Amm |
| $3,000 | 3.77% [E42] | $2,851 | Pump.fun Amm |
| $10,000 | 9.26% [E43] | $8,902 | Pump.fun Amm |
| $30,000 | 23.70% [E44] | $22,578 | Pump.fun Amm |
| $100,000 | 50.50% [E45] | $48,890 | Pump.fun Amm |
| $300,000 | 75.29% [E46] | $73,240 | Pump.fun Amm |
| $1.00M | 91.02% [E47] | $88,756 | Pump.fun Amm |
| $3.00M | 96.81% [E48] | $94,370 | Pump.fun Amm |

- largest quote is above 90% impact: effectively unsellable at that size

### STONK — $90,401 before −5% [E66]

| Sale | Measured impact | Proceeds | Route |
|---|---|---|---|
| $1,000 | 0.31% [E58] | $997 | Whirlpool → BisonFi |
| $3,000 | 0.25% [E59] | $2,989 | Whirlpool → BisonFi → Meteora DLMM |
| $10,000 | 0.70% [E60] | $9,919 | Meteora DLMM → Whirlpool → BisonFi |
| $30,000 | 1.85% [E61] | $29,393 | Meteora DLMM → Whirlpool → BisonFi |
| $100,000 | 5.48% [E62] | $94,411 | Whirlpool → BisonFi → Meteora DLMM |
| $300,000 | 14.05% [E63] | $257,553 | Whirlpool → Meteora DLMM → BisonFi |
| $1.00M | 66.83% [E64] | $330,860 | Meteora DLMM → Manifest → Whirlpool |
| $3.00M | 99.74% [E65] | $7,848 | Manifest |

- ⚠ 98% of reported TVL sits in pools quoted in another token, not in SOL/USDC/USDT
- 1 size step(s) where a bigger sale showed lower impact (routing artefact); the curve is used as measured, not smoothed
- largest quote is above 90% impact: effectively unsellable at that size

### ANT — $1.29M before −5% [E82]

| Sale | Measured impact | Proceeds | Route |
|---|---|---|---|
| $1,000 | 0.04% [E74] | $998 | Meteora DLMM → GoonFi V2 |
| $3,000 | 0.05% [E75] | $2,993 | Meteora DLMM → GoonFi V2 |
| $10,000 | 0.07% [E76] | $9,975 | GoonFi V2 → Meteora DLMM → Scorch |
| $30,000 | 0.11% [E77] | $29,915 | GoonFi V2 → Meteora DLMM |
| $100,000 | 0.29% [E78] | $99,539 | GoonFi V2 → Raydium CLMM → Meteora DLMM |
| $300,000 | 0.82% [E79] | $297,116 | GoonFi V2 → Meteora DLMM → Raydium CLMM |
| $1.00M | 3.72% [E80] | $961,464 | Meteora DLMM → Raydium CLMM |
| $3.00M | 13.27% [E81] | $2.60M | Meteora DLMM → Raydium CLMM |


## Fresh launches (Coingecko)

Of the 20 [E83] newest Solana pools Coingecko listed at snapshot time, 6 [E84] reported a reserve under $1,000. The long tail does not start thin — it starts empty.

| Pool | DEX | Reported reserve | 24h volume |
|---|---|---|---|
| DOOYET / SOL |  | $5 | $322 |
| BetOnBlak / SOL |  | $26 | $95 |
| $MadeN / SOL |  | $33 | $120 |
| cap / SOL |  | $454 | $200 |
| mayhem met / SOL |  | $832 | $83 |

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
| [E1] | n/a | pools | coingecko | /onchain/networks/solana/pools | 401 needs API key |
| [E2] | 20 | pools | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/pools?page=1&s… | 200 ok |
| [E3] | 20 | pools | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/pools?page=2&s… | 200 ok |
| [E4] | 5 | tokens | jupiter | https://lite-api.jup.ag/price/v3?ids=DQp7BTxMSEXXfu1tWCWSVXJbXX44dn… | 200 ok |
| [E5] | 1 | pools | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/DQp7BTx… | 200 ok |
| [E6] | 0.0001 | USD | jupiter | /price/v3 | 200 ok |
| [E7] | 204,602.3895 | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/DQp7BTx… | 200 ok |
| [E8] | 204,602.3895 | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/DQp7BTx… | 200 ok |
| [E9] | 24,941,610.4759 | USD | geckoterminal | pool volume_usd.h24 | 200 ok |
| [E10] | 1,000,000,000.0000 | tokens | solana-rpc | getTokenSupply | 200 ok |
| [E11] | 0.0203 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=DQp7BTxMSEXXfu1tWCW… | 200 ok |
| [E12] | 0.0364 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=DQp7BTxMSEXXfu1tWCW… | 200 ok |
| [E13] | 0.0987 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=DQp7BTxMSEXXfu1tWCW… | 200 ok |
| [E14] | 0.2350 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=DQp7BTxMSEXXfu1tWCW… | 200 ok |
| [E15] | 0.4997 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=DQp7BTxMSEXXfu1tWCW… | 200 ok |
| [E16] | 0.7485 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=DQp7BTxMSEXXfu1tWCW… | 200 ok |
| [E17] | 0.9083 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=DQp7BTxMSEXXfu1tWCW… | 200 ok |
| [E18] | 0.9673 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=DQp7BTxMSEXXfu1tWCW… | 200 ok |
| [E19] | 4,399.8697 | USD | jupiter | derived from measured quotes | 200 ok |
| [E20] | 1 | pools | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/B31XHbS… | 200 ok |
| [E21] | 0.0001 | USD | jupiter | /price/v3 | 200 ok |
| [E22] | 117,588.0823 | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/B31XHbS… | 200 ok |
| [E23] | 117,588.0823 | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/B31XHbS… | 200 ok |
| [E24] | 20,122,377.3112 | USD | geckoterminal | pool volume_usd.h24 | 200 ok |
| [E25] | 1,000,000,000.0000 | tokens | solana-rpc | getTokenSupply | 200 ok |
| [E26] | 0.0321 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=B31XHbSzdex5vTMC9AV… | 200 ok |
| [E27] | 0.0630 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=B31XHbSzdex5vTMC9AV… | 200 ok |
| [E28] | 0.1604 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=B31XHbSzdex5vTMC9AV… | 200 ok |
| [E29] | 0.3532 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=B31XHbSzdex5vTMC9AV… | 200 ok |
| [E30] | 0.6415 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=B31XHbSzdex5vTMC9AV… | 200 ok |
| [E31] | 0.8421 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=B31XHbSzdex5vTMC9AV… | 200 ok |
| [E32] | 0.9467 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=B31XHbSzdex5vTMC9AV… | 200 ok |
| [E33] | 0.9816 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=B31XHbSzdex5vTMC9AV… | 200 ok |
| [E34] | 2,059.7075 | USD | jupiter | derived from measured quotes | 200 ok |
| [E35] | 1 | pools | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/6w1ocgz… | 200 ok |
| [E36] | 0.0002 | USD | jupiter | /price/v3 | 200 ok |
| [E37] | 196,638.8562 | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/6w1ocgz… | 200 ok |
| [E38] | 196,638.8562 | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/6w1ocgz… | 200 ok |
| [E39] | 20,257,908.4706 | USD | geckoterminal | pool volume_usd.h24 | 200 ok |
| [E40] | 999,999,970.8719 | tokens | solana-rpc | getTokenSupply | 200 ok |
| [E41] | 0.0185 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6w1ocgzqwa862dmjE4b… | 200 ok |
| [E42] | 0.0377 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6w1ocgzqwa862dmjE4b… | 200 ok |
| [E43] | 0.0926 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6w1ocgzqwa862dmjE4b… | 200 ok |
| [E44] | 0.2370 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6w1ocgzqwa862dmjE4b… | 200 ok |
| [E45] | 0.5050 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6w1ocgzqwa862dmjE4b… | 200 ok |
| [E46] | 0.7529 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6w1ocgzqwa862dmjE4b… | 200 ok |
| [E47] | 0.9102 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6w1ocgzqwa862dmjE4b… | 200 ok |
| [E48] | 0.9681 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6w1ocgzqwa862dmjE4b… | 200 ok |
| [E49] | 4,382.8341 | USD | jupiter | derived from measured quotes | 200 ok |
| [E50] | 20 | pools | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/6GmAFSY… | 200 ok |
| [E51] | 0.0639 | USD | jupiter | /price/v3 | 200 ok |
| [E52] | 122,646,783.1428 | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/6GmAFSY… | 200 ok |
| [E53] | 1,889,989.8383 | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/6GmAFSY… | 200 ok |
| [E54] | 120,756,793.3045 | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/6GmAFSY… | 200 ok |
| [E55] | 23,235,181.0221 | USD | geckoterminal | pool volume_usd.h24 | 200 ok |
| [E56] | 48,786,392.2535 | USD | geckoterminal | pool market_cap_usd | 200 ok |
| [E57] | 763,441,039.4321 | tokens | solana-rpc | getTokenSupply | 200 ok |
| [E58] | 0.0031 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6GmAFSYs4gk3FDao5Fz… | 200 ok |
| [E59] | 0.0025 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6GmAFSYs4gk3FDao5Fz… | 200 ok |
| [E60] | 0.0070 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6GmAFSYs4gk3FDao5Fz… | 200 ok |
| [E61] | 0.0185 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6GmAFSYs4gk3FDao5Fz… | 200 ok |
| [E62] | 0.0548 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6GmAFSYs4gk3FDao5Fz… | 200 ok |
| [E63] | 0.1405 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6GmAFSYs4gk3FDao5Fz… | 200 ok |
| [E64] | 0.6683 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6GmAFSYs4gk3FDao5Fz… | 200 ok |
| [E65] | 0.9974 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6GmAFSYs4gk3FDao5Fz… | 200 ok |
| [E66] | 90,400.6617 | USD | jupiter | derived from measured quotes | 200 ok |
| [E67] | 20 | pools | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/ANTBTZQ… | 200 ok |
| [E68] | 113.0481 | USD | jupiter | /price/v3 | 200 ok |
| [E69] | 6,456,335.6387 | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/ANTBTZQ… | 200 ok |
| [E70] | 5,658,171.9806 | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/ANTBTZQ… | 200 ok |
| [E71] | 798,163.6581 | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/ANTBTZQ… | 200 ok |
| [E72] | 41,968,546.6767 | USD | geckoterminal | pool volume_usd.h24 | 200 ok |
| [E73] | 39,409.0757 | tokens | solana-rpc | getTokenSupply | 200 ok |
| [E74] | 0.0004 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=ANTBTZQ1EUuTxUs3tfe… | 200 ok |
| [E75] | 0.0005 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=ANTBTZQ1EUuTxUs3tfe… | 200 ok |
| [E76] | 0.0007 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=ANTBTZQ1EUuTxUs3tfe… | 200 ok |
| [E77] | 0.0011 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=ANTBTZQ1EUuTxUs3tfe… | 200 ok |
| [E78] | 0.0029 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=ANTBTZQ1EUuTxUs3tfe… | 200 ok |
| [E79] | 0.0082 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=ANTBTZQ1EUuTxUs3tfe… | 200 ok |
| [E80] | 0.0372 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=ANTBTZQ1EUuTxUs3tfe… | 200 ok |
| [E81] | 0.1327 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=ANTBTZQ1EUuTxUs3tfe… | 200 ok |
| [E82] | 1,291,682.7516 | USD | jupiter | derived from measured quotes | 200 ok |
| [E83] | 20 | pools | coingecko | https://api.coingecko.com/api/v3/onchain/networks/solana/new_pools | 200 ok |
| [E84] | 6 | pools | coingecko | https://api.coingecko.com/api/v3/onchain/networks/solana/new_pools | 200 ok |

## Limitations

- **A quote is not a fill.** Impact is measured at one moment against live pool state; the price can move before a transaction lands, and MEV can take more. Soundings measures the market's own answer, not a guarantee.
- **5% is a policy choice.** The ladder is published, so a reader can apply their own threshold.
- **One route per size.** Jupiter optimises each quote independently; a real seller might split an order differently, which would usually improve the fill.
- **Indexer liquidity lags.** Reported liquidity is a snapshot, and for new tokens it is often missing entirely (zero reserves reported) — which is itself part of the finding.
- **Public endpoints throttle.** Without a Coingecko key the onchain endpoints still answer, but their status moves between 200, 401 and 429 with the plan and the throttle state; every answer is recorded as it came, and the report degrades to GeckoTerminal + Jupiter and says so.

## Attribution

Price, market-cap and pool data: **CoinGecko API** — <https://www.coingecko.com/en/api>. Where Coingecko data appears, it is labelled `coingecko` in the provenance table. Routing and price impact: **Jupiter** aggregator API. On-chain reads: Solana JSON-RPC. Pool listings when Coingecko is unavailable: **GeckoTerminal**.
