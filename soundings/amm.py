"""Constant-product market-maker maths, kept exact and kept small.

Everything here is the textbook x*y=k model, written so the report can state
what it assumes instead of hiding it:

    sell S of quote currency into a pool holding Q of quote currency
    price ratio after = 1 / (1 + S/Q)^2
    impact           = 1 - 1/(1 + S/Q)^2   ->   S = Q * ((1-p)^-1/2 - 1)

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
    """Price impact of selling `size_usd` into a pool with `quote_reserve_usd`."""
    if size_usd < 0 or not math.isfinite(size_usd):
        raise ValueError(f"size must be >= 0 and finite, got {size_usd!r}")
    reserve = _check_reserve(quote_reserve_usd)
    return 1.0 - 1.0 / (1.0 + size_usd / reserve) ** 2


def size_for_impact(impact: float, quote_reserve_usd: float) -> float:
    """Inverse of :func:`impact_for_size`."""
    p = _check_impact(impact)
    reserve = _check_reserve(quote_reserve_usd)
    return reserve * ((1.0 - p) ** -0.5 - 1.0)


def effective_reserve(size_usd: float, impact: float) -> float:
    """The quote reserve a constant-product pool would need to show `impact`
    at `size_usd`.  Used to compare a measured curve with the indexer's TVL."""
    if size_usd <= 0:
        raise ValueError("size must be positive")
    p = _check_impact(impact)
    if p == 0.0:
        return math.inf
    return size_usd / ((1.0 - p) ** -0.5 - 1.0)


def proceeds(size_usd: float, impact: float, fee_bps: float = 0.0) -> float:
    """USD received after `impact` and an explicit fee (in basis points)."""
    if not (0.0 <= fee_bps < 10_000):
        raise ValueError("fee_bps must be in [0, 10000)")
    return size_usd * (1.0 - impact) * (1.0 - fee_bps / 10_000.0)


def ladder(quote_reserve_usd: float, targets: tuple[float, ...] = (0.01, 0.05, 0.10, 0.25)) -> list[tuple[float, float]]:
    """(impact, size) pairs a perfect constant-product pool would show."""
    return [(p, size_for_impact(p, quote_reserve_usd)) for p in targets]


def depth_share_of_tvl(impact: float, value_split: float = 0.5) -> float:
    """How much of a pool's total value sits on the quote side when the price
    is at `value_split` of its value in the base token... a modelling helper.

    A pool holding both sides at equal value has half its TVL on the quote
    side.  This is why a "5% depth" can never be a large fraction of TVL: at
    most 2.6% of the quote side, i.e. ~1.3% of a balanced pool's TVL.
    """
    _check_impact(impact)
    if not (0.0 < value_split <= 1.0):
        raise ValueError("value_split must be in (0, 1]")
    return value_split * ((1.0 - impact) ** -0.5 - 1.0)


def model_error(predicted: float, measured: float) -> float:
    """Signed relative error, guarded for zeros."""
    if measured <= EPS:
        return math.inf if predicted > EPS else 0.0
    return (predicted - measured) / measured
