# Submission pack — Long Tail: Analytics, Data & Media with Coingecko Data

Everything here is prepared for a human to review and paste. **Nothing has been
submitted and no account was created.** Those steps belong to the entrant.

---

## 1. The entry in one paragraph

**Soundings answers one question with a measurement instead of a belief: for a
Solana token, how many dollars could be sold at a price impact of at most 5%?**
Its answer is an **estimate** — the size at which the router crosses that
threshold, interpolated between two quotes it did return — and the report never
presents that size as a quote.
It reads the token's own pool list from Coingecko page by page — the pages this
run reads, four at most, with a list that holds more marked as a floor
(GeckoTerminal when Coingecko refuses), asks a live Solana router what selling
$1k … $3M would actually return, and publishes an estimated largest sale whose
price impact stays at or below 5% — interpolated between the two measured quotes
that bracket it, and labelled as interpolated — beside the liquidity the indexer
claims. On the most-traded long-tail tokens at snapshot time, **at least** $8.07M
of cash-quoted liquidity (STONK's and ANT's figures are floors) absorbed an
estimated $1.39M of selling at that impact — an interpolation between quoted
sizes, not a size any router quoted — the median of the five measured tokens was
an estimated $4,400, and one token carried $119M of look-alike TVL. Every figure
in the report carries the request that produced it, and a failed request shows as
`n/a`, never as `$0`.

**Live demo:** <https://check.amerb.com/soundings/> — the desk is the recorded
2026-12-03 snapshot, and the mint box on that page measures any token live.
**Source:** <https://github.com/hhddyhiid/soundings>
**Demo video:** [`docs/assets/soundings-demo.mp4`](../docs/assets/soundings-demo.mp4) (2:15, narration-free, real output)

## 2. Track compliance — official text vs. what this is

| Requirement (official wording) | How this entry satisfies it |
|---|---|
| "Open to individuals and teams worldwide" | No age gate, no KYC, no residence proof used or needed |
| "Projects must be built during the hackathon" | New code, built 2026-12-03 and revised 2026-12-07; no pre-existing project |
| "One project, one track" | Only this track is being entered |
| "Coingecko API data must be a core part of the product" | Coingecko is the primary pool universe, the new-pool feed and the market context; see §4 |
| "The project must use Solana" | Depth is Solana router quotes; supply and wallet reads are Solana RPC; see §4 |
| "Never commit API keys" | No key exists in the repo; `.env.example` holds blanks; fixtures are public responses |
| "A link to your live app or demo" | <https://check.amerb.com/soundings/> |
| "A public GitHub repo" | <https://github.com/hhddyhiid/soundings> |
| "A demo video of up to 3 minutes" | `docs/assets/soundings-demo.mp4`, 2:15; script in §6 |
| "README with setup, .env.example, How Coingecko / How Solana, 2–4 screenshots" | All present; screenshots are browser captures of the live page, and drawn images say they are drawn |
| "Attribution" | Report footer, dashboard footer links, and a `coingecko` source label on every Coingecko figure |

## 3. The 90-second judge path

```
1) Open https://check.amerb.com/soundings/ — the desk as cards. Note Buffett:
   $2,060 of depth at ≤5% price impact beside $20.12M of 24h volume and 9,769× churn.
2) Paste any mint into the box → a live measurement from one page load
   (the screenshot in the README shows STONK measured on 2026-12-07).
3) ./run.sh from the repo root → demo_output/report.md, report.json, card.svg.
4) Read "The desk" → then "Flow, concentration and supply" → then
   "What the numbers say". Each number carries [En].
5) Open "Gaps and refusals" → the real 401/429s and what each n/a means.
6) python3 -m unittest discover -s tests → the suite, no network.
```

## 4. How the sponsor is used (for the form's two required sections)

**Coingecko.** The pool universe and the liquidity/volume figures come from
`/onchain/networks/solana/pools`; the "fresh launches" section is built entirely
from `/onchain/networks/solana/new_pools`; the market context (SOL/BTC price and
24h change) comes from `/coins/markets` and works without a key; the per-token
pool list is `/onchain/networks/solana/tokens/{address}/pools`, read page by page. The
keyless onchain tier moves between 200/401/429 with the plan and the throttle
state; every answer is recorded rather than hidden, falling back to
GeckoTerminal (the same JSON:API schema) and Jupiter when Coingecko refuses.
With an Analyst key the same code path reads Coingecko throughout.

**Solana.** Depth is measured by Jupiter's Solana router — the thing that would
actually execute the sale — and each rung shows the on-chain venues it would
touch (Pump.fun AMM, Whirlpool, Meteora DLMM, Raydium CLMM, GoonFi, BisonFi,
Manifest, Scorch). `getTokenSupply` gives total supply (not a circulating float); `getTokenAccountsByOwner` turns
the ladder into a specific wallet's exit; `--mint` runs the same path for any SPL
mint. Nothing is signed; every call is read-only.

## 5. Counter-audit — the seven ways this could be wrong

| Risk | What was done about it |
|---|---|
| Interpolation error between rungs | Log-log interpolation tested against a known x·y=k curve; the largest bracketed crossing wins (the router's curve is not monotone), and when the target is outside the ladder the figure is labelled a lower bound (`≥`) or an estimate (`~`) — never an unqualified number |
| "TVL" and "depth" measuring different things | Cash-quoted basis excludes pools quoted in other tokens; self-quoted pools are removed; the exclusion is shown, not silently applied |
| A partial sample printed as a total | If a token's own pool list fails, its TVL/volume/yield are `n/a`; a front-page pool is cited as evidence, never summed into a total |
| A size that was never quoted | The depth is interpolated between two measured quotes and labelled `interpolated`; the report prints the largest sale the router actually quoted inside the target beside it |
| Router optimisation making us look deep | Each rung is one route, so the figure is one ladder's estimate, not a bound in either direction; a real order would be routed again and could do better or worse |
| A source silently failing | Every refusal — and every pool-list page that failed — is an evidence row with its status; §Gaps explains each `n/a`; the headline names tokens it had to exclude |
| Volume read as demand | The flow table shows trades, unique wallets and volume per wallet; the report says explicitly that this is not a wash-trading verdict |

## 6. Demo video — 2:15, captions only

The video is built from the tool's real output: the CLI's own stdout, the
committed report, and browser screenshots of the live page. It is captioned
rather than narrated, so every claim on screen can be paused and checked.

| Time | Shot | Caption |
|---|---|---|
| 0:00–0:10 | Title card | "TVL is not exit liquidity." |
| 0:10–0:28 | `./run.sh` output, the headline | "$8.07M of cash-quoted liquidity; an estimated $1.39M could be sold at ≤5% price impact." |
| 0:28–0:48 | The desk table | "Buffett: $2,060 of exit depth, $20.12M of volume a day, 9,769× churn." |
| 0:48–1:08 | STONK row + look-alike caveat | "97.2% of the TVL its read pools report sits in one pool quoted in a look-alike ticker. An estimated $90,401 of exit depth." |
| 1:08–1:28 | Live page, STONK typed into the box | "Paste any mint. The page re-runs GeckoTerminal, Jupiter and RPC: an estimated $78,165 at ≤5% price impact." |
| 1:28–1:45 | Evidence table / Gaps section | "Every figure carries the request that produced it — including the 401s and 429s." |
| 1:45–2:05 | `--position`, `--target`, `diff` | "A $50k exit priced; a 2% policy; week-over-week depth change." |
| 2:05–2:15 | End card | "Soundings: measure the exit before you take it. github.com/hhddyhiid/soundings" |

## 7. Form fields (draft)

- **Project name:** Soundings
- **Track:** Long Tail: Analytics, Data & Media with Coingecko Data
- **One-liner:** Measure how much a Solana token absorbs at a stated price impact — an estimate from live router quotes, with every figure traced to the request that produced it.
- **Live app:** <https://check.amerb.com/soundings/>
- **Repo:** <https://github.com/hhddyhiid/soundings>
- **Tech:** Python 3.10+ standard library; Coingecko onchain + markets API; GeckoTerminal fallback; Jupiter quote/routing API; Solana JSON-RPC; SVG/Markdown/JSON outputs; stdlib HTTP dashboard.
- **What is new:** exit depth measured from actual quotes (not modelled TVL), cash-quoted basis (excludes look-alike-token and self-quoted pools), a flow view that refuses to call volume demand, and citations for every number — including the ones that failed.
