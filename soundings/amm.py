"""Constant-product market-maker maths, kept exact and kept small.

Everything here is the textbook x*y=k model, written so the report can state
what it assumes instead of hiding it:

    sell S of quote currency into a pool holding Q of quote currency
    execution price   = Q / (Q + S)  of the mid price
    impact            = 1 - Q/(Q+S)   ->   S = Q * p/(1-p)

The ``impact`` here is **the same quantity the report measures**: Jupiter's
``priceImpactPct``, the shortfall of the execution price against the mid price.
It is not the price drop after the trade — for a constant-product pool that drop
is ``1 - (1 - impact)^2``, roughly twice as large.  Getting this definition
wrong once made the module's "ceiling" (1.3% of TVL) smaller than the yields the
report measures (2.2%), which is why it is stated here and in METHOD §1.

The router does not run one constant-product pool -- it hops across
concentrated-liquidity venues -- so these functions are used for *bounds and
sanity checks*, never to fabricate a measurement.  The measured depth comes
from depth.py; this module is what lets us say how far a measured number can
be trusted and what an indexer's TVL could have supported in theory.
"""

from __future__ import annotations

import math

EPS = 1e-12


def _check_impact(impact: float) -> float:
    if not (0.0 <= impact < 1.0):
        raise ValueError(f"impact must be in [0, 1), got {impact!r}")
    return impact


def _check_reserve(reserve_usd: float) -> float:
    if reserve_usd <= 0 or not math.isfinite(reserve_usd):
        raise ValueError(f"reserve must be positive and finite, got {reserve_usd!r}")
    return reserve_usd


def impact_for_size(size_usd: float, quote_reserve_usd: float) -> float:
    """Price impact of selling `size_usd` into a pool with `quote_reserve_usd`.

    ``1 - Q/(Q+S)``: the execution price as a shortfall against the mid price,
    which is what Jupiter reports as ``priceImpactPct`` (v6: the previous form
    computed the post-trade price *drop*, twice as large).
    """
    if size_usd < 0 or not math.isfinite(size_usd):
        raise ValueError(f"size must be >= 0 and finite, got {size_usd!r}")
    reserve = _check_reserve(quote_reserve_usd)
    return size_usd / (reserve + size_usd)


def size_for_impact(impact: float, quote_reserve_usd: float) -> float:
    """Inverse of :func:`impact_for_size`: ``S = Q * p/(1-p)``."""
    p = _check_impact(impact)
    reserve = _check_reserve(quote_reserve_usd)
    return reserve * p / (1.0 - p)


def effective_reserve(size_usd: float, impact: float) -> float:
    """The quote reserve a constant-product pool would need to show `impact`
    at `size_usd`.  Used to compare a measured curve with the indexer's TVL."""
    if size_usd <= 0:
        raise ValueError("size must be positive")
    p = _check_impact(impact)
    if p == 0.0:
        return math.inf
    return size_usd * (1.0 - p) / p


def proceeds(size_usd: float, impact: float, fee_bps: float = 0.0) -> float:
    """USD received after `impact` and an explicit fee (in basis points)."""
    if not (0.0 <= fee_bps < 10_000):
        raise ValueError("fee_bps must be in [0, 10000)")
    return size_usd * (1.0 - impact) * (1.0 - fee_bps / 10_000.0)


def ladder(quote_reserve_usd: float, targets: tuple[float, ...] = (0.01, 0.05, 0.10, 0.25)) -> list[tuple[float, float]]:
    """(impact, size) pairs a perfect constant-product pool would show."""
    return [(p, size_for_impact(p, quote_reserve_usd)) for p in targets]


def depth_share_of_tvl(impact: float, value_split: float = 0.5) -> float:
    """How much of a pool's total value a sale at `impact` would be.

    A pool holding both sides at equal value has half its TVL on the quote side.
    Selling ``S = Q * p/(1-p)`` against that side is ``p/(1-p)`` of it — 5.26%
    at a 5% impact — so about 2.6% of a balanced pool's TVL.  That is the ceiling
    the measured yields are read against; a smaller measured yield is the gap
    this report is about.
    """
    p = _check_impact(impact)
    if not (0.0 < value_split <= 1.0):
        raise ValueError("value_split must be in (0, 1]")
    return value_split * p / (1.0 - p)


def model_error(predicted: float, measured: float) -> float:
    """Signed relative error, guarded for zeros."""
    if measured <= EPS:
        return math.inf if predicted > EPS else 0.0
    return (predicted - measured) / measured
