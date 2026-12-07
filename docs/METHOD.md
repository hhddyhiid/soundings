# Method — what Soundings measures, and what it refuses to claim

This is the document a reviewer should read before trusting a number in the report.
It is deliberately short: each choice below is also enforced by a test.

## 1. The question

> For one Solana token, how many dollars could be sold at a price impact of at
> most a stated threshold — and how does that compare with the liquidity an
> indexer says the token holds?

The answer is measured, not modelled. The router that would execute the sale is
asked what each size would return; the report publishes the largest size whose
price impact stays at or below the threshold — as an **estimate** of the amount
that could be sold, because that size is normally **interpolated between two
quotes that were returned** — the
crossing itself was never quoted — so the figure is labelled `interpolated`, and
the largest sale the router *did* quote inside the target (and the first rung
past it) is printed beside it.

**Impact is not a price drop.** `priceImpactPct` compares the execution price
with the pool's mid price before the trade. In a constant-product pool, the price
after a trade whose impact is 5% has moved by roughly twice that, about 9.8%. The
report, the card and the CLI therefore say "at a price impact of ≤5%,
interpolated between measured quotes" and never name a percentage price drop.

## 2. The three inputs

| Input | Source | What it is used for |
|---|---|---|
| Pool footprint | Coingecko onchain pools (primary), GeckoTerminal (fallback) | Which pools belong to the token, their reserve, 24h volume, trades and unique wallets |
| Quote ladder | Jupiter `swap/v1/quote`, eight sizes from $1k to $3M | Price impact and proceeds at each size, plus the venues the route touches |
| Float | Solana RPC `getTokenSupply` | TVL as a share of **total-supply value** (`TVL / supply value` only — per-wallet figures come from the pools' transaction counts, not from supply). `getTokenSupply` returns the whole supply, not the circulating float, and the report says so. |

Nothing is signed and nothing is written on-chain. Every request is recorded in
the report's evidence ledger with its endpoint, status, timestamp and note.
A row the run **computes** rather than reads — the depth interpolated between two
quotes — carries `"status": "derived"` in `report.json`'s `evidence[]` and no
HTTP code, because no request returned that size; the Markdown provenance table
prints the same word.

## 3. Depth at a threshold

1. Quotes are sorted by size; sizes whose quote failed are gaps, not zeros.
2. Every pair of quotes that brackets the target impact is interpolated in
   log-log space (`size(impact)`): impact rises with size; the inverse (size at a
   given impact) is what we interpolate, and it is not linear in either space. The
   **largest** result wins — the largest crossing the sampled ladder supports.
   The router optimises each rung independently, so
   its curve is not always monotone: a bigger sale can occasionally quote a lower
   impact than a smaller one, and stopping at the first crossing understated the
   depth.
3. If the target is below the smallest quote and no measured rung is inside it,
   the answer is a constant-product **estimate**, capped at the smallest measured
   size. It rests on a shape assumption, so it is labelled `estimated-below` and
   printed `~` — never as a bound and never as a measurement.
4. If a measured sale was still inside the target but no bracket goes higher (the
   target is above the largest quote, or a larger rung stayed inside it than the
   largest crossing), the answer is that rung, labelled `above-ladder` and printed
   `≥`: the true depth is *at least* that figure, and this ladder does not know how
   far above it goes.
5. A rung whose impact rounds to `0.0` is floored at `1e-9` for the
   interpolation; the estimate can never exceed the upper bracket.

`Depth.method` carries this state into the report and `Depth.kind` reduces it to
`interpolated` (the target was crossed between two measured quotes), `lower-bound`
or `estimate`. `†` marks a bound or an estimate in the Markdown table; the table's
`≥` and `~` say which kind it is. `Depth.measured_safe_usd`, `measured_safe_impact`,
`next_rung_usd` and `next_rung_impact` carry the quotes the interpolation sits
between, so the report can print *"largest measured sale inside the target:
$100,000 (3.73% impact there; the next rung, $300,000, is 11.70%)"* next to a
figure that was computed, not quoted. A size that was never sent to the router is
never called a measurement.

## 4. Liquidity bases

- **Reported TVL** — the sum of `reserve_in_usd` over the listed pools after the
  self-quoted pairs are removed. This is the indexer's headline number and counts
  both sides of each pool.
- **Cash-quoted TVL** — the same sum restricted to pools a holder can sell into for
  cash: pools quoted **in** SOL, USDC or USDT, **or** whose base side is one of
  them and whose quote side is this token. This is the part that can leave for a
  cash asset (`pipeline.py`'s `cash_pools` is exactly this test).
- **Off-quote TVL** — reported minus cash-quoted. The report shows it separately
  when it exceeds half the reported figure; that is how the look-alike-ticker
  finding is made.
- **Self-quoted pools** — a pool whose base and quote are the same mint is
  excluded entirely: its reserve cannot be sold into.
- **Router liquidity** — Jupiter's own `liquidity` figure for the mint, kept in
  its own field. It is a different quantity from indexer TVL and never fills the
  "reported TVL" column.

**Depth yield** = depth ÷ cash-quoted TVL, computed only from the token's own
pool list, never from a front-page sample. The direction follows the
arithmetic:

- When that list (or a pool's reserve field) is incomplete the sum is a **floor**,
  marked `§`. The true denominator is at least the sum read, so **if the depth in
  the ratio is a bracketed crossing that the run treats as a measured size** the
  true ratio is at most the figure printed — the yield carries `≤`. A live ladder
  does not produce that kind: `depth_at()` returns an interpolation between two
  quotes (the usual case), a lower bound or an estimate, so in practice a floor
  denominator prints `(direction unknown)` unless the query asked for a size the
  router actually quoted at the target.
- When the depth is an **interpolation between measured quotes** (the usual case)
  the numerator is not a bound: the denominator error pushes the true ratio down,
  but
  the interpolated crossing can sit either side of the size it approximates. A
  floor denominator plus an interpolation has **no direction**, so the cell prints
  the figure with `(direction unknown)` (`unknown-direction`). Calling it `≤` was
  the v6.5 defect: the sentence "the true ratio can only be lower" was inferred
  from the denominator alone.
- When the depth is a **lower bound** (`≥`, the largest quote was still inside the
  target) the numerator is *at least* the figure shown. On a complete denominator
  the ratio is at least it and the yield carries `≥`; on a **floor** denominator
  it prints the figure with `(direction unknown)` — the floor pushes the true
  ratio down while the numerator sits at or above the printed figure, so the
  direction depends on which effect is larger and is not claimed. What is never
  said of a lower bound is that it can sit *either side* of the printed figure:
  it cannot sit below it.
- When the depth is an **estimate** the yield carries `~`.
- When a token's cash-quoted TVL is a floor **and** a depth in the ratio is a
  lower bound, the floor pushes the true ratio down while the numerator sits at
  or above the printed figure: the direction depends on which effect is larger
  and is not claimed. When that depth is an interpolation or an estimate, no
  direction is claimed because an interpolation or an estimate need not sit on
  either side. Either
  way the ratio prints the figure followed by `(direction unknown)`
  (`unknown-direction`) — not an interval whose other end is "unknown". A floor
  on one token and a bound on another cancel in the summed desk ratio in the same
  way.

It is deliberately **not capped at 100%**: a figure above that is a sign that the
two populations differ — the indexer's pool set and the router's routes — most
often a pool set that is not fully covered. It is
small by construction: in a balanced constant-product pool a sale whose price
impact is 5% spends about 5.3% of the quote side, and the quote side is about
half the TVL, so roughly 2.6% of it. A yield above 100% is the same difference
made visible in one cell: not an exit larger than the pool.

The JSON field `depth_yield_bound` names *the direction of the bound*, or `null`
when there is none: `upper`, `lower`, `estimate`, `unknown-direction` or `null`.

## 5. When a read fails

A failed request is evidence, never a zero.

| Situation | What the report does |
|---|---|
| Coingecko onchain refuses (401/429) | Records the status, falls back to GeckoTerminal for pools and Jupiter for prices, labels each number with its actual source |
| A token's pool list refuses (429/timeout/not recorded) | TVL, volume and depth yield become `n/a`; a pool sighted on the front page is *not* summed into a total; exit depth is still sized from the router (a measured crossing, a lower bound or an estimate, whichever its ladder supports) |
| The pool list is read but not to its end, or a pool has no reserve/volume field | The pages that were read are summed and the total is marked `§`; a total with no readable field at all is `n/a`, not a floor |
| Every pool in a complete list reports **no** reserve at all | TVL is `n/a` (unknown), not `$0`; the evidence note says no pool reported a reserve |
| The list is complete and contains **no** cash-quoted pool | Cash-quoted TVL is a measured `$0` (not `n/a`, not unknown): the note says "a measured zero, not a missing read", and the whole reported TVL is off-quote |
| A cash-quoted pool exists and reports a **$0** reserve | Cash-quoted TVL is a measured `$0` for a different reason: the note says the cash-quoted pool reports a $0 reserve, and the headline says so too — not that the token has no cash-quoted pool |
| A cash-quoted pool reports **$0** and another cash-quoted pool reports no reserve at all | Cash-quoted TVL is **unknown**, not `$0`: the sum of the pools that answered is not a total, and the note says which pools answered `$0` and how many reported nothing |
| The list was **not** read to its end and the cash-quoted pools that were read report **$0** | Cash-quoted TVL is **unknown**, not a measured `$0`: an unread page may hold a cash-quoted pool, so the note says the total is unknown and the desk prints `n/a §` |
| A continuation page fails (429/timeout/not recorded) | That page is its own evidence row (label names the page and source) and appears in §Gaps with its status; the pages read before it are a floor |
| A continuation page succeeds | It gets its own evidence row too (`pools.<token>.p2`), and the token's pool row lists every page it read — a multi-page total cites every request, not only the first |
| The same pool appears on two pages | It is counted once (by source and on-chain address), and the note says how many duplicate rows were dropped, so a floor can never be inflated by a duplicate |
| The front-page fallback sees the token on the quote side | The pool is evidence that it exists (the reserve is the sum of both sides); its row says the token was sighted on the quote side |
| A ladder rung refuses | The rung is a gap with its status; a 401/403/429 stops the ladder early and says where |
| No price from any source | The ladder is skipped and the report says so; a wallet's token balance is still shown with its dollar value `n/a` |
| An HTTP 200 whose body is not the expected JSON | Recorded as a failed read (`0 no data`, "unreadable payload"), never raised as a traceback |
| A fixture was never recorded (`-2`) | Shown as **not recorded**, distinct from a live refusal |

The aggregate counts only tokens whose cash-quoted TVL was actually read. The
headline states `C of N tokens have a readable cash-quoted TVL` and names the
rest. If nothing liquid could be read, it says that instead of printing `$0 in
all`. An empty sample is `null` in the JSON, never `0`: a median, a total or a
ratio with no sample behind it is unknown, and every renderer prints `n/a`.

## 6. Flow and concentration — what they do and do not say

From the pools' own `transactions.h24` and `volume_usd.h24`:

- **Trades per unique wallet** and **volume per wallet** are activity ratios.
  High values are consistent with bots or a small set of participants recycling
  liquidity, but they do not establish either, and they are not proof of wash
  trading.
- **Unique wallets** are summed across pools, so a wallet trading in two pools is
  counted twice. That makes the figure a **ceiling** on distinct participants,
  not a count of people (and the per-wallet ratios built on it are floors). If a
  pool in the list reports no wallet count the sum is not a ceiling either: the
  figure becomes `n/a` with a note, never a shorter total. And where a token's
  pool list was not read to its end, the sum is over the pools read and is
  neither a ceiling nor a floor: the unread pools can add wallets or none.
- **Top pool share** is the largest pool's reserve divided by reported TVL. A
  concentration above 80% across three or more pools is surfaced as a caveat.
- **TVL / supply value** is reported TVL divided by price × total supply. It can
  exceed 100% because TVL counts both sides of every pool. `getTokenSupply` is
  the whole supply, so this is not a float ratio.

## 7. The fragility score

`fragility = 100 × (0.6 × min(1, log10(1 + churn) / 3) + 0.4 × max(0, 1 − yield / 0.20))`

- **churn** = 24h volume ÷ exit depth at the run's threshold. The depth is an
  interpolation between two quotes wherever no size was quoted at the threshold,
  so the ratio is a ratio of two estimates, not of two measurements.
- **yield** = exit depth ÷ cash-quoted TVL.

It ranks tokens in one snapshot. It does not predict, and it is not comparable
across different thresholds. All inputs are in the JSON, so a reader can compute
their own score.

## 8. Reproducibility

The offline run replays 68 recorded responses byte-for-byte, including three real
`429`s and one `401`. `CI` runs the suite on Python 3.10 and 3.12, runs the demo
twice, compares the `report.md` md5, and fails if the committed `demo_output/`
differs from what the demo produces. A live run is not reproducible by nature —
that is why its output is kept separately in `live_output/` and why every number
carries the timestamp of the request that produced it.

## 9. What Soundings does not do

- It does not predict prices, execute trades, or screen tokens.
- It does not model concentrated liquidity; it asks the router that would route
  the trade.
- It does not claim a quote is a fill: price can move before a transaction lands
  and MEV can take more.
- It does not treat a missing measurement as zero. A shape assumption is used in
  exactly two places: the **log-log interpolation** between the two measured
  quotes that bracket the target (step 2 above), and the **below-ladder
  estimate** scaled along the smallest quote's own curve (step 3), which is
  labelled `~` and capped at the smallest measured quote. Everything else is a
  measured size or a bound on one.
