"""Turn a ladder of measured quotes into a depth number, and say how sure it is.

The router returns a price impact for a specific size.  To answer "how much
before 5%" without running a binary search of forty calls per token, we ask a
fixed geometric ladder of sizes and interpolate in log-log space between the
two quotes that bracket the target.  Log-log is the right space because both
price impact and slippage grow super-linearly with size; over one ladder step
the error of that interpolation on real Solana pools is a few percent, which
is far smaller than the spread between "TVL" and reality that we are measuring.

If the target is not bracketed, nothing is passed off as a measurement: we
return the edge we measured as a bound, or — when even the smallest quote is
already past the target — an estimate that is labelled ``~`` and named as one.
"""

from __future__ import annotations

import math
from typing import Iterable

from .errors import NoQuote
from .models import Depth, QuotePoint


def _clean(quotes: Iterable[QuotePoint]) -> list[QuotePoint]:
    rows = [q for q in quotes if q.size_usd > 0 and 0.0 <= q.impact < 1.0]
    rows.sort(key=lambda q: q.size_usd)
    return rows


def interpolate_loglog(x0: float, y0: float, x1: float, y1: float, x: float) -> float:
    """Linear in log(x) and log(y).  Requires positive inputs and x0 != x1."""
    if x0 <= 0 or x1 <= 0 or y0 <= 0 or y1 <= 0 or x <= 0:
        raise ValueError("log-log interpolation needs positive values")
    if x1 == x0:
        raise ValueError("x0 and x1 must differ")
    t = (math.log(x) - math.log(x0)) / (math.log(x1) - math.log(x0))
    return math.exp(math.log(y0) + t * (math.log(y1) - math.log(y0)))


def depth_at(quotes: Iterable[QuotePoint], target: float = 0.05) -> Depth:
    """The largest sale whose measured impact stays at or below `target`.

    The router's curve is not always monotone: Jupiter optimises each rung
    independently, so a bigger sale can occasionally quote a *lower* impact
    than a smaller one (the report's own ``curve_notes`` says so).  The answer
    therefore cannot be "the first interval that straddles the target" — a
    later rung may be safely inside it.  Every straddling interval is
    interpolated, and the largest candidate wins; if a measured rung beyond the
    winning bracket is still inside the target, the answer is that rung as a
    lower bound (v6, N1).
    """
    if not (0.0 < target < 1.0):
        raise ValueError(f"target impact must be in (0, 1), got {target!r}")
    rows = _clean(quotes)
    if not rows:
        raise NoQuote("-", 0.0, "no usable quotes in ladder")

    #: Every interval whose ends sit on either side of the target, with the
    #: interpolated size at which it crosses.  Collected instead of returned
    #: from the first match: see the docstring.
    crossings: list[tuple[float, QuotePoint, QuotePoint]] = []
    for lower, upper in zip(rows, rows[1:]):
        if lower.impact <= target <= upper.impact:
            if upper.impact == lower.impact:
                #: A flat interval has no crossing point, and calling its lower
                #: size the answer understated a depth that the upper rung was
                #: quoted at.  Skip it: the upper rung then appears in ``safe``
                #: and the answer is that measured rung as a lower bound (v6.2,
                #: H6).
                continue
            #: A rung whose impact rounds to 0.0 (deep pool, small sale) would
            #: make the log-log interpolation take log(0).  Floor it at one
            #: billionth: the estimate stays between the two measured rungs and
            #: is never allowed above the upper one.
            low_impact = lower.impact
            if low_impact <= 0:
                low_impact = 1e-9
            if upper.impact == low_impact:
                #: Both ends round to the same impact (a zero rung floored to
                #: 1e-9 beside a 1e-9 rung): there is no ratio to interpolate,
                #: and asking for one raised ``ValueError`` out of the CLI, which
                #: only catches ``NoQuote``.  The upper rung is still in ``safe``
                #: when it is inside the target, so the answer falls back to a
                #: measured rung (v6.2, H6).
                continue
            estimate = interpolate_loglog(low_impact, lower.size_usd,
                                          upper.impact, upper.size_usd, target)
            crossings.append((min(estimate, upper.size_usd), lower, upper))

    safe = [q for q in rows if q.impact <= target]
    largest_safe = safe[-1] if safe else None
    next_rung = next((q for q in rows if q.impact > target
                     and (largest_safe is None or q.size_usd > largest_safe.size_usd)), None)
    #: What every returned Depth carries: the largest rung that was *actually
    #: quoted* inside the target, and the first rung past it.  The interpolated
    #: crossing itself was never sent to the router, so these are the two
    #: figures a reader can trace to a quote (v6.1, G1).
    probe = {
        "measured_safe_usd": largest_safe.size_usd if largest_safe else None,
        "measured_safe_impact": largest_safe.impact if largest_safe else None,
        "next_rung_usd": next_rung.size_usd if next_rung else None,
        "next_rung_impact": next_rung.impact if next_rung else None,
    }
    best = max(crossings, key=lambda row: row[0], default=None)

    if best is not None and (largest_safe is None or best[0] >= largest_safe.size_usd):
        size, lower, upper = best
        note = "log-log interpolation between measured quotes"
        if lower.impact <= 0:
            note += "; the lower rung's impact rounded to 0, floored at 1e-9"
        return Depth(target, size, "interpolated", lower, upper, note, **probe)

    if largest_safe is not None:
        #: Either no interval crossed the target, or a *larger* measured sale
        #: stayed inside it than the largest crossing found.  The true depth is
        #: at least the largest size that was measured inside the target, and
        #: this ladder does not know how much further it goes.
        note = (f"lower bound, not a measured crossing: the "
                f"${largest_safe.size_usd:,.0f} quote was still inside the "
                f"{target * 100:g}% impact target")
        if best is not None:
            note += (f", although a smaller sale (${best[0]:,.0f}) crossed it — the "
                     f"router's curve is not monotone here, so the largest safely "
                     f"measured size is reported")
        note += "; the true depth is at or above this and is not known from this ladder"
        return Depth(target, largest_safe.size_usd, "above-ladder", largest_safe, None,
                     note, **probe)

    #: Even the smallest quote is already past the target: the safe sale is
    #: smaller than anything we measured.  Scale the smallest quote with the
    #: constant-product shape implied by that quote itself, and cap it at
    #: the measured size so the number can never exceed evidence.  This is a
    #: shape assumption, so it is labelled an *estimate*, not a bound and
    #: not a measurement.
    first = rows[0]
    if first.impact <= 0:
        return Depth(target, first.size_usd, "below-ladder", None, first,
                     "impact under 0.5bps at the smallest quote", **probe)
    implied = first.size_usd / ((1.0 - first.impact) ** -0.5 - 1.0)
    estimate = implied * ((1.0 - target) ** -0.5 - 1.0)
    return Depth(target, min(estimate, first.size_usd), "estimated-below", None, first,
                 f"estimate, not a measurement: scaled from the ${first.size_usd:,.0f} "
                 f"quote, which was already past the target, along its implied "
                 f"constant-product curve", **probe)


def cost_at(quotes: Iterable[QuotePoint], size_usd: float) -> float | None:
    """Total cost (impact + fees) in fraction terms at an arbitrary size.

    Interpolated across the ladder; clamped to the measured ends so it never
    reports a cost cheaper than the smallest quote.  Beyond the largest quote
    the top rung's cost is returned as an **extrapolation**, not a proven floor:
    the router's curve is not monotone (its own ladder shows a bigger sale with
    a lower impact), so a larger sale is not guaranteed to cost more.  Callers
    print ``≈`` rather than ``≥`` for that figure, and
    :func:`cost_is_beyond_ladder` says when it applies (v6.2, H2).
    """
    if size_usd <= 0:
        raise ValueError("size must be positive")
    rows = _clean(quotes)
    if not rows:
        return None
    if size_usd <= rows[0].size_usd:
        return rows[0].total_cost
    for lower, upper in zip(rows, rows[1:]):
        if lower.size_usd <= size_usd <= upper.size_usd:
            cost_lower = max(lower.total_cost, 1e-9)
            cost_upper = max(upper.total_cost, 1e-9)
            if cost_upper == cost_lower:
                #: Two rungs with the same total cost: the interpolated answer is
                #: that cost, and log-log division by zero would raise instead.
                return cost_lower
            return interpolate_loglog(lower.size_usd, cost_lower,
                                      upper.size_usd, cost_upper, size_usd)
    return rows[-1].total_cost


def cost_is_beyond_ladder(quotes: Iterable[QuotePoint], size_usd: float) -> bool:
    """True when ``size_usd`` is larger than every measured quote."""
    rows = _clean(quotes)
    return bool(rows) and size_usd > rows[-1].size_usd


def impact_at(quotes: Iterable[QuotePoint], size_usd: float) -> float | None:
    """Measured impact at an arbitrary size, interpolated across the ladder."""
    if size_usd <= 0:
        raise ValueError("size must be positive")
    rows = _clean(quotes)
    if not rows:
        return None
    if size_usd <= rows[0].size_usd:
        return rows[0].impact
    for lower, upper in zip(rows, rows[1:]):
        if lower.size_usd <= size_usd <= upper.size_usd:
            low = max(lower.impact, 1e-9)
            high = max(upper.impact, 1e-9)
            if high == low:
                return high
            return interpolate_loglog(lower.size_usd, low, upper.size_usd, high, size_usd)
    return rows[-1].impact


def curve_notes(quotes: Iterable[QuotePoint], depth=None) -> list[str]:
    """Human-readable observations about the shape of a measured curve.

    The one-quote case is worded from the depth it produced: a single quote
    that was already past the target yields an *estimate*, and calling that
    "a bound" contradicted the ``~`` beside it (v6.2, H6).
    """
    rows = _clean(quotes)
    notes: list[str] = []
    if len(rows) < 2:
        if getattr(depth, "kind", None) == "estimate":
            return ["fewer than two usable quotes: the depth is an estimate scaled from this "
                    "one quote (marked ~), not a measured crossing"]
        return ["fewer than two usable quotes: depth is a bound, not a curve"]
    inversions = [
        (a, b) for a, b in zip(rows, rows[1:]) if b.impact + 1e-9 < a.impact
    ]
    if inversions:
        notes.append(
            f"{len(inversions)} size step(s) where a bigger sale showed lower impact "
            "(routing artefact); the curve is used as measured, not smoothed"
        )
    if rows[-1].impact >= 0.9:
        notes.append("largest quote is above 90% impact: effectively unsellable at that size")
    biggest_jump = max(
        ((b.impact - a.impact) / max(a.impact, 1e-6) for a, b in zip(rows, rows[1:])),
        default=0.0,
    )
    if biggest_jump > 5:
        notes.append("impact jumps more than 5x across one ladder step: depth is sensitive to size")
    return notes
