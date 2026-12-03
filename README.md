# Soundings — how deep is Solana's long tail, really?

[![CI](https://github.com/hhddyhiid/soundings/actions/workflows/ci.yml/badge.svg)](https://github.com/hhddyhiid/soundings/actions/workflows/ci.yml)

**For:** anyone about to size a position in a Solana token — traders, treasuries, and the people who publish numbers about them.
**What:** it asks a live Solana router what selling $1k … $3M would actually do, and reports the largest sale that stays inside a 5% price drop — then sets that number against the liquidity an indexer claims the token holds.
**Why it exists:** "TVL" is not exit liquidity. It counts both sides of a pool, it can be carried by a pool quoted in a look-alike token, and it says nothing about what a router can execute. On the desk below, the busiest tokens absorb **$2k–$4k** before the price breaks, against **$20M+ of daily volume**.

> Hackathon entry: **Long Tail: Analytics, Data & Media with Coingecko Data** (Coingecko × Superteam, submissions close 15 Dec 2026).
> Submission copy, the 90-second judge path and the counter-audit are in [`submission/long-tail-analytics.md`](submission/long-tail-analytics.md).

![The Soundings demo — the CLI's own output, drawn by scripts/render_assets.py](docs/assets/desk.png)

---

## 1. See it in 30 seconds

No account, no API key, no dependencies — Python 3.10+ standard library only (Pillow is needed only to regenerate the images). Every command on this page is typed at the **repository root** (the directory holding `run.sh`); `run.sh` resolves its own location, so it works from anywhere.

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
```

The mint box does the same thing the `--mint` flag does: paste any Solana mint into the dashboard and it measures that token's exit depth instead of the desk's five. The wallet flag reads your balance on-chain and tells you what **your** exit costs — offline it refuses unless you add `--synthetic`, because the only balance it could replay would be the recorded demo one.

---

## 2. What judges can do without instructions

| Action | What happens |
|---|---|
| `./run.sh` | Full desk measured from fixtures in ~0.3 s; three output files |
| Open `demo_output/report.md` | Every figure carries `[En]` resolving to the request that produced it |
| `make serve` → click around | Same report as cards, with routes, churn and warnings |
| Paste a mint into the box on the dashboard | Measures that token on the spot (`GET /scan?mint=…`, JSON at `/api/scan?mint=…`) |
| `make live` | Live Coingecko/GeckoTerminal/Jupiter/RPC; throttling is displayed, not hidden |
| `python -m soundings scan --live --mint <addr>` | Any SPL token, not just the desk |
| `python -m soundings scan --live --wallet <addr>` | Reads your token balance and sizes your personal exit |
| `make verify` | Prints what each data source answers right now (200/401/429) |
| Read `demo_output/report.md` §Provenance | 60+ requests with status, endpoint and timestamp |

There is no login wall, no database, and no server to fall asleep.

---

## 3. The result on 2026-12-03 (real, not illustrative)

Snapshot: 2026-12-03 05:35 UTC, from the recorded responses in `fixtures/recorded/`.

| Token | Reported TVL | Cash-quoted TVL | Depth at −5% | Depth yield | 24h volume | Churn |
|---|---|---|---|---|---|---|
| Solve | $204,602 | $204,602 | **$4,400** | 2.2% | $24.94M | 5,669× |
| Buffett | $117,588 | $117,588 | **$2,060** | 1.8% | $20.12M | 9,770× |
| Qern | $196,639 | $196,639 | **$4,383** | 2.2% | $20.26M | 4,622× |
| STONK | $122.65M | $1.89M | **$90,401** | 4.8% | $23.24M | 257× |
| ANT | $6.46M | $5.66M | **$1.29M** | 22.8% | $41.97M | 32× |

Three findings the report makes, each one checkable line by line:

1. **Volume is not liquidity.** Buffett traded $20.1M in 24h; a $2,060 sale moves its price 5%. The same exit door is walked through ~9,770 times a day.
2. **TVL can be carried by a look-alike.** 98% of STONK's $122.65M reported TVL sits in one pool whose base token is a *different mint* using the same ticker (quoted against real STONK). Its cash-quoted liquidity is $1.89M; its measured exit depth is $90,401.
3. **The long tail is mostly under $10k deep.** Three of the five busiest tokens absorb less than $10,000 before a 5% drop — a rounding error next to the volumes beside them.

![One token's measured ladder, drawn from the report JSON](docs/assets/ladder.png)

---

## 4. Architecture — *screen → sound → cite*

```mermaid
flowchart LR
    CG[(Coingecko API<br/>onchain pools · markets)] -->|universe, TVL, volume| S[Screen]
    GT[(GeckoTerminal<br/>token → all pools)] -->|fallback + footprint| S
    S -->|candidates| Q[Jupiter quote ladder<br/>8 sizes, Solana routing]
    Q -->|measured impact per size| D[Depth model<br/>log-log interpolation]
    D -->|depth @ −5%| C[Cite]
    R[(Solana RPC<br/>supply · wallet · mint)] --> C
    C --> R1[report.md]
    C --> R2[report.json]
    C --> R3[card.svg]
    C --> R4[dashboard]
```

**Screen** decides *which* pools belong to a token and which of them a holder could actually sell into (cash-quoted: SOL/USDC/USDT). **Sound** asks the router what a sale would do at eight geometric sizes. **Cite** refuses to print a number that does not resolve to a request.

Three deliberate design choices:

- **Measurement over modelling.** A constant-product formula is in `soundings/amm.py`, but only to explain and bound: the depth number comes from the router, because the router is what would execute the trade across concentrated-liquidity venues.
- **Refusals are evidence.** Coingecko's onchain endpoints answer `200`, `401` or `429` depending on the plan and the throttle state; every answer is stored in the ledger with its status and rendered in the provenance table. When Coingecko will not serve pools, the pipeline falls back to GeckoTerminal for pools and Jupiter for prices, labelling each number with the source that actually produced it.
- **One code path.** The dashboard, the Markdown, the JSON and the SVG all read the same `MarketReport` object; a test asserts the numbers in the Markdown are a subset of the ledger.

---

## 5. How the Coingecko API is used

Coingecko is the **primary** source; the code tries it first and only falls back when it refuses.

| Endpoint | Used for | Where in code |
|---|---|---|
| `GET /onchain/networks/solana/pools?sort=h24_volume_usd_desc` | The desk's pool universe (TVL, 24h volume, txns, creation time) | `providers/coingecko.py::top_pools` |
| `GET /onchain/networks/solana/new_pools` | "Fresh launches" section: how thin the newest pools start | `providers/coingecko.py::new_pools` |
| `GET /onchain/networks/solana/tokens/{address}` | Per-token snapshot when available | `providers/coingecko.py::token_snapshot` |
| `GET /coins/markets` | Price / market-cap context and a second opinion on volume | `providers/coingecko.py::markets` |

With `COINGECKO_API_KEY` set the same code reads Coingecko for everything and GeckoTerminal becomes the fallback. Without a key the onchain endpoints still answer, but their status moves between `200`, `401` and `429` with the plan and the throttle state — a live run on 2026-12-03 got `200` three times out of three, while the recorded snapshot carries a `401`. Every answer is stored as it came (`sources[].refused`, and the status column of the provenance table), and the report explains which figures came from the fallback instead. Statuses that are not HTTP codes are written in words: `-1` is **network error**, `-2` is **not recorded** (a fixture the recorder never captured), `0` is **no data**.

Attribution follows Coingecko's guide: every table carries a `coingecko` source label and the report ends with the API credit and link.

## 6. How Solana is used

The product is a Solana measurement, not a chart over a CSV:

- **Routing is the measurement.** Jupiter's quote is the answer to "what would happen if I sold"; its `routePlan` names the actual venues (Pump.fun AMM, Whirlpool, Meteora DLMM, Raydium CLMM, GoonFi, BisonFi, Manifest, Scorch) and the report shows them per rung.
- **`getTokenSupply`** gives each token's float, so the pool's share of supply is available for context.
- **`getTokenAccountsByOwner`** answers the question a holder actually has: `scan --live --wallet <addr>` reads the wallet's balance of the token and turns the ladder into *your* exit — how many bps your position costs and what share of the measured depth it is. The address is checked as base58 for 32 bytes before any request is made, and an offline run refuses it unless `--synthetic` says to replay the recorded demo balance.
- **`--mint`** takes any SPL mint: GeckoTerminal names the token, its decimals and its pools, Jupiter prices it, and the same ladder runs. If an indexer does not know the mint, the report says so on each figure instead of dropping the token.
- **`getTokenLargestAccounts` / `getAccountInfo`** resolve a real example holder from the chain (SPL account layout: owner at bytes 32..64), so the demo is not a made-up wallet.

No transaction is signed and nothing is written on-chain; all calls are read-only. The dashboard sends `Content-Security-Policy`, `X-Content-Type-Options`, `Referrer-Policy`, `X-Frame-Options` and `Permissions-Policy` on every response, answers `HEAD`, escapes every rendered field, serves only `/`, `/scan`, `/api/report`, `/api/scan` and `/health`, and needs no JavaScript (the mint box is a plain GET form).

---

## 7. Quickstart, configuration, tests

```bash
python3 -m soundings demo            # offline, deterministic
python3 -m soundings scan --live     # live network, current state
python3 -m soundings scan --live --mint <address>   # any token, not just the desk
python3 -m soundings serve           # dashboard for the last report (+ mint box)
python3 -m soundings verify --live   # what each source answers right now
python3 -m unittest discover -s tests -v              # what CI runs, and what you can run
```

```
$ python3 -m unittest discover -s tests
Ran 209 tests in 5.7s
OK
```

CI (`.github/workflows/ci.yml`) runs the same suite with `python3 -m unittest discover -s tests -t .`, then runs `./run.sh demo` twice and fails unless the two `report.md` files are byte-identical — and fails if the committed `demo_output/` is not exactly what the demo produces.

```
$ python3 -m soundings demo
Soundings · 2026-12-03T05:35:21Z · offline data · target −5%
==============================================================================
5 of Solana's most-traded long-tail tokens hold $8,066,991 of cash-quoted liquidity, but only
$1,392,926 of it can leave before a 5% drop (17.3%); the median token lets you out with $4,400.
------------------------------------------------------------------------------
token          reported  cash-quoted     depth@5%   yield      24h vol    churn
Solve          $204,602     $204,602       $4,400    2.2%      $24.94M   5,669x
...
```

Configuration is one environment file:

| Variable | Default | Meaning |
|---|---|---|
| `COINGECKO_API_KEY` | — | Analyst key from the hackathon form; turns on the Coingecko-primary path |
| `SOUNDINGS_MODE` | `offline` | `offline` replays fixtures, `live` hits the network |
| `SOUNDINGS_RPC_URL` | `https://api.mainnet-beta.solana.com` | RPC for supply / wallet reads |
| `SOUNDINGS_TIMEOUT` | `25` | Per-request timeout, seconds |

`.env.example` documents all four; no key is committed and no `.env` is required.

---

## 8. What is in the repository

```
soundings/            the package (stdlib only)
  amm.py              constant-product maths, used for bounds and explanation
  address.py          base58 checks for mints and wallets
  depth.py            ladder → depth, with bounds instead of guesses
  metrics.py          depth yield, churn, fragility, aggregates
  provenance.py       ledger + citations
  providers/          coingecko · geckoterminal · jupiter · solana_rpc · fixtures
  pipeline.py         the screen → sound → cite run
  report.py           Markdown, JSON, SVG
  web.py              dashboard (http.server) + mint box
  cli.py              demo · scan · serve · verify
fixtures/recorded/    68 verbatim responses (63×200, 1×401, 1×404, 3×429)
tests/                209 tests, no network
.github/workflows/    CI: the suite + two runs of the demo must agree
scripts/              record_fixtures.py · render_assets.py
demo_output/          report.md · report.json · card.svg from the committed run
live_output/          a real network run (2026-12-03 05:42 UTC), kept as evidence
docs/assets/          images drawn from the real run: the CLI's own stdout and the report
                      JSON (each image says on its face that it is drawn, not captured)
```

---

## 9. Known limitations

- **A quote is not a fill.** Impact is measured at one instant against live pool state; price can move before a transaction lands and MEV can take more. Soundings measures the market's answer, not a promise.
- **One route per size.** Jupiter optimises each rung independently. A seller splitting differently would usually do better, so measured depth is, if anything, conservative.
- **Cash-quoted is a definition.** Excluding pools quoted in other tokens is what makes STONK's number honest, but a holder who wants SPYx exposure could exit there too. The basis is stated, not hidden.
- **Indexer coverage is partial.** GeckoTerminal returned 20 pools per token page and the code reads page 1; a token with more pools than that would have its TVL understated (the measured depth does not depend on it) — a depth yield that reads above 100% is the visible sign of that, not an exit larger than the pool.
- **Public endpoints throttle.** The fixture set includes the real `429`s. A live run can stop a ladder early; the report says where it stopped instead of extrapolating.
- **A missing source degrades, it does not crash.** If one token's pool snapshot cannot be read, its cash-quoted TVL shows as `n/a` with the failed request cited, and the rest of the report renders; if `/price/v3` has no row, the price falls back to the indexer snapshot, then Jupiter's token search, then the pools.
- **Offline fixtures only cover the desk.** `--mint` and the dashboard box are live features. In offline mode, an address with no recording is refused by the CLI (`exit 2`) with a message saying so and pointing at `scan --live --mint <address>`, rather than printing an empty report that could be read as a measured zero; the dashboard box, which cannot exit, shows the `n/a` version of the same answer.
- **Offline wallets need `--synthetic`.** The recorded balance is one demo wallet's, so the CLI will not present it as anyone else's income.
- **5% is a policy choice.** The whole ladder is published so a reader can apply another threshold; `depth_at()` accepts any target.
- **New tokens have no market cap.** Most of the desk reports `market_cap_usd = 0`, which is why the ratios are computed against TVL, not market cap.

## 10. Roadmap

- **30 days:** read every pool page per token (not just page 1); add a daily scheduled run and a week-over-week delta ("Solve's exit depth fell 40%").
- **90 days:** a "would I fit?" endpoint — given a position, split it across routes and compare against the single-quote baseline; publish the method as a small standard others can cite.
- **Not doing:** price prediction, trading execution, or a token screener. Soundings measures one thing and says so.

## 11. Testing notes

The suite is 209 tests, ~6 s, no network:

| File | Covers |
|---|---|
| `test_amm.py` | Exact inverse, monotonicity, guarded inputs, the 1.3%-of-TVL ceiling |
| `test_depth.py` | Bracketing, below/above-ladder bounds, interpolation accuracy on a known curve |
| `test_metrics.py` | Ratios, monotonicity of fragility, aggregates, real-desk regressions |
| `test_providers.py` | Parsing the real payloads; 401/404/429 turn into specific errors |
| `test_pipeline.py` | End to end, determinism, wallet sizing, degradation, arbitrary mints, price fallback |
| `test_http.py` | Status codes written as words (`-1` → network error, `-2` → not recorded) |
| `test_report.py` | Every `[En]` resolves; SVG is valid XML and escapes markup; `n/a` stays `n/a` |
| `test_web.py` | Dashboard, mint box, security headers, HEAD, 400/501/502 paths |
| `test_cli.py` | `demo`, `scan`, `serve`, `verify`, `--mint`, wallet validation, offline mint refusal, `run.sh` argument passing |
| `test_repo.py` | README commands exist in the repo, `LICENSE` is plain MIT, CI runs the suite and the determinism check |

Three tests exist because they caught real bugs during the build: the log-log interpolation originally passed size where impact belonged (depths came out 10⁻⁶ instead of $4,400), the header bar overflowed once the desk contained a $122M reported pool, and a token whose GeckoTerminal pool request failed used to take the whole report down with `KeyError: cash.stonk` — now `test_missing_token_pools_renders_n_a_instead_of_crashing` runs that exact scenario. A fourth came out of the round-3 review: with that same fixture removed, the headline used to add STONK's *reported* $2.23M into a sentence that says "cash-quoted" (`test_reported_tvl_never_enters_the_cash_headline` now pins the honest version).

## 12. License

MIT — see `LICENSE`. Data belongs to its providers: Coingecko API (attribution as above), GeckoTerminal, Jupiter, and Solana's public RPC.

## 13. What changed in v3 (after the round-3 review)

| Review item | What changed | How to see it |
|---|---|---|
| **S-P1-10** — when one token's cash-quoted TVL could not be measured, the headline added its *reported* TVL to a sentence about "cash-quoted" liquidity | `metrics.aggregate()` sums only tokens whose cash-quoted TVL was measured; the headline says `4 of 5 tokens …` and names the rest; a token with no measured cash gets `depth_yield = n/a` instead of depth ÷ reported TVL | remove `gt.token_pools.stonk` from a copy of `fixtures/recorded/` and rerun — the headline reads *"4 of 5 tokens have a measured cash-quoted TVL — $6,177,001 in all…"*; `test_reported_tvl_never_enters_the_cash_headline` pins it |
| **S-P1-11** — the README's quickstart `cd`-ed into a sub-directory that does not exist at the repository root | every command is written for the repository root (`./run.sh`); `test_repo.py` fails if a `cd` line points somewhere that is not here | `./run.sh` from the root of this repository |
| **S-P1-12** — offline `scan --mint` with no recording printed an empty report and exited 0 | refuses with `exit 2`, names the mint and the `scan --live --mint <addr>` command, writes no report file | `python3 -m soundings scan --mint <any non-desk mint>` |
| **S-P2-13** — no CI | `.github/workflows/ci.yml` runs the suite, runs `./run.sh demo` twice and compares the md5 of `report.md`, and fails if the committed `demo_output/` is not what the demo produces | the badge at the top of this README |
| `LICENSE` read as "other" by GitHub | `LICENSE` is the unmodified MIT text; the data-attribution sentence moved to §12 | GitHub's licence label |
| **S-P2-14** — `docs/assets/desk.png` was a PIL drawing of a terminal | still drawn — the build environment has no display server — but the image now says on its face that it is the CLI's own stdout, not a screen capture | `docs/assets/desk.png` |
