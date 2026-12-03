"""The three numbers the report actually argues about.

depth_yield  -- how much of the reported liquidity can actually leave at -5%
churn        -- daily volume divided by that exit capacity: how many times
                the pool's entire exit door is walked through per day
fragility    -- a deliberately simple, documented ranking score (0-100)

One rule runs through every function here: a total is only ever summed over
tokens that were actually measured.  Reported TVL is never substituted for a
missing cash-quoted figure, because "TVL is not exit liquidity" is the whole
argument the report makes — a headline that quietly fell back to reported TVL
would refute itself (S-P1-10).
"""

from __future__ import annotations

import math
from statistics import median

from .models import Aggregate, TokenReport

#: A pool whose 5% depth is a fifth of its reported liquidity is as good as
#: this market gets; below that, the "liquidity" is mostly a headline.
YIELD_REFERENCE = 0.20


def depth_yield(depth_usd: float | None, reported_usd: float | None) -> float | None:
    if depth_usd is None or not reported_usd or reported_usd <= 0:
        return None
    return max(0.0, min(1.0, depth_usd / reported_usd))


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


def enrich(report: TokenReport, reference_usd: float = 10_000.0) -> TokenReport:
    """Fill the derived fields on a token report in one place.

    ``depth_yield`` divides by the *measured* cash-quoted TVL only.  When that
    was not measurable this run, the ratio is unknown (``None`` -> "n/a" in the
    report) rather than computed against the reported TVL the report argues
    against; ``depth_share_of_reported`` is the explicitly-labelled ratio that
    does use reported TVL.
    """
    depth = report.depth.depth_usd if report.depth else None
    report.depth_yield = depth_yield(depth, report.cash_liquidity_usd)
    report.depth_share_of_reported = depth_yield(depth, report.reported_liquidity_usd)
    report.churn = churn(report.volume_24h_usd, depth)
    report.fragility = fragility(report.churn, report.depth_yield)
    report.impact_at_10k_bps = impact_at_reference_bps(report, reference_usd)
    return report


def aggregate(reports: list[TokenReport], shallow_threshold: float = 10_000.0) -> Aggregate:
    measured = [r for r in reports if r.depth is not None]
    #: Tokens whose cash-quoted TVL was actually read.  Everything in the
    #: headline is summed over this set, so numerator and denominator describe
    #: the same tokens.
    cash_measured = [r for r in reports if r.cash_liquidity_usd is not None]
    unmeasured_cash = [r.token.symbol for r in reports if r.cash_liquidity_usd is None]
    depths = [r.depth.depth_usd for r in measured if r.depth]
    reported = [r.reported_liquidity_usd or 0.0 for r in reports]
    basis = [r.cash_liquidity_usd for r in cash_measured if r.cash_liquidity_usd is not None]
    off_quote = [r.off_quote_usd or 0.0 for r in reports]
    yields = [r.depth_yield for r in reports if r.depth_yield is not None]
    churns = [r.churn for r in reports if r.churn is not None]
    total_reported = sum(reported)
    total_basis = sum(basis)
    total_depth = sum(depths)
    #: Exit capacity of the tokens the cash total covers — the only depth
    #: figure that is a ratio of `total_basis`.
    depth_on_basis = sum(r.depth.depth_usd for r in cash_measured if r.depth)
    return Aggregate(
        count=len(measured),
        total_reported_liquidity_usd=total_reported,
        total_basis_liquidity_usd=total_basis,
        total_off_quote_usd=sum(off_quote),
        total_depth_usd=total_depth,
        median_depth_usd=median(depths) if depths else 0.0,
        median_depth_yield=median(yields) if yields else 0.0,
        median_churn=median(churns) if churns else 0.0,
        shallow_count=sum(1 for d in depths if d < shallow_threshold),
        volume_weighted_depth_yield=(depth_on_basis / total_basis) if total_basis > 0 else 0.0,
        tokens_total=len(reports),
        cash_measured_count=len(cash_measured),
        total_basis_including_unmeasured_usd=total_basis + sum(
            r.reported_liquidity_usd or 0.0 for r in reports if r.cash_liquidity_usd is None),
        total_depth_on_cash_basis_usd=depth_on_basis,
        unmeasured_cash_symbols=unmeasured_cash,
    )


def headline(agg: Aggregate, target: float) -> str:
    """One sentence a person would repeat, built only from measured values.

    When some tokens could not be measured, the sentence says how many of how
    many, and names the rest — it never silently widens the denominator or
    substitutes a reported figure for a missing measured one.
    """
    if not agg.count:
        return "No token in this sample could be measured."
    pct = target * 100
    total = agg.tokens_total or agg.count
    if agg.cash_measured_count >= total:
        return (
            f"{total} of Solana's most-traded long-tail tokens hold "
            f"${agg.total_basis_liquidity_usd:,.0f} of cash-quoted liquidity, "
            f"but only ${agg.total_depth_on_cash_basis_usd:,.0f} of it can leave before a {pct:.0f}% drop "
            f"({agg.volume_weighted_depth_yield * 100:.1f}%); the median token lets you out "
            f"with ${agg.median_depth_usd:,.0f}."
        )
    missing = ", ".join(agg.unmeasured_cash_symbols)
    verb = "is" if len(agg.unmeasured_cash_symbols) == 1 else "are"
    return (
        f"{agg.cash_measured_count} of {total} tokens have a measured cash-quoted TVL — "
        f"${agg.total_basis_liquidity_usd:,.0f} in all — and only "
        f"${agg.total_depth_on_cash_basis_usd:,.0f} of that can leave before a {pct:.0f}% drop "
        f"({agg.volume_weighted_depth_yield * 100:.1f}%); the median token lets you out with "
        f"${agg.median_depth_usd:,.0f}. {missing} {verb} not measurable in this run and {verb} "
        f"excluded from those totals, not filled in."
    )
