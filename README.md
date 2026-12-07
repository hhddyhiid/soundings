# Soundings — how deep is Solana's long tail, really?

[![CI](https://github.com/hhddyhiid/soundings/actions/workflows/ci.yml/badge.svg)](https://github.com/hhddyhiid/soundings/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Data: CoinGecko API](https://img.shields.io/badge/data-CoinGecko%20API-8dc63f)](https://www.coingecko.com/en/api)

**Live demo:** <https://check.amerb.com/soundings/> — the desk is the recorded
2026-12-03 snapshot; **the mint box on that page measures any token live**, right now.
`GET /soundings/health` reports the deployed version's build; this tree is **0.6.10**
(the deployment is updated separately by @edu).
**Demo video:** [`docs/assets/soundings-demo.mp4`](docs/assets/soundings-demo.mp4) — 2:15,
captioned, built from the tool's real output and this page's screenshots.

**For:** anyone about to size a position in a Solana token — traders, treasuries, and the people who publish numbers about them.
**What:** it asks a live Solana router what selling $1k … $3M would actually do, and reports an estimated largest sale whose price impact stays at or below 5% — interpolated between the two measured quotes that bracket it, with the largest sale actually quoted inside the target printed beside it — then sets that number against the liquidity an indexer claims the token holds.
**Why it exists:** "TVL" is not exit liquidity. It counts both sides of a pool, it can be carried by a pool quoted in a look-alike token, and it says nothing about what a router can execute. On the desk below, **three of the five tokens** absorb **$2,060–$4,400** at a ≤5% price impact, against **$20M+ of daily volume** each; the two deepest absorb $90,401 and $1.29M.

> Hackathon entry: **Long Tail: Analytics, Data & Media with Coingecko Data** (Coingecko × Superteam, submissions close 15 Dec 2026).
> Submission copy, the 90-second judge path and the counter-audit are in [`submission/long-tail-analytics.md`](submission/long-tail-analytics.md).

![The reference deployment, captured in a browser on 2026-12-07](docs/assets/live-desk.png)

---

## 1. See it in 30 seconds

No account, no API key, no dependencies — Python 3.10+ standard library only (Pillow is needed only to regenerate the drawn images). Every command on this page is typed at the **repository root** (the directory holding `run.sh`); `run.sh` resolves its own location, so it works from anywhere.

```bash
./run.sh                  # run from the repository root; same as: make demo
```

That replays 68 recorded responses (Coingecko, GeckoTerminal, Jupiter and Solana RPC) and writes `demo_output/report.md`, `report.json` and `card.svg`. The output is deterministic: the same bytes every run, because the evidence is fixed.

Then:

```bash
make serve                # http://127.0.0.1:8000 — the dashboard, with a mint box
make live                 # the same measurement against the network, right now
python -m soundings scan --live --mint <any SPL mint address>   # measure a token that is not on the desk
python -m soundings scan --live --wallet <your Solana address>  # what your own exit costs
python -m soundings scan --live --position 50000                # what a $50k exit costs, per token
python -m soundings scan --live --target 2                      # a 2% policy instead of 5%
python -m soundings diff old/report.json new/report.json        # week-over-week depth change
```

The mint box does the same thing the `--mint` flag does: paste any Solana mint into the dashboard and it measures that token's exit depth instead of the desk's five. The wallet flag reads your balance on-chain and tells you what **your** exit costs — offline it refuses unless you add `--synthetic`, because the only balance it could replay would be the recorded demo one.

---

## 2. What judges can do without instructions

| Action | What happens |
|---|---|
| `./run.sh` | Full desk measured from fixtures in ~0.3 s; three output files |
| Open `demo_output/report.md` | Every figure carries `[En]` resolving to the request that produced it |
| `make serve` → click around | Same report as cards, with routes, flow, warnings, and each card's evidence table |
| Paste a mint into the box on the dashboard | Measures that token on the spot (`GET /scan?mint=…`, JSON at `/api/scan?mint=…`) |
| `make live` | Live Coingecko/GeckoTerminal/Jupiter/RPC; throttling is displayed, not hidden |
| `python -m soundings scan --live --mint <addr>` | Any SPL token, not just the desk |
| `python -m soundings scan --live --wallet <addr>` | Reads your token balance and sizes your personal exit |
| `python -m soundings scan --position 50000` | Prices one specific exit size against every measured ladder |
| `python -m soundings diff a.json b.json` | Per-token depth change between two snapshots |
| `make verify` | Prints what each data source answers right now (200/401/429) |
| Read `demo_output/report.md` §Provenance and §Gaps | 90+ requests with status, endpoint, timestamp, and what each `n/a` means |

There is no login wall and no database: the public deployment is one small process. It answers `HEAD`, sets `Content-Security-Policy`, `X-Content-Type-Options`, `Referrer-Policy`, `X-Frame-Options` and `Permissions-Policy` on every response, caches scans for five minutes and rate-limits them per visitor.

### The same page, two more views

| Every card, with its caveats | A live mint measurement (2026-12-07) |
|---|---|
| ![The desk as cards](docs/assets/live-cards.png) | ![A live scan of STONK from the mint box](docs/assets/live-scan.png) |

Both are browser captures of <https://check.amerb.com/soundings/> — not drawings. The second one was produced by pasting STONK's mint into the box: the page re-ran GeckoTerminal, Jupiter and Solana RPC and returned that day's numbers.

---

## 3. The result on 2026-12-03 (real, not illustrative)

Snapshot: 2026-12-03 05:35 UTC, from the recorded responses in `fixtures/recorded/`.

| Token | Reported TVL | Cash-quoted TVL | Depth at ≤5% price impact | Depth yield | 24h volume | Churn | Fragility |
|---|---|---|---|---|---|---|---|
| Solve | $204,602 | $204,602 | **$4,400** | 2.2% | $24.94M | 5,668× | 96 |
| Buffett | $117,588 | $117,588 | **$2,060** | 1.8% | $20.12M | 9,769× | 96 |
| Qern | $196,639 | $196,639 | **$4,383** | 2.2% | $20.26M | 4,622× | 96 |
| STONK | $122.65M § | $1.89M § | **$90,401** | 4.8% (direction unknown) | $23.24M § | 257× § | 79 |
| ANT | $6.46M § | $5.66M § | **$1.29M** | 22.8% (direction unknown) | $41.97M § | 32× § | 30 |

§ the recorded snapshot carries one page of each token's pool list, so STONK's and ANT's
TVL and volume are **floors**, not complete totals. Their depth yields carry no direction:
the denominator is a floor (which lowers the true ratio) while the depth is an interpolation
between two quotes (which can sit either side of the printed size), so the desk prints
`4.8% (direction unknown)` and `22.8% (direction unknown)` rather than a `≤` neither input
supports. A live run pages through the list and marks `§` only when it could not read it to
the end — and a list it read completely that holds no cash-quoted pool shows $0, a measured
zero, not `n/a`.

Every depth figure above is **interpolated** between the two measured quotes that bracket
the 5% target — $4,400 for Solve sits between a quoted $3,000 (3.64%) and $10,000 (9.87%).
The size itself was never quoted, so the report says so and prints the largest sale the
router *did* quote inside the target beside it (Solve: $3,000; STONK: $30,000; ANT:
$1,000,000 — in the 2026-12-06 live run STONK's was $100,000).

Four findings the report makes, each one checkable line by line:

1. **Volume is not liquidity.** Buffett traded $20.1M in 24h; a $2,060 sale is the interpolated size at which the router's price impact reaches 5% — a figure between two quotes, not a quote. The same exit door is walked through ~9,769 times a day.
2. **TVL can be carried by a look-alike.** One pool whose base token is a *different mint* using the same ticker (quoted against real STONK) carries 97.2% of STONK's $122.65M reported TVL; 98.5% of it is quoted in another token rather than SOL/USDC/USDT. Its cash-quoted liquidity is $1.89M; its exit depth is $90,401 — an interpolation between the $30,000 and $100,000 quotes.
3. **The long tail is mostly under $10k deep.** Three of the five busiest tokens in this sample absorb less than $10,000 at a ≤5% price impact — a rounding error next to the volumes beside them.
4. **Flow, not people.** Solve's 24h volume is 5,668× its exit depth, from 2,015 unique wallets in its pool — 23 trades per wallet. That describes automated or recycled flow; it is not a wash-trading verdict, and the report does not call it one.

The same snapshot, read as flow and supply ([§Flow, concentration and supply](demo_output/report.md) in the full report):

| Token | Top pool share | Trades 24h | Unique wallets | Trades / wallet | Volume / wallet | TVL / supply value |
|---|---|---|---|---|---|---|
| Solve | 100.0% | 46,649 | 2,015 | 23.1 | $12,378 | 163.4% |
| Buffett | 100.0% | 32,566 | 2,863 | 11.4 | $7,028 | 141.3% |
| Qern | 100.0% | 38,161 | 2,891 | 13.2 | $7,007 | 84.6% |
| STONK | 97.2% | 326,053 | 56,115 | 5.8 | $414 | 251.5% |
| ANT | 45.9% | 187,252 | 25,775 | 7.3 | $1,628 | 144.9% |

![The desk as one card, drawn from the committed run](docs/assets/card.png)

*Drawn by `scripts/render_assets.py` from `demo_output/report.json` — not a screen capture. Every bar is scaled to the widest reported TVL, a floor carries `§`, and the depth figure is the same interpolated estimate the report prints.*

![One token's measured ladder, drawn from the report JSON](docs/assets/ladder.png)

**Reading `report.json`.** Each token's `depth_yield_bound` is one of `upper`,
`lower`, `estimate`, `unknown-direction` or `null`: `upper` means the
cash-quoted denominator is a floor under a measured-size depth; `lower` means
the depth itself is a lower bound; `estimate` means the depth is scaled from
the smallest quote's curve; `unknown-direction` means the denominator is a floor
and the numerator is not a measured size, so neither direction is claimed (a
lower bound sits at or above the printed figure, while an interpolation or an
estimate need not); and `null` means there is no claimable bound at all — a complete cash-quoted
denominator with an interpolated depth (or no ratio to bound, because the
cash-quoted TVL was not readable this run). The aggregate list
`yield_without_direction_symbols` names the tokens whose **summed** ratio has no
direction, and its companion sentence `yield_without_direction_method` says so;
it is not the union of the `unknown-direction` cells, because a token with no
readable cash-quoted TVL has a `null` bound and still belongs to no directionless
sum. The pre-0.6.8 name `unknown_yield_symbols` read as if it were that union,
which it never was.

Each `evidence[]` row carries the `status` of the request behind it, except a
row the run computes: the depth interpolated between two quotes has
`"status": "derived"`, since no request returned that size. `derived` is a word,
not an HTTP code — reading it as `200 ok` would credit one call with a figure
nobody quoted.

---

## 4. Architecture — *screen → sound → cite*

```mermaid
flowchart LR
    CG[(Coingecko API<br/>onchain pools · new pools · markets)] -->|universe, TVL, volume, context| S[Screen]
    GT[(GeckoTerminal<br/>token → all pools)] -->|fallback + footprint| S
    S -->|candidates| Q[Jupiter quote ladder<br/>8 sizes, Solana routing]
    Q -->|measured impact per size| D[Depth model<br/>log-log interpolation]
    D -->|depth @ ≤5% impact| C[Cite]
    R[(Solana RPC<br/>supply · wallet · mint)] --> C
    C --> R1[report.md]
    C --> R2[report.json]
    C --> R3[card.svg]
    C --> R4[dashboard]
```

**Screen** decides *which* pools belong to a token and which of them a holder could actually sell into (cash-quoted: SOL/USDC/USDT). **Sound** asks the router what a sale would do at eight geometric sizes. **Cite** refuses to print a number that does not resolve to a request.

Three deliberate design choices:

- **Measurement over modelling.** A constant-product formula is in `soundings/amm.py`, but only to explain and bound: the depth number comes from the router, because the router is what would execute the trade across concentrated-liquidity venues.
- **Refusals are evidence.** Coingecko's onchain endpoints answer `200`, `401` or `429` depending on the plan and the throttle state; every answer is stored in the ledger with its status and rendered in the provenance table. When Coingecko will not serve pools, the pipeline falls back to GeckoTerminal for pools and Jupiter for prices, labelling each number with the source that actually produced it. When a token's *own* pool list cannot be read, its TVL/volume/yield become `n/a` — never a partial sum, never `$0`.
- **One code path.** The dashboard, the Markdown, the JSON and the SVG all read the same `MarketReport` object; a test asserts the numbers in the Markdown are a subset of the ledger.

---

## 5. How the Coingecko API is used

Coingecko is the **primary** source; the code tries it first and only falls back when it refuses.

| Endpoint | Used for | Where in code |
|---|---|---|
| `GET /onchain/networks/solana/pools?sort=h24_volume_usd_desc` | The desk's pool universe (TVL, 24h volume, txns, creation time) | `providers/coingecko.py::top_pools` |
| `GET /onchain/networks/solana/new_pools` | "Fresh launches" section: how thin the newest pools start, with the distribution of reserves | `providers/coingecko.py::new_pools` |
| `GET /coins/markets?ids=solana,bitcoin` | Market context for the same snapshot: SOL and BTC price and 24h change, because every SOL-quoted exit is also a position on SOL | `pipeline.py::_load_market_context` |
| `GET /onchain/networks/solana/tokens/{address}/pools` | The token's own pool list, read page by page (20 pools a page, up to four pages) — not just the front page | `providers/coingecko.py::token_pools` |

Coingecko is asked for the pool list **whether or not a key is set** — the endpoint sometimes answers without one, and the refusal is recorded when it does not. With `COINGECKO_API_KEY` set the same code reads Coingecko for everything and GeckoTerminal becomes the fallback. Without a key the onchain endpoints usually answer `401`, and their status moves between `200`, `401` and `429` with the plan and the throttle state — a live run on 2026-12-03 got `200` three times out of three, while the recorded snapshot carries a `401`. Every answer is stored as it came (`sources[].refused`, and the status column of the provenance table), and the report explains which figures came from the fallback instead. Statuses that are not HTTP codes are written in words: `-1` is **network error**, `-2` is **not recorded** (a fixture the recorder never captured), `0` is **no data**.

Attribution follows Coingecko's guide: every table carries a `coingecko` source label, the report ends with the API credit, and the dashboard footer links to <https://www.coingecko.com/en/api>. The same is done for GeckoTerminal, Jupiter and Solana RPC.

---

## 6. How Solana is used

The product is a Solana measurement, not a chart over a CSV:

- **Routing is the measurement.** Jupiter's quote is the answer to "what would happen if I sold"; its `routePlan` names the actual venues (Pump.fun AMM, Whirlpool, Meteora DLMM, Raydium CLMM, GoonFi, BisonFi, Manifest, Scorch) and the report shows them per rung.
- **`getTokenSupply`** gives each token's **total supply** (not a circulating float), which the report uses for exactly one figure: the pools' TVL as a share of total-supply value (`TVL / supply value`). Per-wallet figures come from the pools' own transaction counts, not from supply.
- **`getTokenAccountsByOwner`** answers the question a holder actually has: `scan --live --wallet <addr>` reads the wallet's balance of the token and turns the ladder into *your* exit — how many bps your position costs and what share of the exit depth it is. The address is checked as base58 for 32 bytes before any request is made, and an offline run refuses it unless `--synthetic` says to replay the recorded demo balance.
- **`--mint`** takes any SPL mint: GeckoTerminal names the token, its decimals and its pools, Jupiter prices it, and the same ladder runs. If an indexer does not know the mint, the report says so on each figure instead of dropping the token.
- **No transaction is signed and nothing is written on-chain; all calls are read-only.**

---

## 7. Commands, flags, configuration

```bash
python3 -m soundings demo            # offline, deterministic
python3 -m soundings scan --live     # live network, current state
python3 -m soundings scan --live --mint <address>      # any token, not just the desk
python3 -m soundings scan --live --wallet <address>    # size your own exit
python3 -m soundings scan --position 50000             # price one exit size
python3 -m soundings scan --target 2                   # 2% instead of 5%
python3 -m soundings scan --strict                     # exit 3 if any token is not fully measured
python3 -m soundings serve           # dashboard for the last report (+ mint box)
python3 -m soundings diff A.json B.json                # per-token depth change
python3 -m soundings verify --live   # what each source answers right now
python3 -m unittest discover -s tests -v               # what CI runs, and what you can run
```

Exit codes: `0` measured, `1` a bad argument or a run that could not start, `2` an offline
refusal (no recording for that mint), `3` a degraded run **only with `--strict`** — some
token's pool list or ladder was incomplete. A judge's `scan --live` therefore does not fail
because a public endpoint throttled; a scheduled job can ask to be told.

Configuration is one environment file (`.env.example` documents all of it, and no `.env` is required):

| Variable | Default | Meaning |
|---|---|---|
| `COINGECKO_API_KEY` | — | adds the keyed Coingecko path; without it the pool list is still asked of Coingecko first, then GeckoTerminal |
| `SOUNDINGS_MODE` | `offline` | `offline` replays fixtures, `live` hits the network |
| `SOUNDINGS_RPC_URL` | `https://api.mainnet-beta.solana.com` | RPC for supply / wallet reads |
| `SOUNDINGS_TIMEOUT` | `25` | Per-request timeout, seconds |
| `SOUNDINGS_PAUSE_SCALE` | `1` | Multiplier on the polite spacing between live calls (0 disables) |
| `SOUNDINGS_BASE_PATH` | — | URL prefix when behind a reverse proxy, e.g. `/soundings` |
| `PORT` / `SOUNDINGS_PORT` | `8000` | Port for `serve` (hosting platforms set `PORT`) |

The per-source spacing is what keeps a live run from being throttled by the public
indexers: 2.6 s between Coingecko calls, 2.6 s between GeckoTerminal calls, 0.35 s between
Jupiter calls and 0.5 s between RPC calls. A `429` with `Retry-After` is honoured (capped at
8 s), and a source that still refuses is recorded rather than retried in a loop.

---

## 8. Tests and CI

```
$ python3 -m unittest discover -s tests
Ran 590 tests in 20s
OK
```

`.github/workflows/ci.yml` runs the same suite on Python 3.10 and 3.12, `compileall`,
then runs `./run.sh demo` twice and fails unless the two `report.md` files are byte-identical,
and fails if the committed `demo_output/` is not exactly what the demo produces.

| File | Covers |
|---|---|
| `test_amm.py` | Exact inverse, monotonicity, guarded inputs, the 2.6%-of-TVL ceiling |
| `test_depth.py` | Bracketing, below/above-ladder bounds, interpolation accuracy on a known curve |
| `test_metrics.py` | Ratios, monotonicity of fragility, aggregates, real-desk regressions |
| `test_providers.py` | Parsing the real payloads; 401/404/429 turn into specific errors |
| `test_pipeline.py` | End to end, determinism, wallet sizing, degradation, arbitrary mints, price fallback |
| `test_http.py` | Status codes written as words (`-1` → network error, `-2` → not recorded) |
| `test_report.py` | Every `[En]` resolves; SVG is valid XML and escapes markup; `n/a` stays `n/a` |
| `test_web.py` | Dashboard, mint box, security headers, HEAD, 400/501/502 paths |
| `test_cli.py` | `demo`, `scan`, `serve`, `verify`, `--mint`, wallet validation, offline mint refusal, `run.sh` argument passing |
| `test_repo.py` | README commands exist, LICENSE is plain MIT, CI runs the suite and the determinism check, attribution links present |
| **`test_regressions_95.py`** | **49 tests for the v4 round: 429 semantics, zero-impact rungs, position/target, diff, strict exit, base path, scan cache and rate limit, request pacing, self-quoted pools, dashboard attribution and snapshot age** |
| **`test_v5.py`** | **the third blind review, item by item: pool fields kept missing + floors, `n/a` wallets without a price, one token set for the weighted yield, real pagination, uncapped yield, `≥`/`~` depth labels, Coingecko-first without a key, forwarded-IP rate limiting, `--target` copy, sub-dollar cells, `diff` matched by mint** |
| **`test_v61.py`** | **the v6.1 repair groups: interpolated-vs-measured depth and the largest quoted sale inside the target, `null` instead of `0` for an empty sample, per-page pool evidence and cross-page de-duplication, Solana `uiAmount: null`, JSON-RPC errors as failed reads, quote size vs size sent, copy that follows the number, `md()` escaping** |
| **`test_v6.py`** | **the v5 review's six repair groups: per-request provenance and per-page gap rows, unknown-vs-floor TVL, `≤`/`≥` yield bounds, impact-not-drop wording, largest-safe-size `depth_at`, `≈` on a position past the ladder (an extrapolation, not a floor), scan JSON bound to its mint, retry-after from the window, non-JSON 200 as a failed read, `diff` refusing two thresholds, `--target 2.5` printing 2.5** |
| **`test_v63.py`** | **the v6.3 fix list, item by item: the old "5% drop" wording removed from the produced artefacts, the reported-vs-cash factor computed from the snapshot, `≤` rounded outward and no "between X% and unknown", shares over the pools read not called floors, a reference on every desk cell and on the flow row, `null` instead of `0` for an empty intersection, a non-router depth failure not called a missing route, the card's cash-basis denominator, the documents and the size key** |
| **`test_v64.py`** | **the v6.4 fix list, item by item: the depth sentence a token without depth no longer gets, the churn footnote's numerator, the safe-table sentence covering bounds and estimates, the position cell's reference, the CLI keeping `≥`/`~`/`≤`/`(direction unknown)` and a measured `0x`, the README's `§` churn, the DEX of a fresh launch, the documents' test count, `1 of 1 has`, `/health` 503 without a report, sub-unit wallet balances, out-of-range decimals asking the router, and the card's minimum-bar footnote** |
| **`test_v65.py`** | **the v6.5 fix list, item by item: an interpolated size described as an estimate on every surface (never as capacity that is guaranteed to sell), the provenance legend naming the artefact it renders, the headline's component references, the CLI's `§` on TVL and volume, the drawn card's one scale rule, a depth bar kept inside the canvas, the floor sentence's plural verb, the Q&A's four live commands, and the README's three over-claims** |
| **`test_v66.py`** | **the v6.6 fix list (Z1–Z7): a complete list with no cash pool as a measured `$0`, the two-way missing-measurement summary, no direction on an interpolated numerator over a floor denominator, the interpolated size called an estimate where the number is, the citation promise scoped to cells with a figure, the page/CLI wording, and METHOD §4 matching the code** |
| **`test_v67.py`** | **the v6.7 fix list (W1–W13): the reason behind a measured `$0` (`zero_reserve_cash_pool` vs `no_cash_pool`), `null` instead of `measured` as a bound, "the true ratio" in the denominator sentence, TVL and volume floors said apart, a failed pool list not printed as zero pools, "no row" vs "unusable row" from `/price/v3`, the off-quote note naming the missing reserves, the churn mark describing its input, the submission's seven rows and its captions, the hand-built `measured` depth documented, the attribution and the provenance price's digits, the single-token headline without its repeated figure, and the dashboard's gap summary, card method and truncated churn** |
| **`test_v610.py`** | **the v6.10 fix list: an unread pool-list page beside a `$0` cash pool as unknown (N1), `derived` instead of `200` in the JSON evidence (N2), one statement of "no direction" in JSON/METHOD/submission (N3/N7/N16), flow rows citing the TVL and price they divide (N4), a failed snapshot following the depth's kind (N5), no depth sentence for a token without a ladder (N6), `≈` past the ladder in the README (N8), the CLI not promising the desk's extra table (N9), reported TVL as a comparison not a ceiling (N10), the interpolated impact not called measured (N11), the card stating an empty intersection (N12), the headline's kinds from the ratio's own sample (N13), `_ratio_text`'s docstring (N14), and a real PNG check (N15)** |

Four tests exist because they caught real bugs during the build: the log-log interpolation originally passed size where impact belonged (depths came out 10⁻⁶ instead of $4,400), the header bar overflowed once the desk contained a $122M reported pool, and a token whose GeckoTerminal pool request failed used to take the whole report down with `KeyError: cash.stonk`. A fourth came out of the round-3 review: with that same fixture removed, the headline used to add STONK's *reported* $2.23M into a sentence that says "cash-quoted" (`test_reported_tvl_never_enters_the_cash_headline` pins the honest version).

---

## 9. What is in the repository

```
soundings/            the package (stdlib only)
  amm.py              constant-product maths, used for bounds and explanation
  address.py          base58 checks for mints and wallets
  depth.py            ladder → depth, with bounds instead of guesses
  metrics.py          depth yield, churn, fragility, flow, aggregates
  provenance.py       ledger + citations
  providers/          coingecko · geckoterminal · jupiter · solana_rpc · fixtures
  pipeline.py         the screen → sound → cite run
  report.py           Markdown, JSON, SVG
  web.py              dashboard (http.server) + mint box + cache + rate limit
  cli.py              demo · scan · serve · verify · diff
fixtures/recorded/    68 verbatim responses (63×200, 1×401, 1×404, 3×429)
tests/                590 tests, no network
.github/workflows/    CI: the suite on 3.10 and 3.12 + two runs of the demo must agree
scripts/              record_fixtures.py · render_assets.py · make_demo_video.py
demo_output/          report.md · report.json · card.svg from the committed run
live_output/          a real network run with 0.6.10 (2026-12-07 01:42Z), kept as evidence:
                      page 2 of STONK's pool list and page 3 of ANT's answered 429, so their
                      TVL and volume are floors (`§`) beside the depth they did measure
                      (STONK $75,654 and ANT $855,758, each an interpolation); Solve,
                      Buffett and Qern read `<$1` of reserves with `$0` volume this run and
                      every rung answered NO_ROUTES_FOUND, so their depth is `not measured`,
                      never `$0` (a failed route is not proof the pool is gone) — their TVL
                      and volume stay on the desk
docs/assets/          the browser captures above + images drawn from the real run (each
                      drawn image says on its face that it is drawn, not captured)
submission/           the entry copy, track compliance table and demo script
docs/                 METHOD.md · JUDGE_QA.md · DEPLOY.md
```

---

## 10. Known limitations

- **A quote is not a fill.** Impact is measured at one instant against live pool state; price can move before a transaction lands and MEV can take more. Soundings measures the market's answer, not a promise.
- **One route per size.** Jupiter optimises each rung independently. A seller splitting differently may do better or worse, so the exit depth is one ladder's estimate, not a bound in either direction.
- **A position is interpolated, not re-quoted.** The position column reads the same measured ladder at your size; a real order of that size would be routed again. A position larger than the largest quote is priced at the top rung and printed `≈` with "beyond the ladder; an extrapolation" — the router's curve is not monotone, so that figure is not a proven floor.
- **Cash-quoted is a definition.** Excluding pools quoted in other tokens is what makes STONK's number honest, but a holder who wants SPYx exposure could exit there too. The basis is stated, not hidden.
- **Indexer coverage is paged, and sometimes partial.** Pool lists are read page by page (20 pools a page, up to four pages) and a short page ends the list. A token whose list could not be read to its end shows its TVL and volume as floors (`§`, `≥`) rather than totals; a token with more than four full pages keeps the same mark. Depth yield is deliberately **not capped**: a ratio **above 100%** is a sign that the two populations differ — the indexer's pool set and the router's routes — most often a pool set that is not fully covered, not an exit larger than the pool.
- **Public endpoints throttle.** The fixture set includes the real `429`s. A live run can stop a ladder early; the report says where it stopped instead of extrapolating. Per-source pacing and `Retry-After` reduce it; they cannot remove it.
- **A missing source degrades to `n/a`, not to zero.** If one token's pool snapshot cannot be read, its TVL, volume and yield show as `n/a` with the failed request cited, and the rest of the report renders. Where a price and decimals let the ladder be sized, the token's exit depth is still measured and shown.
- **Offline fixtures only cover the desk.** `--mint` and the dashboard box are live features. In offline mode, an address with no recording is refused by the CLI (`exit 2`) with a message saying so and pointing at `scan --live --mint <address>`, rather than printing an empty report that could be read as a measured zero; the dashboard box, which cannot exit, shows the `n/a` version of the same answer.
- **Offline wallets need `--synthetic`.** The recorded balance is one demo wallet's, so the CLI will not present it as anyone else's income.
- **The threshold is a policy choice.** The whole ladder is published so a reader can apply another one; the default is 5%, `--target 2` switches to 2% and every table header, headline and card follows the number that was actually used.
- **Flow is not identity.** Trades per wallet and volume per wallet are activity ratios; they are consistent with automation or recycled volume but do not establish either, and are not a wash-trading verdict.
- **New tokens have no market cap.** Most of the desk reports `market_cap_usd = 0`, which is why the ratios are computed against TVL and total-supply value, not market cap.

## 11. Roadmap

- **30 days:** read further into a token's pool list (the code stops at four pages today) and run `diff` on a daily schedule and publish a week-over-week delta ("Solve's exit depth fell 40%").
- **90 days:** split a position across routes and compare against the single-quote baseline; publish the method as a small standard others can cite.
- **Not doing:** price prediction, trading execution, or a token screener. Soundings measures one thing and says so.

## 12. Documentation

- [`docs/METHOD.md`](docs/METHOD.md) — the depth model, thresholds, cash basis, flow heuristics, and what each number does *not* mean.
- [`docs/JUDGE_QA.md`](docs/JUDGE_QA.md) — the five questions a judge should ask this entry, answered with commands.
- [`docs/DEPLOY.md`](docs/DEPLOY.md) — one-command deployment behind a path prefix, with the checks to run afterwards.
- [`CHANGELOG.md`](CHANGELOG.md) — what changed in each version, including the review items closed.
- [`submission/long-tail-analytics.md`](submission/long-tail-analytics.md) — the entry copy and the demo script.

## 13. License and attribution

MIT — see `LICENSE`. Data belongs to its providers: **Coingecko API**
(<https://www.coingecko.com/en/api>), **GeckoTerminal**
(<https://www.geckoterminal.com/>), **Jupiter** (<https://station.jup.ag/docs/apis/swap-api>)
and **Solana's public RPC** (<https://solana.com/docs/rpc>). Soundings is not affiliated with
or endorsed by any of them; the numbers are the APIs' answers, not a promise about the future.
