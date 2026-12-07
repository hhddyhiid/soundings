# Soundings — how deep is Solana's long tail?

*Soundings 0.6.10 · measured from offline data · target ≤5% price impact · 5 tokens · generated 2026-12-03T05:35:21Z*

> Market context, from the same recorded run (requests 05:26–05:35Z) — SOL $69.31 (-4.5% 24h), BTC $57,789.00 (-3.7% 24h) [E107]. Every SOL-quoted exit is also a position on SOL.

> **5 of 5 tokens have a readable cash-quoted TVL — $8,066,991 in all — and 5 of 5 have an exit-depth figure; across the 5 where both were read, only an estimated $1,392,926 of that $8,066,991 could be sold at a price impact of ≤5%, interpolated between measured quotes (the depth-to-cash ratio is 17.3% with the direction unknown — the printed figure could be above or below the truth), and the median of the 5 tokens with a depth is an estimated $4,400. Each token's largest sale actually quoted inside the target is listed under the desk. The TVL and volume of STONK and ANT are floors: a pool field or a page of the token's pool list was missing, so those sums are lower bounds, not complete totals. The depth-yield ratio divides an interpolated depth by a cash-quoted TVL that is a floor for STONK and ANT: the denominator error pushes the true ratio down and the interpolation can sit either side of the printed size, so the ratio may lie on either side of the figure printed.**

> *Components of that sentence, as rows a reader can check: cash-quoted TVL [E10] [E29] [E48] [E68] [E90]; exit depth [E23] [E42] [E61] [E83] [E104]. Every other figure in it is summed, divided or taken as a median from these, and the desk below cites each one.*

## Why this exists

A pool's headline liquidity counts both sides of the trade and is reported by an indexer that may be minutes or hours behind. Neither number answers the only question a holder has: *if I sell now, how much can leave before the price breaks?* Soundings asks a live Solana router for quotes at growing sizes and estimates the largest sale whose price impact stays at or below 5% by interpolating between the quotes it did get, then sets it against what the market claims to hold. The interpolated size itself was never quoted, so the report says what was estimated and prints the largest sale that was actually quoted inside the target beside it. Price impact is the router's own measure of the trade's cost; it is not the same quantity as the price drop after the trade, so this report never writes the threshold as one.

## The desk

| Token | Reported TVL | Cash-quoted TVL | Depth at ≤5% price impact | Depth yield | 24h volume | Churn | Fragility |
|---|---|---|---|---|---|---|---|
| **Solve** | $204,602 [E9] | $204,602 [E10] | $4,400 [E23] | 2.2% [E23][E10] | $24.94M [E11] | 5,668× [E23][E11] | 96 [E23] [E11] [E10] |
| **Buffett** | $117,588 [E28] | $117,588 [E29] | $2,060 [E42] | 1.8% [E42][E29] | $20.12M [E30] | 9,769× [E42][E30] | 96 [E42] [E30] [E29] |
| **Qern** | $196,639 [E47] | $196,639 [E48] | $4,383 [E61] | 2.2% [E61][E48] | $20.26M [E49] | 4,622× [E61][E49] | 96 [E61] [E49] [E48] |
| **STONK** | $122.65M § [E67] ‡ | $1.89M § [E68] [E69] | $90,401 [E83] | 4.8% (direction unknown) [E83][E68] | $23.24M § [E70] | 257× § [E83][E70] | 79 [E83] [E70] [E68] |
| **ANT** | $6.46M § [E89] ‡ | $5.66M § [E90] [E91] | $1.29M [E104] | 22.8% (direction unknown) [E104][E90] | $41.97M § [E92] | 32× § [E104][E92] | 30 [E104] [E92] [E90] |

### Where each interpolated depth sits

| Token | Depth at ≤5% price impact | largest measured sale inside the target |
|---|---|---|
| **Solve** | $4,400 — interpolated between two quotes [E23] | $3,000 (3.64% impact there; the next rung, $10,000, is 9.87%) |
| **Buffett** | $2,060 — interpolated between two quotes [E42] | $1,000 (3.21% impact there; the next rung, $3,000, is 6.30%) |
| **Qern** | $4,383 — interpolated between two quotes [E61] | $3,000 (3.77% impact there; the next rung, $10,000, is 9.26%) |
| **STONK** | $90,401 — interpolated between two quotes [E83] | $30,000 (1.85% impact there; the next rung, $100,000, is 5.48%) |
| **ANT** | $1.29M — interpolated between two quotes [E104] | $1.00M (3.72% impact there; the next rung, $3.00M, is 13.27%) |

`largest measured sale inside the target` is a quote the router actually returned at or below the threshold. Where the row says `interpolated between two quotes`, the figure was computed between that rung and the first rung past the target, not quoted; a row marked `lower bound` is the largest sale the router actually quoted inside the target, and a row marked `estimate` is scaled from the smallest quote's own curve, so it rests on that quote's shape rather than on a measurement.

† the depth is not a bracketed interpolation: `≥` means the largest quoted sale was still inside the target, so the true depth is at or above that figure (a lower bound, not the answer, and truncated — never rounded up); `~` means the sale that reaches the target is smaller than anything quoted and the figure is an estimate from the smallest quote's own curve.  
§ the token's pool list or one of its pool fields was incomplete this run; the figure beside the mark is a floor, not a complete total — TVL and volume are marked separately, because a missing volume does not make a completely read TVL a bound.  A churn marked `§` divides a **floor volume** by the depth printed in the desk — an interpolation, not a quoted size — so the mark says its volume input is a floor, not that the churn is one: the depth itself could be larger or smaller than the interpolation, so the churn's direction is unknown (and the figure is truncated, never rounded up).  A depth yield marked `≤` has a floor for a denominator and a measured depth for a numerator (the true cash-quoted TVL is at least the sum read), so the true ratio is at most the figure shown, rounded up so the bound contains the truth; `≥` on a yield means its depth is a lower bound and is truncated down; `(direction unknown)` means the denominator is a floor while the depth is not a measured size — the floor pushes the true ratio down, while a lower bound sits at or above the printed figure and an interpolation or an estimate need not, so neither direction is claimed.  
A share marked `(pools read)` is computed over the pools this run read; the full-list share can be higher or lower, so it is neither a floor nor a ceiling.  
Fragility is a ranking score only: for a token marked `§` its volume input may be a floor and its depth an interpolation, so its rank can move with a better read.  
‡ part of the reported TVL sits in pools whose quote side is another token (including look-alike tickers), not SOL/USDC/USDT; the cash-quoted column keeps only what a holder can sell into for a cash asset, and depth yield is measured against it.

An `n/a` with a citation is a failed read, not a measured zero. When a token's own pool list could not be read (429, timeout, no recording), its TVL and volume are `n/a` and it is excluded from the liquidity totals; where a price and decimals let the ladder be sized, its exit depth is measured from the router and still shown, and where they do not, the depth cell says `not measured`. The token's pool list is read page by page (20 pools a page, up to four pages); a list that ends on a short page is complete, and a list that could not be read to its end is marked `§` and its sums are called floors. The Provenance table carries the status of the request behind every row; every desk-table cell that carries a figure names the evidence row it was read from, and each flow-table row cites the rows its figures are taken from. A cell with no figure says why in that token's warnings. The ladder table under each token lists the proceeds and route of every quoted rung, and each rung's impact cell carries the reference for the response all three of its columns are read from.

## Flow, concentration and supply

| Token | Top pool share | Trades 24h | Unique wallets | Trades / wallet | Volume / wallet | TVL / supply value |
|---|---|---|---|---|---|---|
| **Solve** | 100.0% | 46,649 | 2,015 | 23.1 | $12,378 | 163.4% [E11] [E6] [E14] [E9] [E7] [E12] [E13] |
| **Buffett** | 100.0% | 32,566 | 2,863 | 11.4 | $7,028 | 141.3% [E30] [E25] [E33] [E28] [E26] [E31] [E32] |
| **Qern** | 100.0% | 38,161 | 2,891 | 13.2 | $7,007 | 84.6% [E49] [E44] [E52] [E47] [E45] [E50] [E51] |
| **STONK** | 97.2% (pools read) | 326,053 | 56,115 | 5.8 | $414 | 251.5% [E70] [E64] [E74] [E67] [E65] [E71] [E72] |
| **ANT** | 45.9% (pools read) | 187,252 | 25,775 | 7.3 | $1,628 | 144.9% [E92] [E86] [E95] [E89] [E87] [E93] [E94] |

Unique wallets are summed across a token's pools, so a wallet trading in two pools is counted twice — where a token's pool list was read to the end, that makes the figure a **ceiling** on distinct participants, not a count of people (and trades per wallet and volume per wallet are therefore floors).

For STONK and ANT, the token's pool list was not read to the end (STONK 1 page(s), ANT 1 page(s)), so these are wallet counts over the pools read — **not a ceiling** on the token's participants — and trades and volume per wallet are not bounds either.

When one pool in the list reported no wallet count the sum is not a ceiling at all, so the cell reads `n/a` rather than a shorter total. High trades per wallet and volume per wallet describe automated or recycled flow; they do not prove wash trading, and the report does not call it that. **TVL / supply value** divides reported TVL by price × total supply: `getTokenSupply` returns the whole supply, not the circulating float, so the ratio is a share of total supply value and can read above 100% because TVL counts both sides of every pool.

Depth yield = depth ÷ cash-quoted TVL. The desk ratio quoted in the headline is Σ depth ÷ Σ cash-quoted TVL over the tokens that have both figures — it is a cash-basis aggregate, **not** weighted by volume, and the JSON names it `depth_to_cash_yield` for that reason. Churn = 24h volume ÷ depth: how many times the entire exit door is walked through per day. Fragility is a 0–100 ranking score (60% churn, 40% yield penalty), documented in `soundings/metrics.py` — it ranks, it does not predict.

## What the numbers say

- The median of the 5 tokens with a depth is an estimated $4,400 that could be sold at a price impact of ≤5% (interpolated between measured quotes; the largest sale actually quoted inside the target is $3,000); 3 of 5 tokens absorb less than $10,000.
- $121,554,957 of the desk's $129,621,948 reported TVL (93.8%) is quoted in another token rather than SOL/USDC/USDT — one look-alike pool can carry most of a token's headline liquidity. The share is over the pools read; STONK's and ANT's lists were not read to the end, so the full-list share can be higher or lower — it is not a floor.
- Buffett trades $20.12M a day against $2,060 of depth at ≤5% price impact — churn of 9,769×, i.e. the same exit door is walked through thousands of times a day.
- The deepest exit in the desk is ANT at $1.29M — 22.8% of its cash-quoted liquidity with the direction unknown — the denominator is a floor and the depth is an interpolation between measured quotes, so the printed figure could be above or below the truth.

## What each token actually absorbs

### Solve — an estimated $4,400 at a ≤5% price impact [E23]

*$24.94M traded in 24h against $4,400 of exit depth*

*$4,400 (interpolated between measured quotes at $3,000 [3.64%] and $10,000 [9.87%]; the size itself was not quoted)*

largest measured sale inside the target: $3,000 (3.64% impact there; the next rung, $10,000, is 9.87%)

| Sale | Measured impact | Proceeds | Route |
|---|---|---|---|
| $1,000 | 2.03% [E15] | $980 | Pump.fun Amm |
| $3,000 | 3.64% [E16] | $2,885 | Pump.fun Amm |
| $10,000 | 9.87% [E17] | $9,016 | Pump.fun Amm |
| $30,000 | 23.50% [E18] | $22,959 | Pump.fun Amm |
| $100,000 | 49.97% [E19] | $50,052 | Pump.fun Amm |
| $300,000 | 74.85% [E20] | $75,501 | Pump.fun Amm |
| $1.00M | 90.83% [E21] | $91,804 | Pump.fun Amm |
| $3.00M | 96.73% [E22] | $97,866 | Pump.fun Amm |

- largest quote is above 90% impact: effectively unsellable at that size

### Buffett — an estimated $2,060 at a ≤5% price impact [E42]

*$20.12M traded in 24h against $2,060 of exit depth*

*$2,060 (interpolated between measured quotes at $1,000 [3.21%] and $3,000 [6.30%]; the size itself was not quoted)*

largest measured sale inside the target: $1,000 (3.21% impact there; the next rung, $3,000, is 6.30%)

| Sale | Measured impact | Proceeds | Route |
|---|---|---|---|
| $1,000 | 3.21% [E34] | $971 | Pump.fun Amm |
| $3,000 | 6.30% [E35] | $2,815 | Pump.fun Amm |
| $10,000 | 16.04% [E36] | $8,407 | Pump.fun Amm |
| $30,000 | 35.32% [E37] | $19,408 | Pump.fun Amm |
| $100,000 | 64.15% [E38] | $35,859 | Pump.fun Amm |
| $300,000 | 84.21% [E39] | $47,326 | Pump.fun Amm |
| $1.00M | 94.67% [E40] | $53,362 | Pump.fun Amm |
| $3.00M | 98.16% [E41] | $55,382 | Pump.fun Amm |

- largest quote is above 90% impact: effectively unsellable at that size

### Qern — an estimated $4,383 at a ≤5% price impact [E61]

*$20.26M traded in 24h against $4,383 of exit depth*

*$4,383 (interpolated between measured quotes at $3,000 [3.77%] and $10,000 [9.26%]; the size itself was not quoted)*

largest measured sale inside the target: $3,000 (3.77% impact there; the next rung, $10,000, is 9.26%)

| Sale | Measured impact | Proceeds | Route |
|---|---|---|---|
| $1,000 | 1.85% [E53] | $969 | Pump.fun Amm |
| $3,000 | 3.77% [E54] | $2,851 | Pump.fun Amm |
| $10,000 | 9.26% [E55] | $8,902 | Pump.fun Amm |
| $30,000 | 23.70% [E56] | $22,578 | Pump.fun Amm |
| $100,000 | 50.50% [E57] | $48,890 | Pump.fun Amm |
| $300,000 | 75.29% [E58] | $73,240 | Pump.fun Amm |
| $1.00M | 91.02% [E59] | $88,756 | Pump.fun Amm |
| $3.00M | 96.81% [E60] | $94,370 | Pump.fun Amm |

- largest quote is above 90% impact: effectively unsellable at that size

### STONK — an estimated $90,401 at a ≤5% price impact [E83]

*$23.24M traded in 24h against $90,401 of exit depth*

*$90,401 (interpolated between measured quotes at $30,000 [1.85%] and $100,000 [5.48%]; the size itself was not quoted)*

largest measured sale inside the target: $30,000 (1.85% impact there; the next rung, $100,000, is 5.48%)

| Sale | Measured impact | Proceeds | Route |
|---|---|---|---|
| $1,000 | 0.31% [E75] | $997 | Whirlpool → BisonFi |
| $3,000 | 0.25% [E76] | $2,989 | Whirlpool → BisonFi → Meteora DLMM |
| $10,000 | 0.70% [E77] | $9,919 | Meteora DLMM → Whirlpool → BisonFi |
| $30,000 | 1.85% [E78] | $29,393 | Meteora DLMM → Whirlpool → BisonFi |
| $100,000 | 5.48% [E79] | $94,411 | Whirlpool → BisonFi → Meteora DLMM |
| $300,000 | 14.05% [E80] | $257,553 | Whirlpool → Meteora DLMM → BisonFi |
| $1.00M | 66.83% [E81] | $330,860 | Meteora DLMM → Manifest → Whirlpool |
| $3.00M | 99.74% [E82] | $7,848 | Manifest |

- ⚠ the token's pool list was not read to the end (page 2 of the token's pool list answered not recorded); TVL and volume are floors over the 20 pool(s) that were read, not complete totals
- ⚠ 98% of reported TVL sits in pools quoted in another token, not in SOL/USDC/USDT
- 1 size step(s) where a bigger sale showed lower impact (routing artefact); the curve is used as measured, not smoothed
- largest quote is above 90% impact: effectively unsellable at that size

### ANT — an estimated $1.29M at a ≤5% price impact [E104]

*$41.97M traded in 24h against $1.29M of exit depth*

*$1,291,683 (interpolated between measured quotes at $1,000,000 [3.72%] and $3,000,000 [13.27%]; the size itself was not quoted)*

largest measured sale inside the target: $1.00M (3.72% impact there; the next rung, $3.00M, is 13.27%)

| Sale | Measured impact | Proceeds | Route |
|---|---|---|---|
| $1,000 | 0.04% [E96] | $998 | Meteora DLMM → GoonFi V2 |
| $3,000 | 0.05% [E97] | $2,993 | Meteora DLMM → GoonFi V2 |
| $10,000 | 0.07% [E98] | $9,975 | GoonFi V2 → Meteora DLMM → Scorch |
| $30,000 | 0.11% [E99] | $29,915 | GoonFi V2 → Meteora DLMM |
| $100,000 | 0.29% [E100] | $99,539 | GoonFi V2 → Raydium CLMM → Meteora DLMM |
| $300,000 | 0.82% [E101] | $297,116 | GoonFi V2 → Meteora DLMM → Raydium CLMM |
| $1.00M | 3.72% [E102] | $961,464 | Meteora DLMM → Raydium CLMM |
| $3.00M | 13.27% [E103] | $2.60M | Meteora DLMM → Raydium CLMM |

- ⚠ the token's pool list was not read to the end (page 2 of the token's pool list answered not recorded); TVL and volume are floors over the 20 pool(s) that were read, not complete totals

## Fresh launches (Coingecko)

Of the 20 [E105] newest Solana pools Coingecko listed at snapshot time, 6 [E106] of the 20 that listed a reserve reported one under $1,000, and the smallest was $5. Thin, but not empty.

| Pool | DEX | Reported reserve | 24h volume |
|---|---|---|---|
| DOOYET / SOL | pumpswap | $5 | $322 |
| BetOnBlak / SOL | pump-fun | $26 | $95 |
| $MadeN / SOL | pump-fun | $33 | $120 |
| cap / SOL | pump-fun | $454 | $200 |
| mayhem met / SOL | pump-fun | $832 | $83 |

*Rows are the five smallest of the Coingecko snapshot; values come from the same `cg.new_pools` evidence record.*

## How it is measured

1. **Universe** — the most-traded Solana pools, read from Coingecko when it will answer and from GeckoTerminal otherwise (identical schema; the source label on every number says which). A token's own pool list is read page by page (20 pools a page, up to four pages, and a short page ends the list), so the total covers every page this run read — and a list with more pages than that is marked `§` with its totals called floors, not totals.
2. **Ladder** — for each token, Jupiter is asked what selling $1,000, $3,000, $10,000, $30,000, $100,000, $300,000, $1,000,000, $3,000,000 would return right now. The answer includes the price impact and the venues the order would touch.
3. **Depth** — the largest sale estimated to stay at or below the target price impact, found by log-log interpolation inside every pair of quotes that brackets it and keeping the largest result (the router's curve is not always monotone, so the first crossing is not the answer). When the target is not bracketed the report does not invent a crossing: it prints a lower bound (`≥`, a measured sale was still inside the target) or an estimate (`~`, scaled from the smallest quote's own curve) and says which one it is.
4. **Depth yield** — that number divided by the **cash-quoted TVL**: the reported liquidity of the pools a holder can sell into for SOL/USDC/USDT, after removing self-quoted pools whose base and quote token are the same mint (TVL that can never be sold into). The reported-TVL figure beside it is not the denominator: for STONK the two differ by 65×, which is the report's argument in one column. It is small by construction: in a balanced constant-product pool a sale whose price impact is 5% spends about 5.3% of the quote side, and the quote side is about half the TVL, so roughly 2.6% of TVL — and a pool whose quote side dominates can go higher. (Impact is measured against the mid price; the price after the trade falls by roughly twice that, which is why this report does not call the threshold a price drop.) The interesting part is how much *smaller than* the reported TVL the measured number is (a comparison, not a bound: a yield above 100% is allowed and is discussed above). The ratio is only claimed when the token's own pool list was read; a front-page sample cannot stand in for it, because a missing pool would make the denominator (and so the yield) wrong in the flattering direction. When a pool field or page is missing the denominator is a floor: where the depth in the ratio is a measured size the ratio is printed `≤`; where it is an interpolation, a bound or an estimate the cell prints the figure with `(direction unknown)`, because the floor pushes the true ratio down while a lower bound sits at or above the printed figure and an interpolation need not. It is deliberately not capped at 100%: a figure above that is a sign that the two populations differ — the indexer's pool set and the router's routes, most often a pool set that is not fully covered.

## Provenance

Every desk-table cell that carries a figure names the evidence row it was read from; a cell with no figure (`n/a`, `not measured`) says why in that token's warnings. Every ladder rung carries a reference too: the ladder table under each token lists the proceeds and route of every quoted rung, each row citing the one response all three of its columns come from. A headline figure is the sum of the cells named beside it in the desk. Each row of the flow table cites the volume, pool and supply rows its figures are taken from, and its TVL / supply value also cites the TVL and price rows it divides; fragility, churn and the ratios are derived from the cells beside them — a fragility cell cites the depth, volume and cash rows it is built from — and the position column is derived from the same ladder the depth cell cites. A refusal (401 without a key, 429 while throttled) is recorded as evidence too — a row with no value is a failed read, not a zero.

| Ref | Value | Unit | Source | Endpoint | Status | Fetched (UTC) |
|---|---|---|---|---|---|---|
| [E1] | n/a | pools | coingecko | /onchain/networks/solana/pools | 401 needs API key | 2026-12-03T05:28:18Z |
| [E2] | 20 | pools | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/pools?page=1&s… | 200 ok | 2026-12-03T05:26:38Z |
| [E3] | 20 | pools | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/pools?page=2&s… | 200 ok | 2026-12-03T05:26:40Z |
| [E4] | 5 | tokens | jupiter | https://lite-api.jup.ag/price/v3?ids=DQp7BTxMSEXXfu1tWCWSVXJbXX44dn… | 200 ok | 2026-12-03T05:27:39Z |
| [E5] | 1 | pools | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/DQp7BTx… | 200 ok | 2026-12-03T05:34:51Z |
| [E6] | 1 | pools | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/DQp7BTx… | 200 ok | 2026-12-03T05:34:51Z |
| [E7] | $0.0001251929 | USD | jupiter | /price/v3 | 200 ok | 2026-12-03T05:27:39Z |
| [E8] | $101,324 | USD | jupiter | /price/v3 liquidity | 200 ok | 2026-12-03T05:27:39Z |
| [E9] | $204,602 | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/DQp7BTx… | 200 ok | 2026-12-03T05:34:51Z |
| [E10] | $204,602 | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/DQp7BTx… | 200 ok | 2026-12-03T05:34:51Z |
| [E11] | $24.94M | USD | geckoterminal | pool volume_usd.h24 | 200 ok | 2026-12-03T05:34:51Z |
| [E12] | 46649 | trades | geckoterminal | sum of pool transactions.h24 | 200 ok | 2026-12-03T05:34:51Z |
| [E13] | 2015 | wallets | geckoterminal | sum of pool unique wallet counts | 200 ok | 2026-12-03T05:34:51Z |
| [E14] | 1e+09 | tokens | solana-rpc | getTokenSupply | 200 ok | 2026-12-03T05:28:06Z |
| [E15] | 0.0202744 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=DQp7BTxMSEXXfu1tWCW… | 200 ok | 2026-12-03T05:26:57Z |
| [E16] | 0.0364165 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=DQp7BTxMSEXXfu1tWCW… | 200 ok | 2026-12-03T05:26:58Z |
| [E17] | 0.0986543 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=DQp7BTxMSEXXfu1tWCW… | 200 ok | 2026-12-03T05:27:00Z |
| [E18] | 0.235013 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=DQp7BTxMSEXXfu1tWCW… | 200 ok | 2026-12-03T05:27:01Z |
| [E19] | 0.499745 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=DQp7BTxMSEXXfu1tWCW… | 200 ok | 2026-12-03T05:27:02Z |
| [E20] | 0.748479 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=DQp7BTxMSEXXfu1tWCW… | 200 ok | 2026-12-03T05:27:03Z |
| [E21] | 0.908259 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=DQp7BTxMSEXXfu1tWCW… | 200 ok | 2026-12-03T05:27:05Z |
| [E22] | 0.967327 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=DQp7BTxMSEXXfu1tWCW… | 200 ok | 2026-12-03T05:27:06Z |
| [E23] | $4,400 | USD | jupiter | derived from measured quotes | derived | 2026-12-03T05:27:06Z |
| [E24] | 1 | pools | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/B31XHbS… | 200 ok | 2026-12-03T05:34:51Z |
| [E25] | 1 | pools | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/B31XHbS… | 200 ok | 2026-12-03T05:34:51Z |
| [E26] | $8.324478e-05 | USD | jupiter | /price/v3 | 200 ok | 2026-12-03T05:27:39Z |
| [E27] | $56,520 | USD | jupiter | /price/v3 liquidity | 200 ok | 2026-12-03T05:27:39Z |
| [E28] | $117,588 | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/B31XHbS… | 200 ok | 2026-12-03T05:34:51Z |
| [E29] | $117,588 | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/B31XHbS… | 200 ok | 2026-12-03T05:34:51Z |
| [E30] | $20.12M | USD | geckoterminal | pool volume_usd.h24 | 200 ok | 2026-12-03T05:34:51Z |
| [E31] | 32566 | trades | geckoterminal | sum of pool transactions.h24 | 200 ok | 2026-12-03T05:34:51Z |
| [E32] | 2863 | wallets | geckoterminal | sum of pool unique wallet counts | 200 ok | 2026-12-03T05:34:51Z |
| [E33] | 1e+09 | tokens | solana-rpc | getTokenSupply | 200 ok | 2026-12-03T05:28:07Z |
| [E34] | 0.0320617 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=B31XHbSzdex5vTMC9AV… | 200 ok | 2026-12-03T05:27:08Z |
| [E35] | 0.0630095 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=B31XHbSzdex5vTMC9AV… | 200 ok | 2026-12-03T05:27:10Z |
| [E36] | 0.160406 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=B31XHbSzdex5vTMC9AV… | 200 ok | 2026-12-03T05:27:11Z |
| [E37] | 0.353164 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=B31XHbSzdex5vTMC9AV… | 200 ok | 2026-12-03T05:27:12Z |
| [E38] | 0.641468 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=B31XHbSzdex5vTMC9AV… | 200 ok | 2026-12-03T05:27:13Z |
| [E39] | 0.842139 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=B31XHbSzdex5vTMC9AV… | 200 ok | 2026-12-03T05:27:15Z |
| [E40] | 0.946709 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=B31XHbSzdex5vTMC9AV… | 200 ok | 2026-12-03T05:27:16Z |
| [E41] | 0.981562 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=B31XHbSzdex5vTMC9AV… | 200 ok | 2026-12-03T05:27:17Z |
| [E42] | $2,060 | USD | jupiter | derived from measured quotes | derived | 2026-12-03T05:27:17Z |
| [E43] | 1 | pools | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/6w1ocgz… | 200 ok | 2026-12-03T05:34:51Z |
| [E44] | 1 | pools | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/6w1ocgz… | 200 ok | 2026-12-03T05:34:51Z |
| [E45] | $0.0002324145 | USD | jupiter | /price/v3 | 200 ok | 2026-12-03T05:27:39Z |
| [E46] | $97,614 | USD | jupiter | /price/v3 liquidity | 200 ok | 2026-12-03T05:27:39Z |
| [E47] | $196,639 | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/6w1ocgz… | 200 ok | 2026-12-03T05:34:51Z |
| [E48] | $196,639 | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/6w1ocgz… | 200 ok | 2026-12-03T05:34:51Z |
| [E49] | $20.26M | USD | geckoterminal | pool volume_usd.h24 | 200 ok | 2026-12-03T05:34:51Z |
| [E50] | 38161 | trades | geckoterminal | sum of pool transactions.h24 | 200 ok | 2026-12-03T05:34:51Z |
| [E51] | 2891 | wallets | geckoterminal | sum of pool unique wallet counts | 200 ok | 2026-12-03T05:34:51Z |
| [E52] | 1e+09 | tokens | solana-rpc | getTokenSupply | 200 ok | 2026-12-03T05:28:09Z |
| [E53] | 0.018486 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6w1ocgzqwa862dmjE4b… | 200 ok | 2026-12-03T05:27:20Z |
| [E54] | 0.0376639 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6w1ocgzqwa862dmjE4b… | 200 ok | 2026-12-03T05:27:21Z |
| [E55] | 0.0926224 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6w1ocgzqwa862dmjE4b… | 200 ok | 2026-12-03T05:27:22Z |
| [E56] | 0.236961 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6w1ocgzqwa862dmjE4b… | 200 ok | 2026-12-03T05:27:24Z |
| [E57] | 0.505039 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6w1ocgzqwa862dmjE4b… | 200 ok | 2026-12-03T05:27:25Z |
| [E58] | 0.752888 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6w1ocgzqwa862dmjE4b… | 200 ok | 2026-12-03T05:27:26Z |
| [E59] | 0.910183 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6w1ocgzqwa862dmjE4b… | 200 ok | 2026-12-03T05:27:27Z |
| [E60] | 0.968147 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6w1ocgzqwa862dmjE4b… | 200 ok | 2026-12-03T05:27:29Z |
| [E61] | $4,383 | USD | jupiter | derived from measured quotes | derived | 2026-12-03T05:27:29Z |
| [E62] | 20 | pools | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/6GmAFSY… | 200 ok | 2026-12-03T05:35:21Z |
| [E63] | n/a | pools | fixture | fixture://gt.token_pools.stonk.p2 | not recorded | unknown |
| [E64] | 20 | pools | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/6GmAFSY… | 200 ok | 2026-12-03T05:35:21Z |
| [E65] | $0.06388832 | USD | jupiter | /price/v3 | 200 ok | 2026-12-03T05:27:39Z |
| [E66] | $2.23M | USD | jupiter | /price/v3 liquidity | 200 ok | 2026-12-03T05:27:39Z |
| [E67] | $122.65M | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/6GmAFSY… | 200 ok | 2026-12-03T05:35:21Z |
| [E68] | $1.89M | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/6GmAFSY… | 200 ok | 2026-12-03T05:35:21Z |
| [E69] | $120.76M | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/6GmAFSY… | 200 ok | 2026-12-03T05:35:21Z |
| [E70] | $23.24M | USD | geckoterminal | pool volume_usd.h24 | 200 ok | 2026-12-03T05:35:21Z |
| [E71] | 326053 | trades | geckoterminal | sum of pool transactions.h24 | 200 ok | 2026-12-03T05:35:21Z |
| [E72] | 56115 | wallets | geckoterminal | sum of pool unique wallet counts | 200 ok | 2026-12-03T05:35:21Z |
| [E73] | $48.79M | USD | geckoterminal | pool market_cap_usd | 200 ok | 2026-12-03T05:35:21Z |
| [E74] | 7.63441e+08 | tokens | solana-rpc | getTokenSupply | 200 ok | 2026-12-03T05:34:09Z |
| [E75] | 0.00311785 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6GmAFSYs4gk3FDao5Fz… | 200 ok | 2026-12-03T05:27:41Z |
| [E76] | 0.00249426 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6GmAFSYs4gk3FDao5Fz… | 200 ok | 2026-12-03T05:27:42Z |
| [E77] | 0.0070436 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6GmAFSYs4gk3FDao5Fz… | 200 ok | 2026-12-03T05:27:43Z |
| [E78] | 0.0185108 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6GmAFSYs4gk3FDao5Fz… | 200 ok | 2026-12-03T05:27:45Z |
| [E79] | 0.0547586 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6GmAFSYs4gk3FDao5Fz… | 200 ok | 2026-12-03T05:27:46Z |
| [E80] | 0.140466 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6GmAFSYs4gk3FDao5Fz… | 200 ok | 2026-12-03T05:27:47Z |
| [E81] | 0.668277 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6GmAFSYs4gk3FDao5Fz… | 200 ok | 2026-12-03T05:27:48Z |
| [E82] | 0.997377 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6GmAFSYs4gk3FDao5Fz… | 200 ok | 2026-12-03T05:27:50Z |
| [E83] | $90,401 | USD | jupiter | derived from measured quotes | derived | 2026-12-03T05:27:50Z |
| [E84] | 20 | pools | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/ANTBTZQ… | 200 ok | 2026-12-03T05:34:51Z |
| [E85] | n/a | pools | fixture | fixture://gt.token_pools.ant.p2 | not recorded | unknown |
| [E86] | 20 | pools | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/ANTBTZQ… | 200 ok | 2026-12-03T05:34:51Z |
| [E87] | $113.0481 | USD | jupiter | /price/v3 | 200 ok | 2026-12-03T05:27:39Z |
| [E88] | $4.72M | USD | jupiter | /price/v3 liquidity | 200 ok | 2026-12-03T05:27:39Z |
| [E89] | $6.46M | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/ANTBTZQ… | 200 ok | 2026-12-03T05:34:51Z |
| [E90] | $5.66M | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/ANTBTZQ… | 200 ok | 2026-12-03T05:34:51Z |
| [E91] | $798,164 | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/ANTBTZQ… | 200 ok | 2026-12-03T05:34:51Z |
| [E92] | $41.97M | USD | geckoterminal | pool volume_usd.h24 | 200 ok | 2026-12-03T05:34:51Z |
| [E93] | 187252 | trades | geckoterminal | sum of pool transactions.h24 | 200 ok | 2026-12-03T05:34:51Z |
| [E94] | 25775 | wallets | geckoterminal | sum of pool unique wallet counts | 200 ok | 2026-12-03T05:34:51Z |
| [E95] | 39409.1 | tokens | solana-rpc | getTokenSupply | 200 ok | 2026-12-03T05:34:09Z |
| [E96] | 0.000408782 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=ANTBTZQ1EUuTxUs3tfe… | 200 ok | 2026-12-03T05:27:52Z |
| [E97] | 0.000542079 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=ANTBTZQ1EUuTxUs3tfe… | 200 ok | 2026-12-03T05:27:53Z |
| [E98] | 0.000745551 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=ANTBTZQ1EUuTxUs3tfe… | 200 ok | 2026-12-03T05:27:55Z |
| [E99] | 0.00109427 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=ANTBTZQ1EUuTxUs3tfe… | 200 ok | 2026-12-03T05:27:56Z |
| [E100] | 0.0028755 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=ANTBTZQ1EUuTxUs3tfe… | 200 ok | 2026-12-03T05:27:57Z |
| [E101] | 0.00822895 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=ANTBTZQ1EUuTxUs3tfe… | 200 ok | 2026-12-03T05:27:59Z |
| [E102] | 0.0371757 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=ANTBTZQ1EUuTxUs3tfe… | 200 ok | 2026-12-03T05:28:00Z |
| [E103] | 0.132658 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=ANTBTZQ1EUuTxUs3tfe… | 200 ok | 2026-12-03T05:28:01Z |
| [E104] | $1.29M | USD | jupiter | derived from measured quotes | derived | 2026-12-03T05:28:01Z |
| [E105] | 20 | pools | coingecko | https://api.coingecko.com/api/v3/onchain/networks/solana/new_pools | 200 ok | 2026-12-03T05:28:12Z |
| [E106] | 6 | pools | coingecko | https://api.coingecko.com/api/v3/onchain/networks/solana/new_pools | 200 ok | 2026-12-03T05:28:12Z |
| [E107] | 2 | coins | coingecko | https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&ids=… | 200 ok | 2026-12-03T05:28:24Z |

`derived` is not a request status: the figure was computed from the rows its note names, so no status exists for it. Read as a `200 ok` it would claim that one call returned a size that was never quoted.

- [E23] **Solve depth at ≤5% price impact** — interpolated between [E16] and [E17]; this size was never quoted
- [E42] **Buffett depth at ≤5% price impact** — interpolated between [E34] and [E35]; this size was never quoted
- [E61] **Qern depth at ≤5% price impact** — interpolated between [E54] and [E55]; this size was never quoted
- [E83] **STONK depth at ≤5% price impact** — interpolated between [E78] and [E79]; this size was never quoted
- [E104] **ANT depth at ≤5% price impact** — interpolated between [E102] and [E103]; this size was never quoted

## Gaps and refusals — what `n/a` means here

| Ref | Figure | Status | What happened |
|---|---|---|---|
| [E1] | Coingecko pool universe | 401 needs API key | no pools returned |
| [E63] | STONK pool list, page 2 (fixture) | not recorded | page 2 of the token's pool list answered not recorded (response was not recorded); the pages read before it are summed as a floor, not a total |
| [E85] | ANT pool list, page 2 (fixture) | not recorded | page 2 of the token's pool list answered not recorded (response was not recorded); the pages read before it are summed as a floor, not a total |

A gap is published, not patched: no figure in this report was estimated from a failed request. The rows above are the ones a reader should check before quoting a number next to them.

## Limitations

- **A quote is not a fill.** Impact is measured at one moment against live pool state; the price can move before a transaction lands, and MEV can take more. Soundings measures the market's own answer, not a guarantee.
- **5% is a policy choice, not a constant.** The ladder is published, so a reader can apply their own threshold; this run used ≤5% price impact, and `--target` applies another for you. The threshold is the router's price impact; the price after the trade moves further.
- **One route per size.** Jupiter optimises each quote independently; a real seller might split an order differently and do better or worse, so the figure is one ladder's estimate, not a bound in either direction.
- **Indexer liquidity lags and is paged.** Reported liquidity is a snapshot read page by page; a token with more pools than the pages this run read keeps its exit depth but shows its TVL and volume as floors (`§`). A depth yield above 100% is a sign that the two populations differ — the indexer's pool set and the router's routes — not an exit larger than the pool.
- **Public endpoints throttle.** Without a Coingecko key the onchain endpoints still answer, but their status moves between 200, 401 and 429 with the plan and the throttle state; every answer is recorded as it came, and the report degrades to GeckoTerminal + Jupiter and says so. A token whose pool list could not be read keeps its exit depth but loses its TVL, volume and yield to `n/a` — a partial sample is never printed as a total.
- **A position is interpolated, not re-quoted.** The position column reads the same measured ladder at your size; a real order of that size would be routed again and could do better or worse. A position larger than the largest quote is priced at the top rung and marked `≈` (beyond the ladder): that figure is an extrapolation along the last measured step, not a proven floor — the router's curve is not monotone, so a larger sale is not guaranteed to cost more than the top rung.
- **Flow is not identity.** Trades per wallet and volume per wallet are activity ratios; they are consistent with automation or recycled volume but do not establish either, and are not a wash-trading verdict.

## Attribution

Price, market-cap and pool data: **CoinGecko** when a key answers, otherwise **GeckoTerminal** — <https://www.coingecko.com/en/api> · <https://www.geckoterminal.com/>. Price fallbacks and routing: **Jupiter** aggregator API — <https://station.jup.ag/docs/apis/swap-api>. On-chain reads: **Solana JSON-RPC** — <https://solana.com/docs/rpc>. Every figure in the provenance table is labelled with the source that actually answered it — the attribution names what this run used, not what it might have used.

This report is generated by Soundings from those APIs at the timestamps in the provenance table. It is not affiliated with, or endorsed by, Coingecko, GeckoTerminal, Jupiter or the Solana Foundation; the numbers are the APIs' answers, not a promise about the future.
