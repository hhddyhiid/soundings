# Changelog

## 0.6.10 — 2026-12-07 (the v6.10 fix list: one required honesty fix and the wording the reviews read)

N1 is the re-review's only release blocker; N2–N17 are the optional items taken
with it. Every item is pinned by a test in `tests/test_v610.py`, and the
item-by-item answer is `AUDIT_UPGRADE_95.md` appendix L. No algorithm changed —
the ladder, the log-log interpolation, the pool-list paging and the 429/401
degradation are the same code.

### N1 — an unread pool-list page beside a $0 cash pool is unknown (P2)

- `pipeline.py` set `cash = 0.0` and `cash_zero_reason = "zero_reserve_cash_pool"`
  whenever the read pages summed to $0, without asking whether the list was read
  to its end. With STONK's page 2 unrecorded and its page-1 pools all $0, the desk
  printed `$0 §` and the note `a measured zero, not a missing read` — while the
  `§` said the opposite. A page no one read can hold a cash-quoted pool, so the
  total is unknown: `cash = None`, `cash_zero_reason = None`, and the cell reads
  `n/a §`.
- The cash note now covers the unread page (`… and page(s) of this token's pool
  list were not read, so the total is unknown (not zero)`), and the `measured
  zero` branch is reachable only on a complete list. `metrics` already counts
  readable cash TVLs from `cash_liquidity_usd`, so the headline drops to
  `4 of 5 … could not be read this run` and names the token.
- Three regression tests: an unread page beside a $0 pool is unknown, a complete
  list of $0 cash pools is still a measured zero (W1 kept), and the S1 case (a $0
  pool beside one that reported no reserve) is still unknown.

### N2 — a derived depth row has no HTTP status in the JSON (P3)

- `pipeline.py` recorded `depth.<slug>` with `status=200` while the Markdown said
  `derived` is not a request status. `Evidence.status` is now `int | None`, a
  derived row stores `None`, and `report.json` prints `"status": "derived"`.
  `ok`/`failures()` treat a derived row as neither success nor refusal, and the
  gaps table excludes it.

### N3 / N7 / N16 — one statement of "no direction" (P3)

- The JSON method string, METHOD §4, README's `depth_yield_bound` note and the
  aggregate qualifier no longer say a lower bound and an estimate "point
  opposite ways". A lower bound sits at or above the printed figure and the
  direction depends on which effect is larger; an interpolation or an estimate
  need not sit on either side, so no direction is claimed.
- The submission and JUDGE_QA drop `the exit depth figure is conservative` for
  `one ladder's estimate, not a bound in either direction`.

### N4 / N5 / N6 / N8 — citations and warnings (P3)

- The flow table's `TVL / supply value` cell cites the TVL and price rows it
  divides, and the provenance preamble says so.
- A failed pool snapshot's tail follows the depth's kind: `still measured` only
  for an interpolated/measured crossing, `still an estimate …` for an estimate,
  `still a lower bound …` for one.
- A token with no ladder is no longer told its depth is measured in another
  token's terms; it gets `no cash-quoted exit exists` instead, and `only` is gone
  because one quote mint does not prove every pool is like it.
- README's test table prints `≈` (an extrapolation) for a position past the
  ladder, the mark `report.py` draws.

### N9 / N10 / N11 / N14 — what the words claim (P3)

- The CLI replaces the desk-table pointer with `(per-token detail is in the
  Markdown report.)`; the Markdown keeps its sentence.
- Reported TVL is no longer a "ceiling": `how much smaller than the reported TVL
  the measured number is (a comparison, not a bound: a yield above 100% is
  allowed …)`.
- The Depth definition says `estimated to stay at or below the target price
  impact`, not `measured impact` — the interpolated size was never quoted.
- `_ratio_text`'s docstring now matches its branches: an interpolation over a
  complete denominator prints the plain figure; an estimated-below depth gets `~`.

### N12 / N13 / N15 / N17 — intersection, sample and self-report (P3)

- With no token holding both a cash figure and a depth, the card states the empty
  intersection instead of dividing an unknown (`no token in this run has both …`).
- The headline's depth-kind phrase comes from the ratio's own sample
  (`ratio_depth_kinds`), so a token outside the ratio cannot label an all-measured
  sum as interpolated. All-measured and all-interpolated samples are unchanged.
- The v6.9 test comment no longer claims a PNG was opened; `test_v610` opens
  `docs/assets/card.png` and checks the format and 1200×630 size.
- Appendix K's diff line now says the demo's headline and desk numbers are
  unchanged and names the U4/U5/U6/U11 wording rewrites.

### Y0 — the run that was published (2026-12-07)

- `live_output/` is now a real network run of 2026-12-07T01:42:04Z: 5 of 5
  tokens with a readable cash-quoted TVL ($6,366,111), 2 of 5 with an exit
  depth ($931,412, 14.6%, direction unknown); STONK's pool page 2 and ANT's
  page 3 answered `429`, so their TVL and volume are floors (§) beside the
  depth the router sized (STONK $75,654, ANT $855,758, both interpolations).
- `docs/assets/live-desk.png`, `live-cards.png` and `live-scan.png` were
  re-captured in a browser on the deployed 0.6.10 build; the mint box measured
  STONK live at `$78,165` for a ≤5% impact.
- `docs/assets/soundings-demo.mp4` re-recorded (2:15, 1080p) from that run and
  those captures; the throttled-run slide now quotes the floor (§) instead of
  calling the token's TVL `n/a`.
- The six money totals use `math.fsum`. Python 3.12 changed how `sum()`
  accumulates floats, so the same demo printed `…6387` on 3.12 and
  `…638699998` on 3.10/3.11 and CI's "the committed output is the demo's own
  output" step failed on the older interpreters. `fsum` is correctly rounded:
  the 3.12 bytes do not move, and 3.11 now reproduces them exactly.
- The v6.8 ladder-title test imports `scripts/render_assets.py`, which draws
  with Pillow; on a bare interpreter that import raised `ModuleNotFoundError`.
  The test skips with that reason when Pillow is absent (590 tests, OK,
  1 skipped) and CI installs Pillow so it runs there.
- CI runs the suite on 3.10 and 3.12, byte-compiles the package, and exercises
  `--target 2` / `--position 5000` on the demo.

## 0.6.9 — 2026-12-07 (the v6.9 fix list: one numerator per denominator, one count per gap, and the words the reviews read)

The review is `1-soundings-v69-fixlist.md` (v6.8 → v6.9); every item below is one
of its U1–U11, each pinned by a test in `tests/test_v69.py`, and the item-by-item
answer is `AUDIT_UPGRADE_95.md` appendix K. No algorithm changed — the ladder, the
log-log interpolation, the pool-list paging and the 429/401 degradation are the
same code. What changed is where a figure comes from and what the sentence
around it claims.

### U1 — the card's headline pairs one numerator with one denominator (P2)

- `render_card_svg()` and `scripts/render_assets.py` printed `$X of $Y` with
  `X = total_depth_usd` (every token with a depth) and
  `Y = total_basis_with_depth_usd` (only tokens with both readings). With one
  token holding a ladder and no cash figure the two samples differ: the committed
  `live_output/card.svg` implied 19.9% where the desk said 17.4%, and a later run
  61.3% against 6.4%. `card_cash_basis_text()` now takes the numerator from
  `total_depth_on_cash_basis_usd` over the same intersection the denominator
  sums, and says `over the N tokens with both readings`.
- The total beside it keeps every token with a depth, and `card_basis_note()`
  names the excluded token under it (`… its cash-quoted total could not be read`).
  The note and the longer sentence get their own lines (16px/15px) so nothing is
  clipped; the demo card's `$1,392,926 of $8,066,991` and `~$1.39M of $8,066,991 §`
  are unchanged, because all five demo tokens are in the intersection.
- Two PNG defects the same case exposed: a token without a cash figure had its
  reported TVL drawn as its cash bar, and its yield printed `0.0%` where the SVG
  prints `n/a`. Both now say nothing rather than a measured zero.

### U2 — the missing-depth count is every token without a depth (P2/P3)

- `report.gap_sentences()` counted each group separately, so a desk with one
  depth-only token and one unreadable token printed `1 of 5 … 1 of 5` while three
  tokens had no depth at all (committed `live_output/report.md`: `2 of 5` over
  three `not measured` rows). One sentence now counts every token without a
  depth and attaches each token's reason: `3 of 5 tokens have no exit-depth
  figure this run: Solve, Buffett (their TVL and volume are still shown); Qern
  (no TVL, volume or exit depth readable this run)`.
- The Markdown report and the dashboard call the same function, so the page
  cannot disagree with the file.

### U3 — "nothing readable" names the three liquidity reads (P3)

- Live Qern printed `1 of 5 tokens has nothing readable this run … Qern` while
  its `getTokenSupply` had answered `200 ok` with `9.99999e+08` tokens. The
  sentence now says `no TVL, volume or exit depth readable this run`, which is
  what the summary is actually about.

### U4 — the citation promise matches the flow table (P3)

- `report.md` promised `every desk- and flow-table cell that carries a figure
  cites the row its figure came from`, while the flow table cites once per row.
  The promise now reads `every desk-table cell … names the evidence row it was
  read from; each flow-table row cites the rows its figures are taken from`, and
  the page footer says `Every figure in the desk and flow tables is cited by its
  row`.

### U5 — `(direction unknown)` does not call a lower bound two-sided (P3)

- The desk footnote said the numerator `can sit either side of the printed
  figure`. True of an interpolation; false of a lower bound, which can only sit
  at or above it. The footnote (and `docs/METHOD.md` §4) now separates the two:
  a floor denominator pushes the true ratio down, a lower-bound numerator sits at
  or above the figure, an interpolation, bound or estimate need not — so neither
  direction is claimed. The conclusion (`direction unknown`) is unchanged.

### U6 — a derived depth is not dressed as a request status (P3)

- The page's evidence table showed `Solve depth at ≤5% price impact | $4,400 |
  jupiter | derived from measured quotes | 200 ok` — no request ever returned
  `$4,400`. `depth.*` rows now print `derived` on the page and in the Markdown
  gaps table, and their note names the two quote rows the crossing sits between:
  `interpolated between [E17] and [E18]; this size was never quoted`.

### U7 — the documents quote the headline that is printed now (P3)

- `docs/JUDGE_QA.md` still described the headline as `4 of 5 tokens have a
  measured cash-quoted TVL … STONK is not measurable in this run`. It now quotes
  the output of its own reproduction command: `4 of 5 tokens have a readable
  cash-quoted TVL — $6,177,001 in all — and 5 of 5 have an exit-depth figure …
  The cash-quoted TVL of STONK could not be read this run, so it is excluded from
  the cash total, not filled in.` A test holds JUDGE_QA, METHOD and README to the
  phrase in both directions.

### U8 — `(pools read)` belongs to a list that was not read to its end (P3)

- `liquidity_partial` is true when one pool merely lacks a reserve field, so a
  complete 20-row list printed `97.2% (pools read)`. The qualifier (card, flow
  table, warning) now keys on `not pools_complete` — the list that actually ended
  early — while `§` keeps marking the floor input.

### U9 — the bps and the percentage are the same figure (P3)

- The page printed `986 bps` for the rung the Markdown called `9.87%`: `:,.0f`
  rounds a half to even, `pct(…, 2)` does not. `format.bps()` derives the basis
  points from that two-decimal percentage, so one conversion lands on the other.

### U10 — an all-measured numerator is not an estimate (P3)

- With every depth in the sum a measured crossing the headline still said `only
  an estimated $30,000 … interpolated between measured quotes` while the desk said
  `bracketed by measured quotes`. `metrics.headline()` and `desk_phrase()` now have
  the all-measured branch: `only $30,000`, `bracketed by measured quotes`.

### U11 — the documentation batch

- `METHOD.md` §9 names both shape assumptions (the log-log interpolation and the
  below-ladder estimate), and the `>100%` yield is described as a sign that the
  two populations differ — the indexer's pool set and the router's routes — most
  often a pool set that is not fully covered (README too).
- README: `COINGECKO_API_KEY` `adds the keyed Coingecko path; without it the pool
  list is still asked of Coingecko first, then GeckoTerminal`; the degraded-token
  caveat gains `where a price and decimals let the ladder be sized`.
- `submission/long-tail-analytics.md`: `Only this track is being entered`, and
  `measured depth` → `exit depth` (also the demo video subtitle, JUDGE_QA and
  README).
- One `§` definition: `format.FLOOR_LEGEND` (`§ = floor, a floor input, or a total
  containing one: a pool field or a pool-list page was missing this run`) is what
  the CLI, the SVG card and the drawn PNG print, instead of three paraphrases.

### Verification

- `python3 -m unittest discover -s tests -t .` — **570 tests**, OK (550 before
  this round; `tests/test_v69.py` adds 20).
- `coverage` — 93% total.
- `./run.sh demo` twice — the three files byte-identical both times
  (`report.md 3105d2cd…`, `report.json 65f91879…`, `card.svg 4f392967…`).
- `scripts/render_assets.py` — `card.png da12a2dd…`, `desk.png 799fdea4…`,
  `ladder.png 91a08f5d…` (unchanged).
- `python3 -m soundings scan --live --out live_output` — exit 0,
  `2026-12-06T23:19:53Z`, `demo_output/` untouched. Card pair 918,628 ÷ 6,365,674
  = 14.4% = `depth_to_cash_yield`; report.md reads `3 of 5 tokens have no
  exit-depth figure`.

## 0.6.8 — 2026-12-07 (the v6.8 fix list: one cash branch, one card denominator, and the word "measured")

The review is `1-soundings-v68-fixlist.md` (v6.7 → v6.8); every item below is one
of its S1–S13, each pinned by a test in `tests/test_v68.py`, and the item-by-item
answer is `AUDIT_UPGRADE_95.md` appendix J. No new feature and no change to what
is measured: one branch where a partial cash pool was announced as a measured
zero, two public cards that divided the same depth by different denominators, the
phrase "measured exit depth" on interfaces whose depths are interpolations, and the
copy and assertion-quality items around them. Deployment, the re-captured
screenshots, the re-recorded video and the three numbers in the entry copy remain
the operator's step.

### S1 — a cash pool that answered `$0` beside one that reported no reserve is unknown (P2)

- `pipeline.py` set `cash_zero_reason = "zero_reserve_cash_pool"` whenever the
  **read** cash reserves summed to `0.0`, even with cash-quoted pools still
  unread. The token then printed `cash = $0`, "a measured zero, not a missing
  read", and was counted among the `5 of 5` tokens with a **readable**
  cash-quoted TVL — a reason that never happened. `cash` is now `None` when the
  sum is `0.0` **and** a cash-quoted reserve is missing, and the cash note says
  which pools answered `$0` and how many reported nothing.
- The W1 case is unchanged: a list read to its end whose cash pools all report
  `$0` is still a measured zero.

### S2 — the two public cards quote one denominator (P2)

- `demo_output/card.svg` divided the $1.39M depth by **reported** TVL
  ($129.62M, 1.1%) while `card.png`, `report.md`, `report.json` and the page
  divided it by **cash-quoted** TVL ($8,066,991, 17.3%). The SVG headline now
  uses the ratio's own denominator (`total_basis_with_depth_usd`) and the same
  sentence the PNG draws — `report.card_cash_basis_text`, imported by the
  drawing script, so the two images cannot drift again.
- Both cards say which basis each drawing uses: `cash-quoted basis; bars are
  scaled to reported TVL`.

### S3 — no interface calls an interpolated depth "measured"

- `measured exit depth` / `measured exit door` are gone from the JSON metric
  definition, the `Aggregate` docstrings, the `README`, the page footer, the CLI
  warning, `docs/METHOD.md` and the wallet line. The JSON definition now says
  the depth is `interpolated between quoted rungs where no size was quoted`; the
  CLI says `the exit depth at the 5% target`.

### S4 — a lower-bound numerator and a median of bounds read as bounds (P3)

- The headline built `at least` and `an estimated` independently, so a
  lower-bound sample read "**at least an estimated $30,000**". The direction
  word and the noun are now one phrase: `at least $30,000 (a lower bound)`.
- `Aggregate.median_depth_kinds` carries the kinds of the median's own sample, so
  a median of lower bounds reads `is at least $15,000`, not `is an estimated`.
- "The depth for A and B **are a lower bound**" → "The depths for A and B are
  lower bounds" (singular kept for one token).
- The desk ratio says `about` when the summed numerator mixes a lower bound with
  an interpolation, instead of inheriting `at least` from one member.

### S5 — the submission and the video script quote the desk's churn (P3)

- `9,770×` → `9,769×` in `submission/long-tail-analytics.md` (twice) and
  `scripts/make_demo_video.py`. The desk, the README and the finding already said
  `9,769×`.

### S6 — the README does not state an interpolated size as a quoted threshold (P3)

- `a $2,060 sale **is where** the price impact reaches 5%` → `a $2,060 sale is
  **the interpolated size at which** … — a figure between two quotes, not a
  quote`.
- The `$2,060–$4,400` range now names its subset: three of the five tokens, with
  the two deepest absorbing $90,401 and $1.29M.

### S7 — the page's evidence table and caveat follow the card (P3)

- The evidence table prints the same `§` as the cell above it (`$6.46M §`, not
  `$6.46M`) for reported TVL, cash-quoted TVL and 24h volume, and a price row
  uses `price_value()` (`$0.0638587`), not `<$1`.
- The concentration caveat is `97.2% (pools read)`, one decimal and the same
  string the card's flow chip prints, instead of a rounded `97%`.

### S8 — the ladder image's title carries the depth kind (P3)

- `ladder.png` said `Buffett — $2,060 at a price impact of ≤5%` beside a
  Markdown figure of "an estimated $2,060". The title is now
  `Buffett — estimated $2,060 …` (or `at least $…`, truncated, for a lower
  bound), and the subtitle says `estimated from Jupiter quotes on Solana`.

### S9 — the JSON names what its directionless list is (P3)

- `aggregate.unknown_yield_symbols` is now `yield_without_direction_symbols`,
  because it was read as "the tokens whose `depth_yield_bound` is
  `unknown-direction`" and it never was: a token with no readable cash-quoted TVL
  carries `null` and still belongs to a directionless sum. The JSON gains
  `yield_without_direction_method`, which spells out `null` vs
  `unknown-direction`; the README lists `upper | lower | estimate |
  unknown-direction | null`. The old attribute name stays as a deprecated alias.

### S10 — the W8 assertion was empty (P3, test quality)

- `test_v67.test_the_churn_mark_describes_its_inputs_not_its_direction` compared
  an always-empty list with `["§"]`, so it passed on every output and failed on a
  correct `10x§`. It now pins the churn cell and the mark cell after it, and a
  companion test proves the assertion fails on a rounded-up `24x`.
- The page/Markdown/CLI floor test compares the mark **in each cell** instead of
  counting `§`; the provenance-price test compares `price_value(item.value)`
  instead of looking for `$0.` or `e-`.

### S11 — METHOD quotes the headline it prints (P3)

- `C of N tokens have a **measured** cash-quoted TVL` → `a **readable**
  cash-quoted TVL`, the phrase `metrics.py` actually builds.

### S12 — a failed pool list keeps its own request's timestamp (P3)

- The `pools.<token>` row of a token whose list failed cited the front-page
  sample's timestamp (a different request). It now carries the failed pool-list
  request's own `fetched_at`.

### S13 — an off-quote total with a missing reserve is a floor (P3)

- `pools quoted in another token hold $121,284,363` printed an exact-looking
  figure over an unread page or a non-cash pool without a reserve; it now ends
  in `§` in exactly those cases, matching the note beside it.

## 0.6.7 — 2026-12-07 (the v6.7 fix list: the page layer, and a reason for every zero)

The review is `1-soundings-v67-fixlist.md` (v6.6 → v6.7); every item below is one
of its groups W1–W13, each pinned by a test in `tests/test_v67.py`, and the
item-by-item answer is `AUDIT_UPGRADE_95.md` appendix I. No new feature and no
change to what is measured: one dashboard that still printed v6.5's sentence, four
places where a sentence and the number under it disagreed, and a set of copy and
provenance fixes. Deployment (Y0), the re-captured screenshots, the re-recorded
video and the three numbers in the entry copy remain the operator's step; the
literal "six ways" → "seven ways" (W9) is the one exception, because the table
under it has seven rows.

### W13 — the page layer: the summary, the card's method, churn's `§` (P1)

- `web.py` printed `Not measured (shown as n/a, not filled in): Solve, Buffett,
  Qern` over cards whose TVL and volume were measured and only their depth was
  missing — the v6.6 Z2 fix had reached the Markdown and not the page. Both
  renderers now build the two sentences in one function,
  `report.gap_sentences` ("no exit-depth figure this run (their TVL and volume
  are still shown)" / "nothing readable this run … shown as n/a").
- A card for a token with no ladder no longer says "at a price impact of ≤5%,
  interpolated between measured quotes": there is no method to describe, so the
  note is not generated.
- Churn is **truncated** wherever it carries `§` (page, CLI, Markdown): the live
  STONK churn 23.9011 printed `24× §`, a floor outside its own bound. The CLI's
  warning and the report's finding now use the same truncation, so one quantity
  is not 5,668× in the table and 5,669× in the sentence beside it.
- A depth-less card prints `n/a` for "largest quoted inside the target", churn
  and the $10k exit instead of empty cells; the reported TVL, cash-quoted TVL,
  volume and churn cells carry the same `§` the CLI and the Markdown desk carry;
  and the fragility footnote says its volume may be a floor and its depth an
  interpolation.

### W1 — a measured `$0` gets the reason it actually has

- `TokenReport.cash_zero_reason` is `"no_cash_pool"` (read to the end, none
  quoted in cash) or `"zero_reserve_cash_pool"` (a cash-quoted pool exists and
  reported $0); a list that was not read keeps `cash = None`.
- The headline and the `cash.<slug>` note branch on it: the zero-reserve case says
  "report a $0 reserve — not because it has none", and never claims the list was
  read to the end when it was not. The cap note gains a fourth branch.

### W2 — `depth_yield_bound` stops calling an interpolation "measured"

- `_yield_bound` returns `None` for an interpolated depth over a complete
  denominator (JSON `null`), so the machine-readable field agrees with
  `depth.kind` and with the function's own docstring. The allowed set is
  documented in METHOD §4: `upper`, `lower`, `estimate`, `unknown-direction`,
  `null`.

### W3 — the denominator sentence names the quantity it moves

- Six places (README §3, METHOD §4, JUDGE_QA, the `_yield_bound` docstring, its
  comment, the generated sentence and the report's legend) now say the error
  **pushes the true ratio down** / **lowers the true ratio**. `pushes the ratio
  down` is zero occurrences in the tree.

### W4 — TVL floors and volume floors are said apart

- `Aggregate` carries `tvl_floor_symbols` and `volume_floor_symbols`, and the
  headline emits three combinations: "The TVL and volume of X are floors", "The
  TVL of X is a floor", "The 24h volume of X is a floor". A complete volume beside
  a missing reserve field is no longer called a volume floor.

### W8 — the churn mark describes its input, not its direction

- The CLI legend reads `§ = floor, or a floor input`; the Markdown footnote says
  the mark means the churn's volume input is a floor, that its depth may sit
  either side of the interpolation, and that its direction is therefore unknown.

### W9 — judge-facing copy

- `submission/long-tail-analytics.md`: "the six ways" → "the seven ways" (seven
  rows beneath it); the reviewer's internal `S-P2-18` id removed; captions say
  "An estimated $90,401 of exit depth", "an estimated $109,434 at ≤5% price
  impact" and "97.2% of the TVL its read pools report"; the one-liner and the
  "one page load" wording match what the tool does. `JUDGE_QA` says a non-measured
  depth is printed "with the mark its kind carries"; METHOD §5 marks a total with
  no readable field `n/a`, not a floor.

### W5–W7, W10–W12 — provenance, price, documentation, wording

- **W5** a failed pool list is `value = None` with the front-page sample named in
  the note, not "0 pools" beside a 429.
- **W6** `/price/v3` "has no row for this mint" and "returned a row without a
  usable price" are different sentences, from one generator used by all three
  fallbacks.
- **W7** an unknown off-quote share names the quantity that is missing (the
  cash-quoted TVL, the pools' reserves, or part of them); only a gap in the
  cash-quoted pools' own reserves makes the cash total a floor.
- **W10** METHOD §4 says the `≤` branch needs a bracketed crossing the run treats
  as measured, and that `depth_at()` never emits that kind; `models.Depth` says
  the same.
- **W11** the attribution names what ran (CoinGecko when a key answers, otherwise
  GeckoTerminal; Jupiter for fallbacks and routing), and a provenance price keeps
  its significant digits (`$0.0638587`) instead of `<$1`.
- **W12** the single-token headline no longer repeats its figure ("This token
  could sell an estimated $123,761 of its $1,683,597 cash-quoted liquidity …");
  the mint box's measurement is "one page load".

### Version and verification

- `__version__ = "0.6.7"`; `AUDIT_UPGRADE_95.md` appendix I answers W1–W13 item by
  item; the README's test count, churn figures and live-run paragraph follow.
- 517 tests, 93% coverage; two `run.sh demo` runs byte-identical to the committed
  `demo_output/`; `card.png`/`desk.png`/`ladder.png` re-rendered; a fresh
  `scan --live` (`2026-12-06T21:23:53Z`) matches the CLI, the page and the report
  cell for cell.

## 0.6.6 — 2026-12-07 (the v6.6 fix list: the direction a ratio can defend)

The review is `1-soundings-v66-fixlist.md` (v6.5 → v6.6); every item below is one
of its groups Z1–Z7, each pinned by a test in `tests/test_v66.py`, and the
item-by-item answer is `AUDIT_UPGRADE_95.md` appendix H. No new feature and no
change to what is measured: four places where a sentence claimed more than the
numbers under it, and three consistency items. Deployment (Y0), the re-captured
screenshots, the re-recorded video and the three numbers in the entry copy remain
the operator's step.

### Z1 — a complete list with no cash pool is a measured $0

- `pipeline.py` keeps `cash = 0.0` when the pool list was read to its end and
  holds no pool quoted in SOL/USDC/USDT. `None` now means exactly two things: a
  pool list that was not read, or a cash-quoted pool that exists and reported no
  reserve.
- The evidence note has three branches (measured zero · the cash pool reported no
  reserve · the list was not read to its end), and the headline gains a "measured
  $0" sentence that says no ratio is claimed because dividing by zero is
  undefined. `off_quote` is now computed for such a token, so the look-alike
  finding (`‡`) appears where it used to vanish.

### Z2 — "no depth" and "nothing readable" are two sentences

- The missing-measurement summary splits into "N of M tokens have no exit-depth
  figure this run (their TVL and volume are still shown)" and "N of M tokens
  have nothing readable this run and are shown as n/a".
- The ladder promise is scoped: "Each token's largest sale ..." only when every
  token has a depth, otherwise "Every token with a measured ladder lists its
  largest quoted sale inside the target under the desk."
- The headline clause that names tokens outside the cash total now names the
  quantity: "The cash-quoted TVL of Qern could not be read this run, so it is
  excluded from the cash total, not filled in."

### Z3 — an interpolated numerator over a floor denominator has no direction

- `_yield_bound` returns `unknown-direction` for `interpolated` as well as
  `lower-bound`/`estimate`: a floor denominator pushes the ratio down while an
  interpolation between two quotes can sit either side of the printed size. The
  desk cell prints `4.8% (direction unknown)`, the JSON says
  `unknown-direction`, and no generated sentence says "the true ratio can only be
  lower" unless every depth in it is a measured size.
- `_headline_qualifiers` builds the new sentence from the kinds actually in the
  ratio; the churn legend now names the depth it divides ("an interpolation, not
  a quoted size"); README §3, METHOD §4, the report's own yield paragraph and
  `JUDGE_QA` follow.
- Eight existing assertions were rewritten to the new semantics (spec change,
  not a relaxation): `test_v6` · `test_v61` · `test_v62` · `test_v63`.

### Z4 — an interpolated size is called an estimate where the number is

- The headline's single-token and multi-token branches call the size
  "an estimated $X"; the median clause names its sample ("the median of the 5
  tokens with a depth is an estimated $X"); the token heading reads "### Solve —
  an estimated $4,400 at a ≤5% price impact"; the findings sentence follows; the
  submission paragraph and METHOD §1 say it too.

### Z5 — the citation promise is scoped to cells with a figure

- Both provenance sentences now say: every desk-table cell **that carries a
  figure** names the evidence row it was read from, and a cell with no figure
  says why in that token's warnings.

### Z6 — three small inconsistencies

- The drawn PNG card's footnote explains `§` ("a floor or a total containing
  one"), and its yield column is right-aligned at a smaller size so
  `(direction unknown)` cannot run off the card edge.
- The CLI prints `not measured` for a missing depth, the same word the page and
  the Markdown desk use; its table now measures its column widths, so the longer
  yield cell cannot push the later columns out of line.
- `models.py`'s `depth_yield_bound` comment and `_yield_bound`'s docstring state
  the Z3 semantics.

### Z7 — METHOD §4 matches `cash_pools`

- Cash-quoted TVL is defined as pools quoted **in** SOL/USDC/USDT **or** whose
  base side is one of them and whose quote side is this token; Reported TVL is
  the sum over the listed pools *after* the self-quoted pairs are removed. A row
  for the measured-zero case joins METHOD §5.

## 0.6.5 — 2026-12-06 (the v6.5 fix list: the sentence's tense and the three surfaces)

The review is `1-soundings-v65-fixlist.md` (v6.4 → v6.5); every item below is one
of its groups Y1–Y8 or the minor list, each pinned by a test in
`tests/test_v65.py`, and the item-by-item answer is `AUDIT_UPGRADE_95.md`
section 0.6.5. No new feature and no change to what is measured: one tense, one
legend, one mark, one scale, one clamp, two grammar fixes and three sentences.
Deployment (Y0), the re-captured screenshots, the re-recorded video and the
three numbers in the entry copy remain the operator's step.

### Y1 — an interpolated size is not executable capacity

- `can be sold` became `could be sold` everywhere a crossing is reported as a
  size: the headline (both branches), the SVG card, the PNG card, the METHOD
  question, the submission paragraph and its demo caption. The figure is an
  interpolation between two quotes, not a size the router was asked for, so a
  sentence that promises the sale will happen claims more than the evidence.
- `Depth.kind` and `desk_phrase`'s "interpolated between measured quotes" stay:
  they are the part that was already true.

### Y2 — the provenance promise matches what is rendered

- The legend promised "every headline figure and every desk-table cell" and a
  `note` column on the quote rows that never existed. It now describes the
  artefact: every desk cell and every ladder rung carries a reference, the
  ladder table under each token lists the proceeds and route of every rung, and
  a headline figure is the sum of the cells named beside it.
- The headline paragraph names the rows its totals are summed from, so the one
  paragraph a judge reads first no longer carries zero `[E` references.

### Y3 — the CLI and its terminal image carry `§`

- `format.floor_mark` is now the single source of the mark; reported TVL,
  cash-quoted TVL, 24h volume and churn in `soundings demo`/`scan` carry it
  like the Markdown table does, the columns widen to 14, and a legend line
  explains `§` when any figure is a floor.

### Y4 — the PNG card's scale is the one its footnote describes

- `scripts/render_assets.py` scaled by `max(cash or reported)`, which drew
  ANT ($6.46M) and STONK ($122.65M) at the same clipped width. It now scales by
  the widest **reported** TVL, cuts a longer bar at the edge and says so.

### Y5 — a depth bar cannot leave the SVG canvas

- The depth bar's denominator is `max(max_reported, depth)`, so a depth above
  the widest reported TVL is drawn at the edge (never past it), and the card's
  footer says when it was cut.

### Y6 — the floor sentence agrees with its two subjects

- "The TVL and volume for ANT **is** a floor" became "The TVL and volume of ANT
  **are** floors": the subject is two quantities whatever the token count.

### Y7 — the Q&A counts its live commands

- `docs/JUDGE_QA.md` said "the two `--live` commands below"; it lists four
  (`verify`, `scan --position`, `scan --wallet`, `scan --mint`).

### Y8 — the README stops diagnosing the market

- `dead pools` became "answered `NO_ROUTES_FOUND` at every size the ladder asked;
  their reserves read `<$1` in this snapshot" (a failed route is not a dead
  pool); "a seller splitting differently would usually do better" became "may do
  better or worse — one ladder's estimate, not a bound"; and the flow ratios
  "are consistent with automation or recycled volume but do not establish
  either". The report's Limitations say the same.

### Minor

- `Depth`'s docstring no longer asks "how much can be sold".
- The near-empty-pool sentence adds that the desk prints it as `<$1`.
- METHOD's interpolation step adds "the largest crossing the sampled ladder
  supports".

## 0.6.4 — 2026-12-06 (the v6.4 fix list: generated sentences and the interface)

The review is `0-soundings-v64-fixlist.md`; every item below is one of its
groups W1–W8 or the minor list, each pinned by a test in `tests/test_v64.py`,
and the item-by-item answer is `AUDIT_UPGRADE_95.md` 附录 F. No new feature and
no change to what is measured: the strings, the references and one CLI column.
Deployment (W0), the re-captured screenshots and the re-recorded video remain
the operator's step.

### W1 — a token with no depth is not told its depth "is still measured"

- The pool-snapshot warning used to end with "Exit depth is still measured."
  for every token whose pool list was unreadable — including one whose ladder
  could not be sized at all (live Qern, printed under the heading "depth not
  measured"). The sentence is now written after the depth is known: "Exit depth
  is still measured." only when there is a depth, otherwise "No exit depth
  could be sized for this token either (see the warnings)."
- The desk legend no longer promises it either: "where a price and decimals let
  the ladder be sized, its exit depth is measured from the router and still
  shown, and where they do not, the depth cell says `not measured`."
- A warning that ends a sentence keeps its period; the next warning starts a
  new sentence instead of printing `.;`.

### W2 — the churn footnote names the numerator

- "A churn marked `§` divides by a floor volume." read the fraction backwards:
  churn is volume ÷ depth, so a floor volume in the **numerator** makes the
  churn a **lower bound**. It now says exactly that.

### W3 — the sentence under the safe table describes every kind in it

- The unconditional "the depth figure above is interpolated between that rung
  and the first rung past the target" contradicted its own table as soon as a
  `≥` or `~` row appeared. It now describes the interpolated row only and says
  what a `lower bound` row and an `estimate` row are.

### W4 — the `--position` cell carries a reference

- `position_cell` cites the depth and volume rows its figure is derived from,
  so the Provenance preamble's "every desk-table cell carries a reference" is
  true of the position column too.

### W5 — the CLI keeps the bounds, and a measured zero

- `format.depth_mark` / `depth_figure` / `yield_mark` / `yield_figure` are the
  one place the `≥` / `~` / `≤` / `(direction unknown)` marks are decided; the
  Markdown table, the SVG card and the CLI summary all read them, so a token
  cannot be `≥$22,863` on the page and `$22,863` in the terminal (the live
  `scan --live --symbol STONK` printed `9.7%` where the report said `≤9.7%`).
- `if token.churn` became `if token.churn is not None`: a measured churn of 0
  prints `0x` with a `§` when its volume is a floor, and `n/a` is kept for an
  unknown churn only.

### W6 — the README's ANT churn carries its `§`

- `32×` → `32× §`, matching the generated report and the table's own footnote.

### W7 — the Fresh launches DEX column and `venue` are filled

- `providers/pools.py::_rel_id` split every relationship id on `_`, which works
  for `solana_<mint>` and raises `IndexError` (caught, `""`) for a dex id such
  as `pump-fun` or `pumpswap`. It now strips a prefix only when there is one, so
  the five Fresh-launch rows name their DEX and every token reports the venue it
  routed through instead of `unknown`.

### W8 — the documents state the real test count

- `Makefile` and `docs/JUDGE_QA.md` said 415 tests; `README.md` said 436. The
  suite is **455** tests (436 + the 19 in `tests/test_v64.py`), and all three
  now say so.

### Minor items

- `metrics.headline`: `1 of 1 has`, `1 of 2 has` — the verb follows the count.
- `web.py` `/health`: a `report.json` missing at request time answers `503`
  with `{"ok": false, "report": "missing"}`, not `{"ok": true}`.
- `format.token_amount`: a 0.4-token wallet balance prints `0.4 tokens`, not
  `0 tokens`; millions print `1.24M`.
- The card footer discloses the minimum bar width: bars are scaled to the widest
  reported TVL, and the thinnest depth bar is drawn at the chart's minimum, so a
  very small bar is not to scale.
- `pipeline.token_from_mint`: decimals are validated (`0 <= decimals <= 18`)
  **before** deciding whether to ask the router, so an out-of-range indexer
  value (25) no longer skips the second opinion and then loses the ladder.

## 0.6.3 — 2026-12-06 (the v6.3 fix list: eight repair groups)

The review is `0-soundings-v63-fixlist.md`; every item below is one of its
groups V0–V8, each pinned by a test in `tests/test_v63.py`, and the item-by-item
answer is `AUDIT_UPGRADE_95.md` 附录 E. Deployment, re-capture of the online
screenshots and the re-recorded video are the operator's step, not this tree's.

### V0 — the old threshold wording is gone from the produced artefacts

- `scripts/render_assets.py` draws `depth at a price impact of ≤5%`, not a
  percentage drop, on the card and the ladder panel; the drawn card now applies
  the report's own `≤`/`≥`/`~` to the percentage column and marks a total that
  includes a floor with `§`. `docs/assets/card.png`, `ladder.png` and `desk.png`
  are re-rendered from the 0.6.3 demo run.
- `tests/test_v63.py` scans the subtitle/card code, `docs/`, `demo_output/` and
  `live_output/` for `before a 5% drop`, `before −5` and `moves its price` and
  fails if any survives. The three browser captures (`live-desk.png`,
  `live-cards.png`, `live-scan.png`) are re-shot after the 0.6.3 deploy; nothing
  here fabricates a page image.

### V1 — the reported-vs-cash factor is computed from the snapshot

- "for STONK the two differ by a factor of sixty" was hard-coded: true of the
  recorded snapshot (65×), false of the live report beside it (1.85×). The
  sentence now picks the token with the widest reported ÷ cash ratio and prints
  its own factor (`65×`, `1.85×`, or two decimals below 2×).
- `*smallerthan` is `*smaller than*`.

### V2 — bound language and rounding

- `metrics._ratio_text()` rounds an upper bound **outward** (`≤22.9%` for
  22.843%), rounds a lower bound **down** (`≥22.8%`), says "about" for an
  estimate, and says `direction unknown (the printed X% could be above or below
  the truth)` where the two ends cancel — never `between X% and unknown`.
- `headline()` reads its `at least` / `about` / `only` word from the depth kinds
  **inside the ratio intersection**, so a lower-bound token outside the ratio
  can no longer make an exact sum say "at least"; a sum mixing a lower bound
  with an estimate says "about".
- `format.money_floor()` / `dollars_floor()` print `$0.4` (truncated) for a
  positive figure under one dollar instead of `<$1`, so "at least" stays true.
- The desk cell, the card and the findings all use `(direction unknown)`.

### V3 — a share over the pools read is not a floor

- The top-pool share prints `97.2% (pools read)` instead of `97.2% §`, and the
off-quote share says "the full-list share can be higher or lower — it is not a
floor". The `§` mark continues to mean a floor on **money** totals only, and the
legend explains the `(pools read)` wording.

### V4 — every desk cell with a number carries its record

- `pipeline._measure_token()` writes `flow.<token>.trades` and
  `flow.<token>.wallets` evidence rows (unit `trades` / `wallets`, with the pool
  count and the ceiling caveat in the note); the flow row cites them.
- The desk's **Fragility** cell cites the depth, volume and cash rows its two
  inputs are built from. A test walks every desk cell that contains a digit.

### V5 — an unknown aggregate is `null`, not `0`

- `Aggregate.total_off_quote_usd`, `total_basis_with_depth_usd` and
  `total_depth_on_cash_basis_usd` are `float | None`; an empty off-quote sample
  or an empty ratio intersection serialises as `null`, and the one `> 0` guard
  that read them is `(value or 0) > 0`.

### V6 — name the reason a depth is missing; label the card's denominator

- `headline()` says "no router route at any rung" only when every token without
  a depth carries the `no usable quote rung` warning; otherwise it says "no
  exit-depth figure this run (see each token's warnings)".
- The card's subtitle is `reported TVL (dark) vs. depth at a price impact of
  ≤X% (light)`; the percentage column is labelled `cash basis` and defined as
  depth ÷ cash-quoted TVL.
- A card total that includes a floor carries `§`, and the footer's `§`
  definition says "or a total that includes a floor".

### V7 — documents, README, format edges

- `docs/METHOD.md`: §9 says the one shape assumption is the below-ladder
  estimate (`~`, capped at the smallest measured quote); §6 adds that a wallet
  sum over a pool list not read to its end is over the pools read and is neither
  a ceiling nor a floor; §4 uses `(direction unknown)`.
- `docs/DEPLOY.md`: the deploy-time command writes `live_output/`, and
  `demo_output/` holds only the deterministic `./run.sh demo` output; the
  post-deploy health example reads `"version": "0.6.3"`.
- `docs/JUDGE_QA.md`: the page-citation example follows the 0.6.3 live run
  (STONK pages 1–2 at 200, page 3 at 429).
- `README.md`: absorb **$2,060–$4,400** (the desk's own numbers); "one small
  process — no database, no login" instead of "no server to fall asleep".
- `metrics.desk_note()` calls a measured `$0` depth what it is: "$0 of exit
  depth in this snapshot (a measured zero)".
- `format.size_key()` keeps ten decimals, so two sizes that differ in the ninth
  get different evidence keys; recorded fixture names (whole dollars) are
  unchanged.

### V8 — the self-score trail is out of the public surface

- `README.md`, `CHANGELOG.md` and `AUDIT_UPGRADE_95.md` carry no review score or
  score delta, and the README no longer links the audit: it stays in the tree for
  internal handover, and 附录 E answers v6.3 item by item without a score.

### Verification

- `python3 -m unittest discover -s tests -t .` — **436 tests**, all passing;
  `coverage --source=soundings` **92%** (3,017 statements, 228 missed).
- `./run.sh demo` twice → byte-identical: `report.md`
  `b000e22366cc05ff6c95c257c9c77184`, `report.json`
  `2139132dd7a9dff231b8559db9572ec2`, `card.svg`
  `e09317b8f439fa7e664fa661f16b3306`.
- `python3 -m soundings scan --live --out live_output` — real run at
  `2026-12-06T12:40:51Z` (STONK reported $3.16M / cash $1.60M → the sentence
  reads `1.97×`; STONK page 3 and ANT page 2 answered 429, so both are floors),
  and `diff demo_output/report.json live_output/report.json` prints its table.
- Not in this tree: deploying 0.6.3, re-capturing `docs/assets/live-desk.png` /
  `live-cards.png` from the new page and re-running the video script (`@edu`).

## 0.6.2 — 2026-12-06 (the v6.1 review: six repair groups H1–H6)

The review is `0-soundings-v62-fixlist.md`; every item below is one of its six
groups H1–H6, each pinned by a test in `tests/test_v62.py`, and the item-by-item
answer is `AUDIT_UPGRADE_95.md` 附录 D.

### H1 — every bound carries its direction; the desk ranks one kind of thing

- `format.money_floor()` / `dollars_floor()` added beside `pct_floor()`: every
  `≥` figure is truncated away from the value it bounds, every `≤` figure is
  rounded outward. Used by the desk table, the token sections, the findings, the
  SVG card and the dashboard cards.
- A wallet sum over a pool list that was **not read to its end** is no longer
  called a ceiling: the Flow section names those tokens and says the counts are
  over the pools read, and that trades/volume per wallet are not bounds either.
- `aggregate()` picks a representative depth only for an **odd** sample; an even
  sample's median is the average of two tokens, so it no longer borrows one
  token's brackets or largest safe rung — the headline and findings describe the
  kinds present instead.
- A floor denominator on one token and a lower-bound/estimated depth on another
  make the summed desk ratio `unknown-direction` ("between X% and unknown"), not
  an upper bound; `leaves` ("at least"/"about"/"only") follows the kinds inside
  the ratio.
- The multi-token headline only says "interpolated between measured quotes" when
  every depth in the sample is one.

### H2 — completeness travels by quantity: reserve, volume, pages

- Pools with the cash asset on the **base** side count as cash-quoted, and the
  ledger note says so.
- `off_quote_usd` is `float | None`; an unread cash basis gives `null` instead of
  `$0`, and the `‡` mark is omitted.
- The "every pool reports $0" warning now requires every pool to have answered.
- `TokenReport.reserve_partial` / `volume_partial` split the old flag: a missing
  volume no longer turns a complete TVL into a floor; `liquidity_partial` remains
  `reserve_partial or not pools_complete` for the yield direction.
- Churn, top-pool share, the off-quote share and the SVG card carry the `§` of
  the figure behind them; the desk note says fragility is a ranking whose inputs
  may be floors.
- Coingecko answering `200` with an empty pool list falls back to GeckoTerminal
  and keeps its own evidence row.
- A position past the top rung is `≈` (an extrapolation), not `≥`: the router's
  curve is not monotone, so a bigger sale is not proven to cost more.

### H3 — mint identity and precision

- Unknown `decimals` stays `None`: the ladder is skipped with a warning instead
  of quoting in a guessed unit.
- Jupiter's token search must return the row for the requested mint.
- `--symbol X --mint <X's mint>` measures one token; the run reports
  `N duplicate token input(s) removed`.
- `--position` and `--target` reject `NaN`/`inf`.
- HTTP 200 with an empty JSON-RPC `result` is a failed read; a missing `decimals`
  falls back to `uiAmount`.

### H4 — display values bound to the ledger and to the run's interval

- `_money_cell()` prints `n/a` for a key with no ledger row.
- The Provenance preamble describes what is actually cited; every Flow row cites
  the volume, pool and supply rows it divides.
- "same snapshot" is gone: the market context names the run's request interval.
- The universe evidence key names the page that answered; `_resolve_mints` writes
  a ledger row for every branch (desk, indexer, Jupiter search, unknown).

### H5 — the outward artefacts

- `0.6.2`; `/health` returns `{"ok":true,"version":"0.6.2"}`.
- The demo video's 0:41 line is "A $2,060 sale is where the router's price impact
  reaches 5%", and its −5% wording is gone; the video is regenerated from the
  0.6.2 outputs (the live-page screenshot awaits a 0.6.2 deployment).
- README: `≤4.8%`, `98.5%`, the 0.6.2 live run (2026-12-06 11:47Z), page 2 of
  STONK's and page 2 of ANT's lists.

### H6 — documentation and the failure summary

- JUDGE_QA (offline/`--live` split, no "no estimated substitutes" claim), METHOD
  (the inverse function, §4 `unknown-direction`), `depth.py` (the estimate
  branch; a flat interval no longer raises), `curve_notes` wording,
  report "How it is measured" point 4, and Fresh launches (generated from the
  snapshot: 6 of 20 under $1,000, smallest $5).
- The missing-depth summary names the dominant failure: `8 of 8 rungs asked
  failed — {... "NO_ROUTES_FOUND"} (HTTP 400)`.
- `size_key()` keeps eight decimals (no collision at 100.00001/100.00002) while
  recorded fixture names still match; `md()` escapes `<` and `>`.

## 0.6.1 — 2026-12-06 (the v6 blind review: six repair groups)

The review is `0-soundings-v61-fixlist.md`; every item below is one of its six
groups G1–G6, each pinned by a test in `tests/test_v61.py`, and the item-by-item
answer is `AUDIT_UPGRADE_95.md` 附录 C.

### G1 — an interpolated crossing is not a measurement

- `depth_at()` returns `kind="interpolated"` for a bracketed crossing: the size
  was computed between two quotes, so it is no longer labelled `measured`
  (`report.json` used to say `depth.method="measured"` beside a note that said
  "log-log interpolation between measured quotes").
- `Depth.describe()` names both bracketing quotes and says the size itself was
  not quoted.
- `Depth.measured_safe_usd` / `measured_safe_impact` / `next_rung_usd` /
  `next_rung_impact` carry the largest sale the router **did** quote inside the
  target and the first rung past it. The desk table has a "Where each
  interpolated depth sits" table and every token section repeats the line; the
  headline prints the largest quoted sale for a single token.
- The headline says "a price impact of ≤5% (interpolated between measured
  quotes; the largest sale actually quoted inside the target is $X)" — never
  "at a measured price impact of ≤5%".

### G2 — a missing measurement is `null`, never 0

- `aggregate()` returns `None` for every total and median with no sample
  (`median_depth_usd`, `median_depth_yield`, `median_churn`,
  `depth_to_cash_yield`, `total_*`, `total_basis_including_unmeasured_usd`) and
  records `median_depth_samples` / `median_depth_yield_samples` /
  `median_churn_samples`. `Aggregate.to_dict()` writes JSON `null`.
- The SVG card prints `n/a` and a `§` for an unknown TVL and "of an unknown
  reported TVL (not zero)" for the total; a sum containing an interpolated or
  estimated depth is marked `~`, never `≥`.
- A depth-yield ratio with a floor denominator **and** a lower-bound or
  estimated numerator is `unknown-direction`: the report says "between X% and
  unknown" instead of claiming an upper bound.
- The Provenance preamble says what it does: headline figures and measurement
  cells carry a reference; ratios, churn, fragility and flow aggregates are
  derived and their inputs are listed.

### G3 — every successful pool page is evidence, and a repeated pool counts once

- Each successful page of a token's pool list gets an evidence row
  (`pools.<token>.p1`, `.p2`, …) and the token's pool row lists every page it
  read with its citation.
- Pool rows are de-duplicated by `(source, pool_address)` across pages; the
  duplicate count is recorded in the note and as a warning.
- The front-page fallback also accepts a pool where the token is the **quote**
  side (the reserve is the sum of both sides), and the note says so.
- A `/price/v3` row without a usable price is described as exactly that, not as
  "had no row".

### G4 — Solana quantities and RPC errors

- `_parse_supply`, `_parse_largest` and `_parse_owned` read `amount`/`decimals`
  first and fall back to `uiAmount`; an unknown quantity is `None`, never
  `0.0`. One unknown account makes an owner's balance unknown.
- A JSON-RPC `error` delivered with HTTP 200 sets `status=0` and records the
  error, so `verify` exits non-zero and the provenance row is not "200 ok".

### G5 — the size sent is the size labelled

- `Jupiter.quote()` refuses a rung that is less than one token (`amount == 0`)
  and, when the integer amount sent is off by more than 1% from the dollars
  requested, labels the quote with the size actually sent plus a note
  ("requested $200.00, sent 1 token(s) = $300.00 at the price used").
- Evidence keys use `size_key()` (`100.1` and `100.9` no longer collide, and
  `1,000,000` is not `1e+06`).
- One token whose every rung is unusable (`NoQuote`) now has `depth=None` and a
  warning; the rest of the desk still renders.

### G6 — the sentence follows the number

- Churn wording is three-tier: "thousands of times", "hundreds of times", or
  the actual multiple ("26× its own depth per day").
- The desk note is generated from the snapshot (`volume_24h_usd == 0` reads "no
  24h volume in this snapshot; …"), not fixed in advance.
- `pct_ceil()` rounds an upper bound outward: `0.228286` prints `≤22.9%`.
- `md()` escapes `|`, newlines, `[` and `]` in every table and list
  interpolation, so a symbol or route label from an indexer cannot break a
  table.
- Findings keep the depth and yield markers (`~`, `≥`, `at most`, and
  `(direction unknown)` where the ratio has no direction).

## 0.6.0 — 2026-12-06 (the v5 review: six repair groups)

The review is `0-REPORT-v5-review.md`; every item below is one of its six repair
groups, and each has a test in `tests/test_v6.py`. The mapping with evidence is
in `AUDIT_UPGRADE_95.md` 附录 B.

### 1. Provenance attribution and pagination failures

- Every pool-list row cites the request that actually answered it: a
  GeckoTerminal list is no longer recorded under a Coingecko key or a Coingecko
  status, and the two sources cannot overwrite each other's row (a live run with
  Coingecko `401` and GeckoTerminal `429` for the same token used to raise
  `DuplicateEvidence` and end the run).
- A continuation page that fails (`429`, timeout, `not recorded`) is its own
  ledger row — `STONK pool list, page 2 (geckoterminal)` — and appears in
  `§Gaps and refusals` with its status, instead of surviving only inside a note.
- Every provenance row now carries its fetch timestamp.

### 2. Measured / estimated / missing made consistent

- When no pool in a token's complete list reports a reserve, TVL is **unknown**
  (`n/a`), not `$0`, and the false sentence "the indexer lists this token's pools
  at $0 reserve" is gone. A genuine `0.0` reserve is still a measurement.
- A wallet with a balance but no price is rendered even when the ladder was
  skipped ("holds N tokens, dollar value n/a"), and a balance with no usable cost
  prints `n/a`, never `0 bps`.
- `Depth(method="measured")` refuses to exist without both bracketing quotes, so
  `bounded` can no longer be a claim without evidence.
- The SVG card marks `≥` / `~` on lower bounds and estimates and no longer signs
  itself "measured, not modelled".
- Headline median, per-wallet volume and every provenance value go through the
  shared formatter: `<$1` and `1e-06`, never a false `$0` or `0.0000`.

### 3. Price impact is not a price drop

- The headline, table header, findings, card, limitations and submission say
  "at a measured price impact of ≤X%" — never "before a X% drop". `amm.py` now
  defines impact the same way Jupiter does (the execution price's shortfall
  against the mid price), so its ceiling (2.6% of a balanced pool's TVL at 5%)
  no longer contradicts the yields the report measures (2.2% for Solve).

### 4. First crossing, position past the ladder, web plumbing

- `depth_at` scans **every** bracketing interval and keeps the largest safe sale
  (a non-monotone ladder no longer returns `$50` when `$1,000` was measured at
  2% impact). A larger measured sale that stayed inside the target makes the
  answer an explicit lower bound.
- A `--position` larger than the largest quote prints `≥9,674 bps (beyond the
  ladder)`, not an exact figure from the top rung.
- A dashboard scan links the JSON of the mint it measured (`/api/scan?mint=…`),
  `Retry-After` on a 429 is the real time left in the hour, and an HTTP 200 whose
  body is not the expected JSON becomes a recorded failed read instead of a
  `ValueError` traceback.

### 5. Lower bounds, missing values, missing pages

- A depth yield whose denominator is a floor is printed `≤` (the true TVL is at
  least the sum read), and METHOD §4 now states the direction correctly. The
  headline says "at most" for that ratio and explains why.
- A single-token report with a lower-bound depth says "at least", not "only".
- A cross-pool unique-wallet or trade count with one silent pool is `None` with a
  note, not a shorter sum presented as a ceiling.
- Four full pages are reported as "whether the list ends there was not
  established", never "the list continues".
- `diff` refuses two reports measured at different thresholds (unless
  `--allow-different-targets`), and says when it fell back from mint to symbol or
  refused an ambiguous symbol.

### 6. Threshold precision and copy

- Every threshold display keeps the digits it was given: `--target 2.5` prints
  `2.5%`, `--target 0.3` prints `0.3%`, including the dashboard card.
- `report.py` reads `report.target_impact` in the findings; "every pool the
  indexer will serve", the unused `/tokens/{address}` endpoint and the word
  "bound" are gone from the report and the submission.
- README, METHOD and the submission agree with the flow table on STONK
  (97.2% in one pool; 98.4% off-quote), call `getTokenSupply` what it is (total
  supply, not a float), and explain the desk ratio's real formula
  (`depth_to_cash_yield` = Σ depth ÷ Σ cash TVL, not volume-weighted).
- `--strict` exits 3 on a report with no tokens; `DEPLOY.md` overwrites
  `X-Forwarded-For`/`X-Real-IP` so the per-visitor rate limit cannot be spoofed.

Tests 305 → 354; coverage 91% → 92%; `live_output/` regenerated with 0.6.0
(real page-2/page-3 `429`s recorded per page).

## 0.5.0 — 2026-12-06 (the third blind review: five repair groups)

Every item below is one numbered deduction in the third blind review
(`0-out3.md`). The full mapping, with evidence, is in `AUDIT_UPGRADE_95.md` §11;
each item has a test in `tests/test_v5.py`.

### C. Execution & honesty

- **① missing pool fields are no longer summed as zero.** A pool with no
  `reserve_in_usd` or no 24h volume keeps that field missing; the total is the
  sum of the pools that answered, is marked `§` in the table, carries a `floor:`
  note in the evidence, and is named as a floor in the headline. A pool list
  where *no* pool reported volume reports `n/a`, not `0`.
- **② a wallet with no price is no longer valued at $0.** The browser balance is
  reported in tokens, `usd_value`, `cost_bps` and `share_of_depth` are `n/a`, and
  the line says "not zero".
- **③ weighted depth yield uses one token set top and bottom.** Numerator,
  denominator and the count printed beside the ratio all come from the tokens
  where *both* the cash TVL and the depth were read. The headline states the two
  coverages separately ("N of M have a readable cash-quoted TVL … K of M have an
  exit-depth figure … across the J where both were read …").
- **④ a non-empty first page is no longer "complete".** Pool lists are read page
  by page (20 a page, up to four pages); `pools_complete` is set only when a short
  page ends the list. A list that could not be read to its end is `pools_partial`,
  its sums are floors, and the "whole pool footprint" copy is gone from the
  submission and the README.
- **⑤ depth yield is no longer capped at 100%.** README §10 and the code now say
  the same thing: a ratio above 100% is the sign of partial indexer coverage.
- **⑥ the participant bound was the wrong way round.** Summing unique wallets
  across pools over-counts, so the figure is a **ceiling** on distinct
  participants (the per-wallet ratios are floors). Corrected in the report,
  METHOD and README.
- **⑦ depth outside the ladder is labelled for what it is.** `≥` (lower bound:
  the largest quote was still inside the target) or `~` (estimate from the
  smallest quote's own curve), never "a bound" for both. The headline and the
  card carry the same distinction.
- **⑩ the rate limit keys on the visitor, not the proxy.** `CF-Connecting-IP`,
  then `X-Real-IP`, then the first `X-Forwarded-For` hop, then the socket.
- **⑪ / ⑫ `--target` copy and table cells.** No literal "5%" survives a
  `--target 2` run (table header, headline, card footer, limitations), and every
  table cell goes through `money()`, so `$0.0004` reads `<$1`, not `$0`.

### B. Coingecko at work

- **⑧ the advertised-but-unused per-token snapshot endpoint is deleted** from the
  provider and the README; every endpoint in the README is one the pipeline calls.
- **⑨ Coingecko is asked first with or without a key.** The token pool list now
  tries Coingecko before GeckoTerminal in every mode, records the `401` when there
  is no key, and says in the warning which source was used instead.
- **⑬ supply's actual job is stated.** `getTokenSupply` feeds the `TVL / float
  value` figure only; the README/METHOD/CHANGELOG no longer claim it feeds the
  per-wallet numbers.

### A. Usefulness

- **⑭ `soundings diff` matches tokens by mint.** Two tokens with one ticker no
  longer have their depths compared to each other; duplicated labels show a mint
  prefix and the JSON says `"matched_on": "mint"`.

### Tests

- **267 → 305 tests**, all offline; `tests/test_v5.py` adds 38 checks that map
  one-to-one onto the review's items.

## 0.4.0 — 2026-12-06 (the v4 review round)

Everything below is a review-driven change; each item has a test in
`tests/test_regressions_95.py` unless noted.

### Honesty of degraded runs

- **S-P2-18 closed.** When a token's own pool list cannot be read (429, timeout,
  or no recording), its reported TVL, cash-quoted TVL, volume and depth yield are
  now `n/a`, not a partial sum and never `$0`. A pool sighted on the front page is
  evidence that a pool exists, not a measurement of the token's liquidity.
- The liquidity, cash, volume and pool evidence entries now carry the **actual
  request status** instead of a hard-coded `200`. A sampled pool is cited as a
  `429`/`-2`, not as an `ok`.
- Jupiter's own quote-side liquidity is kept in a separate field
  (`router_liquidity_usd`) and never fills the "reported TVL" column.
- The headline has explicit states for: nothing measurable, no readable cash
  basis, a near-empty pool, and a single-token scan (grammar included). It never
  prints "$0 in all" for a failed read.
- `money()` prints `<$1` for a real sub-dollar value instead of rounding it to
  `$0`.

### Accuracy and coverage

- Self-quoted pools (base mint == quote mint) are excluded from all liquidity
  sums, as the method always said they were.
- A rung whose impact rounds to `0.0` no longer breaks the log-log
  interpolation; the estimate is floored and bounded by the upper rung.
- Flow table added: trades, unique wallets, trades/wallet, volume/wallet, top-pool
  share, TVL/float value. The pool parser now keeps 24h buy+sell counts.
- `getTokenSupply` is actually used for the `TVL / float value` figure, instead of
  being fetched and ignored. (It does **not** feed the per-wallet figures — those
  are trades and wallets from the pools themselves; v5 corrected this line.)
- Market context from Coingecko `/coins/markets`: SOL and BTC price and 24h change,
  cited, with the point that every SOL-quoted exit is also a position on SOL.
- `--target PERCENT`: the 5% threshold is a published policy, now switchable.
- `--position USD`: prices one specific exit size against every ladder.
- `soundings diff A.json B.json`: per-token depth change between snapshots
  (table or `--json`), the roadmap's daily-delta feature without a database.
- `--strict`: exit `3` when a run is degraded, so automation can tell without a
  live scan failing on a public 429.
- Coingecko market-context request added to `verify`.
- With a `COINGECKO_API_KEY`, per-token pool lists now come from Coingecko's
  `/onchain/networks/solana/tokens/{mint}/pools` first, with GeckoTerminal as
  the labelled fallback — the README's "sponsor first" claim is now true for
  every pool number, not only the universe.

### Politeness and operations

- Per-source request spacing in the live transport (2.6 s Coingecko/GT, 0.35 s
  Jupiter, 0.5 s RPC), configurable with `SOUNDINGS_PAUSE_SCALE`. `429` +
  `Retry-After` is honoured, capped at 8 s.
- Dashboard: scan cache (5 minutes), per-client rate limit (12/hour), `Retry-After`
  on refusal, `$PORT`/`SOUNDINGS_PORT`, and `SOUNDINGS_BASE_PATH`/`--base-path`
  for a reverse-proxied deployment.
- Dashboard: snapshot age ("recorded 4.0 days ago"), an explicit "not today's
  market" chip for offline mode, per-card evidence tables with source links, and
  a footer that links Coingecko, GeckoTerminal, Jupiter and Solana RPC.
- `report.md` gained a **Gaps and refusals** section explaining every `n/a`.

### Presentation

- Real browser screenshots of the reference deployment replace the drawn
  terminal image in the README (`docs/assets/live-*.png`).
- `docs/METHOD.md`, `docs/JUDGE_QA.md`, `docs/DEPLOY.md` added; submission copy
  updated with the live URL and the new numbers.
- README rewritten around the judge path, with the v4 review table and the exact
  commands to reproduce each claim.

### Tests and CI

- 209 → 267 tests. New file `test_regressions_95.py` (49 tests) covers the items
  above; `test_repo.py` now checks the attribution links and the documented test
  count.
- CI runs the suite on Python **3.10 and 3.12**, plus `compileall`, the double
  demo run and the committed-output check.
- `make package` now builds `downloads/soundings-v95.tar.gz` from this directory
  (it used to point at the old `hackathon-proto-d` path).

## 0.3.0 — 2026-12-03 (round-3 review)

- S-P1-10: headline no longer substitutes reported TVL for a missing cash figure.
- S-P1-11: README commands are root-relative; `test_repo.py` added.
- S-P1-12: offline `--mint` with no recording exits `2` instead of an empty report.
- S-P2-13: CI added (suite + determinism + committed output).
- Plain MIT `LICENSE`; attribution moved to the README.
- `docs/assets/desk.png` says on its face that it is drawn, not captured.

## 0.2.0 — 2026-12-03

- Any-mint scan (`--mint`) and wallet sizing (`--wallet`); dashboard mint box.
- Price fallback chain: `/price/v3` → indexer → token search → pools.
- Missing token pools no longer crash the report (`KeyError: cash.stonk`).
- 145 → 187 tests.

## 0.1.0 — 2026-12-03

- First working measurement: Coingecko pools/GeckoTerminal fallback, Jupiter
  ladder, depth interpolation, Markdown/JSON/SVG outputs, evidence ledger.
