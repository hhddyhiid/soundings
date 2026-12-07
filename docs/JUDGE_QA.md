# Judge Q&A — five questions, answered with the tool itself

Every answer below is a command you can run from the repository root, or a link
to the number in the committed report. Every offline command runs with no key
and no network; the four `--live` commands below are the exceptions and say so.

## 1. "Is this just a chart of TVL?"

No — TVL is the number the report argues *against*. The measurement is a router
quote ladder: what selling $1,000 … $3,000,000 would actually return right now.

```bash
./run.sh
sed -n '/What each token actually absorbs/,/Fresh launches/p' demo_output/report.md
```

The ladder for Buffett is $1,000 → 3.21%, $3,000 → 6.30%, $10,000 → 16.04%,
$100,000 → 64.15%. The report turns that into "a price impact of ≤5% is crossed at
$2,060, interpolated between the $1,000 and $3,000 quotes" — with the largest sale
the router actually quoted inside the target ($1,000) printed beside it — and sets
it against its $117,588 TVL and $20.12M daily volume.

## 2. "How do I know Coingecko data is core, not decoration?"

Coingecko supplies the pool universe, the new-pool feed, the market context and
each token's own pool list (read page by page); with an Analyst key it is the
primary source for all of it. Without one, the onchain endpoints still answer, and
the code still asks Coingecko first — the recorded snapshot carries their real
`401`, and every live run records the status it got before falling back.

```bash
python3 -m soundings verify --live   # prints what each endpoint answers now
grep -n "coingecko" demo_output/report.md | head
```

Every figure that came from Coingecko is labelled `coingecko` in the provenance
table, and the dashboard footer links to <https://www.coingecko.com/en/api>.

## 3. "What happens when an API is down or throttled?"

A refusal is evidence, never a zero. Remove one token's pool recording and rerun:

```bash
cp -r fixtures/recorded /tmp/fx && rm /tmp/fx/gt.token_pools.stonk.json
python3 -m soundings demo --fixtures /tmp/fx --out /tmp/out
```

The headline becomes "4 of 5 tokens have a readable cash-quoted TVL — $6,177,001 in all —
and 5 of 5 have an exit-depth figure; across the 4 where both were read …" and closes
with "The cash-quoted TVL of STONK could not be read this run, so it is excluded from
the cash total, not filled in."
STONK's TVL and volume are `n/a` with the failed request cited; its exit depth is
still measured and shown. The §Gaps section names the request and what it means.

The other direction is pinned too: a list that *is* read to its end and holds no
pool quoted in SOL/USDC/USDT is a measured `$0` — the cash cell prints `$0`, the
whole reported TVL is marked off-quote (`‡`), and the note says "a measured zero,
not a missing read". "The read failed" and "the answer is zero" are not the same
sentence, and the tool prints the one the data supports.

The same holds live: when GeckoTerminal answered `429` for a token's pool list on
2026-12-07, the report printed `n/a`, not `$0`, and a test
(`test_one_429_token_is_excluded_from_the_cash_total`) pins it. A continuation
page that fails is its own row in §Gaps, and every page that *succeeds* is its own
row too — the 0.6.10 live run records ANT's pages 1 and 2 (200, 20 pools each) in
the provenance table and `pools.ant.p3` (429) in §Gaps, and the token's pool row
cites every page it read. STONK's page 2 answered `429` in the same run, so its
TVL and volume are floors (`§`) while the depth it did measure stays on the desk.

## 4. "Is the measurement honest about its own uncertainty?"

- The target is a policy: `--target 2` re-computes the whole desk at 2%, from the
  same ladder. `--target 5` is the default, not a hidden assumption.
- A depth inside the ladder is **interpolated** between the two quotes that bracket
  the target, and the report says so: the size itself was not quoted, and the
  largest sale the router did quote inside the target is printed next to it.  The
  headline, the token heading and the median sentence call that size an
  **estimated** figure, not an amount that could be sold.
- A depth yield is given a direction only when its two ends support one.  A floor
  denominator makes the ratio `≤` only over a **measured** depth; over the
  interpolated depth the desk actually prints, the cell says
  `(direction unknown)` — the denominator error pushes the true ratio down while the
  interpolation can sit either side of the printed size, so the report does not
  claim which side of it the truth is on.
- A depth outside the ladder is labelled for what it is: a lower bound (`≥`, a
  measured sale was still inside the target) or an estimate (`~`, scaled from the
  smallest quote), and the table marks either with `†`. Never a bare number.
- The full ladder is published, so a reader can apply any threshold by hand.
- The report states that a quote is not a fill, that one route per size is one
  ladder's estimate, not a bound in either direction, and that indexer coverage
  can be partial.
- A missing number is `n/a`. No gap is filled silently: a depth that is not a
  measured crossing is printed with the mark its kind carries — `≥` for a lower
  bound, `~` for an estimate, and "interpolated between measured quotes" for a
  crossing between two quotes. The tests walk the
  Markdown to check that every `[En]` resolves to a ledger entry.

## 5. "Would I actually use this before a trade?"

Two commands answer the question a position-holder has:

```bash
python3 -m soundings scan --live --position 50000
python3 -m soundings scan --live --wallet <your Solana address>
```

The first prices a $50,000 exit against every ladder — bps of cost and the share
of the exit depth it uses. The second reads your actual token balance on-chain
and does the same for your position. Both are read-only; nothing is signed.

For a token that is not on the desk, paste its mint into the box at
<https://check.amerb.com/soundings/> or run:

```bash
python3 -m soundings scan --live --mint <any SPL mint>
```

## Bonus: "Why should I trust the tests?"

```bash
python3 -m unittest discover -s tests -v
```

590 tests, no network, about twenty seconds. They include the review's own
reproduction commands: a removed pool fixture, a 429 on a token's pool list, a
zero-impact rung, a rate-limited scan box, a position larger than the ladder, and
a byte-for-byte determinism check that CI runs twice.
