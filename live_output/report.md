# Soundings — how deep is Solana's long tail?

*Soundings 0.6.10 · measured from live data · target ≤5% price impact · 5 tokens · generated 2026-12-07T01:42:04Z*

> **5 of 5 tokens have a readable cash-quoted TVL — $6,366,111 in all — and 2 of 5 have an exit-depth figure; across the 2 where both were read, only an estimated $931,412 of that $6,366,111 could be sold at a price impact of ≤5%, interpolated between measured quotes (the depth-to-cash ratio is 14.6% with the direction unknown — the printed figure could be above or below the truth), and the median of the 2 tokens with a depth is an estimated $465,706. Every token with a measured ladder lists its largest quoted sale inside the target under the desk. The TVL and volume of STONK and ANT are floors: a pool field or a page of the token's pool list was missing, so those sums are lower bounds, not complete totals. The depth-yield ratio divides an interpolated depth by a cash-quoted TVL that is a floor for STONK and ANT: the denominator error pushes the true ratio down and the interpolation can sit either side of the printed size, so the ratio may lie on either side of the figure printed.**

> *Components of that sentence, as rows a reader can check: cash-quoted TVL [E11] [E30] [E49] [E69] [E93]; exit depth [E84] [E107]. Every other figure in it is summed, divided or taken as a median from these, and the desk below cites each one.*

> *3 of 5 tokens have no exit-depth figure this run: Solve, Buffett, Qern (their TVL and volume are still shown).*

## Why this exists

A pool's headline liquidity counts both sides of the trade and is reported by an indexer that may be minutes or hours behind. Neither number answers the only question a holder has: *if I sell now, how much can leave before the price breaks?* Soundings asks a live Solana router for quotes at growing sizes and estimates the largest sale whose price impact stays at or below 5% by interpolating between the quotes it did get, then sets it against what the market claims to hold. The interpolated size itself was never quoted, so the report says what was estimated and prints the largest sale that was actually quoted inside the target beside it. Price impact is the router's own measure of the trade's cost; it is not the same quantity as the price drop after the trade, so this report never writes the threshold as one.

## The desk

| Token | Reported TVL | Cash-quoted TVL | Depth at ≤5% price impact | Depth yield | 24h volume | Churn | Fragility |
|---|---|---|---|---|---|---|---|
| **Solve** | <$1 [E10] | <$1 [E11] | not measured | n/a | $0 [E12] | n/a | n/a |
| **Buffett** | <$1 [E29] | <$1 [E30] | not measured | n/a | $0 [E31] | n/a | n/a |
| **Qern** | <$1 [E48] | <$1 [E49] | not measured | n/a | $0 [E50] | n/a | n/a |
| **STONK** | $2.87M § [E68] ‡ | $1.57M § [E69] [E70] | $75,654 [E84] | 4.8% (direction unknown) [E84][E69] | $3.03M § [E71] | 40× § [E84][E71] | 63 [E84] [E71] [E69] |
| **ANT** | $5.61M § [E92] ‡ | $4.80M § [E93] [E94] | $855,758 [E107] | 17.8% (direction unknown) [E107][E93] | $6.94M § [E95] | 8× § [E107][E95] | 24 [E107] [E95] [E93] |

### Where each interpolated depth sits

| Token | Depth at ≤5% price impact | largest measured sale inside the target |
|---|---|---|
| **STONK** | $75,654 — interpolated between two quotes [E84] | $30,000 (2.54% impact there; the next rung, $100,000, is 6.13%) |
| **ANT** | $855,758 — interpolated between two quotes [E107] | $300,000 (1.19% impact there; the next rung, $1.00M, is 6.19%) |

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
| **Solve** | 100.0% | 0 | 0 | n/a | n/a | 0.0% [E12] [E7] [E15] [E10] [E8] [E13] [E14] |
| **Buffett** | 100.0% | 0 | 0 | n/a | n/a | 0.0% [E31] [E26] [E34] [E29] [E27] [E32] [E33] |
| **Qern** | 100.0% | 0 | 0 | n/a | n/a | 0.0% [E50] [E45] [E53] [E48] [E46] [E51] [E52] |
| **STONK** | 30.6% (pools read) | 51,377 | 12,389 | 4.2 | $245 | 7.7% [E71] [E65] [E75] [E68] [E66] [E72] [E73] |
| **ANT** | 57.4% (pools read) | 56,985 | 9,075 | 6.3 | $765 | 101.3% [E95] [E89] [E98] [E92] [E90] [E96] [E97] |

Unique wallets are summed across a token's pools, so a wallet trading in two pools is counted twice — where a token's pool list was read to the end, that makes the figure a **ceiling** on distinct participants, not a count of people (and trades per wallet and volume per wallet are therefore floors).

For STONK and ANT, the token's pool list was not read to the end (STONK 1 page(s), ANT 2 page(s)), so these are wallet counts over the pools read — **not a ceiling** on the token's participants — and trades and volume per wallet are not bounds either.

When one pool in the list reported no wallet count the sum is not a ceiling at all, so the cell reads `n/a` rather than a shorter total. High trades per wallet and volume per wallet describe automated or recycled flow; they do not prove wash trading, and the report does not call it that. **TVL / supply value** divides reported TVL by price × total supply: `getTokenSupply` returns the whole supply, not the circulating float, so the ratio is a share of total supply value and can read above 100% because TVL counts both sides of every pool.

Depth yield = depth ÷ cash-quoted TVL. The desk ratio quoted in the headline is Σ depth ÷ Σ cash-quoted TVL over the tokens that have both figures — it is a cash-basis aggregate, **not** weighted by volume, and the JSON names it `depth_to_cash_yield` for that reason. Churn = 24h volume ÷ depth: how many times the entire exit door is walked through per day. Fragility is a 0–100 ranking score (60% churn, 40% yield penalty), documented in `soundings/metrics.py` — it ranks, it does not predict.

## What the numbers say

- The median of the 2 tokens with a depth is an estimated $465,706 that could be sold at a price impact of ≤5% (interpolated between measured quotes; the median of 2 tokens, each marked in the desk); 0 of 2 tokens absorb less than $10,000.
- $2,106,964 of the desk's $8,473,075 reported TVL (24.9%) is quoted in another token rather than SOL/USDC/USDT — one look-alike pool can carry most of a token's headline liquidity. The share is over the pools read; STONK's and ANT's lists were not read to the end, so the full-list share can be higher or lower — it is not a floor.
- STONK trades $3.03M a day against $75,654 of depth at ≤5% price impact — churn of 40×, i.e. the same exit door is walked through 40× its own depth per day.
- The deepest exit in the desk is ANT at $855,758 — 17.8% of its cash-quoted liquidity with the direction unknown — the denominator is a floor and the depth is an interpolation between measured quotes, so the printed figure could be above or below the truth.

## What each token actually absorbs

### Solve — depth not measured

*no 24h volume in this snapshot; reported reserve <$1*

Coingecko pool list answered 401 needs API key; GeckoTerminal used; price taken from the indexer snapshot; /price/v3 returned a row without a usable price; no usable quote rung: 8 of 8 rungs asked failed — {"error":"No routes found","errorCode":"NO_ROUTES_FOUND"} (HTTP 400)

### Buffett — depth not measured

*no 24h volume in this snapshot; reported reserve <$1*

Coingecko pool list answered 429 rate limited; GeckoTerminal used; price taken from pool snapshots; /price/v3 returned a row without a usable price; no usable quote rung: 8 of 8 rungs asked failed — {"error":"No routes found","errorCode":"NO_ROUTES_FOUND"} (HTTP 400)

### Qern — depth not measured

*no 24h volume in this snapshot; reported reserve <$1*

Coingecko pool list answered 401 needs API key; GeckoTerminal used; price taken from pool snapshots; /price/v3 returned a row without a usable price; no usable quote rung: 8 of 8 rungs asked failed — {"error":"No routes found","errorCode":"NO_ROUTES_FOUND"} (HTTP 400)

### STONK — an estimated $75,654 at a ≤5% price impact [E84]

*$3.03M traded in 24h against $75,654 of exit depth*

*$75,654 (interpolated between measured quotes at $30,000 [2.54%] and $100,000 [6.13%]; the size itself was not quoted)*

largest measured sale inside the target: $30,000 (2.54% impact there; the next rung, $100,000, is 6.13%)

| Sale | Measured impact | Proceeds | Route |
|---|---|---|---|
| $1,000 | 0.70% [E76] | $997 | Meteora DLMM → Raydium CLMM → Whirlpool → BisonFi |
| $3,000 | 0.82% [E77] | $2,988 | Raydium CLMM → Meteora DLMM → Whirlpool → BisonFi |
| $10,000 | 1.46% [E78] | $9,896 | Meteora DLMM → Raydium CLMM → Hadron → Whirlpool |
| $30,000 | 2.54% [E79] | $29,361 | Whirlpool → Raydium CLMM → Scorch → Meteora DLMM |
| $100,000 | 6.13% [E80] | $94,269 | Meteora DLMM → Whirlpool → Raydium CLMM |
| $300,000 | 15.16% [E81] | $255,595 | Whirlpool → Raydium CLMM → Meteora DLMM |
| $1.00M | 56.22% [E82] | $439,688 | Whirlpool → Raydium CLMM → WhaleStreet → BisonFi |
| $3.00M | 82.21% [E83] | $535,940 | Raydium CLMM → Scorch → Whirlpool |

- ⚠ Coingecko pool list answered 429 rate limited; GeckoTerminal used
- ⚠ the token's pool list was not read to the end (page 2 of the token's pool list answered 429 rate limited); TVL and volume are floors over the 20 pool(s) that were read, not complete totals

### ANT — an estimated $855,758 at a ≤5% price impact [E107]

*$6.94M traded in 24h against $855,758 of exit depth*

*$855,758 (interpolated between measured quotes at $300,000 [1.19%] and $1,000,000 [6.19%]; the size itself was not quoted)*

largest measured sale inside the target: $300,000 (1.19% impact there; the next rung, $1.00M, is 6.19%)

| Sale | Measured impact | Proceeds | Route |
|---|---|---|---|
| $1,000 | 0.00% [E99] | $999 | GoonFi V2 |
| $3,000 | 0.00% [E100] | $2,995 | Whirlpool → GoonFi V2 → Manifest |
| $10,000 | 0.02% [E101] | $9,981 | Archer → Whirlpool → GoonFi V2 |
| $30,000 | 0.10% [E102] | $29,920 | Meteora DLMM → GoonFi V2 |
| $100,000 | 0.29% [E103] | $99,541 | Raydium CLMM → GoonFi V2 → Meteora DLMM |
| $300,000 | 1.19% [E104] | $295,936 | Raydium CLMM → GoonFi V2 → Meteora DLMM |
| $1.00M | 6.19% [E105] | $936,504 | Raydium CLMM → Meteora DLMM |
| $3.00M | 17.65% [E106] | $2.47M | Raydium CLMM → GoonFi V2 → Meteora DLMM |

- ⚠ Coingecko pool list answered 429 rate limited; GeckoTerminal used
- ⚠ the token's pool list was not read to the end (page 3 of the token's pool list answered 429 rate limited); TVL and volume are floors over the 40 pool(s) that were read, not complete totals
- impact jumps more than 5x across one ladder step: depth is sensitive to size

## Fresh launches (Coingecko)

Coingecko's new-pool feed was not readable in this run (429 rate limited). The gap is recorded in the ledger rather than filled in.

## How it is measured

1. **Universe** — the most-traded Solana pools, read from Coingecko when it will answer and from GeckoTerminal otherwise (identical schema; the source label on every number says which). A token's own pool list is read page by page (20 pools a page, up to four pages, and a short page ends the list), so the total covers every page this run read — and a list with more pages than that is marked `§` with its totals called floors, not totals.
2. **Ladder** — for each token, Jupiter is asked what selling $1,000, $3,000, $10,000, $30,000, $100,000, $300,000, $1,000,000, $3,000,000 would return right now. The answer includes the price impact and the venues the order would touch.
3. **Depth** — the largest sale estimated to stay at or below the target price impact, found by log-log interpolation inside every pair of quotes that brackets it and keeping the largest result (the router's curve is not always monotone, so the first crossing is not the answer). When the target is not bracketed the report does not invent a crossing: it prints a lower bound (`≥`, a measured sale was still inside the target) or an estimate (`~`, scaled from the smallest quote's own curve) and says which one it is.
4. **Depth yield** — that number divided by the **cash-quoted TVL**: the reported liquidity of the pools a holder can sell into for SOL/USDC/USDT, after removing self-quoted pools whose base and quote token are the same mint (TVL that can never be sold into). The reported-TVL figure beside it is not the denominator: for STONK the two differ by 1.83×, which is the report's argument in one column. It is small by construction: in a balanced constant-product pool a sale whose price impact is 5% spends about 5.3% of the quote side, and the quote side is about half the TVL, so roughly 2.6% of TVL — and a pool whose quote side dominates can go higher. (Impact is measured against the mid price; the price after the trade falls by roughly twice that, which is why this report does not call the threshold a price drop.) The interesting part is how much *smaller than* the reported TVL the measured number is (a comparison, not a bound: a yield above 100% is allowed and is discussed above). The ratio is only claimed when the token's own pool list was read; a front-page sample cannot stand in for it, because a missing pool would make the denominator (and so the yield) wrong in the flattering direction. When a pool field or page is missing the denominator is a floor: where the depth in the ratio is a measured size the ratio is printed `≤`; where it is an interpolation, a bound or an estimate the cell prints the figure with `(direction unknown)`, because the floor pushes the true ratio down while a lower bound sits at or above the printed figure and an interpolation need not. It is deliberately not capped at 100%: a figure above that is a sign that the two populations differ — the indexer's pool set and the router's routes, most often a pool set that is not fully covered.

## Provenance

Every desk-table cell that carries a figure names the evidence row it was read from; a cell with no figure (`n/a`, `not measured`) says why in that token's warnings. Every ladder rung carries a reference too: the ladder table under each token lists the proceeds and route of every quoted rung, each row citing the one response all three of its columns come from. A headline figure is the sum of the cells named beside it in the desk. Each row of the flow table cites the volume, pool and supply rows its figures are taken from, and its TVL / supply value also cites the TVL and price rows it divides; fragility, churn and the ratios are derived from the cells beside them — a fragility cell cites the depth, volume and cash rows it is built from — and the position column is derived from the same ladder the depth cell cites. A refusal (401 without a key, 429 while throttled) is recorded as evidence too — a row with no value is a failed read, not a zero.

| Ref | Value | Unit | Source | Endpoint | Status | Fetched (UTC) |
|---|---|---|---|---|---|---|
| [E1] | n/a | pools | coingecko | /onchain/networks/solana/pools | 401 needs API key | 2026-12-07T01:40:36Z |
| [E2] | 20 | pools | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/pools?page=1&s… | 200 ok | 2026-12-07T01:40:37Z |
| [E3] | 20 | pools | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/pools?page=2&s… | 200 ok | 2026-12-07T01:40:39Z |
| [E4] | 5 | tokens | jupiter | https://lite-api.jup.ag/price/v3?ids=DQp7BTxMSEXXfu1tWCWSVXJbXX44dn… | 200 ok | 2026-12-07T01:40:39Z |
| [E5] | n/a | pools | coingecko | https://api.coingecko.com/api/v3/onchain/networks/solana/tokens/DQp… | 401 needs API key | 2026-12-07T01:40:39Z |
| [E6] | 1 | pools | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/DQp7BTx… | 200 ok | 2026-12-07T01:40:42Z |
| [E7] | 1 | pools | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/DQp7BTx… | 200 ok | 2026-12-07T01:40:42Z |
| [E8] | $0.0001273017 | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/DQp7BTx… | 200 ok | 2026-12-07T01:40:44Z |
| [E9] | <$1 | USD | jupiter | /price/v3 liquidity | 200 ok | 2026-12-07T01:40:44Z |
| [E10] | <$1 | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/DQp7BTx… | 200 ok | 2026-12-07T01:40:42Z |
| [E11] | <$1 | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/DQp7BTx… | 200 ok | 2026-12-07T01:40:42Z |
| [E12] | $0 | USD | geckoterminal | pool volume_usd.h24 | 200 ok | 2026-12-07T01:40:42Z |
| [E13] | 0 | trades | geckoterminal | sum of pool transactions.h24 | 200 ok | 2026-12-07T01:40:42Z |
| [E14] | 0 | wallets | geckoterminal | sum of pool unique wallet counts | 200 ok | 2026-12-07T01:40:42Z |
| [E15] | 1e+09 | tokens | solana-rpc | getTokenSupply | 200 ok | 2026-12-07T01:40:45Z |
| [E16] | n/a | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=DQp7BTxMSEXXfu1tWCW… | HTTP 400 | 2026-12-07T01:40:45Z |
| [E17] | n/a | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=DQp7BTxMSEXXfu1tWCW… | HTTP 400 | 2026-12-07T01:40:45Z |
| [E18] | n/a | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=DQp7BTxMSEXXfu1tWCW… | HTTP 400 | 2026-12-07T01:40:45Z |
| [E19] | n/a | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=DQp7BTxMSEXXfu1tWCW… | HTTP 400 | 2026-12-07T01:40:46Z |
| [E20] | n/a | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=DQp7BTxMSEXXfu1tWCW… | HTTP 400 | 2026-12-07T01:40:46Z |
| [E21] | n/a | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=DQp7BTxMSEXXfu1tWCW… | HTTP 400 | 2026-12-07T01:40:46Z |
| [E22] | n/a | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=DQp7BTxMSEXXfu1tWCW… | HTTP 400 | 2026-12-07T01:40:47Z |
| [E23] | n/a | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=DQp7BTxMSEXXfu1tWCW… | HTTP 400 | 2026-12-07T01:40:47Z |
| [E24] | n/a | pools | coingecko | https://api.coingecko.com/api/v3/onchain/networks/solana/tokens/B31… | 429 rate limited | 2026-12-07T01:40:50Z |
| [E25] | 1 | pools | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/B31XHbS… | 200 ok | 2026-12-07T01:40:50Z |
| [E26] | 1 | pools | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/B31XHbS… | 200 ok | 2026-12-07T01:40:50Z |
| [E27] | $0.0001350254 | USD | geckoterminal | pool base_token_price_usd | 200 ok | 2026-12-07T01:40:50Z |
| [E28] | <$1 | USD | jupiter | /price/v3 liquidity | 200 ok | 2026-12-07T01:40:50Z |
| [E29] | <$1 | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/B31XHbS… | 200 ok | 2026-12-07T01:40:50Z |
| [E30] | <$1 | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/B31XHbS… | 200 ok | 2026-12-07T01:40:50Z |
| [E31] | $0 | USD | geckoterminal | pool volume_usd.h24 | 200 ok | 2026-12-07T01:40:50Z |
| [E32] | 0 | trades | geckoterminal | sum of pool transactions.h24 | 200 ok | 2026-12-07T01:40:50Z |
| [E33] | 0 | wallets | geckoterminal | sum of pool unique wallet counts | 200 ok | 2026-12-07T01:40:50Z |
| [E34] | 9.99999e+08 | tokens | solana-rpc | getTokenSupply | 200 ok | 2026-12-07T01:40:55Z |
| [E35] | n/a | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=B31XHbSzdex5vTMC9AV… | HTTP 400 | 2026-12-07T01:40:55Z |
| [E36] | n/a | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=B31XHbSzdex5vTMC9AV… | HTTP 400 | 2026-12-07T01:40:56Z |
| [E37] | n/a | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=B31XHbSzdex5vTMC9AV… | HTTP 400 | 2026-12-07T01:40:56Z |
| [E38] | n/a | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=B31XHbSzdex5vTMC9AV… | HTTP 400 | 2026-12-07T01:40:56Z |
| [E39] | n/a | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=B31XHbSzdex5vTMC9AV… | HTTP 400 | 2026-12-07T01:40:57Z |
| [E40] | n/a | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=B31XHbSzdex5vTMC9AV… | HTTP 400 | 2026-12-07T01:40:57Z |
| [E41] | n/a | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=B31XHbSzdex5vTMC9AV… | HTTP 400 | 2026-12-07T01:40:57Z |
| [E42] | n/a | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=B31XHbSzdex5vTMC9AV… | HTTP 400 | 2026-12-07T01:40:58Z |
| [E43] | n/a | pools | coingecko | https://api.coingecko.com/api/v3/onchain/networks/solana/tokens/6w1… | 401 needs API key | 2026-12-07T01:41:01Z |
| [E44] | 1 | pools | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/6w1ocgz… | 200 ok | 2026-12-07T01:41:01Z |
| [E45] | 1 | pools | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/6w1ocgz… | 200 ok | 2026-12-07T01:41:01Z |
| [E46] | $9.062382e-05 | USD | geckoterminal | pool base_token_price_usd | 200 ok | 2026-12-07T01:41:01Z |
| [E47] | <$1 | USD | jupiter | /price/v3 liquidity | 200 ok | 2026-12-07T01:41:01Z |
| [E48] | <$1 | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/6w1ocgz… | 200 ok | 2026-12-07T01:41:01Z |
| [E49] | <$1 | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/6w1ocgz… | 200 ok | 2026-12-07T01:41:01Z |
| [E50] | $0 | USD | geckoterminal | pool volume_usd.h24 | 200 ok | 2026-12-07T01:41:01Z |
| [E51] | 0 | trades | geckoterminal | sum of pool transactions.h24 | 200 ok | 2026-12-07T01:41:01Z |
| [E52] | 0 | wallets | geckoterminal | sum of pool unique wallet counts | 200 ok | 2026-12-07T01:41:01Z |
| [E53] | 9.99999e+08 | tokens | solana-rpc | getTokenSupply | 200 ok | 2026-12-07T01:41:06Z |
| [E54] | n/a | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6w1ocgzqwa862dmjE4b… | HTTP 400 | 2026-12-07T01:41:06Z |
| [E55] | n/a | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6w1ocgzqwa862dmjE4b… | HTTP 400 | 2026-12-07T01:41:07Z |
| [E56] | n/a | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6w1ocgzqwa862dmjE4b… | HTTP 400 | 2026-12-07T01:41:07Z |
| [E57] | n/a | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6w1ocgzqwa862dmjE4b… | HTTP 400 | 2026-12-07T01:41:07Z |
| [E58] | n/a | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6w1ocgzqwa862dmjE4b… | HTTP 400 | 2026-12-07T01:41:08Z |
| [E59] | n/a | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6w1ocgzqwa862dmjE4b… | HTTP 400 | 2026-12-07T01:41:08Z |
| [E60] | n/a | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6w1ocgzqwa862dmjE4b… | HTTP 400 | 2026-12-07T01:41:08Z |
| [E61] | n/a | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6w1ocgzqwa862dmjE4b… | HTTP 400 | 2026-12-07T01:41:09Z |
| [E62] | n/a | pools | coingecko | https://api.coingecko.com/api/v3/onchain/networks/solana/tokens/6Gm… | 429 rate limited | 2026-12-07T01:41:17Z |
| [E63] | 20 | pools | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/6GmAFSY… | 200 ok | 2026-12-07T01:41:17Z |
| [E64] | n/a | pools | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/6GmAFSY… | 429 rate limited | 2026-12-07T01:41:22Z |
| [E65] | 20 | pools | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/6GmAFSY… | 200 ok | 2026-12-07T01:41:17Z |
| [E66] | $0.04870402 | USD | jupiter | /price/v3 | 200 ok | 2026-12-07T01:40:39Z |
| [E67] | $1.67M | USD | jupiter | /price/v3 liquidity | 200 ok | 2026-12-07T01:40:39Z |
| [E68] | $2.87M | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/6GmAFSY… | 200 ok | 2026-12-07T01:41:17Z |
| [E69] | $1.57M | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/6GmAFSY… | 200 ok | 2026-12-07T01:41:17Z |
| [E70] | $1.30M | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/6GmAFSY… | 200 ok | 2026-12-07T01:41:17Z |
| [E71] | $3.03M | USD | geckoterminal | pool volume_usd.h24 | 200 ok | 2026-12-07T01:41:17Z |
| [E72] | 51377 | trades | geckoterminal | sum of pool transactions.h24 | 200 ok | 2026-12-07T01:41:17Z |
| [E73] | 12389 | wallets | geckoterminal | sum of pool unique wallet counts | 200 ok | 2026-12-07T01:41:17Z |
| [E74] | $37.13M | USD | geckoterminal | pool market_cap_usd | 200 ok | 2026-12-07T01:41:17Z |
| [E75] | 7.59857e+08 | tokens | solana-rpc | getTokenSupply | 200 ok | 2026-12-07T01:41:22Z |
| [E76] | 0.00697565 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6GmAFSYs4gk3FDao5Fz… | 200 ok | 2026-12-07T01:41:22Z |
| [E77] | 0.00818095 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6GmAFSYs4gk3FDao5Fz… | 200 ok | 2026-12-07T01:41:23Z |
| [E78] | 0.0145899 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6GmAFSYs4gk3FDao5Fz… | 200 ok | 2026-12-07T01:41:23Z |
| [E79] | 0.0254427 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6GmAFSYs4gk3FDao5Fz… | 200 ok | 2026-12-07T01:41:23Z |
| [E80] | 0.0613013 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6GmAFSYs4gk3FDao5Fz… | 200 ok | 2026-12-07T01:41:24Z |
| [E81] | 0.151628 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6GmAFSYs4gk3FDao5Fz… | 200 ok | 2026-12-07T01:41:24Z |
| [E82] | 0.562175 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6GmAFSYs4gk3FDao5Fz… | 200 ok | 2026-12-07T01:41:24Z |
| [E83] | 0.822111 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=6GmAFSYs4gk3FDao5Fz… | 200 ok | 2026-12-07T01:41:25Z |
| [E84] | $75,654 | USD | jupiter | derived from measured quotes | derived | 2026-12-07T01:41:25Z |
| [E85] | n/a | pools | coingecko | https://api.coingecko.com/api/v3/onchain/networks/solana/tokens/ANT… | 429 rate limited | 2026-12-07T01:41:33Z |
| [E86] | 20 | pools | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/ANTBTZQ… | 200 ok | 2026-12-07T01:41:33Z |
| [E87] | 20 | pools | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/ANTBTZQ… | 200 ok | 2026-12-07T01:41:38Z |
| [E88] | n/a | pools | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/ANTBTZQ… | 429 rate limited | 2026-12-07T01:41:43Z |
| [E89] | 40 | pools | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/ANTBTZQ… | 200 ok | 2026-12-07T01:41:33Z |
| [E90] | $126.5445 | USD | jupiter | /price/v3 | 200 ok | 2026-12-07T01:40:39Z |
| [E91] | $3.32M | USD | jupiter | /price/v3 liquidity | 200 ok | 2026-12-07T01:40:39Z |
| [E92] | $5.61M | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/ANTBTZQ… | 200 ok | 2026-12-07T01:41:33Z |
| [E93] | $4.80M | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/ANTBTZQ… | 200 ok | 2026-12-07T01:41:33Z |
| [E94] | $808,544 | USD | geckoterminal | https://api.geckoterminal.com/api/v2/networks/solana/tokens/ANTBTZQ… | 200 ok | 2026-12-07T01:41:33Z |
| [E95] | $6.94M | USD | geckoterminal | pool volume_usd.h24 | 200 ok | 2026-12-07T01:41:33Z |
| [E96] | 56985 | trades | geckoterminal | sum of pool transactions.h24 | 200 ok | 2026-12-07T01:41:33Z |
| [E97] | 9075 | wallets | geckoterminal | sum of pool unique wallet counts | 200 ok | 2026-12-07T01:41:33Z |
| [E98] | 43731.9 | tokens | solana-rpc | getTokenSupply | 200 ok | 2026-12-07T01:41:43Z |
| [E99] | 0 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=ANTBTZQ1EUuTxUs3tfe… | 200 ok | 2026-12-07T01:41:43Z |
| [E100] | 0 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=ANTBTZQ1EUuTxUs3tfe… | 200 ok | 2026-12-07T01:41:44Z |
| [E101] | 0.000213301 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=ANTBTZQ1EUuTxUs3tfe… | 200 ok | 2026-12-07T01:41:44Z |
| [E102] | 0.000979716 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=ANTBTZQ1EUuTxUs3tfe… | 200 ok | 2026-12-07T01:41:44Z |
| [E103] | 0.00289906 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=ANTBTZQ1EUuTxUs3tfe… | 200 ok | 2026-12-07T01:41:45Z |
| [E104] | 0.0118739 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=ANTBTZQ1EUuTxUs3tfe… | 200 ok | 2026-12-07T01:41:45Z |
| [E105] | 0.0619092 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=ANTBTZQ1EUuTxUs3tfe… | 200 ok | 2026-12-07T01:41:45Z |
| [E106] | 0.176537 | fraction | jupiter | https://lite-api.jup.ag/swap/v1/quote?inputMint=ANTBTZQ1EUuTxUs3tfe… | 200 ok | 2026-12-07T01:41:46Z |
| [E107] | $855,758 | USD | jupiter | derived from measured quotes | derived | 2026-12-07T01:41:46Z |
| [E108] | n/a | pools | coingecko | /onchain/networks/solana/new_pools | 429 rate limited | 2026-12-07T01:41:54Z |
| [E109] | n/a | coins | coingecko | /coins/markets | 429 rate limited | 2026-12-07T01:42:04Z |

`derived` is not a request status: the figure was computed from the rows its note names, so no status exists for it. Read as a `200 ok` it would claim that one call returned a size that was never quoted.

- [E84] **STONK depth at ≤5% price impact** — interpolated between [E79] and [E80]; this size was never quoted
- [E107] **ANT depth at ≤5% price impact** — interpolated between [E104] and [E105]; this size was never quoted

## Gaps and refusals — what `n/a` means here

| Ref | Figure | Status | What happened |
|---|---|---|---|
| [E1] | Coingecko pool universe | 401 needs API key | {"status":{"timestamp":"2026-12-07T01:40:37.025Z","error_code":401,"error_message":"Requests without API key are not all |
| [E5] | Solve Coingecko pool list | 401 needs API key | {"status":{"timestamp":"2026-12-07T01:40:39.844Z","error_code":401,"error_message":"Requests without API key are not all |
| [E16] | Solve: sell $1,000 | HTTP 400 | {"error":"No routes found","errorCode":"NO_ROUTES_FOUND"} |
| [E17] | Solve: sell $3,000 | HTTP 400 | {"error":"No routes found","errorCode":"NO_ROUTES_FOUND"} |
| [E18] | Solve: sell $10,000 | HTTP 400 | {"error":"No routes found","errorCode":"NO_ROUTES_FOUND"} |
| [E19] | Solve: sell $30,000 | HTTP 400 | {"error":"No routes found","errorCode":"NO_ROUTES_FOUND"} |
| [E20] | Solve: sell $100,000 | HTTP 400 | {"error":"No routes found","errorCode":"NO_ROUTES_FOUND"} |
| [E21] | Solve: sell $300,000 | HTTP 400 | {"error":"No routes found","errorCode":"NO_ROUTES_FOUND"} |
| [E22] | Solve: sell $1,000,000 | HTTP 400 | {"error":"No routes found","errorCode":"NO_ROUTES_FOUND"} |
| [E23] | Solve: sell $3,000,000 | HTTP 400 | {"error":"No routes found","errorCode":"NO_ROUTES_FOUND"} |
| [E24] | Buffett Coingecko pool list | 429 rate limited | Throttled |
| [E35] | Buffett: sell $1,000 | HTTP 400 | {"error":"No routes found","errorCode":"NO_ROUTES_FOUND"} |
| [E36] | Buffett: sell $3,000 | HTTP 400 | {"error":"No routes found","errorCode":"NO_ROUTES_FOUND"} |
| [E37] | Buffett: sell $10,000 | HTTP 400 | {"error":"No routes found","errorCode":"NO_ROUTES_FOUND"} |
| [E38] | Buffett: sell $30,000 | HTTP 400 | {"error":"No routes found","errorCode":"NO_ROUTES_FOUND"} |
| [E39] | Buffett: sell $100,000 | HTTP 400 | {"error":"No routes found","errorCode":"NO_ROUTES_FOUND"} |
| [E40] | Buffett: sell $300,000 | HTTP 400 | {"error":"No routes found","errorCode":"NO_ROUTES_FOUND"} |
| [E41] | Buffett: sell $1,000,000 | HTTP 400 | {"error":"No routes found","errorCode":"NO_ROUTES_FOUND"} |
| [E42] | Buffett: sell $3,000,000 | HTTP 400 | {"error":"No routes found","errorCode":"NO_ROUTES_FOUND"} |
| [E43] | Qern Coingecko pool list | 401 needs API key | {"status":{"timestamp":"2026-12-07T01:41:01.176Z","error_code":401,"error_message":"Requests without API key are not all |
| [E54] | Qern: sell $1,000 | HTTP 400 | {"error":"No routes found","errorCode":"NO_ROUTES_FOUND"} |
| [E55] | Qern: sell $3,000 | HTTP 400 | {"error":"No routes found","errorCode":"NO_ROUTES_FOUND"} |
| [E56] | Qern: sell $10,000 | HTTP 400 | {"error":"No routes found","errorCode":"NO_ROUTES_FOUND"} |
| [E57] | Qern: sell $30,000 | HTTP 400 | {"error":"No routes found","errorCode":"NO_ROUTES_FOUND"} |
| [E58] | Qern: sell $100,000 | HTTP 400 | {"error":"No routes found","errorCode":"NO_ROUTES_FOUND"} |
| [E59] | Qern: sell $300,000 | HTTP 400 | {"error":"No routes found","errorCode":"NO_ROUTES_FOUND"} |
| [E60] | Qern: sell $1,000,000 | HTTP 400 | {"error":"No routes found","errorCode":"NO_ROUTES_FOUND"} |
| [E61] | Qern: sell $3,000,000 | HTTP 400 | {"error":"No routes found","errorCode":"NO_ROUTES_FOUND"} |
| [E62] | STONK Coingecko pool list | 429 rate limited | {"status":{"error_code":429,"error_message":"You've exceeded the Rate Limit. Please visit https://www.coingecko.com/en/a |
| [E64] | STONK pool list, page 2 (geckoterminal) | 429 rate limited | page 2 of the token's pool list answered 429 rate limited ({"status":{"error_code":429,"error_message":"You've exceeded the Rate Limit. Please visit https://www.coingecko.com/en/a); the pages read before it are summed as |
| [E85] | ANT Coingecko pool list | 429 rate limited | {"status":{"error_code":429,"error_message":"You've exceeded the Rate Limit. Please visit https://www.coingecko.com/en/a |
| [E88] | ANT pool list, page 3 (geckoterminal) | 429 rate limited | page 3 of the token's pool list answered 429 rate limited ({"status":{"error_code":429,"error_message":"You've exceeded the Rate Limit. Please visit https://www.coingecko.com/en/a); the pages read before it are summed as |
| [E108] | Coingecko new pools | 429 rate limited | {"status":{"error_code":429,"error_message":"You've exceeded the Rate Limit. Please visit https://www.coingecko.com/en/a |
| [E109] | Coingecko market context | 429 rate limited | {"status":{"error_code":429,"error_message":"You've exceeded the Rate Limit. Please visit https://www.coingecko.com/en/a |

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
