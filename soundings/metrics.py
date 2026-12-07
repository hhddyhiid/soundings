"""The numbers the report actually argues about.

depth_yield  -- how much of the reported liquidity can actually leave at -5%
churn        -- daily volume divided by that exit capacity: how many times
                the pool's entire exit door is walked through per day
fragility    -- a deliberately simple, documented ranking score (0-100)
flow         -- trades and unique wallets behind the 24h volume, so "volume"
                can be read as flow rather than as independent demand

Two rules run through every function here:

1. A total is only ever summed over tokens that were actually measured.
   Reported TVL is never substituted for a missing cash-quoted figure, because
   "TVL is not exit liquidity" is the whole argument the report makes.
2. A missing measurement is ``None``, never ``0.0``.  A token whose pool list
   answered 429 is not a token that holds nothing (S-P2-18); it is a token this
   run could not measure, and the headline counts it that way.
"""

from __future__ import annotations

import math
from statistics import median

from .format import dollars, dollars_floor, money, pct, pct_ceil, pct_floor, target_pct
from .models import Aggregate, TokenReport

#: A pool whose 5% depth is a fifth of its reported liquidity is as good as
#: this market gets; below that, the "liquidity" is mostly a headline.
YIELD_REFERENCE = 0.20


def depth_yield(depth_usd: float | None, reported_usd: float | None) -> float | None:
    """Exit depth as a share of the liquidity the indexer claims for the token.

    Deliberately **not capped at 100%**.  A router can route through pools the
    indexer's snapshot does not cover (or prices differently), so a measured
    depth above the indexed TVL is a diagnostic — it says the indexer's
    coverage is partial — and printing "100%" would hide it.  README §10 says
    the same in words; this comment is the code half of that promise.
    """
    if depth_usd is None or not reported_usd or reported_usd <= 0:
        return None
    return max(0.0, depth_usd / reported_usd)


def churn(volume_24h_usd: float | None, depth_usd: float | None) -> float | None:
    if volume_24h_usd is None or not depth_usd or depth_usd <= 0:
        return None
    return max(0.0, volume_24h_usd / depth_usd)


def fragility(churn_value: float | None, yield_value: float | None) -> float | None:
    """0 = deep relative to its volume; 100 = a revolving door.

    Two transparent factors, no fitted coefficients:
      churn factor  = min(1, log10(1+churn)/3)   (churn of 1,000 saturates)
      yield factor  = max(0, 1 - yield/0.20)
    The score is 60% churn, 40% yield penalty.  It ranks, it does not predict.
    """
    if churn_value is None or yield_value is None:
        return None
    churn_factor = min(1.0, math.log10(1.0 + max(churn_value, 0.0)) / 3.0)
    yield_factor = max(0.0, 1.0 - max(yield_value, 0.0) / YIELD_REFERENCE)
    return round(100.0 * (0.6 * churn_factor + 0.4 * yield_factor), 1)


def impact_at_reference_bps(report: TokenReport, reference_usd: float = 10_000.0) -> float | None:
    from .depth import impact_at

    impact = impact_at(report.quotes, reference_usd)
    return None if impact is None else round(impact * 10_000, 1)


def position_cost(report: TokenReport, position_usd: float | None) -> tuple[float | None, float | None, str | None]:
    """What one specific position would cost to exit, how much of the measured
    depth it would use, and whether the figure is exact.

    This is the question a treasury actually asks; the ladder only answers it
    for round numbers.  A position larger than the largest quote is priced at
    the top rung's cost, which is a *floor* (a bigger sale only costs more), so
    the third element is ``beyond-ladder`` and the renderer prints ``≥`` rather
    than presenting ``9,674 bps`` as an exact answer (v6, N2).
    """
    if not position_usd or position_usd <= 0 or not report.quotes:
        return None, None, None
    from .depth import cost_at, cost_is_beyond_ladder

    cost = cost_at(report.quotes, position_usd)
    beyond = cost_is_beyond_ladder(report.quotes, position_usd)
    share = None
    if report.depth and report.depth.depth_usd:
        share = position_usd / report.depth.depth_usd
    return (None if cost is None else round(cost * 10_000, 1)), share, \
        (None if cost is None else ("beyond-ladder" if beyond else "measured"))


def enrich(report: TokenReport, reference_usd: float = 10_000.0,
           position_usd: float | None = None) -> TokenReport:
    """Fill the derived fields on a token report in one place.

    ``depth_yield`` divides by the *measured* cash-quoted TVL only.  When that
    was not measurable this run, the ratio is unknown (``None`` -> "n/a" in the
    report) rather than computed against the reported TVL the report argues
    against; ``depth_share_of_reported`` is the explicitly-labelled ratio that
    does use reported TVL.
    """
    depth = report.depth.depth_usd if report.depth else None
    report.depth_yield = depth_yield(depth, report.cash_liquidity_usd)
    report.depth_yield_bound = _yield_bound(report)
    #: This ratio is explicitly "depth over reported TVL" — the comparison the
    #: report argues against — so it is computed whenever a reported figure
    #: exists, and labelled as such in the report.
    report.depth_share_of_reported = depth_yield(depth, report.reported_liquidity_usd)
    report.churn = churn(report.volume_24h_usd, depth)
    report.fragility = fragility(report.churn, report.depth_yield)
    report.impact_at_10k_bps = impact_at_reference_bps(report, reference_usd)
    if report.trades_24h is not None and report.unique_traders_24h:
        report.trades_per_trader = round(report.trades_24h / report.unique_traders_24h, 2)
        if report.volume_24h_usd is not None:
            #: Not rounded here: rounding $0.0001 to two decimals is how a real
            #: per-wallet volume became a printed "$0" (v6).  ``money()``
            #: decides how many digits a figure gets.
            report.volume_per_trader_usd = report.volume_24h_usd / report.unique_traders_24h
    if report.reported_liquidity_usd and report.price_usd and report.supply:
        #: getTokenSupply returns **total supply**, not a circulating float; the
        #: ratio is named after what it divides by.
        supply_value = report.price_usd * report.supply
        if supply_value > 0:
            report.liquidity_to_float = report.reported_liquidity_usd / supply_value
    report.position_usd = position_usd
    (report.position_cost_bps, report.position_share_of_depth,
     report.position_cost_kind) = position_cost(report, position_usd)
    report.desk_note = desk_note(report)
    return report


def depth_kinds(reports: list[TokenReport]) -> list[str]:
    """The distinct kinds of depth in the sample, in a stable order.

    A sentence about several tokens cannot borrow one token's brackets, and it
    must not call every figure "interpolated" when the sample contains a bound
    or an estimate (v6.2, H1).
    """
    order = ("measured", "interpolated", "lower-bound", "estimate")
    present = {getattr(r.depth, "kind", "measured") for r in reports if r.depth is not None}
    return [kind for kind in order if kind in present]


def desk_phrase(kinds: list[str]) -> str:
    """What the desk's depth figures *are*, from the kinds actually present."""
    kinds = set(kinds)
    has_estimate = "estimate" in kinds
    has_lower = "lower-bound" in kinds
    if has_estimate and has_lower:
        return "a lower bound where the desk is marked ≥ and estimated where it is marked ~"
    if has_estimate:
        return "estimated from each token's smallest quote where it is marked ~"
    if has_lower:
        return "a lower bound for the tokens marked ≥"
    #: v6.9 (U10): every figure in the sample is a measured crossing, so the
    #: desk phrase says that instead of calling all of them interpolations.
    if kinds and kinds <= {"measured"}:
        return "bracketed by measured quotes"
    return "interpolated between measured quotes"


def _yield_bound(report: TokenReport) -> str | None:
    """Which way ``depth_yield`` can be wrong.

    * ``upper`` — the cash-quoted TVL is a floor (`§`) **and** the depth is a
      measured size: the true denominator is at least the sum read, so the true
      ratio is at most the figure printed.
    * ``lower`` — the depth is a lower bound (the largest quoted sale was still
      inside the target), so the ratio is at least the figure printed.
    * ``estimate`` — the depth is scaled from the smallest quote's shape.
    * ``unknown-direction`` — a floor denominator together with a numerator that
      is not a measured size.  The denominator error pushes the true ratio down,
      but
      an interpolated crossing sits between two quotes and can be either side of
      the size it approximates, and a lower-bound/estimated depth pushes the
      other way — so nothing can be said about which side of the printed figure
      the truth is on.  One ``upper`` came from the denominator alone and made
      the headline say the true ratio "can only be lower", which the numerator
      contradicts (v6.1, G2; extended to ``interpolated`` in v6.6, Z3).
    * ``None`` — no bound at all: an interpolated numerator over a complete
      denominator.  It used to return ``"measured"``, which said the numerator
      was a measurement it never was, and disagreed with the same report's
      ``depth.kind`` (v6.7, W2).
    """
    if report.depth is None or report.depth_yield is None:
        return None
    kind = getattr(report.depth, "kind", "measured")
    if report.liquidity_partial:
        if kind in ("interpolated", "lower-bound", "estimate"):
            return "unknown-direction"
        return "upper"
    if kind == "lower-bound":
        return "lower"
    if kind == "estimate":
        return "estimate"
    if kind == "interpolated":
        #: v6.7 (W2): an interpolation on a complete denominator has no bound.
        return None
    return "measured"


def desk_note(report: TokenReport) -> str:
    """A sentence about this snapshot, generated from this snapshot.

    The desk used to carry a fixed note ("high volume, tiny reserve") that was
    printed beside a live run where Qern had ``volume_24h_usd = 0``: a label
    contradicting the number next to it (v6.1, G6).  Nothing here is authored
    in advance — every clause is read from the token report.
    """
    depth = report.depth.depth_usd if report.depth else None
    volume = report.volume_24h_usd
    if volume is None:
        return "24h volume was not reported for this token in this snapshot"
    if volume == 0:
        reserve = (f"reported reserve {money(report.reported_liquidity_usd)}"
                   if report.reported_liquidity_usd is not None
                   else "reported reserve unknown")
        return f"no 24h volume in this snapshot; {reserve}"
    if depth:
        return f"{money(volume)} traded in 24h against {money(depth)} of exit depth"
    if depth is not None:
        #: ``0`` is a measurement, not a gap: this token's pools were read and
        #: the router could move nothing inside the target.  Saying "no exit-depth
        #: figure" about a measured zero calls a fact a missing read (v6.3, V7).
        return (f"{money(volume)} traded in 24h against $0 of exit depth in this "
                f"snapshot (a measured zero)")
    return f"{money(volume)} traded in 24h; no exit-depth figure to set it against"


def depth_claim(depth, target: float) -> str:
    """The threshold sentence, with the evidence its figure actually has.

    An interpolated crossing was never quoted: the size itself was computed
    between two quotes that were.  So the sentence names the interpolation and
    prints the largest sale that *was* quoted inside the target, rather than
    calling the interpolated size a measured one (v6.1, G1).  ``None`` asks for
    the generic threshold only — used when the figure is a median of several
    tokens and no single token's brackets describe it (v6.2, H1).
    """
    impact = target_pct(target)
    if depth is None:
        return f"a price impact of ≤{impact} (interpolated between measured quotes)"
    kind = getattr(depth, "kind", "interpolated")
    safe = getattr(depth, "measured_safe_usd", None)
    if kind == "lower-bound":
        at = f" ({dollars_floor(safe)})" if safe is not None else ""
        return (f"a price impact of ≤{impact} at the largest quoted sale{at}, a lower "
                f"bound, not a measured crossing")
    if kind == "estimate":
        return (f"a price impact of ≤{impact} at an estimated size (scaled from the "
                f"smallest quote's curve, not a measurement)")
    if kind == "measured":
        return f"a price impact of ≤{impact} (bracketed by measured quotes)"
    text = f"a price impact of ≤{impact} (interpolated between measured quotes"
    if safe is not None:
        text += f"; the largest sale actually quoted inside the target is {dollars(safe)}"
    return text + ")"


def aggregate(reports: list[TokenReport], shallow_threshold: float = 10_000.0) -> Aggregate:
    measured = [r for r in reports if r.depth is not None]
    #: Tokens whose cash-quoted TVL was actually read.
    cash_measured = [r for r in reports if r.cash_liquidity_usd is not None]
    #: The strict intersection used for the volume-weighted yield: numerator and
    #: denominator must describe the same tokens, or the ratio reads as a share
    #: of a population it never covered.
    both = [r for r in cash_measured if r.depth is not None]
    unmeasured_cash = [r.token.symbol for r in reports if r.cash_liquidity_usd is None]
    unmeasured_liquidity = [r.token.symbol for r in reports if r.reported_liquidity_usd is None]
    depths = [r.depth.depth_usd for r in measured if r.depth]
    reported = [r.reported_liquidity_usd for r in reports if r.reported_liquidity_usd is not None]
    basis = [r.cash_liquidity_usd for r in cash_measured if r.cash_liquidity_usd is not None]
    #: Only measured off-quote shares are summed.  ``None`` means the cash basis
    #: could not be read, so the difference between reported and cash TVL was
    #: never computed; adding it as ``0.0`` would print a measured zero for an
    #: unread figure (v6.2, H2).
    off_quote = [r.off_quote_usd for r in reports if r.off_quote_usd is not None]
    yields = [r.depth_yield for r in reports if r.depth_yield is not None]
    churns = [r.churn for r in reports if r.churn is not None]
    #: v6.1 (G2): an empty sample is **unknown**, not a measured zero.  Every
    #: total below used to be ``sum([]) == 0``, which put "$0 reported liquidity"
    #: (and a 0.0 median) on a run that had read nothing at all.
    total_reported = math.fsum(reported) if reported else None
    total_basis = math.fsum(basis) if basis else None
    total_depth = math.fsum(depths) if depths else None
    #: Exit capacity and cash basis of the *same* tokens — the only pair a ratio
    #: may be computed from.  Both are ``None`` when that intersection is empty:
    #: ``sum([])`` is a zero the run never measured (v6.3, V5).
    depth_on_basis = (math.fsum(r.depth.depth_usd for r in both if r.depth) if both else None)
    basis_with_depth = (math.fsum(r.cash_liquidity_usd for r in both
                            if r.cash_liquidity_usd is not None) if both else None)
    basis_floor = [r.token.symbol for r in both if r.liquidity_partial]
    #: v6.7 (W4): the two floors a token can carry, tracked apart.  A complete
    #: volume beside a missing reserve field is not a volume floor, and the
    #: headline may not say it is.
    tvl_floor = [r.token.symbol for r in reports
                 if r.liquidity_partial and r.reported_liquidity_usd is not None]
    volume_floor = [r.token.symbol for r in reports
                    if r.volume_partial and r.volume_24h_usd is not None]
    #: v6.7 (W1): why each measured $0 is zero, from the token's own record.
    zero_cash = [r for r in reports if r.cash_liquidity_usd == 0.0]
    zero_reserve_cash = [r.token.symbol for r in zero_cash
                         if r.cash_zero_reason == "zero_reserve_cash_pool"]
    no_cash_pool = [r.token.symbol for r in zero_cash
                    if r.cash_zero_reason != "zero_reserve_cash_pool"]
    #: The desk ratio is Σ depth ÷ Σ cash TVL.  One floor denominator makes the
    #: ratio an upper bound *only while every depth in it is a measured size*;
    #: one lower-bound or estimated depth pushes the numerator the other way and
    #: cancels that direction.  The two need not sit on the same token — a floor
    #: on A and a lower bound on B make the desk ratio directionless — so the
    #: unknown-direction list is the whole intersection, not the overlap of the
    #: two conditions per token (v6.2, H1).
    both_kinds = {getattr(r.depth, "kind", "measured") for r in both}
    unknown_yield = ([r.token.symbol for r in both]
                     if (basis_floor and both_kinds & {"interpolated", "lower-bound",
                                                       "estimate"}) else [])
    #: The token at the median depth: a single-token sentence quotes *this*
    #: depth, with its brackets and its largest measured safe rung.  An even
    #: sample's median is an average of two tokens and belongs to neither, so
    #: no representative is chosen — the sentence then names what the sample's
    #: figures are instead of borrowing one token's brackets (v6.2, H1).
    ordered = sorted(measured, key=lambda r: r.depth.depth_usd) if measured else []
    representative = (ordered[len(ordered) // 2].depth
                      if ordered and len(ordered) % 2 == 1 else None)
    #: The kinds inside the ratio intersection: the summed numerator is "at
    #: least" only if a lower bound is in *that* sum, and the whole-desk list
    #: would let a token outside the ratio change the word (v6.3, V2).
    ratio_kinds = depth_kinds(both)
    #: v6.8 (S4): the kinds behind the **median**, read from the same sample the
    #: median is taken over.  A median of lower bounds is itself a lower bound;
    #: asking "is there an estimate anywhere on the desk" answered a different
    #: question and let a median of two bounds print as "an estimated".
    median_kinds = depth_kinds(measured)
    #: A missing depth has several causes and only one of them is the router.
    #: The headline may call it a missing route only when every token without a
    #: depth actually failed at the router (v6.3, V6).
    no_depth = [r for r in reports if r.depth is None]
    no_depth_all_router = bool(no_depth) and all(
        any("no usable quote rung" in warning for warning in r.warnings)
        for r in no_depth)
    unmeasured_part = [r.reported_liquidity_usd for r in reports if r.cash_liquidity_usd is None]
    total_basis_including: float | None
    #: v6.1 (G2): one token whose reported TVL is unknown makes this figure
    #: unknown too — it used to be filled with ``or 0.0``, i.e. a missing read
    #: silently shrank the total.
    if not reports or any(r.reported_liquidity_usd is None for r in reports):
        total_basis_including = None
    else:
        total_basis_including = (total_basis or 0.0) + math.fsum(
            value for value in unmeasured_part if value is not None)
    return Aggregate(
        count=len(measured),
        total_reported_liquidity_usd=total_reported,
        total_basis_liquidity_usd=total_basis,
        total_off_quote_usd=math.fsum(off_quote) if off_quote else None,
        total_depth_usd=total_depth,
        median_depth_usd=median(depths) if depths else None,
        median_depth_yield=median(yields) if yields else None,
        median_churn=median(churns) if churns else None,
        median_depth_samples=len(depths),
        median_depth_yield_samples=len(yields),
        median_churn_samples=len(churns),
        shallow_count=sum(1 for d in depths if d < shallow_threshold),
        depth_to_cash_yield=((depth_on_basis or 0.0) / basis_with_depth
                             if (basis_with_depth or 0.0) > 0 else None),
        tokens_total=len(reports),
        cash_measured_count=len(cash_measured),
        basis_with_depth_count=len(both),
        total_basis_with_depth_usd=basis_with_depth,
        basis_floor_symbols=basis_floor,
        yield_without_direction_symbols=unknown_yield,
        representative_depth=representative,
        depth_kinds=depth_kinds(measured),
        median_depth_kinds=median_kinds,
        ratio_depth_kinds=ratio_kinds,
        no_depth_all_router=no_depth_all_router,
        partial_liquidity_symbols=[r.token.symbol for r in reports
                                   if r.liquidity_partial and r.reported_liquidity_usd is not None],
        tvl_floor_symbols=tvl_floor,
        volume_floor_symbols=volume_floor,
        zero_reserve_cash_symbols=zero_reserve_cash,
        no_cash_pool_symbols=no_cash_pool,
        unknown_liquidity_symbols=[r.token.symbol for r in reports
                                   if r.liquidity_partial and r.reported_liquidity_usd is None],
        lower_bound_depth_symbols=[r.token.symbol for r in reports
                                   if r.depth is not None
                                   and getattr(r.depth, "kind", "measured") == "lower-bound"],
        estimated_depth_symbols=[r.token.symbol for r in reports
                                 if r.depth is not None
                                 and getattr(r.depth, "kind", "measured") == "estimate"],
        total_basis_including_unmeasured_usd=total_basis_including,
        total_depth_on_cash_basis_usd=depth_on_basis,
        unmeasured_cash_symbols=unmeasured_cash,
        unmeasured_liquidity_symbols=unmeasured_liquidity,
    )


def headline(agg: Aggregate, target: float) -> str:
    """One sentence a person would repeat, built only from measured values.

    Two coverages are always stated separately, because they are different
    populations: tokens with a **readable cash-quoted TVL**, and tokens with a
    **readable exit-depth figure**.  The ratio is computed on their intersection only,
    and the sentence says how many tokens that is.  When some tokens could not
    be measured the sentence names them; totals that rest on an incomplete pool
    list are called floors; a depth that is a lower bound is called one.

    The threshold is a *price impact*, so the sentence says "at a measured
    price impact of ≤X%" — never "before a X% drop", which is a different
    (larger) quantity.
    """
    if not agg.count:
        if agg.cash_measured_count:
            if agg.no_depth_all_router:
                return (
                    f"No token in this sample produced a usable exit quote: none of the "
                    f"{agg.cash_measured_count} tokens whose liquidity could be read had a "
                    f"router route at any rung. Nothing is claimed about their depth."
                )
            #: v6.3 (V6): a depth can be missing because the router answered
            #: NO_ROUTES_FOUND, but also because the token had no price or no
            #: decimals to size a rung.  The sentence names the gap, not a cause.
            return (
                f"No exit-depth figure this run for any of the {agg.cash_measured_count} "
                f"tokens whose liquidity could be read (see each token's warnings); nothing "
                f"is claimed about their depth."
            )
        return "No token in this sample could be measured."
    impact = target_pct(target)
    total = agg.tokens_total or agg.count
    #: v6.4: "1 of 1 have" / "1 of 2 tokens have" read as machine output.  The
    #: verb agrees with the count in the subject ("1 of 2 tokens has"), and the
    #: noun stays "tokens" because the population is always token counts.
    basis_cover = (f"{agg.cash_measured_count} of {total} tokens "
                   f"{'has' if agg.cash_measured_count == 1 else 'have'} "
                   f"a readable cash-quoted TVL")
    lower_bounds = agg.lower_bound_depth_symbols
    depth_cover = (f"{agg.count} of {total} {'has' if agg.count == 1 else 'have'} "
                   f"an exit-depth figure")
    if lower_bounds:
        depth_cover += f" ({len(lower_bounds)} of them a lower bound)"
    both_cover = (f"the {agg.basis_with_depth_count} where both were read"
                  if agg.basis_with_depth_count else "no token")
    tail = _headline_qualifiers(agg)
    #: The depth is an interpolation between quotes, not a quote; say which and
    #: print the largest sale that was actually quoted inside the target.  An
    #: odd sample's median is one token's figure; an even sample's is not, so
    #: the sentence then describes the kinds present instead of quoting one
    #: token's brackets and safe rung (v6.2, H1).
    #: v6.10 (N13): when a ratio is claimed, the phrase describes the kinds in
    #: **that** sum, not every depth on the desk.  A token with a depth and no
    #: cash figure is outside the numerator the phrase was describing, and the
    #: old list let its interpolation label an all-measured sum.
    claim_kinds = agg.ratio_depth_kinds or agg.depth_kinds
    claim = (depth_claim(agg.representative_depth, target)
             if agg.representative_depth is not None
             else f"a price impact of ≤{impact} ({desk_phrase(claim_kinds)})")
    if agg.cash_measured_count == 0:
        if total == 1:
            return (
                f"This token's exit depth was measured ({dollars(agg.median_depth_usd)} at "
                f"{claim}), but its cash-quoted TVL was not readable "
                f"this run ({depth_cover}), so no depth-yield ratio is claimed.{tail}"
            )
        return (
            f"Exit depth was measured for {agg.count} of {total} tokens, but none of them "
            f"had a readable cash-quoted TVL this run, so no depth-yield ratio is claimed; "
            f"the median exit-depth figure is {dollars(agg.median_depth_usd)} at "
            f"{claim}.{tail}"
        )
    if (agg.total_basis_liquidity_usd is not None
            and agg.total_basis_liquidity_usd == 0):
        #: v6.6 (Z1): a complete list with no cash-quoted pool is a *measured*
        #: zero.  Called "unreadable" it tells the reader the run failed when it
        #: succeeded, and it buries the look-alike finding: the whole of this
        #: token's liquidity is quoted in another token.  Dividing by that zero
        #: is undefined, so no ratio is claimed — and the sentence says which.
        #: v6.7 (W1): the reason comes from the token's own record, not from the
        #: value being 0 — a cash-quoted pool that reported $0 reserve is not an
        #: absent pool, and saying so was a reason that never happened.
        zero_reserve = agg.zero_reserve_cash_symbols
        if total == 1:
            if zero_reserve:
                return (
                    f"This token's cash-quoted liquidity is a measured $0, because the pool(s) "
                    f"quoted in SOL, USDC or USDT report a $0 reserve — not because it has "
                    f"none. Its exit depth is {dollars(agg.median_depth_usd)} at {claim}, so no "
                    f"depth-yield ratio is claimed — dividing by a zero denominator is "
                    f"undefined.{tail}"
                )
            return (
                f"This token's cash-quoted liquidity is a measured $0: its pool list was read "
                f"to the end and no pool in it is quoted in SOL, USDC or USDT. Its exit depth "
                f"is {dollars(agg.median_depth_usd)} at {claim}, so no depth-yield ratio is "
                f"claimed — dividing by a zero denominator is undefined.{tail}"
            )
        if zero_reserve and agg.no_cash_pool_symbols:
            zero_clause = ("the cash-quoted pool(s) in those lists report a $0 reserve where one "
                           "exists, and no pool in the rest is quoted in SOL, USDC or USDT")
        elif zero_reserve:
            zero_clause = ("the cash-quoted pool(s) in those lists report a $0 reserve, not an "
                           "absent pool")
        else:
            zero_clause = "no pool in those lists is quoted in SOL, USDC or USDT"
        return (
            f"{basis_cover} and hold a measured $0 between them — {zero_clause}; {depth_cover} "
            f"(median {dollars(agg.median_depth_usd)} at {claim}). No depth-yield ratio is "
            f"claimed: dividing by a zero denominator is undefined.{tail}"
        )
    if (agg.total_basis_liquidity_usd is not None
            and 0 < agg.total_basis_liquidity_usd < 1.0):
        if total == 1:
            return (
                f"This token holds less than $1 of cash-quoted liquidity, and its exit depth is "
                f"{dollars(agg.median_depth_usd)} at {claim}. A "
                f"near-empty pool is a measurement, not a missing one, and the desk prints it as "
                f"`<$1`.{tail}"
            )
        return (
            f"{basis_cover} and hold less than $1 of it; {depth_cover} "
            f"(median {dollars(agg.median_depth_usd)} at {claim}). "
            f"A near-empty pool is a measurement, not a missing one, and the desk prints it as "
            f"`<$1`.{tail}"
        )
    if total == 1:
        #: v6.7 (W12): the figure was printed twice in one sentence — "This token's
        #: exit-depth figure is $123,761: that is an estimated $123,761 of …".  One
        #: clause now carries it, with the qualifier its kind earns.
        return (
            f"This token could sell {_depth_phrase(agg)} of its "
            f"{dollars(agg.total_basis_liquidity_usd)} cash-quoted liquidity at {claim} "
            f"({_ratio_clause(agg)}).{tail}"
        )
    if not agg.basis_with_depth_count:
        #: v6.1 (G2): no token has both figures.  The old sentence printed
        #: "$0 of that $X could be sold" — a zero the run never measured.
        return (
            f"{basis_cover} and {depth_cover}; no token in this sample has both a readable "
            f"cash-quoted TVL and an exit-depth figure, so no depth-yield ratio is claimed; "
            f"the median exit-depth figure is {dollars(agg.median_depth_usd)} at {claim}.{tail}"
        )
    #: "at least" only when *every* figure in the summed numerator is a lower
    #: bound; an estimate or an interpolation is not a floor and says
    #: "estimated".  A sum that mixes a lower bound with either is neither, so
    #: it says "an estimated" rather than borrowing the bound's direction (v6.3,
    #: V2; v6.8, S4).
    ratio_kinds = set(agg.ratio_depth_kinds)
    if ratio_kinds and ratio_kinds <= {"measured"}:
        #: v6.9 (U10): every depth in the sum is a measured crossing, so the
        #: figure is not an estimate — calling it one undersold the evidence and
        #: contradicted the desk's own `bracketed by measured quotes`.
        numerator = f"only {dollars(agg.total_depth_on_cash_basis_usd)}"
    elif ratio_kinds <= {"measured", "lower-bound"} and "lower-bound" in ratio_kinds:
        #: v6.8 (S4): the direction word and the noun are one phrase.  The old
        #: code appended "an estimated" after "at least" unconditionally and
        #: produced "at least an estimated $30,000", which is not a sentence
        #: about a lower bound.
        numerator = (f"at least {dollars_floor(agg.total_depth_on_cash_basis_usd)} "
                     f"(a lower bound)")
    elif ratio_kinds <= {"measured", "interpolated"}:
        numerator = f"only an estimated {dollars(agg.total_depth_on_cash_basis_usd)}"
    else:
        numerator = f"an estimated {dollars(agg.total_depth_on_cash_basis_usd)}"
    #: v6.6 (Z4): the numerator is an interpolation between two quotes, not a
    #: quoted size, so the sentence calls the figure an estimate in the same
    #: breath as the number and names the sample the median comes from — "the
    #: median token lets you out with $X" read as a quoted amount of five
    #: tokens' median when it was neither quoted nor a single token (Z4).
    #: v6.8 (S4): the median's own kinds decide its word — a median of lower
    #: bounds reads "at least", not "an estimated".
    median_kinds = set(agg.median_depth_kinds)
    if median_kinds and median_kinds <= {"measured", "lower-bound"} and "lower-bound" in median_kinds:
        median_text = f"at least {dollars_floor(agg.median_depth_usd)}"
    elif median_kinds and median_kinds <= {"measured"}:
        median_text = dollars(agg.median_depth_usd)
    else:
        median_text = f"an estimated {dollars(agg.median_depth_usd)}"
    opening = (f"{basis_cover} — {dollars(agg.total_basis_liquidity_usd)} in all — and "
               f"{depth_cover}; across {both_cover}, {numerator} "
               f"of that "
               f"{dollars(agg.total_basis_with_depth_usd)} could be sold at a price impact of "
               f"≤{impact}, "
               f"{desk_phrase(claim_kinds)} ({_ratio_clause(agg)}), and the "
               f"median of the {agg.median_depth_samples} "
               f"{'token' if agg.median_depth_samples == 1 else 'tokens'} with a depth is "
               f"{median_text}."
               + (" Each token's largest sale actually quoted inside the target is listed "
                  "under the desk."
                  if agg.count == agg.tokens_total else
                  " Every token with a measured ladder lists its largest quoted sale inside "
                  "the target under the desk."))
    if agg.cash_measured_count >= total:
        return opening + tail
    missing = ", ".join(agg.unmeasured_cash_symbols)
    pronoun = "it is" if len(agg.unmeasured_cash_symbols) == 1 else "they are"
    #: v6.6 (Z2): "X is not measurable in this run" read as the whole token when
    #: only its cash-quoted TVL failed to read; the clause names the quantity.
    return (opening + f" The cash-quoted TVL of {missing} could not be read this run, so "
                      f"{pronoun} excluded from the cash total, not filled in." + tail)


def _depth_phrase(agg: Aggregate) -> str:
    """The single-token depth, with the qualifier and direction its evidence supports."""
    if agg.lower_bound_depth_symbols:
        #: ``≥$X`` must not round up: a bound that excludes the truth is false.
        return f"at least {dollars_floor(agg.total_depth_on_cash_basis_usd)}"
    if agg.estimated_depth_symbols:
        return f"about {dollars(agg.total_depth_on_cash_basis_usd)}"
    if "interpolated" in set(agg.ratio_depth_kinds):
        #: v6.7 (W12): the figure is an interpolation, so the one clause that
        #: carries it still says so — dropping the old opening must not drop the
        #: qualifier with it.
        return f"an estimated {dollars(agg.total_depth_on_cash_basis_usd)}"
    return dollars(agg.total_depth_on_cash_basis_usd)


def _ratio_clause(agg: Aggregate) -> str:
    """The ratio as one clause inside a parenthesis.

    ``_ratio_text`` answers "which mark belongs beside this figure" and is used
    in the desk; inside a sentence it used to produce "(direction unknown (the
    printed 17.3% could be above or below the truth) of the liquidity)" — a
    parenthesis inside a parenthesis with a dangling noun.  The headline gets a
    clause that stands on its own (v6.6, Z3).
    """
    if agg.depth_to_cash_yield is None:
        return "no ratio"
    if agg.yield_without_direction_symbols:
        return (f"the depth-to-cash ratio is {pct(agg.depth_to_cash_yield)} with the direction "
                f"unknown — the printed figure could be above or below the truth")
    return f"{_ratio_text(agg)} of the liquidity"


def _ratio_text(agg: Aggregate) -> str:
    """The desk ratio, hedged when its inputs cannot establish a direction.

    Σ depth ÷ Σ cash TVL.  Each end of the fraction has a known direction:

    * cash TVL is a floor (`§`) -> the true denominator is larger -> ``≤``, and
      the percentage is rounded *up* so the bound contains the truth;
    * depth is a lower bound -> ``≥``, rounded *down* for the same reason;
    * depth is an estimated size (scaled below the ladder) -> ``~`` / "about";
    * an interpolation over a complete denominator -> the plain figure: the
      crossing sits between two measured quotes, so the size is computed rather
      than guessed, and the desk's depth column carries the kind;
    * both ends are bounds and the direction cannot be established -> no
      direction at all, so the text says that instead of presenting the figure
      as an interval with "unknown" as its other end (v6.3, V2).

    The kinds are read from the ratio's own intersection, not from the desk.
    """
    if agg.depth_to_cash_yield is None:
        return "n/a"
    ratio = agg.depth_to_cash_yield
    if agg.yield_without_direction_symbols:
        return (f"direction unknown (the printed {pct(ratio)} could be above or below "
                f"the truth)")
    if agg.basis_floor_symbols:
        return f"at most {pct_ceil(ratio)}"
    kinds = set(agg.ratio_depth_kinds)
    #: v6.8 (S4): every figure in the sum must be a lower bound for the ratio to
    #: be one.  A sum that mixes a lower bound with an interpolation is neither:
    #: the interpolation can sit either side of the printed size, so it says
    #: "about" like any other mixed sample instead of inheriting `at least`.
    if kinds <= {"measured", "lower-bound"} and "lower-bound" in kinds:
        return f"at least {pct_floor(ratio)}"
    if kinds <= {"measured", "interpolated"}:
        return pct(ratio)
    return f"about {pct(ratio)}"


def _headline_qualifiers(agg: Aggregate) -> str:
    """Sentences that keep a total or a depth from being read as more than it is."""
    out = ""
    #: v6.7 (W4): TVL floors and volume floors are tracked apart and said apart.
    #: One missing volume field does not make a completely read TVL a bound, and
    #: a report that said "the TVL and volume are floors" over a complete volume
    #: contradicted its own legend.
    tvl_floors = agg.tvl_floor_symbols
    volume_floors = agg.volume_floor_symbols
    both_floors = [symbol for symbol in tvl_floors if symbol in volume_floors]
    tvl_only = [symbol for symbol in tvl_floors if symbol not in volume_floors]
    volume_only = [symbol for symbol in volume_floors if symbol not in tvl_floors]
    if both_floors:
        names = _join(both_floors)
        #: v6.5 (Y6): the subject is "The TVL and volume" — two quantities — so
        #: the verb is plural whatever the number of tokens named.
        out += (f" The TVL and volume of {names} are floors: a pool field or a page of the "
                f"token's pool list was missing, so those sums are lower bounds, not complete totals.")
    if tvl_only:
        names = _join(tvl_only)
        out += (f" The TVL of {names} "
                f"{'is a floor' if len(tvl_only) == 1 else 'are floors'}: a pool "
                f"field or a page of the token's pool list was missing, so that sum is a lower "
                f"bound, not a complete total.")
    if volume_only:
        names = _join(volume_only)
        out += (f" The 24h volume of {names} "
                f"{'is a floor' if len(volume_only) == 1 else 'are floors'}: "
                f"a pool field or a page of the token's pool list was missing, so that sum is a "
                f"lower bound, not a complete total.")
    if agg.lower_bound_depth_symbols:
        names = _join(agg.lower_bound_depth_symbols)
        #: v6.8 (S4): "The depth for A and B are a lower bound" — the subject and
        #: the noun are both plural when the sample is.
        if len(agg.lower_bound_depth_symbols) == 1:
            out += (f" The depth for {names} is a lower bound, not a measured crossing: the "
                    f"largest quoted sale was still inside the target, so the true figure is at "
                    f"least that and is not known from this ladder.")
        else:
            out += (f" The depths for {names} are lower bounds, not measured crossings: the "
                    f"largest quoted sales were still inside the target, so the true figures are "
                    f"at least those and are not known from these ladders.")
    if agg.estimated_depth_symbols:
        names = _join(agg.estimated_depth_symbols)
        verb = "is" if len(agg.estimated_depth_symbols) == 1 else "are"
        out += (f" The depth for {names} {verb} an estimate from the smallest quote's own curve, "
                f"not a measurement: the sale that reaches the target is smaller than anything "
                f"quoted.")
    if agg.basis_floor_symbols or agg.yield_without_direction_symbols:
        unknown = agg.yield_without_direction_symbols
        floors = [symbol for symbol in agg.basis_floor_symbols if symbol not in unknown]
        if floors:
            names = _join(floors)
            out += (f" The depth-yield ratio is an upper bound because the cash-quoted TVL for "
                    f"{names} is a floor — the true denominator is at least the sum read, and "
                    f"every depth in it is a measured size, so the true ratio can only be "
                    f"lower.")
        if unknown:
            #: The cancellation is a property of the **sum**, not of each named
            #: token: a floor on one token and a non-measured numerator on another
            #: make the desk ratio directionless, while each token's own ratio may
            #: still have a direction (its cell says which) (v6.2, H1).
            floors_in = _join([symbol for symbol in agg.basis_floor_symbols])
            kinds_in_ratio = set(agg.ratio_depth_kinds)
            bounds_in = _join([symbol for symbol in
                               (agg.lower_bound_depth_symbols + agg.estimated_depth_symbols)
                               if symbol in unknown])
            interp_in = _join([symbol for symbol in unknown
                               if symbol not in agg.lower_bound_depth_symbols
                               and symbol not in agg.estimated_depth_symbols])
            if kinds_in_ratio <= {"measured", "interpolated"}:
                #: v6.6 (Z3): an interpolation is not an upper bound.  The floor
                #: denominator pushes the true ratio down; the interpolated numerator
                #: can sit either side of the printed size, so no direction is
                #: claimed.  The old sentence announced "the true ratio can only be
                #: lower" from the denominator alone.
                out += (f" The depth-yield ratio divides an interpolated depth by a "
                        f"cash-quoted TVL that is a floor for {floors_in}: the denominator "
                        f"error pushes the true ratio down and the interpolation can sit "
                        f"either side of the printed size, so the ratio may lie on either side "
                        f"of the figure printed.")
            else:
                numerator = []
                if interp_in:
                    numerator.append(f"an interpolation for {interp_in}")
                if bounds_in:
                    numerator.append(f"a lower bound or an estimate for {bounds_in}")
                #: v6.10 (N3): an estimate need not sit on either side of the
                #: printed figure, so the sentence no longer says every pair of
                #: errors has a direction to point against.
                out += (f" The desk ratio has no direction at all: the cash-quoted TVL for "
                        f"{floors_in} is a floor, while the depth is "
                        f"{' and '.join(numerator)} — neither direction is claimed, so "
                        f"the true ratio may lie on either side of the figure printed.")
    if agg.unknown_liquidity_symbols:
        names = _join(agg.unknown_liquidity_symbols)
        verb = "is" if len(agg.unknown_liquidity_symbols) == 1 else "are"
        out += (f" The TVL for {names} {verb} unknown, not zero: the token's pool list was read "
                f"and no pool in it reported a reserve.")
    return out


def _join(names: list[str]) -> str:
    """``Solve``, ``Solve and Buffett``, ``Solve, Buffett and Qern``."""
    if len(names) <= 1:
        return "".join(names)
    return ", ".join(names[:-1]) + f" and {names[-1]}"


#: The two sentences that send a reader to the desk's "Where each interpolated
#: depth sits" table.  The Markdown carries that table; the terminal does not,
#: so the CLI says where the detail lives instead of promising a table it never
#: prints (v6.10, N9).
_DESK_TABLE_TAILS = (
    " Each token's largest sale actually quoted inside the target is listed under the desk.",
    " Every token with a measured ladder lists its largest quoted sale inside the target "
    "under the desk.",
)
CLI_DETAIL_TAIL = " (per-token detail is in the Markdown report.)"


def for_cli(headline_text: str) -> str:
    """The headline as the terminal should print it.

    Same numbers and same claims; only the pointer to the desk's extra table is
    replaced, because the CLI prints the desk but not that table.
    """
    for tail in _DESK_TABLE_TAILS:
        if tail in headline_text:
            return headline_text.replace(tail, CLI_DETAIL_TAIL)
    return headline_text
