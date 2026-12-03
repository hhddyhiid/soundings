# Submission pack — Long Tail: Analytics, Data & Media with Coingecko Data

Everything here is prepared for a human to review and paste. **Nothing has been
submitted, no account was created, and no API key was claimed.** Those steps
belong to the entrant.

---

## 1. The entry in one paragraph

**Soundings answers one question with a measurement instead of a belief: for a
Solana token, how many dollars can leave before the price falls 5%?** It reads
the token's whole pool footprint from Coingecko (GeckoTerminal when Coingecko
refuses), asks a live Solana router what selling $1k … $3M would actually
return, and publishes the largest sale that stays inside a 5% price impact —
beside the liquidity the indexer claims. On the most-traded long-tail tokens at
snapshot time, $8.07M of cash-quoted liquidity absorbed $1.39M of selling, the
median token let a holder out with $4,400, and one token carried $119M of fake
TVL from a pool quoting a look-alike ticker. Every figure in the report carries
the request that produced it.

## 2. Track compliance — official text vs. what this is

| Requirement (official wording) | How this entry satisfies it |
|---|---|
| "Open to individuals and teams worldwide" | No age gate, no KYC, no residence proof used or needed |
| "Projects must be built during the hackathon" | New code, built 2026-12-03; no pre-existing project |
| "One project, one track" | Only this track is entered with Soundings |
| "Coingecko API data must be a core part of the product" | Coingecko is the primary universe and liquidity source; see §4 |
| "The project must use Solana" | Measurements are Solana router quotes; supply and wallet reads are Solana RPC; see §4 |
| "Never commit API keys" | No key exists in the repo; `.env.example` holds blanks; fixtures are public responses |
| "A link to your live app or demo" | `python -m soundings demo` (offline) / `make serve` (dashboard) |
| "A public GitHub repo" | Directory ready to push; no history to sanitise |
| "A demo video of up to 3 minutes" | Script in §6 |
| "README with setup, .env.example, How Coingecko / How Solana, 2–4 screenshots" | All present; screenshots are rendered from real output |
| "Attribution" | Report footer + `coingecko` source label on every Coingecko figure |

## 3. The 90-second judge path

```
1) ./run.sh            # from the repository root, no install step
   → 5 tokens, 8 seconds of reading. Headline: $1,392,926 of selling capacity.
2) Open demo_output/report.md → "The desk" table. Note Buffett: $2,060 depth,
   $20.12M volume, churn 9,770×.
3) Scroll to "What each token actually absorbs" → the measured ladder:
   $1,000 → 3.21%, $3,000 → 6.30%, $10,000 → 16.04%.
4) Scroll to "Provenance" → every [En] resolves; Coingecko's 401 is in there.
5) make serve → the same numbers as cards (and the routes each exit uses).
   Paste any mint address into the box on that page → its exit depth, live.
```

## 4. How the sponsor is used (for the form's two required sections)

**Coingecko.** The pool universe and the liquidity/volume figures come from
`/onchain/networks/solana/pools` and `/onchain/networks/solana/new_pools`; the
"fresh launches" section is built entirely from Coingecko's new-pool feed; token
context uses `/coins/markets` and `/onchain/networks/solana/tokens/{address}`.
The keyless tier moves between 200/401/429 with the plan and the throttle
state; every answer is recorded rather than hidden, falling back to
GeckoTerminal (the same JSON:API schema) and Jupiter when Coingecko refuses.
With an Analyst key the same code path reads Coingecko throughout.

**Solana.** Depth is measured by Jupiter's Solana router — the thing that would
actually execute the sale — and each rung shows the on-chain venues it would
touch (Pump.fun AMM, Whirlpool, Meteora DLMM, Raydium CLMM, GoonFi, BisonFi,
Manifest, Scorch). `getTokenSupply` gives float; `getTokenAccountsByOwner`
turns the ladder into a specific wallet's exit; `getTokenLargestAccounts` and
`getAccountInfo` resolve a real example holder from chain state.

## 5. Counter-audit — the four ways this could be wrong

| Risk | What was done about it |
|---|---|
| Interpolation error between rungs | Log-log interpolation tested against a known x·y=k curve; error <5% and reported as a *bound* whenever the target is outside the ladder |
| "TVL" and "depth" measuring different things | Cash-quoted basis excludes pools quoted in other tokens; the exclusion is shown, not silently applied |
| Router optimisation making us look deep | Each rung is one route; splitting an order usually improves the fill, so measured depth is conservative |
| A source silently failing | Every refusal is an evidence row with its status; the report says which fallback produced each number |

## 6. Demo video — 2:30 script

| Time | Shot | Line |
|---|---|---|
| 0:00–0:12 | Terminal: `./run.sh` | "This is the ninth-busiest token on Solana. It traded twenty million dollars yesterday." |
| 0:12–0:25 | The desk table | "Here is what that market absorbs: two thousand and sixty dollars before the price falls five percent." |
| 0:25–0:45 | Ladder for Buffett | "I didn't model that. I asked the router what selling one, three, ten thousand dollars would do — 3.2%, 6.3%, 16%." |
| 0:45–1:05 | STONK row + warning | "And this is why TVL lies: 119 million of STONK's 122 million TVL sits in a pool quoted in a look-alike ticker." |
| 1:05–1:25 | `make serve` + the mint box | "Same numbers as cards; paste any mint and it measures that token instead." |
| 1:25–1:45 | `scan --live --wallet` | "Point it at a wallet and it answers the real question: what does *my* exit cost?" |
| 1:45–2:05 | Provenance table | "Every figure carries the request that produced it — including the ones Coingecko refused." |
| 2:05–2:20 | `make test` | "209 tests, no network, five seconds." |
| 2:20–2:30 | Card | "Soundings: measure the exit before you take it." |

## 7. Form fields (draft)

- **Project name:** Soundings
- **Track:** Long Tail: Analytics, Data & Media with Coingecko Data
- **One-liner:** Measure how much of a Solana token you can actually sell before the price breaks — with every figure traced to the request that produced it.
- **Tech:** Python 3.10+ standard library; Coingecko onchain + markets API; GeckoTerminal fallback; Jupiter quote/routing API; Solana JSON-RPC; SVG/Markdown/JSON outputs; stdlib HTTP dashboard.
- **What is new:** measured depth (not modelled TVL), cash-quoted basis (excludes look-alike-token pools), citations for every number.
