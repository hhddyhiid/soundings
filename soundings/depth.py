"""Turn a ladder of measured quotes into a depth number, and say how sure it is.

The router returns a price impact for a specific size.  To answer "how much
before 5%" without running a binary search of forty calls per token, we ask a
fixed geometric ladder of sizes and interpolate in log-log space between the
two quotes that bracket the target.  Log-log is the right space because both
price impact and slippage grow super-linearly with size; over one ladder step
the error of that interpolation on real Solana pools is a few percent, which
is far smaller than the spread between "TVL" and reality that we are measuring.

If the target is not bracketed, we never invent a number: we return the edge
we measured and label it as a bound.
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
    """The largest sale whose measured impact stays at or below `target`."""
    if not (0.0 < target < 1.0):
        raise ValueError(f"target impact must be in (0, 1), got {target!r}")
    rows = _clean(quotes)
    if not rows:
        raise NoQuote("-", 0.0, "no usable quotes in ladder")

    if target <= rows[0].impact:
        # Even the smallest quote is already past the target: the safe sale is
        # smaller than anything we measured.  Scale the smallest quote with the
        # constant-product shape implied by that quote itself, and cap it at
        # the measured size so the number can never exceed evidence.
        first = rows[0]
        if first.impact <= 0:
            return Depth(target, first.size_usd, "below-ladder", None, first,
                         "impact under 0.5bps at the smallest quote")
        implied = first.size_usd / ((1.0 - first.impact) ** -0.5 - 1.0)
        estimate = implied * ((1.0 - target) ** -0.5 - 1.0)
        return Depth(target, min(estimate, first.size_usd), "extrapolated-below", None, first,
                     f"extrapolated from the ${first.size_usd:,.0f} quote")

    for lower, upper in zip(rows, rows[1:]):
        if lower.impact <= target <= upper.impact:
            if upper.impact == lower.impact:
                return Depth(target, lower.size_usd, "measured", lower, upper)
            estimate = interpolate_loglog(lower.impact, lower.size_usd,
                                          upper.impact, upper.size_usd, target)
            return Depth(target, estimate, "measured", lower, upper,
                         "log-log interpolation between measured quotes")

    last = rows[-1]
    return Depth(target, last.size_usd, "above-ladder", last, None,
                 f"target not reached at the largest quote (${last.size_usd:,.0f})")


def cost_at(quotes: Iterable[QuotePoint], size_usd: float) -> float | None:
    """Total cost (impact + fees) in fraction terms at an arbitrary size.

    Interpolated across the ladder; clamped to the measured ends so it never
    reports a cost cheaper than the smallest or dearer than the largest quote.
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
            return interpolate_loglog(lower.size_usd, cost_lower,
                                      upper.size_usd, cost_upper, size_usd)
    return rows[-1].total_cost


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
            return interpolate_loglog(lower.size_usd, low, upper.size_usd, high, size_usd)
    return rows[-1].impact


def curve_notes(quotes: Iterable[QuotePoint]) -> list[str]:
    """Human-readable observations about the shape of a measured curve."""
    rows = _clean(quotes)
    notes: list[str] = []
    if len(rows) < 2:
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
