"""Plain data carriers.  No network, no maths, no rendering."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

SOL = "So11111111111111111111111111111111111111112"
USDC = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"


@dataclass(frozen=True)
class TokenRef:
    """A token Soundings is asked to measure."""

    symbol: str
    mint: str
    decimals: int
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
    source: str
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
        }


@dataclass
class Depth:
    """The answer to 'how much can leave before the price falls `target`'."""

    target: float
    depth_usd: float
    method: str  # "measured" (bracketed), "extrapolated-below", "above-ladder"
    lower: QuotePoint | None = None
    upper: QuotePoint | None = None
    note: str = ""

    @property
    def bounded(self) -> bool:
        return self.method == "measured"

    def describe(self) -> str:
        if self.method == "measured":
            return f"${self.depth_usd:,.0f} (bracketed by measured quotes)"
        if self.method == "extrapolated-below":
            return f"${self.depth_usd:,.0f} (below the smallest measured quote)"
        return f"${self.depth_usd:,.0f} (greater than the largest measured quote)"

    def to_dict(self) -> dict[str, Any]:
        return {
            "target": self.target,
            "depth_usd": round(self.depth_usd, 2),
            "method": self.method,
            "bounded": self.bounded,
            "note": self.note,
            "lower": self.lower.to_dict() if self.lower else None,
            "upper": self.upper.to_dict() if self.upper else None,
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
    off_quote_usd: float = 0.0
    cash_liquidity_usd: float | None = None
    pool_count: int = 0
    quotes: list[QuotePoint] = field(default_factory=list)
    depth: Depth | None = None
    wallets: list[dict[str, Any]] = field(default_factory=list)
    evidence: dict[str, str] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)

    # derived, filled by metrics.py
    depth_yield: float | None = None
    depth_share_of_reported: float | None = None
    churn: float | None = None
    fragility: float | None = None
    impact_at_10k_bps: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "symbol": self.token.symbol,
            "mint": self.token.mint,
            "quote_mint": self.token.quote_mint,
            "venue": self.token.venue,
            "note": self.token.note,
            "price_usd": self.price_usd,
            "reported_liquidity_usd": self.reported_liquidity_usd,
            "reported_liquidity_basis": self.reported_liquidity_basis,
            "off_quote_usd": self.off_quote_usd,
            "cash_liquidity_usd": self.cash_liquidity_usd,
            "pool_count": self.pool_count,
            "volume_24h_usd": self.volume_24h_usd,
            "market_cap_usd": self.market_cap_usd,
            "supply": self.supply,
            "depth": self.depth.to_dict() if self.depth else None,
            "depth_yield": self.depth_yield,
            "depth_share_of_reported": self.depth_share_of_reported,
            "churn": self.churn,
            "fragility": self.fragility,
            "impact_at_10k_bps": self.impact_at_10k_bps,
            "quotes": [q.to_dict() for q in self.quotes],
            "wallets": self.wallets,
            "warnings": self.warnings,
            "evidence": self.evidence,
        }


@dataclass
class Aggregate:
    count: int  # tokens whose exit depth was measured
    total_reported_liquidity_usd: float
    total_basis_liquidity_usd: float  # measured cash-quoted TVL only, never estimated
    total_off_quote_usd: float
    total_depth_usd: float  # exit depth of every measured token
    median_depth_usd: float
    median_depth_yield: float
    median_churn: float
    shallow_count: int  # tokens whose 5% depth is under $10,000
    volume_weighted_depth_yield: float  # depth ÷ cash basis, over the measured tokens only
    #: How the headline keeps itself honest (S-P1-10): the denominator, how many
    #: of those tokens had a measured cash-quoted TVL, and what was left out.
    tokens_total: int = 0
    cash_measured_count: int = 0
    #: cash where measured, reported TVL otherwise — for orientation only; no
    #: headline figure is ever built from it.
    total_basis_including_unmeasured_usd: float = 0.0
    total_depth_on_cash_basis_usd: float = 0.0
    unmeasured_cash_symbols: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "count": self.count,
            "tokens_total": self.tokens_total,
            "cash_measured_count": self.cash_measured_count,
            "unmeasured_cash_symbols": list(self.unmeasured_cash_symbols),
            "total_reported_liquidity_usd": round(self.total_reported_liquidity_usd, 2),
            "total_basis_liquidity_usd": round(self.total_basis_liquidity_usd, 2),
            "total_basis_including_unmeasured_usd": round(self.total_basis_including_unmeasured_usd, 2),
            "total_off_quote_usd": round(self.total_off_quote_usd, 2),
            "total_depth_usd": round(self.total_depth_usd, 2),
            "total_depth_on_cash_basis_usd": round(self.total_depth_on_cash_basis_usd, 2),
            "median_depth_usd": round(self.median_depth_usd, 2),
            "median_depth_yield": round(self.median_depth_yield, 6),
            "median_churn": round(self.median_churn, 3),
            "shallow_count": self.shallow_count,
            "volume_weighted_depth_yield": round(self.volume_weighted_depth_yield, 6),
        }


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

    def to_dict(self) -> dict[str, Any]:
        return {
            "generated_at": self.generated_at,
            "mode": self.mode,
            "target_impact": self.target_impact,
            "ladder": list(self.ladder),
            "headline": self.headline,
            "aggregate": self.aggregate.to_dict() if self.aggregate else None,
            "tokens": [t.to_dict() for t in self.tokens],
            "sources": self.sources,
            "launches": self.launches,
            "warnings": self.warnings,
        }
