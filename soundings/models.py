"""Plain data carriers.  No network, no maths, no rendering."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .format import target_pct as _target_text

SOL = "So11111111111111111111111111111111111111112"
USDC = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"


def _round(value: float | None, digits: int) -> float | None:
    """Round a figure that may be unknown; ``None`` stays ``None`` (JSON null)."""
    return None if value is None else round(value, digits)



@dataclass(frozen=True)
class TokenRef:
    """A token Soundings is asked to measure."""

    symbol: str
    mint: str
    decimals: int | None
    quote_mint: str
    venue: str  # where the token mainly trades, e.g. "pumpswap"
    note: str = ""

    @property
    def slug(self) -> str:
        return self.symbol.lower().replace(" ", "-")


@dataclass
class PoolSnapshot:
    """One pool as an indexer reported it at one moment."""

    address: str
    name: str
    dex: str
    base_mint: str
    quote_mint: str
    reserve_usd: float | None
    volume_24h_usd: float | None
    market_cap_usd: float | None
    created_at: str | None
    base_price_usd: float | None
    unique_traders_24h: int | None
    txns_24h: int | None = None
    source: str = "unknown"
    evidence: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "address": self.address,
            "name": self.name,
            "dex": self.dex,
            "base_mint": self.base_mint,
            "quote_mint": self.quote_mint,
            "reserve_usd": self.reserve_usd,
            "volume_24h_usd": self.volume_24h_usd,
            "market_cap_usd": self.market_cap_usd,
            "created_at": self.created_at,
            "source": self.source,
            "evidence": self.evidence,
        }


@dataclass
class QuotePoint:
    """One router answer: sell `size_usd`, receive `proceeds_usd`, pay `impact`."""

    size_usd: float
    impact: float
    proceeds_usd: float
    routes: tuple[str, ...]
    evidence: str = ""
    #: Set when the router could only be asked for a different size than the
    #: one ordered (a low-decimals token: $200 is 1 token = $300).  The figure
    #: is the size that was actually sent, and this sentence says so.
    request_note: str = ""

    @property
    def total_cost(self) -> float:
        """Fraction lost to impact plus fees: 1 - out/in."""
        if self.size_usd <= 0:
            return 1.0
        return max(0.0, 1.0 - self.proceeds_usd / self.size_usd)

    def to_dict(self) -> dict[str, Any]:
        return {
            "size_usd": round(self.size_usd, 2),
            "impact": round(self.impact, 6),
            "proceeds_usd": round(self.proceeds_usd, 2),
            "total_cost": round(self.total_cost, 6),
            "routes": list(self.routes),
            "evidence": self.evidence,
            "request_note": self.request_note,
        }


@dataclass
class Depth:
    """The estimated size that could be sold at an impact of at most `target`.

    The figure is an interpolation between two quoted sizes, not a size the
    router was asked for, so neither this docstring nor any rendered sentence
    presents it as executable capacity (v6.5, Y1).

    ``target`` is a **price impact** (the router's ``priceImpactPct``), not a
    price drop: a sale whose impact is 5% leaves the pool's mid price lower by
    more than 5% once the trade-size effect is counted.  Every rendered sentence
    says "price impact of ≤X%" — interpolated between measured quotes when the
    crossing was computed — and never "before a X% drop".
    """

    target: float
    depth_usd: float
    # "interpolated" (bracketed), "measured" (a two-quote bracket a caller
    # certifies as a measured crossing; ``depth_at()`` never emits it), "estimated-below",
    # "above-ladder"
    method: str
    lower: QuotePoint | None = None
    upper: QuotePoint | None = None
    note: str = ""
    #: The largest sale that was **actually quoted** at or below the target.
    #: The crossing itself was never asked for, so this is the measured rung a
    #: reader can check; ``None`` when no quoted rung was inside the target.
    measured_safe_usd: float | None = None
    measured_safe_impact: float | None = None
    #: The first measured rung past the target, for the same reason: it is the
    #: quote that shows where the interpolated crossing comes from above.
    next_rung_usd: float | None = None
    next_rung_impact: float | None = None

    def __post_init__(self) -> None:
        #: A depth may only call itself *measured* when both brackets exist: a
        #: crossing is two quotes, and ``bounded`` is derived from that word.
        #: (v6: the constructor used to accept ``Depth(…, "measured")`` with no
        #: quotes at all, so ``bounded`` was a claim without evidence.)
        if self.method in ("measured", "interpolated") and (
                self.lower is None or self.upper is None):
            raise ValueError(
                "a bracketed depth needs both bracketing quotes; use 'above-ladder' "
                "or 'estimated-below' when the target was not crossed"
            )
        if (self.method in ("measured", "interpolated")
                and self.lower is not None and self.upper is not None
                and self.lower.impact > self.upper.impact):
            raise ValueError("measured depth lower bracket is past the upper bracket")
    @property
    def kind(self) -> str:
        """What the number is, in one word, so no renderer has to infer it.

        ``interpolated`` — the threshold was crossed between two quotes and the
        size at which it crosses was computed between them.  The size itself
        was never quoted, so the number is not called *measured* (v6.1, G1).
        ``measured`` — a two-quote bracket a caller certifies as a measured
        crossing.  The live ladder does not produce it: :func:`soundings.depth.depth_at`
        returns an interpolation between two quotes, a lower bound or an estimate
        (v6.7, W10).
        ``lower-bound`` — the largest quote was still inside the target, so the
        true depth is at least this figure (it is not an interpolated crossing,
        and it is not an extrapolation either).
        ``estimate`` — the smallest quote was already past the target, so the
        figure is scaled along that quote's own implied curve: a shape
        assumption, never a measurement.
        """
        if self.method in ("measured", "interpolated"):
            return self.method
        if self.method == "above-ladder":
            return "lower-bound"
        return "estimate"

    @property
    def bounded(self) -> bool:
        """True when the figure sits between two measured quotes."""
        return self.kind in ("measured", "interpolated")

    def describe(self) -> str:
        if self.kind == "interpolated":
            lower = self.lower
            upper = self.upper
            if lower is None or upper is None:  # pragma: no cover - guarded above
                return f"${self.depth_usd:,.0f} (interpolated between measured quotes)"
            return (f"${self.depth_usd:,.0f} (interpolated between measured quotes at "
                    f"${lower.size_usd:,.0f} [{lower.impact * 100:.2f}%] and "
                    f"${upper.size_usd:,.0f} [{upper.impact * 100:.2f}%]; the size "
                    f"itself was not quoted)")
        if self.kind == "measured":
            return (f"${self.depth_usd:,.0f} (bracketed by measured quotes, at a "
                    f"price impact of at most {_target_text(self.target)})")
        if self.kind == "estimate":
            size = f"${self.lower.size_usd:,.0f}" if self.lower else "the smallest quote"
            return (f"about ${self.depth_usd:,.0f} (estimate: scaled from the {size} quote, "
                    f"which was already past the target — not a measurement)")
        size = f"${self.lower.size_usd:,.0f}" if self.lower else "the largest quote"
        return (f"at least ${self.depth_usd:,.0f} (lower bound: the {size} quote was still "
                f"inside the {_target_text(self.target)} impact target, so the true depth "
                f"is at or above this)")

    def to_dict(self) -> dict[str, Any]:
        return {
            "target": self.target,
            "depth_usd": round(self.depth_usd, 2),
            "method": self.method,
            "kind": self.kind,
            "bounded": self.bounded,
            "note": self.note,
            "lower": self.lower.to_dict() if self.lower else None,
            "upper": self.upper.to_dict() if self.upper else None,
            "measured_safe_usd": (None if self.measured_safe_usd is None
                                  else round(self.measured_safe_usd, 2)),
            "measured_safe_impact": self.measured_safe_impact,
            "next_rung_usd": (None if self.next_rung_usd is None
                              else round(self.next_rung_usd, 2)),
            "next_rung_impact": self.next_rung_impact,
        }


@dataclass
class TokenReport:
    """Everything measured about one token, with the evidence that supports it."""

    token: TokenRef
    price_usd: float | None
    reported_liquidity_usd: float | None
    reported_liquidity_basis: str
    volume_24h_usd: float | None
    market_cap_usd: float | None
    supply: float | None
    #: Reported TVL in pools whose quote side is another token.  ``None`` when
    #: the cash basis could not be read at all: the difference then exists but
    #: nobody measured it, and writing ``0.0`` said the token had no off-quote
    #: liquidity (v6.2, H2).
    off_quote_usd: float | None = None
    cash_liquidity_usd: float | None = None
    #: v6.7 (W1): *why* the cash-quoted TVL is zero, when it is zero.  A ``0.0``
    #: alone cannot tell a complete list that holds no cash-quoted pool from a
    #: cash-quoted pool that reported a $0 reserve, and the headline used to
    #: print the first reason over both.  ``None`` where the figure is not zero
    #: (and where the zero's cause predates this field).
    #:   "no_cash_pool"           — the list was read to its end and holds none
    #:   "zero_reserve_cash_pool" — a cash-quoted pool exists and reported $0
    cash_zero_reason: str | None = None
    pool_count: int = 0
    quotes: list[QuotePoint] = field(default_factory=list)
    depth: Depth | None = None
    wallets: list[dict[str, Any]] = field(default_factory=list)
    evidence: dict[str, str] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)

    #: Whether the token's *own* pool list was read **to the end of its
    #: pagination**.  When it was not (429, timeout, no recording), a row
    #: sampled from the front page is evidence of a pool, not a measurement of
    #: the token's TVL; the liquidity fields stay None and the report says so
    #: instead of printing a partial sum as a total (S-P2-18).
    pools_complete: bool = False
    #: The token's own list was read, but the indexer had (or might have) more
    #: pages than this run read.  The totals are then floors, marked as such.
    pools_partial: bool = False
    pools_pages_read: int = 0
    pool_source: str = "unknown"
    pool_status: int = 0
    #: At least one pool in the read list reported no **reserve**, so reported
    #: and cash-quoted TVL are floors rather than complete sums (a missing
    #: field stays missing; it is never counted as 0.0).
    reserve_partial: bool = False
    #: At least one pool reported no **24h volume**, so the volume total is a
    #: floor.  Kept apart from ``reserve_partial``: a complete TVL is not made
    #: into a bound by a missing volume figure (v6.2, H2).
    volume_partial: bool = False
    #: Backwards-compatible name for "the liquidity denominator is a floor":
    #: a missing pool field or a pool list that was not read to its end.  This
    #: is what the yield direction is decided on; volume is not part of it.
    liquidity_partial: bool = False
    #: Jupiter's own quote-side liquidity.  Kept apart from indexer TVL: it is
    #: a different quantity and must never fill the "reported TVL" column.
    router_liquidity_usd: float | None = None
    #: What the pools themselves say about flow (Coingecko/GeckoTerminal only).
    trades_24h: int | None = None
    unique_traders_24h: int | None = None
    top_pool_share: float | None = None
    #: Reported TVL divided by (price x supply): how much of the float's value
    #: sits in the pools at all.
    liquidity_to_float: float | None = None

    # derived, filled by metrics.py
    depth_yield: float | None = None
    #: Which way ``depth_yield`` can be wrong, and why — *the direction of the
    #: bound*, or ``None`` when there is none or the figure is not bounded.
    #: ``upper`` — the
    #: denominator (cash-quoted TVL) is a floor **and the depth is a measured
    #: size**, so the true ratio is at most the figure shown; ``lower`` — the depth
    #: is a lower bound, so the ratio is at least it; ``estimate`` — the depth rests
    #: on a shape assumption; ``unknown-direction`` — a floor denominator over an
    #: interpolation, a lower bound or an estimate, where neither direction is
    #: claimed (v6.6, Z3: an interpolation is not an upper bound; v6.10, N3: an
    #: estimate need not sit on either side).  ``None`` — no bound: an interpolated numerator over
    #: a complete denominator used to ship the word ``measured`` here, which said
    #: the numerator was a measurement it never was (v6.7, W2).
    depth_yield_bound: str | None = None
    depth_share_of_reported: float | None = None
    churn: float | None = None
    fragility: float | None = None
    impact_at_10k_bps: float | None = None
    trades_per_trader: float | None = None
    volume_per_trader_usd: float | None = None
    position_usd: float | None = None
    position_cost_bps: float | None = None
    #: ``measured`` (interpolated inside the ladder) or ``beyond-ladder`` (the
    #: position is larger than the largest quote, so the figure is a floor on
    #: the cost and is printed with ``≥``).
    position_cost_kind: str | None = None
    position_share_of_depth: float | None = None
    #: A sentence about *this* run's snapshot for the token (volume, reserve),
    #: generated in metrics.enrich.  The desk's static `TokenRef.note` says why
    #: the token was picked; it is not a claim about the numbers beside it.
    desk_note: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "symbol": self.token.symbol,
            "mint": self.token.mint,
            "quote_mint": self.token.quote_mint,
            "venue": self.token.venue,
            "note": self.desk_note or self.token.note,
            "price_usd": self.price_usd,
            "reported_liquidity_usd": self.reported_liquidity_usd,
            "reported_liquidity_basis": self.reported_liquidity_basis,
            "off_quote_usd": (None if self.off_quote_usd is None
                              else round(self.off_quote_usd, 2)),
            "cash_liquidity_usd": self.cash_liquidity_usd,
            "cash_zero_reason": self.cash_zero_reason,
            "pool_count": self.pool_count,
            "pools_complete": self.pools_complete,
            "pools_partial": self.pools_partial,
            "pools_pages_read": self.pools_pages_read,
            "liquidity_partial": self.liquidity_partial,
            "reserve_partial": self.reserve_partial,
            "volume_partial": self.volume_partial,
            "pool_source": self.pool_source,
            "pool_status": self.pool_status,
            "router_liquidity_usd": self.router_liquidity_usd,
            "trades_24h": self.trades_24h,
            "unique_traders_24h": self.unique_traders_24h,
            "top_pool_share": self.top_pool_share,
            "liquidity_to_float": self.liquidity_to_float,
            "volume_24h_usd": self.volume_24h_usd,
            "market_cap_usd": self.market_cap_usd,
            "supply": self.supply,
            "depth": self.depth.to_dict() if self.depth else None,
            "depth_yield": self.depth_yield,
            "depth_yield_bound": self.depth_yield_bound,
            "depth_share_of_reported": self.depth_share_of_reported,
            "churn": self.churn,
            "fragility": self.fragility,
            "impact_at_10k_bps": self.impact_at_10k_bps,
            "trades_per_trader": self.trades_per_trader,
            "volume_per_trader_usd": self.volume_per_trader_usd,
            "position_usd": self.position_usd,
            "position_cost_bps": self.position_cost_bps,
            "position_cost_kind": self.position_cost_kind,
            "position_share_of_depth": self.position_share_of_depth,
            "quotes": [q.to_dict() for q in self.quotes],
            "wallets": self.wallets,
            "warnings": self.warnings,
            "evidence": self.evidence,
        }


@dataclass
class Aggregate:
    """Desk totals.  Every one of them is ``None`` when nothing was measured.

    v6.1 (G2): these fields used to be ``0.0`` when the sample was empty, so a
    run that measured nothing printed "$0 reported liquidity" — a statement
    about the market that the run had no evidence for.  A missing measurement
    stays ``None`` here and serialises as JSON ``null``.
    """

    count: int  # tokens whose exit depth was measured
    total_reported_liquidity_usd: float | None
    total_basis_liquidity_usd: float | None  # measured cash-quoted TVL only, never estimated
    #: Over the tokens whose cash basis was readable.  ``None`` when no token's
    #: cash basis was readable: the difference was never computed, and a summed
    #: ``0.0`` is a false measured zero (v6.3, V5).
    total_off_quote_usd: float | None
    total_depth_usd: float | None  # exit depth of every measured token
    median_depth_usd: float | None
    median_depth_yield: float | None
    median_churn: float | None
    shallow_count: int  # tokens whose 5% depth is under $10,000
    #: Σ exit depth (interpolated between quoted rungs where no size was quoted)
    #: ÷ Σ cash-quoted TVL, over the tokens that have BOTH figures.  It is *not*
    #: volume-weighted (the old field name said it was); see
    #: :func:`soundings.metrics.aggregate`.  v6.8 (S3): no figure in this sum is
    #: called "measured" — five of five live depths are interpolations.
    depth_to_cash_yield: float | None
    #: How the headline keeps itself honest (S-P1-10): the denominator, how many
    #: of those tokens had a measured cash-quoted TVL, and what was left out.
    tokens_total: int = 0
    cash_measured_count: int = 0
    #: The strict intersection the weighted yield is computed on: tokens with
    #: BOTH a readable cash TVL and a measured depth.  Numerator, denominator
    #: and the count printed next to the ratio all come from this one list.
    basis_with_depth_count: int = 0
    #: ``None`` when the intersection is empty — no token has both figures — so
    #: JSON consumers read an unknown, not a zero (v6.3, V5).
    total_basis_with_depth_usd: float | None = None
    #: How many samples each median rests on, so a median of one is visible.
    median_depth_samples: int = 0
    median_depth_yield_samples: int = 0
    median_churn_samples: int = 0
    #: The token whose depth sits at the median; its depth (with its brackets
    #: and its largest measured safe rung) is what a single-token sentence
    #: quotes.  Rendering it here keeps the headline and the table agreeing.
    #: Only filled for an **odd** sample: with an even count the median is the
    #: average of two tokens, and attaching one token's brackets to it would
    #: describe a number that token does not have (v6.2, H1).
    representative_depth: Any = None
    #: The distinct depth kinds in the median's own sample, so a median of lower
    #: bounds can read "at least" instead of "an estimated" (v6.8, S4).
    median_depth_kinds: list[str] = field(default_factory=list)
    #: The distinct ``Depth.kind`` values in the sample, so a sentence about the
    #: median of several tokens can name what the figures actually are
    #: (interpolated / lower bound / estimate) without borrowing one token's.
    depth_kinds: list[str] = field(default_factory=list)
    #: Tokens whose TVL or volume total is a floor (a pool field was missing,
    #: or the pool list had more pages than were read).
    partial_liquidity_symbols: list[str] = field(default_factory=list)
    #: v6.7 (W4): TVL floors and volume floors, apart — a complete volume beside a
    #: missing reserve field is not a volume floor, and one sentence for both said
    #: it was.
    tvl_floor_symbols: list[str] = field(default_factory=list)
    volume_floor_symbols: list[str] = field(default_factory=list)
    #: v6.7 (W1): tokens whose cash-quoted TVL is a measured ``$0``, split by why:
    #: a complete list with no cash-quoted pool, or a cash-quoted pool that
    #: reported a $0 reserve.  The value is right either way; the sentence that
    #: explains it is not the same sentence.
    zero_reserve_cash_symbols: list[str] = field(default_factory=list)
    no_cash_pool_symbols: list[str] = field(default_factory=list)
    #: Tokens whose TVL is not a floor but unknown: the pool list was read and
    #: no pool in it reported a reserve at all.  Kept apart from the floor list
    #: so the headline does not call an unknown sum a lower bound (v6, N3).
    unknown_liquidity_symbols: list[str] = field(default_factory=list)
    #: Tokens whose depth is a lower bound rather than a measured crossing.
    lower_bound_depth_symbols: list[str] = field(default_factory=list)
    #: Tokens whose depth is an estimate (the smallest quote was already past
    #: the target), so the figure rests on a shape assumption.
    estimated_depth_symbols: list[str] = field(default_factory=list)
    #: The distinct depth kinds **inside the ratio intersection** (tokens with
    #: both a cash TVL and a depth).  "at least", "about" and "only" describe
    #: the summed numerator, so they must be read from the tokens that form it,
    #: not from the whole desk (v6.3, V2).
    ratio_depth_kinds: list[str] = field(default_factory=list)
    #: True when every token that has a readable cash TVL and no depth failed at
    #: the router ("no usable quote rung").  When false, the headline must not
    #: say the tokens had no router route: the depth can be missing for another
    #: reason (no price, no decimals), and the warnings say which (v6.3, V6).
    no_depth_all_router: bool = False
    #: cash where measured, reported TVL otherwise — for orientation only; no
    #: headline figure is ever built from it.
    total_basis_including_unmeasured_usd: float | None = None
    #: ``None`` when the intersection is empty (v6.3, V5).
    total_depth_on_cash_basis_usd: float | None = None
    unmeasured_cash_symbols: list[str] = field(default_factory=list)
    #: Tokens in the yield intersection whose cash-quoted TVL is a floor; with a
    #: measured depth in the numerator the ratio is an upper bound and the
    #: headline says "at most".
    basis_floor_symbols: list[str] = field(default_factory=list)
    #: Tokens whose ratio has no direction at all: a floor denominator (the
    #: true denominator is at least the sum read) and a numerator that is not a
    #: measured size — an interpolation (either side of the printed size), a lower
    #: bound (at least) or an estimate (about).  The two directions cancel, so the
    #: desk ratio says `(direction unknown)` rather than a one-ended bound.
    #: v6.8 (S9): this is the JSON field ``yield_without_direction_symbols``.  It
    #: is **not** the list of tokens whose ``depth_yield_bound`` is
    #: ``unknown-direction``: that field exists only where the denominator is a
    #: floor, and a token with no readable cash-quoted TVL has no ratio to carry a
    #: direction at all (``depth_yield_bound`` is ``null``).  The two are
    #: different answers to different questions, so the name now says which one
    #: this list answers.
    yield_without_direction_symbols: list[str] = field(default_factory=list)

    @property
    def unknown_yield_symbols(self) -> list[str]:
        """Deprecated alias for :attr:`yield_without_direction_symbols`.

        The pre-0.6.8 name is kept so existing callers do not crash; the JSON
        field was renamed because it read as the union of every token whose
        bound says ``unknown-direction``, which it never was.
        """
        return self.yield_without_direction_symbols
    #: Tokens whose reported TVL was not readable this run (their pool list
    #: answered 429/timeout).  Kept separate from the cash list: depth can be
    #: measured without an indexer, but TVL cannot.
    unmeasured_liquidity_symbols: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "count": self.count,
            "tokens_total": self.tokens_total,
            "cash_measured_count": self.cash_measured_count,
            "basis_with_depth_count": self.basis_with_depth_count,
            "basis_floor_symbols": list(self.basis_floor_symbols),
            "yield_without_direction_method": (
                "null = no claimable bound (complete cash-quoted denominator with an "
                "interpolated depth); unknown-direction = no direction is claimed (a floor "
                "denominator combined with a depth that is a lower bound, an interpolation "
                "or an estimate: the floor lowers the true ratio, while a lower bound sits "
                "at or above the printed figure and an interpolation or an estimate need "
                "not), each token's depth_yield_bound says which"),
            "yield_without_direction_symbols": list(self.yield_without_direction_symbols),
            "total_basis_with_depth_usd": _round(self.total_basis_with_depth_usd, 2),
            "partial_liquidity_symbols": list(self.partial_liquidity_symbols),
            "tvl_floor_symbols": list(self.tvl_floor_symbols),
            "volume_floor_symbols": list(self.volume_floor_symbols),
            "zero_reserve_cash_symbols": list(self.zero_reserve_cash_symbols),
            "no_cash_pool_symbols": list(self.no_cash_pool_symbols),
            "unknown_liquidity_symbols": list(self.unknown_liquidity_symbols),
            "lower_bound_depth_symbols": list(self.lower_bound_depth_symbols),
            "estimated_depth_symbols": list(self.estimated_depth_symbols),
            "unmeasured_cash_symbols": list(self.unmeasured_cash_symbols),
            "unmeasured_liquidity_symbols": list(self.unmeasured_liquidity_symbols),
            "total_reported_liquidity_usd": _round(self.total_reported_liquidity_usd, 2),
            "total_basis_liquidity_usd": _round(self.total_basis_liquidity_usd, 2),
            "total_basis_including_unmeasured_usd": _round(self.total_basis_including_unmeasured_usd, 2),
            "total_off_quote_usd": _round(self.total_off_quote_usd, 2),
            "total_depth_usd": _round(self.total_depth_usd, 2),
            "total_depth_on_cash_basis_usd": _round(self.total_depth_on_cash_basis_usd, 2),
            "median_depth_usd": _round(self.median_depth_usd, 2),
            "median_depth_yield": _round(self.median_depth_yield, 6),
            "median_churn": _round(self.median_churn, 3),
            "median_depth_samples": self.median_depth_samples,
            "median_depth_kinds": list(self.median_depth_kinds),
            "median_depth_yield_samples": self.median_depth_yield_samples,
            "median_churn_samples": self.median_churn_samples,
            "depth_kinds": list(self.depth_kinds),
            "ratio_depth_kinds": list(self.ratio_depth_kinds),
            "no_depth_all_router": self.no_depth_all_router,
            "representative_kind": (getattr(self.representative_depth, "kind", None)
                                    if self.representative_depth is not None else None),
            "shallow_count": self.shallow_count,
            "depth_to_cash_yield": _round(self.depth_to_cash_yield, 6),
            "depth_to_cash_yield_definition": (
                "sum of exit depth at the target (interpolated between quoted rungs where "
                "no size was quoted) divided by the cash-quoted TVL of the same tokens; "
                "not volume-weighted"),
        }

    @property
    def volume_weighted_depth_yield(self) -> float | None:
        """Deprecated alias for :attr:`depth_to_cash_yield`.

        The ratio was never volume-weighted; the name is kept only so older
        callers do not crash.  New code and the JSON use ``depth_to_cash_yield``.
        """
        return self.depth_to_cash_yield


@dataclass
class MarketReport:
    generated_at: str
    mode: str
    target_impact: float
    ladder: tuple[int, ...]
    tokens: list[TokenReport]
    aggregate: Aggregate | None
    sources: list[dict[str, Any]]
    warnings: list[str] = field(default_factory=list)
    headline: str = ""
    launches: dict[str, Any] = field(default_factory=dict)
    market_context: dict[str, Any] = field(default_factory=dict)
    position_usd: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "generated_at": self.generated_at,
            "mode": self.mode,
            "target_impact": self.target_impact,
            "ladder": list(self.ladder),
            "headline": self.headline,
            "position_usd": self.position_usd,
            "aggregate": self.aggregate.to_dict() if self.aggregate else None,
            "tokens": [t.to_dict() for t in self.tokens],
            "sources": self.sources,
            "launches": self.launches,
            "market_context": self.market_context,
            "warnings": self.warnings,
        }
