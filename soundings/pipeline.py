"""The pipeline: universe -> prices -> measured ladders -> one report.

Every branch that can fail has a written-down fallback, and every fallback
leaves a mark in the ledger.  A report that quietly said "$0" for a source it
could not read would be worse than no report.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from statistics import median
from typing import Any

from . import metrics
from .address import is_address
from .config import MAJORS, Settings
from .depth import depth_at
from .desk import BY_MINT, DESK
from .errors import ProviderError, SoundingsError
from .http import describe_status
from .models import SOL, Depth, MarketReport, PoolSnapshot, QuotePoint, TokenRef, TokenReport
from .providers.base import as_float, as_int
from .providers.coingecko import CoinGecko
from .providers.fixtures import Fixtures
from .providers.geckoterminal import GeckoTerminal
from .providers.jupiter import Jupiter
from .providers.solana_rpc import SolanaRpc
from .provenance import Ledger

LAUNCH_RESERVE_FLOOR = 1_000.0
REFERENCE_SIZE_USD = 10_000.0


@dataclass
class RunResult:
    report: MarketReport
    ledger: Ledger
    notes: list[str] = field(default_factory=list)


@dataclass
class _Universe:
    pools: list[PoolSnapshot]
    source: str
    evidence: str


def build_report(settings: Settings, wallet: str | None = None,
                 symbols: list[str] | None = None, mints: list[str] | None = None,
                 synthetic: bool = False) -> RunResult:
    ledger = Ledger()
    fixtures = Fixtures(settings.fixture_dir)
    cg = CoinGecko(settings, fixtures=fixtures)
    gt = GeckoTerminal(settings, fixtures=fixtures)
    jup = Jupiter(settings, fixtures=fixtures)
    rpc = SolanaRpc(settings, fixtures=fixtures)

    chosen = _select(symbols) if symbols else ([] if mints else list(DESK))
    if mints:
        chosen = chosen + _resolve_mints(mints, gt, jup)
    if not chosen:
        raise SoundingsError("nothing to measure: pass --symbol or --mint")
    if wallet is not None:
        _check_wallet(wallet, settings, synthetic)
    universe = _load_universe(cg, gt, ledger)
    prices = _load_prices(jup, [t.mint for t in chosen], ledger)

    reports: list[TokenReport] = []
    for token in chosen:
        reports.append(_measure_token(token, universe, prices, jup, gt, rpc, ledger, settings, wallet))

    launches = {} if (mints and not symbols) else _launch_watch(cg, ledger)

    aggregate = metrics.aggregate(reports)
    headline = metrics.headline(aggregate, settings.target_impact)
    warnings = _collect_warnings(reports, universe)
    generated_at = max((e.fetched_at for e in ledger.entries.values()), default="unknown")

    report = MarketReport(
        generated_at=generated_at,
        mode=settings.mode,
        target_impact=settings.target_impact,
        ladder=settings.ladder,
        tokens=reports,
        aggregate=aggregate,
        sources=ledger.source_summary(),
        warnings=warnings,
        headline=headline,
        launches=launches,
    )
    return RunResult(report=report, ledger=ledger, notes=universe_source_note(universe))


def universe_source_note(universe: _Universe) -> list[str]:
    return [f"pool universe read from {universe.source} ({len(universe.pools)} pools)"]


def _select(symbols: list[str] | None) -> list[TokenRef]:
    if not symbols:
        return list(DESK)
    wanted = {s.strip().upper() for s in symbols}
    chosen = [t for t in DESK if t.symbol.upper() in wanted]
    unknown = wanted - {t.symbol.upper() for t in DESK}
    if unknown:
        raise SoundingsError(f"unknown token(s): {', '.join(sorted(unknown))}")
    return chosen


def _check_wallet(wallet: str, settings: Settings, synthetic: bool) -> None:
    """Refuse a wallet we cannot honestly answer for.

    Two separate mistakes are possible here and both used to be silent: a
    string that is not an address at all, and an offline run that replays the
    recorded demo balance as if it were the caller's.
    """
    if not is_address(wallet):
        raise SoundingsError(
            f"{wallet.strip()!r} is not a Solana address (base58, 32 bytes, 32-44 characters)")
    if not settings.live and not synthetic:
        raise SoundingsError(
            "offline mode cannot read on-chain balances; add --synthetic to replay the "
            "recorded demo wallet, or run `scan --live --wallet <address>`")


def _resolve_mints(mints: list[str], gt: GeckoTerminal, jup: Jupiter) -> list[TokenRef]:
    """Turn ``--mint`` arguments into token refs.

    A mint the desk already carries reuses the desk's own description (and so
    its recorded fixtures offline); anything else is resolved from the
    indexers at the moment of the scan.
    """
    answered: set[str] = set()
    out: list[TokenRef] = []
    for raw in mints:
        mint = (raw or "").strip()
        if not mint:
            continue
        if not is_address(mint):
            raise SoundingsError(
                f"{mint!r} is not a Solana mint address (base58, 32 bytes, 32-44 characters)")
        if mint in answered:
            continue
        out.append(BY_MINT[mint] if mint in BY_MINT else token_from_mint(mint, gt, jup))
        answered.add(mint)
    return out


def token_from_mint(mint: str, gt: GeckoTerminal, jup: Jupiter) -> TokenRef:
    """Describe any Solana mint well enough to measure it.

    The indexer names the token and its decimals and prices it; the router's
    token search is the second opinion on decimals when the indexer has no
    record.  If neither knows the mint, it is still measured — with the mint
    itself as the label — rather than dropped from the report.
    """
    slug = f"mint-{mint.lower()}"
    info = gt.token_info(slug, mint)
    pools_fetched = gt.token_pools(slug, mint)
    pools = pools_fetched.data if pools_fetched.ok and pools_fetched.data else []

    symbol = str((info.data or {}).get("symbol") or "").strip() if info.ok else ""
    decimals = (info.data or {}).get("decimals") if info.ok else None
    if not symbol or decimals is None:
        meta = jup.token(slug, mint)
        row = meta.data if meta.ok and isinstance(meta.data, dict) else {}
        symbol = symbol or str(row.get("symbol") or "").strip()
        decimals = decimals if decimals is not None else as_int(row.get("decimals"))
    if not symbol:
        symbol = mint[:6]
    if not isinstance(decimals, int) or not (0 <= decimals <= 18):
        decimals = 6

    base_pools = [p for p in pools if p.base_mint == mint]
    cash_pool = next((p for p in base_pools if p.quote_mint in MAJORS), None)
    if cash_pool is None and base_pools:
        cash_pool = max(base_pools, key=lambda p: p.reserve_usd or 0.0)
    venue = "unknown"
    if cash_pool is not None:
        venue = cash_pool.dex or "unknown"
    elif pools:
        venue = pools[0].dex or "unknown"
    quote_mint = cash_pool.quote_mint if cash_pool and cash_pool.quote_mint else SOL

    return TokenRef(
        symbol=symbol,
        mint=mint,
        decimals=decimals,
        quote_mint=quote_mint,
        venue=venue,
        note="any mint: resolved from the indexers" if pools else "any mint: no pool snapshot yet",
    )


def _load_universe(cg: CoinGecko, gt: GeckoTerminal, ledger: Ledger) -> _Universe:
    """Coingecko first; GeckoTerminal when Coingecko will not talk.

    Both indexers return the same pool schema, so the fallback changes the
    label on the numbers and nothing else.
    """
    attempts: list[tuple[str, str, Any]] = []
    try:
        fetched = cg.top_pools(page=1)
        if fetched.ok and fetched.data:
            ledger.add(key="source.cg.pools", label="Coingecko pool universe",
                       value=len(fetched.data), unit="pools", source=fetched.source,
                       endpoint=fetched.url, status=fetched.status, fetched_at=fetched.fetched_at)
            return _Universe(fetched.data, "coingecko", "source.cg.pools")
        attempts.append(("coingecko", "returned no pools", fetched))
        ledger.add(key="source.cg.pools", label="Coingecko pool universe",
                   value=None, unit="pools", source="coingecko",
                   endpoint="/onchain/networks/solana/pools", status=fetched.status,
                   fetched_at=fetched.fetched_at, note=fetched.error or "no pools returned")
    except ProviderError as exc:
        attempts.append(("coingecko", str(exc), None))
        ledger.add(key="source.cg.pools", label="Coingecko pool universe",
                   value=None, unit="pools", source="coingecko",
                   endpoint="/onchain/networks/solana/pools", status=exc.status,
                   fetched_at="unknown", note=str(exc))

    pools: list[PoolSnapshot] = []
    for page in (1, 2):
        try:
            fetched = gt.top_pools(page=page)
            if fetched.ok and fetched.data:
                pools.extend(fetched.data)
                ledger.add(key=f"source.gt.pools.p{page}",
                           label=f"GeckoTerminal pool universe, page {page}",
                           value=len(fetched.data), unit="pools", source=fetched.source,
                           endpoint=fetched.url, status=fetched.status,
                           fetched_at=fetched.fetched_at)
            else:
                ledger.add(key=f"source.gt.pools.p{page}",
                           label=f"GeckoTerminal pool universe, page {page}",
                           value=None, unit="pools", source="geckoterminal",
                           endpoint=f"/networks/solana/pools?page={page}", status=fetched.status,
                           fetched_at=fetched.fetched_at, note="empty")
        except ProviderError as exc:
            ledger.add(key=f"source.gt.pools.p{page}",
                       label=f"GeckoTerminal pool universe, page {page}",
                       value=None, unit="pools", source="geckoterminal",
                       endpoint=f"/networks/solana/pools?page={page}", status=exc.status,
                       fetched_at="unknown", note=str(exc))
    if not pools:
        raise SoundingsError("no pool universe could be read from Coingecko or GeckoTerminal")
    return _Universe(pools, "geckoterminal", "source.gt.pools.p1")


def _load_prices(jup: Jupiter, mints: list[str], ledger: Ledger) -> dict[str, dict[str, Any]]:
    fetched = jup.prices(mints)
    ledger.add(key="source.jupiter.price", label="Jupiter price snapshot",
               value=len(fetched.data or {}), unit="tokens", source=fetched.source,
               endpoint=fetched.url, status=fetched.status, fetched_at=fetched.fetched_at,
               note=fetched.error)
    return fetched.data or {}


def _measure_token(token: TokenRef, universe: _Universe, prices: dict[str, dict[str, Any]],
                   jup: Jupiter, gt: GeckoTerminal, rpc: SolanaRpc, ledger: Ledger,
                   settings: Settings, wallet: str | None) -> TokenReport:
    slug = token.slug
    fetched_pools = gt.token_pools(slug, token.mint)
    if fetched_pools.ok and fetched_pools.data:
        rows = fetched_pools.data
        pools_stamp = fetched_pools.fetched_at
        pool_endpoint = fetched_pools.url
        pool_gap = ""
    else:
        rows = [p for p in universe.pools if p.base_mint == token.mint]
        pools_stamp = _stamp(ledger, universe.evidence)
        pool_endpoint = fetched_pools.url
        if fetched_pools.status == 200:
            pool_gap = "the token's pool list came back empty"
        elif fetched_pools.status == -2:
            pool_gap = "the token's pool list was not recorded in this fixture set"
        else:
            pool_gap = f"the token's pool list answered {describe_status(fetched_pools.status)}"

    reported = sum(p.reserve_usd or 0.0 for p in rows)
    cash = sum(p.reserve_usd or 0.0 for p in rows if p.quote_mint in MAJORS)
    off_quote = max(reported - cash, 0.0)
    volume = sum(p.volume_24h_usd or 0.0 for p in rows)
    mcap = next((p.market_cap_usd for p in rows if p.market_cap_usd), None)

    warning_list: list[str] = []
    evidence: dict[str, str] = {}

    evidence["pools"] = ledger.add(
        key=f"pools.{slug}", label=f"{token.symbol} pool snapshot", value=len(rows),
        unit="pools", source=fetched_pools.source, endpoint=pool_endpoint,
        status=fetched_pools.status, fetched_at=pools_stamp,
        note=(pool_gap + "; pools sampled from the universe instead") if pool_gap else "",
    ).key
    if pool_gap and rows:
        warning_list.append(
            f"pool snapshot unavailable ({pool_gap}); pools sampled from the universe")

    price_row = prices.get(token.mint) or {}
    price = as_float(price_row.get("price_usd"))
    price_source, price_endpoint = "jupiter", "/price/v3"
    price_status = 200 if price else 0
    price_note = "" if price else "no price returned for this mint"
    price_stamp = _stamp(ledger, "source.jupiter.price")

    if not price:
        # Fallback 1: the indexer's own snapshot for the mint.  A token whose
        # row is missing from /price/v3 is not a token that cannot be measured;
        # it is a token whose price has to come from somewhere else.
        info = gt.token_info(slug, token.mint)
        info_price = as_float((info.data or {}).get("price_usd")) if info.ok else None
        if info_price:
            price = info_price
            price_source, price_endpoint, price_status = info.source, info.url, info.status
            price_stamp = info.fetched_at
            price_note = "price table had no row; indexer snapshot used"
            warning_list.append("price taken from the indexer snapshot; /price/v3 had no row")
    if not price:
        # Fallback 2: the router's token search, which carries a usdPrice.
        meta = jup.token(slug, token.mint)
        meta_price = as_float((meta.data or {}).get("usdPrice")) if meta.ok else None
        if meta_price:
            price = meta_price
            price_source, price_endpoint, price_status = meta.source, meta.url, meta.status
            price_stamp = meta.fetched_at
            price_note = "price table had no row; token search used"
            warning_list.append("price taken from Jupiter's token search; /price/v3 had no row")
    if not price:
        # Fallback 3: the pools themselves, which carry a base-token price.
        pool_prices = [p.base_price_usd for p in rows
                       if p.base_mint == token.mint and p.base_price_usd]
        if pool_prices:
            price = float(median(pool_prices))
            price_source, price_endpoint, price_status = rows[0].source, "pool base_token_price_usd", 200
            price_stamp = pools_stamp
            price_note = f"price table had no row; median of {len(pool_prices)} pool price(s) used"
            warning_list.append("price taken from pool snapshots; /price/v3 had no row")
    if not price:
        price_status = 0
        price_note = "no price from /price/v3, the indexer, token search or the pools"

    evidence["price"] = ledger.add(
        key=f"price.{slug}", label=f"{token.symbol} price",
        value=price, unit="USD", source=price_source,
        endpoint=price_endpoint, status=price_status,
        fetched_at=price_stamp, note=price_note,
    ).key

    if rows:
        basis = "indexer TVL across every listed pool (both sides)"
        basis_note = (f"{len(rows)} pool(s), {len({p.dex for p in rows})} venue(s); "
                      f"pools quoted in another token hold ${off_quote:,.0f}")
        ref = ledger.add(key=f"liq.{slug}", label=f"{token.symbol} reported liquidity",
                         value=reported, unit="USD", source=rows[0].source,
                         endpoint=pool_endpoint, status=200,
                         fetched_at=pools_stamp, note=basis_note)
    else:
        jup_liq = as_float(price_row.get("liquidity_usd"))
        reported = jup_liq or 0.0
        basis = "router-reported liquidity (quote side)" if jup_liq else "unavailable"
        ref = ledger.add(key=f"liq.{slug}", label=f"{token.symbol} reported liquidity",
                         value=jup_liq, unit="USD", source="jupiter",
                         endpoint="/price/v3 liquidity", status=200 if jup_liq else 0,
                         fetched_at=_stamp(ledger, "source.jupiter.price"),
                         note=pool_gap or "no indexer pool matched this mint")
        warning_list.append(f"no indexer pool matched ({pool_gap or 'no pools returned'}); "
                            "liquidity taken from the router")
    evidence["liquidity"] = ref.key

    if rows:
        evidence["cash"] = ledger.add(
            key=f"cash.{slug}", label=f"{token.symbol} cash-quoted liquidity", value=cash,
            unit="USD", source=rows[0].source, endpoint=pool_endpoint, status=200,
            fetched_at=pools_stamp,
            note="TVL of pools quoted in SOL, USDC or USDT: the part a holder can sell into for a cash asset",
        ).key
    else:
        # No pool snapshot: the cash-quoted share is *unknown*, not zero.  Record
        # the gap under the same key so the report can cite it and print "n/a".
        evidence["cash"] = ledger.add(
            key=f"cash.{slug}", label=f"{token.symbol} cash-quoted liquidity",
            value=None, unit="USD", source=fetched_pools.source,
            endpoint=pool_endpoint, status=fetched_pools.status,
            fetched_at=pools_stamp,
            note=(pool_gap or "no pool snapshot for this mint")
                 + "; the cash-quoted share is unknown (not zero)",
        ).key
    if off_quote > 0:
        evidence["offquote"] = ledger.add(
            key=f"offquote.{slug}", label=f"{token.symbol} TVL quoted in another token",
            value=off_quote, unit="USD", source=rows[0].source, endpoint=pool_endpoint,
            status=200, fetched_at=pools_stamp,
            note="TVL of pools whose quote side is another token; excluded from the cash basis",
        ).key
        if reported and off_quote / reported > 0.5:
            warning_list.append(
                f"{off_quote / reported * 100:.0f}% of reported TVL sits in pools quoted in another "
                f"token, not in SOL/USDC/USDT")

    evidence["volume"] = ledger.add(
        key=f"vol.{slug}", label=f"{token.symbol} 24h volume", value=volume or None,
        unit="USD", source=rows[0].source if rows else "jupiter",
        endpoint="pool volume_usd.h24", status=200 if volume else 0,
        fetched_at=pools_stamp, note=f"{len(rows)} pool(s) summed",
    ).key

    if mcap:
        evidence["market_cap"] = ledger.add(
            key=f"mcap.{slug}", label=f"{token.symbol} market cap", value=mcap, unit="USD",
            source=rows[0].source, endpoint="pool market_cap_usd", status=200,
            fetched_at=pools_stamp,
            note="indexer value; zero/absent for most new tokens",
        ).key

    supply_fetched = rpc.supply(slug, token.mint)
    supply = (supply_fetched.data or {}).get("amount") if supply_fetched.ok else None
    evidence["supply"] = ledger.add(
        key=f"supply.{slug}", label=f"{token.symbol} supply", value=supply,
        unit="tokens", source="solana-rpc", endpoint="getTokenSupply",
        status=supply_fetched.status, fetched_at=supply_fetched.fetched_at,
        note=supply_fetched.error,
    ).key

    quotes: list[QuotePoint] = []
    if not price:
        warning_list.append("no price: ladder skipped")
    else:
        for size in settings.ladder:
            fetched = jup.quote(slug, token.mint, token.quote_mint, size, price, token.decimals)
            key = f"quote.{slug}.{int(size)}"
            if fetched.ok and fetched.data is not None:
                quote: QuotePoint = fetched.data
                quote.evidence = ledger.add(
                    key=key, label=f"{token.symbol}: sell ${size:,.0f}", value=quote.impact,
                    unit="fraction", source=fetched.source, endpoint=fetched.url,
                    status=fetched.status, fetched_at=fetched.fetched_at,
                    note=f"proceeds ${quote.proceeds_usd:,.0f}; route {' > '.join(quote.routes)}",
                ).key
                quotes.append(quote)
                continue
            ledger.add(key=key, label=f"{token.symbol}: sell ${size:,.0f}", value=None,
                       unit="fraction", source=fetched.source, endpoint=fetched.url,
                       status=fetched.status, fetched_at=fetched.fetched_at, note=fetched.error)
            if fetched.status in (401, 403, 429):
                warning_list.append(f"ladder stopped at ${size:,.0f} ({fetched.status})")
                break
            if fetched.status != 200:
                continue

    depth: Depth | None = None
    if quotes:
        depth = depth_at(quotes, settings.target_impact)
        ledger.add(key=f"depth.{slug}", label=f"{token.symbol} depth at -{settings.target_impact*100:.0f}%",
                   value=depth.depth_usd, unit="USD", source="jupiter",
                   endpoint="derived from measured quotes", status=200,
                   fetched_at=_stamp(ledger, quotes[-1].evidence),
                   note=depth.describe())
    evidence["depth"] = f"depth.{slug}" if depth else ""

    report = TokenReport(
        token=token,
        price_usd=price,
        reported_liquidity_usd=reported if reported else None,
        reported_liquidity_basis=basis,
        volume_24h_usd=volume or None,
        market_cap_usd=mcap,
        supply=supply,
        off_quote_usd=off_quote,
        cash_liquidity_usd=cash if rows else None,
        pool_count=len(rows),
        quotes=quotes,
        depth=depth,
        evidence={k: v for k, v in evidence.items() if v},
        warnings=warning_list,
    )
    metrics.enrich(report, REFERENCE_SIZE_USD)

    if wallet:
        report.wallets.append(_size_wallet(report, wallet, rpc, ledger))
    return report


def _size_wallet(report: TokenReport, wallet: str, rpc: SolanaRpc, ledger: Ledger) -> dict[str, Any]:
    fetched = rpc.wallet_balance(report.token.slug, wallet, report.token.mint)
    amount = (fetched.data or {}).get("amount") if fetched.ok else None
    if amount is None:
        ledger.add(key=f"wallet.{report.token.slug}", label="wallet balance", value=None,
                   unit="tokens", source="solana-rpc", endpoint="getTokenAccountsByOwner",
                   status=fetched.status, fetched_at=fetched.fetched_at, note=fetched.error)
        return {"wallet": wallet, "status": fetched.status, "amount": None,
                "note": "balance could not be read"}
    usd = amount * (report.price_usd or 0.0)
    from .depth import cost_at
    cost = cost_at(report.quotes, usd) if usd > 0 else None
    share = (usd / report.depth.depth_usd) if report.depth and report.depth.depth_usd else None
    ledger.add(key=f"wallet.{report.token.slug}", label="wallet balance", value=amount,
               unit="tokens", source="solana-rpc", endpoint="getTokenAccountsByOwner",
               status=fetched.status, fetched_at=fetched.fetched_at,
               note=f"fixture note: {fetched.note}" if not fetched.url.startswith("http") else "")
    return {
        "wallet": wallet,
        "status": fetched.status,
        "amount": amount,
        "usd_value": round(usd, 2),
        "cost_bps": None if cost is None else round(cost * 10_000, 1),
        "share_of_depth": None if share is None else round(share, 4),
        "source_note": fetched.note,
    }


def _launch_watch(cg: CoinGecko, ledger: Ledger) -> dict[str, Any]:
    """A Coingecko-driven second section: what the newest pools start with."""
    try:
        fetched = cg.new_pools()
    except ProviderError as exc:
        ledger.add(key="cg.new_pools", label="Coingecko new pools", value=None, unit="pools",
                   source="coingecko", endpoint="/onchain/networks/solana/new_pools",
                   status=exc.status, fetched_at="unknown", note=str(exc))
        return {"available": False, "status": exc.status}
    if not fetched.ok or not fetched.data:
        ledger.add(key="cg.new_pools", label="Coingecko new pools", value=None, unit="pools",
                   source="coingecko", endpoint="/onchain/networks/solana/new_pools",
                   status=fetched.status, fetched_at=fetched.fetched_at, note=fetched.error)
        return {"available": False, "status": fetched.status}

    pools: list[PoolSnapshot] = fetched.data
    reserves = [p.reserve_usd for p in pools if p.reserve_usd is not None]
    thin = sum(1 for r in reserves if r < LAUNCH_RESERVE_FLOOR)
    ledger.add(key="cg.new_pools", label="Coingecko new pools", value=len(pools), unit="pools",
               source="coingecko", endpoint=fetched.url, status=fetched.status,
               fetched_at=fetched.fetched_at)
    ledger.add(key="cg.new_pools.thin", label="new pools under $1k reserve", value=thin,
               unit="pools", source="coingecko", endpoint=fetched.url, status=fetched.status,
               fetched_at=fetched.fetched_at, note=f"threshold ${LAUNCH_RESERVE_FLOOR:,.0f}")
    sample = []
    for pool in sorted(pools, key=lambda p: p.reserve_usd if p.reserve_usd is not None else -1)[:5]:
        sample.append({"name": pool.name, "dex": pool.dex, "reserve_usd": pool.reserve_usd,
                       "volume_24h_usd": pool.volume_24h_usd, "created_at": pool.created_at})
    return {"available": True, "status": fetched.status, "count": len(pools),
            "thin_count": thin, "with_reserve": len(reserves), "sample": sample}


def _stamp(ledger: Ledger, key: str) -> str:
    return ledger.entries[key].fetched_at if key in ledger.entries else "unknown"


def _collect_warnings(reports: list[TokenReport], universe: _Universe) -> list[str]:
    out: list[str] = []
    for report in reports:
        for warning in report.warnings:
            out.append(f"{report.token.symbol}: {warning}")
        if report.depth and not report.depth.bounded:
            out.append(f"{report.token.symbol}: depth is a bound, not a bracketed measurement")
    missing = [r.token.symbol for r in reports if not r.quotes]
    if missing:
        out.append("no ladder for: " + ", ".join(missing))
    return out
