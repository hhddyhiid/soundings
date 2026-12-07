"""The pipeline: universe -> prices -> measured ladders -> one report.

Every branch that can fail has a written-down fallback, and every fallback
leaves a mark in the ledger.  A report that quietly said "$0" for a source it
could not read would be worse than no report.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import math
from statistics import median
from typing import Any

from . import metrics
from .address import is_address
from .config import MAJORS, Settings
from .depth import depth_at
from .desk import BY_MINT, DESK
from .errors import NoQuote, ProviderError, SoundingsError
from .format import size_key, target_pct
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
#: GeckoTerminal and Coingecko onchain both page pool lists 20 at a time.
TOKEN_POOLS_PAGE_SIZE = 20
#: How many pages of one token's pool list a single run will read.  Four is
#: 80 pools per token: past that the report says the totals are floors rather
#: than quietly spending the whole rate-limit budget on one token.
TOKEN_POOLS_MAX_PAGES = 4


@dataclass
class _PoolList:
    """One token's own pool list, and how far into it this run read.

    ``complete`` is the only state in which a sum may be called a total: the
    indexer served a short page, so its list ended there.  A full first page
    proves nothing on its own — that conflation is what v5 fixes.
    """

    rows: list[PoolSnapshot]
    complete: bool
    partial: bool
    pages: int
    status: int
    source: str
    endpoint: str
    stamp: str
    gap: str
    skipped: list[str] = field(default_factory=list)
    #: One evidence row per page that was actually read (``pools.<slug>.p1`` …),
    #: so a multi-page list is cited page by page instead of only by its first
    #: request.  Each entry is (page, ledger key).
    page_refs: list[tuple[int, str]] = field(default_factory=list)
    #: Pool rows repeated across pages (same source and address), counted once
    #: in the totals; the note says how many were dropped.
    duplicates: int = 0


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
                 synthetic: bool = False, position_usd: float | None = None) -> RunResult:
    ledger = Ledger()
    fixtures = Fixtures(settings.fixture_dir)
    cg = CoinGecko(settings, fixtures=fixtures)
    gt = GeckoTerminal(settings, fixtures=fixtures)
    jup = Jupiter(settings, fixtures=fixtures)
    rpc = SolanaRpc(settings, fixtures=fixtures)

    chosen = _select(symbols) if symbols else ([] if mints else list(DESK))
    if mints:
        chosen = chosen + _resolve_mints(mints, gt, jup, ledger)
    #: ``--symbol Solve --mint <Solve's mint>`` named one token twice, and the
    #: desk summed it twice: 5 tokens became 6 rows and the total depth doubled
    #: (v6.2, H3).  Identity is the mint; the first mention wins and the run
    #: says how many inputs it dropped.
    chosen, duplicates = _dedupe_tokens(chosen)
    if not chosen:
        raise SoundingsError("nothing to measure: pass --symbol or --mint")
    if wallet is not None:
        _check_wallet(wallet, settings, synthetic)
    universe = _load_universe(cg, gt, ledger)
    prices = _load_prices(jup, [t.mint for t in chosen], ledger)

    reports: list[TokenReport] = []
    for token in chosen:
        reports.append(_measure_token(token, universe, prices, cg, jup, gt, rpc, ledger,
                                      settings, wallet, position_usd))

    arbitrary_scan = bool(mints and not symbols)
    launches = {} if arbitrary_scan else _launch_watch(cg, ledger)
    market_context = {} if arbitrary_scan else _load_market_context(cg, ledger)

    aggregate = metrics.aggregate(reports)
    headline = metrics.headline(aggregate, settings.target_impact)
    warnings = _collect_warnings(reports, universe)
    #: Some evidence rows carry a non-timestamp (``unknown`` for a request that
    #: never had one, e.g. a page the fixture set never recorded).  Comparing
    #: those lexicographically against ISO stamps would make "unknown" the
    #: latest moment of the whole run.
    stamps = [entry.fetched_at for entry in ledger.entries.values()
              if entry.fetched_at and entry.fetched_at[:1].isdigit()]
    generated_at = max(stamps, default="unknown")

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
        market_context=market_context,
        position_usd=position_usd,
    )
    notes = universe_source_note(universe)
    if duplicates:
        notes.append(f"{duplicates} duplicate token input(s) removed")
    return RunResult(report=report, ledger=ledger, notes=notes)


def _dedupe_tokens(tokens: list[TokenRef]) -> tuple[list[TokenRef], int]:
    """Keep the first mention of each mint; return how many were dropped."""
    seen: set[str] = set()
    kept: list[TokenRef] = []
    for token in tokens:
        if token.mint in seen:
            continue
        seen.add(token.mint)
        kept.append(token)
    return kept, len(tokens) - len(kept)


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


def _resolve_mints(mints: list[str], gt: GeckoTerminal, jup: Jupiter,
                   ledger: Ledger) -> list[TokenRef]:
    """Turn ``--mint`` arguments into token refs.

    A mint the desk already carries reuses the desk's own description (and so
    its recorded fixtures offline); anything else is resolved from the
    indexers at the moment of the scan, and every branch leaves a ledger row
    (v6.2, H4): the file header promises that no fallback is silent.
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
        if mint in BY_MINT:
            token = BY_MINT[mint]
            ledger.add(key=f"mint.{token.slug}.meta", label=f"{token.symbol} metadata",
                       value=token.symbol, unit="symbol", source="desk",
                       endpoint="built-in desk entry", status=200,
                       fetched_at="", note=(f"the desk already carries this mint: "
                                            f"{token.decimals} decimals, quoted in {token.venue}"))
        else:
            token = token_from_mint(mint, gt, jup, ledger)
        out.append(token)
        answered.add(mint)
    return out


def token_from_mint(mint: str, gt: GeckoTerminal, jup: Jupiter,
                    ledger: Ledger | None = None) -> TokenRef:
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
    meta_status = info.status
    source, endpoint = info.source, info.url
    branch = "indexer token snapshot"
    #: v6.4: the indexer's decimals are validated *before* deciding whether to
    #: ask the router.  The fallback used to run only when decimals was ``None``,
    #: so an out-of-range value (25, -1, a string) skipped the second opinion and
    #: was then thrown away by the guard below — the ladder was skipped for want
    #: of a number the router was never asked for.
    def _valid_decimals(value: object) -> bool:
        number = as_int(value)
        return isinstance(number, int) and 0 <= number <= 18

    if not symbol or not _valid_decimals(decimals):
        meta = jup.token(slug, mint)
        row = meta.data if meta.ok and isinstance(meta.data, dict) else {}
        fallback_symbol = str(row.get("symbol") or "").strip()
        fallback_decimals = as_int(row.get("decimals"))
        if fallback_symbol or fallback_decimals is not None:
            source, endpoint, meta_status = meta.source, meta.url, meta.status
            branch = "Jupiter token search"
            symbol = symbol or fallback_symbol
            if not _valid_decimals(decimals):
                decimals = fallback_decimals
    if decimals is not None:
        decimals = as_int(decimals)
    if not isinstance(decimals, int) or not (0 <= decimals <= 18):
        #: v6.2 (H3): decimals decide the token amount sent to the router and
        #: therefore every dollar figure.  Guessing 6 scales the AMM by 10^Δ,
        #: so an unknown stays ``None`` and the ladder is skipped with a warning
        #: instead of being measured in the wrong unit.
        decimals = None
    if not symbol:
        symbol = mint[:6]
    meta_note = (f"symbol and decimals from the {branch}; {decimals} decimals"
                 if decimals is not None else
                 f"symbol from the {branch}; decimals unknown, so no ladder can be sized")
    if ledger is not None:
        ledger.add(key=f"mint.{slug}.meta", label=f"{symbol} metadata",
                   value=symbol, unit="symbol", source=source, endpoint=endpoint,
                   status=meta_status if symbol else 0,
                   fetched_at=getattr(info, "fetched_at", "unknown"), note=meta_note,
                   replace=True)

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
        note=(("any mint: resolved from the indexers" if pools
               else "any mint: no pool snapshot yet")
              + ("" if decimals is not None else
                 "; decimals unknown, so the ladder could not be sized")),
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
    last_ok = 0
    for page in (1, 2):
        try:
            fetched = gt.top_pools(page=page)
            if fetched.ok and fetched.data:
                pools.extend(fetched.data)
                last_ok = page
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
    #: The evidence key has to name the page that actually answered.  With page
    #: 1 refused and page 2 served, the old code still cited ``p1`` — a request
    #: that failed (v6.2, H4).
    return _Universe(pools, "geckoterminal", f"source.gt.pools.p{last_ok or 1}")


def _load_prices(jup: Jupiter, mints: list[str], ledger: Ledger) -> dict[str, dict[str, Any]]:
    fetched = jup.prices(mints)
    ledger.add(key="source.jupiter.price", label="Jupiter price snapshot",
               value=len(fetched.data or {}), unit="tokens", source=fetched.source,
               endpoint=fetched.url, status=fetched.status, fetched_at=fetched.fetched_at,
               note=fetched.error)
    return fetched.data or {}


def _record_skipped_page(ledger: Ledger, tag: str, token: TokenRef, page: int,
                        fetched: Any) -> None:
    """Record one page of a pool list that could not be read.

    v6 (N5): a paginated read that stops on page 2 used to leave the failure
    only inside the ``pools.*`` note — the provenance table cited the page-1
    request as ``200`` and §Gaps said nothing about the page.  Each failed page
    now gets its own evidence row, so the table can be read as "which request
    failed, with what status".  ``-2`` (not recorded) is included here: for a
    continuation page it is a real gap in the evidence, not a replay artefact
    the reader should have to infer from a note.
    """
    key = f"{tag}.{token.slug}.p{page}"
    detail = describe_status(fetched.status)
    if fetched.error:
        detail += f" ({fetched.error})"
    ledger.add(
        key=key, label=f"{token.symbol} pool list, page {page} ({fetched.source})",
        value=None, unit="pools", source=fetched.source, endpoint=fetched.url,
        status=fetched.status, fetched_at=fetched.fetched_at,
        note=(f"page {page} of the token's pool list answered {detail}; the pages "
              f"read before it are summed as a floor, not a total"),
        replace=True,
    )


def _read_pool_list(token: TokenRef, cg: CoinGecko, gt: GeckoTerminal,
                    ledger: Ledger) -> _PoolList:
    """Read a token's own pool list, page by page, sponsor first.

    Coingecko is asked first even without a key: the onchain endpoints do
    answer without one sometimes, and the README says Coingecko is the primary
    source for every pool figure.  When it refuses, the refusal is recorded and
    GeckoTerminal's list is read instead.

    A page of 20 rows may be followed by another page, so ``complete`` is only
    set when a short page ends the list.  When a later page cannot be read the
    rows already in hand are returned with ``partial=True``: their sum is a
    floor, and the report has to say so (v5: ④).  The failed page is also its
    own ledger row (v6: N5), and every row is labelled with the provider that
    actually answered it.
    """
    skipped: list[str] = []
    last_first: Any = None
    for provider, tag in ((cg, "pools_cg"), (gt, "pools")):
        pages: list[list[PoolSnapshot]] = []
        page_refs: list[tuple[int, str]] = []
        first = None
        gap = ""
        for page in range(1, TOKEN_POOLS_MAX_PAGES + 1):
            fetched = provider.token_pools(token.slug, token.mint, page)
            if first is None:
                first = fetched
                last_first = fetched
            if not fetched.ok:
                if page == 1:
                    break
                gap = (f"page {page} of the token's pool list answered "
                       f"{describe_status(fetched.status)}")
                _record_skipped_page(ledger, tag, token, page, fetched)
                break
            batch = list(fetched.data or [])
            pages.append(batch)
            #: v6.1 (G3): a page that *succeeded* used to leave no record at
            #: all — only failures were written down — so a two-page read was
            #: cited by its first request only.  Every page now has its own
            #: evidence row, and `pools.<slug>` lists them.
            ref = ledger.add(
                key=f"{tag}.{token.slug}.p{page}",
                label=f"{token.symbol} pool list, page {page} ({fetched.source})",
                value=len(batch), unit="pools", source=fetched.source,
                endpoint=fetched.url, status=fetched.status,
                fetched_at=fetched.fetched_at, note="page read", replace=True,
            )
            page_refs.append((page, ref.key))
            if len(batch) < TOKEN_POOLS_PAGE_SIZE:
                break
        else:
            #: Four full pages read, and nothing proves the list ends there.
            #: The old wording ("the list continues") asserted a next page that
            #: was never seen (v6, N21); the honest statement is that the run
            #: stopped at its page budget.
            gap = (f"all {TOKEN_POOLS_MAX_PAGES} pages this run reads were full "
                   f"({sum(len(b) for b in pages)} pool(s)); whether the token's list "
                   f"ends there was not established")

        if tag == "pools_cg" and pages and not any(pages) and first is not None \
                and first.status == 200:
            #: v6.2 (H2): Coingecko answering **200 with an empty list** used to
            #: end the read here — the fallback only ran when Coingecko refused.
            #: An empty successful page is an answer, but it is not evidence that
            #: the token has no pools, so the other indexer is asked and this
            #: answer keeps its own row.
            ledger.add(key=f"pools_cg.{token.slug}",
                       label=f"{token.symbol} Coingecko pool list",
                       value=0, unit="pools", source=first.source, endpoint=first.url,
                       status=first.status, fetched_at=first.fetched_at,
                       note="Coingecko answered 200 with an empty pool list; GeckoTerminal "
                            "was asked instead, so the empty answer is not treated as the "
                            "token's pool list", replace=True)
            skipped.append("200 with an empty list")
            continue

        if not pages or first is None:
            #: -2 means "this fixture set never recorded the request" — an
            #: artefact of offline replay, not a refusal by the source, so a
            #: page-1 miss gets no provenance row.  Everything else is a real
            #: answer and is cited as the request that failed.  Only the
            #: Coingecko attempt gets its own row here: the fallback's final
            #: answer is the ``pools.*`` row the caller writes, and recording it
            #: twice under one key raised DuplicateEvidence on a live run where
            #: both sources refused (v6).
            if first is not None and first.status != -2:
                skipped.append(describe_status(first.status))
                if tag == "pools_cg":
                    ledger.add(key=f"pools_cg.{token.slug}",
                               label=f"{token.symbol} Coingecko pool list",
                               value=None, unit="pools", source=first.source,
                               endpoint=first.url,
                               status=first.status, fetched_at=first.fetched_at,
                               note=first.error or "no data", replace=True)
            continue

        rows = [row for batch in pages for row in batch]
        rows, duplicates = _dedupe_pools(rows)
        if not rows:
            gap = "the token's pool list came back empty"
            complete, partial = False, False
        else:
            #: A short last page means the indexer's list ended there.  A full
            #: one means "there may be more"; only the gap-free full-page case
            #: is caught by the for/else above, so recompute here.
            ended = not gap and len(pages[-1]) < TOKEN_POOLS_PAGE_SIZE
            complete = ended
            partial = not ended
        return _PoolList(rows=rows, complete=complete, partial=partial,
                         pages=len(pages), status=first.status, source=first.source,
                         endpoint=first.url, stamp=first.fetched_at, gap=gap,
                         skipped=skipped, page_refs=page_refs, duplicates=duplicates)

    #: No source produced a page.  The caller falls back to the front-page
    #: sample, which proves a pool exists but never stands in for a total.  The
    #: last page-1 answer (GeckoTerminal's) is kept so the provenance row cites
    #: the request that actually failed instead of a made-up status.
    status = last_first.status if last_first is not None else 0
    source = last_first.source if last_first is not None else "geckoterminal"
    endpoint = last_first.url if last_first is not None else ""
    stamp = last_first.fetched_at if last_first is not None else "unknown"
    return _PoolList(rows=[], complete=False, partial=False, pages=0, status=status,
                     source=source, endpoint=endpoint, stamp=stamp,
                     gap="; ".join(skipped) or "no pool list could be read",
                     skipped=skipped)


def _dedupe_pools(rows: list[PoolSnapshot]) -> tuple[list[PoolSnapshot], int]:
    """Drop a pool repeated across pages, keeping its first sighting.

    v6.1 (G3): two pages of one list can carry the same pool (the indexer's
    cursor moved while the list was read), and summing both copies inflated
    reported TVL — a figure already labelled a floor could be raised by a
    duplicate.  A pool is identified by the source that reported it and its
    on-chain address.
    """
    seen: set[tuple[str, str]] = set()
    kept: list[PoolSnapshot] = []
    duplicates = 0
    for row in rows:
        identity = (row.source, row.address)
        if row.address and identity in seen:
            duplicates += 1
            continue
        seen.add(identity)
        kept.append(row)
    return kept, duplicates


def _measure_token(token: TokenRef, universe: _Universe, prices: dict[str, dict[str, Any]],
                   cg: CoinGecko, jup: Jupiter, gt: GeckoTerminal, rpc: SolanaRpc,
                   ledger: Ledger, settings: Settings, wallet: str | None,
                   position_usd: float | None = None) -> TokenReport:
    slug = token.slug
    listed = _read_pool_list(token, cg, gt, ledger)
    have_list = bool(listed.rows) and listed.pages > 0
    complete = have_list and listed.complete
    pool_gap = listed.gap
    pools_stamp = listed.stamp
    pool_endpoint = listed.endpoint
    pool_source = listed.source
    pool_status = listed.status
    dropped_self_pools = 0
    quote_side_only = 0
    if have_list:
        #: A pool whose base and quote are the same mint cannot be sold into;
        #: counting its reserve as liquidity would be a category error.
        raw_rows = list(listed.rows)
        rows = [p for p in raw_rows if not (p.base_mint and p.base_mint == p.quote_mint)]
        dropped_self_pools = len(raw_rows) - len(rows)
        pool_gap = "" if complete else pool_gap
    else:
        #: v6.1 (G3): the front-page fallback used to see only pools where the
        #: token was the *base* side.  Reserve is the sum of both sides, so a
        #: pool sighted with the token on the quote side is just as much
        #: evidence that the pool exists; the note says which side was seen.
        rows = [p for p in universe.pools
                if token.mint in (p.base_mint, p.quote_mint) and p.base_mint != p.quote_mint]
        quote_side_only = sum(1 for p in rows if p.base_mint != token.mint)
        #: The row is the token's own pool list, so it cites the request that
        #: failed (source, endpoint, status all from that request).  The sighted
        #: sample comes from the universe instead, and the note says which
        #: source it came from — one row cannot carry two sources (v6).
        #: v6.8 (S12): the timestamp follows the same rule.  It used to be the
        #: front-page sample's, so a token whose pool list answered 429 at
        #: 21:37:30 was cited at 21:37:14 — the moment of a different request.
        #: The failed list request's own stamp is kept (``listed.stamp``); the
        #: universe stamp stays in the note's "sighted in the … sample" clause.
        if listed.stamp and listed.stamp != "unknown":
            pools_stamp = listed.stamp
        else:
            pools_stamp = _stamp(ledger, universe.evidence)
        pool_source = listed.source
        pool_status = listed.status or -1
        if not pool_gap:
            if listed.status == 200:
                pool_gap = "the token's pool list came back empty"
            elif listed.status == -2:
                pool_gap = "the token's pool list was not recorded in this fixture set"
            else:
                pool_gap = f"the token's pool list answered {describe_status(listed.status)}"

    #: Two separate completeness flags, because they describe two different
    #: sums: a token whose pool list is complete and whose reserves all arrived
    #: has an exact TVL even if one pool stayed silent about its 24h volume
    #: (v6.2, H2).
    reserve_notes: list[str] = []
    volume_notes: list[str] = []
    flow_notes: list[str] = []
    cash_zero_reason: str | None = None
    if have_list:
        #: ① A pool field that did not arrive stays missing.  Summing `or 0.0`
        #: turned "the indexer did not say" into "this pool holds nothing", and
        #: the total then read as complete.  The sum over the pools that did
        #: answer is kept, but it is a floor and is labelled as one.
        reserves = [p.reserve_usd for p in rows]
        known_reserves = [value for value in reserves if value is not None]
        missing_reserves = len(reserves) - len(known_reserves)
        #: v6 (N3): when *no* pool in the list reported a reserve there is no
        #: sum at all — not "$0".  The token's TVL is unknown, and printing a
        #: zero-initialised total (and the sentence "the indexer lists this
        #: token's pools at $0 reserve") was a false statement about the data.
        reported = math.fsum(known_reserves) if known_reserves else None
        #: Both directions count: a pool whose **base** side is SOL/USDC/USDT and
        #: whose quote side is this token is just as much an exit into cash as
        #: the reverse (METHOD §4 says so).  Only the quote-side test used to
        #: pass, so those pools fell into "off-quote" and the cash basis was
        #: understated (v6.2, H2).
        cash_pools = [p for p in rows
                      if p.quote_mint in MAJORS
                      or (p.base_mint in MAJORS and p.quote_mint == token.mint)]
        base_side_cash = sum(1 for p in cash_pools if p.base_mint in MAJORS)
        known_cash_reserves = [p.reserve_usd for p in cash_pools if p.reserve_usd is not None]
        #: v6.6 (Z1): a complete list that contains no cash-quoted pool at all is a
        #: MEASURED zero, not an unknown.  "Unknown" is reserved for (a) a pool
        #: list that was not read, and (b) a cash-quoted pool that exists but
        #: reported no reserve.  The old `sum(...) if ... else None` turned
        #: "read the whole list, none of it is quoted in cash" into "not readable",
        #: which is the mirror of printing `$0` for a 429 — and it hid the
        #: project's own flagship case (a token whose liquidity sits entirely in
        #: look-alike pools), because `off_quote` stayed `None` with it.
        missing_cash_reserves = len(cash_pools) - len(known_cash_reserves)
        if known_cash_reserves:
            cash = math.fsum(known_cash_reserves)
            if cash == 0.0 and missing_cash_reserves:
                #: v6.8 (S1): a cash-quoted pool with no readable reserve keeps
                #: the total unknown.  Summing the ones that answered to $0 and
                #: calling that "a measured zero, not a missing read" is a reason
                #: that never happened — the same class as the v6.6 D1 defect.
                cash = None
            elif cash == 0.0 and not complete:
                #: v6.10 (N1): the list was not read to its end, so a page no one
                #: looked at may hold a cash-quoted pool.  The pools that were
                #: read sum to $0, but that is not a measured zero for the token
                #: — the same rule S1 applies to an unread reserve, applied to an
                #: unread page.  The `§` in the cell and "measured zero, not a
                #: missing read" could not both be true.
                cash = None
            elif cash == 0.0:
                #: v6.7 (W1): a cash-quoted pool exists and reported $0, and the
                #: list was read to its end.  The aggregate value is right; the
                #: *reason* the headline gives for it must not be "no pool is
                #: cash-quoted", which never happened.
                cash_zero_reason = "zero_reserve_cash_pool"
        elif cash_pools or not complete:
            cash = None
        else:
            cash = 0.0
            cash_zero_reason = "no_cash_pool"
        #: ``None`` — not 0.0 — when either side is unknown: the difference
        #: between reported and cash TVL was never computed, and a zero here
        #: printed a measured "$0 off-quote" for an unread figure (v6.2, H2).
        off_quote = (max(reported - cash, 0.0)
                     if (reported is not None and cash is not None) else None)
        volumes = [p.volume_24h_usd for p in rows]
        known_volumes = [value for value in volumes if value is not None]
        missing_volumes = len(volumes) - len(known_volumes)
        volume = math.fsum(known_volumes) if known_volumes else None
        mcap = next((p.market_cap_usd for p in rows if p.market_cap_usd), None)
        top_pool_share = ((max((p.reserve_usd or 0.0) for p in rows) / reported)
                          if reported is not None and reported > 0 and rows else None)
        #: v6 (N9): a cross-pool sum of unique wallets is a ceiling only while
        #: every pool reports its count.  With one pool silent, ``or 0`` made the
        #: ceiling smaller than a figure that is itself only an upper bound —
        #: neither a count nor a ceiling.  The answer is then unknown (None).
        trades, trades_note = _sum_if_complete([p.txns_24h for p in rows], "transaction count")
        traders, traders_note = _sum_if_complete([p.unique_traders_24h for p in rows], "wallet count")
        flow_notes.extend(note for note in (trades_note, traders_note) if note)
        if not known_volumes:
            volume_notes.append("no pool in the list reported a 24h volume (volume is n/a)")
        elif missing_volumes:
            volume_notes.append(f"{missing_volumes} of {len(rows)} pool(s) reported no 24h "
                                f"volume; the volume total is a floor")
        if not known_reserves:
            reserve_notes.append(f"no pool in the list ({len(rows)}) reported a reserve; reported "
                                 f"TVL is unknown (not zero)")
        elif missing_reserves:
            reserve_notes.append(f"{missing_reserves} of {len(rows)} pool(s) reported no reserve; "
                                 f"TVL is a floor")
        if cash_pools and not known_cash_reserves and known_reserves:
            reserve_notes.append("no pool quoted in SOL/USDC/USDT reported a reserve; cash-quoted "
                                 "TVL is unknown (not zero)")
        elif known_cash_reserves and missing_cash_reserves and cash is not None:
            #: v6.8 (S1): when the pools that answered summed to $0 and another
            #: cash-quoted pool reported nothing, ``cash`` is unknown — not a
            #: floor — and the cash note beneath the cell says so.  This note is
            #: the one that used to call it a floor regardless.
            reserve_notes.append(f"{missing_cash_reserves} pool(s) quoted in SOL/USDC/USDT "
                                 f"reported no reserve; cash-quoted TVL is a floor")
    else:
        #: S-P2-18: a row sampled from the front page proves that a pool exists.
        #: It does not reveal the token's TVL, volume or cash basis.  Those need
        #: the token's own pool list, and a failed read is unknown — not zero.
        reported = None
        cash = None
        off_quote = None
        volume = None
        mcap = None
        top_pool_share = None
        trades = None
        traders = None
        cash_zero_reason = None
        missing_reserves = missing_volumes = 0

    reserve_partial = bool(reserve_notes) or (have_list and listed.partial)
    volume_partial = bool(volume_notes) or (have_list and listed.partial)
    liquidity_partial = reserve_partial or (have_list and not complete)

    warning_list: list[str] = []
    evidence: dict[str, str] = {}
    if have_list and listed.skipped and pool_source != "coingecko":
        warning_list.append(f"Coingecko pool list answered {listed.skipped[0]}; "
                            f"GeckoTerminal used")
    if have_list:
        page_text = (f"{listed.pages} page(s) read" if listed.pages > 1 else "one page")
        pool_note = (f"the token's own pool list, read to the end ({page_text}); "
                     f"{len(rows)} pool(s)" if complete else
                     f"the token's own pool list, {page_text}, not to the end "
                     f"({pool_gap}); {len(rows)} pool(s)")
    else:
        pool_note = (f"{pool_gap}; {len(rows)} pool(s) sighted in the "
                     f"{universe.source} front-page sample, not the token's full list")
    if not have_list and quote_side_only:
        pool_note += (f"; {quote_side_only} of them sighted with the token on the quote side "
                      f"(reserve is the sum of both sides)")
    if have_list and listed.page_refs:
        pages_text = ", ".join(f"p{page} {ledger.ref(key)}" for page, key in listed.page_refs)
        pool_note += f"; pages read: {pages_text}"
    if listed.duplicates:
        pool_note += (f"; {listed.duplicates} duplicate pool row(s) across pages counted once")
    if dropped_self_pools:
        pool_note += f"; dropped {dropped_self_pools} self-quoted pool(s)"
    if reserve_notes or volume_notes:
        pool_note += "; " + "; ".join(reserve_notes + volume_notes)
    evidence["pools"] = ledger.add(
        key=f"pools.{slug}", label=f"{token.symbol} pool snapshot",
        #: v6.7 (W5): a failed pool list is a failed read, not "0 pools".  The
        #: value used to be the front-page sample's count beside a 429, which is
        #: the zero-with-a-failure row §Gaps says cannot happen; the sample now
        #: lives in the note.
        value=(len(rows) if have_list else None),
        unit="pools", source=pool_source, endpoint=pool_endpoint,
        status=pool_status, fetched_at=pools_stamp, note=pool_note,
    ).key
    pool_warning_index: int | None = None
    if pool_gap and not have_list:
        #: v6.4 (W1): the sentence used to promise "Exit depth is still measured"
        #: for every token with an unread pool list, which is false for one whose
        #: ladder could not be sized either (no price, no decimals — live Qern
        #: printed it under the heading "depth not measured").  The tail is
        #: written after the depth is known; the index remembers where.
        pool_warning_index = len(warning_list)
        warning_list.append(
            f"pool snapshot unavailable ({pool_gap}); TVL, volume and depth yield are shown "
            f"as n/a — not summed from a partial sample.")
    elif have_list and not complete:
        warning_list.append(
            f"the token's pool list was not read to the end ({pool_gap}); TVL and volume are "
            f"floors over the {len(rows)} pool(s) that were read, not complete totals")
    if reserve_notes or volume_notes:
        warning_list.append("; ".join(reserve_notes + volume_notes))
    if flow_notes:
        warning_list.append("; ".join(flow_notes))
    if dropped_self_pools:
        warning_list.append(
            f"{dropped_self_pools} self-quoted pool(s) excluded (base and quote are the same mint)")
    if listed.duplicates:
        warning_list.append(
            f"{listed.duplicates} duplicate pool row(s) across pages counted once, not twice")

    price_row = prices.get(token.mint) or {}
    #: v6.7 (W6): a mint with no row at all and a row whose price is unusable are
    #: two different answers from /price/v3, and the fallback used to report the
    #: second over both.  One generator builds the sentence for all three
    #: fallbacks, so the three copies cannot drift apart again.
    row_present = token.mint in prices
    price_warning = ("/price/v3 returned a row without a usable price" if row_present
                     else "/price/v3 has no row for this mint")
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
            price_note = "price table had no usable price; indexer snapshot used"
            warning_list.append(f"price taken from the indexer snapshot; {price_warning}")
    if not price:
        # Fallback 2: the router's token search, which carries a usdPrice.
        meta = jup.token(slug, token.mint)
        meta_price = as_float((meta.data or {}).get("usdPrice")) if meta.ok else None
        if meta_price:
            price = meta_price
            price_source, price_endpoint, price_status = meta.source, meta.url, meta.status
            price_stamp = meta.fetched_at
            price_note = "price table had no usable price; token search used"
            warning_list.append(f"price taken from Jupiter's token search; {price_warning}")
    if not price:
        # Fallback 3: the pools themselves, which carry a base-token price.
        pool_prices = [p.base_price_usd for p in rows
                       if p.base_mint == token.mint and p.base_price_usd]
        if pool_prices:
            price = float(median(pool_prices))
            price_source, price_endpoint, price_status = rows[0].source, "pool base_token_price_usd", 200
            price_stamp = pools_stamp
            price_note = f"price table had no usable price; median of {len(pool_prices)} pool price(s) used"
            warning_list.append(f"price taken from pool snapshots; {price_warning}")
    if not price:
        price_status = 0
        price_note = "no price from /price/v3, the indexer, token search or the pools"

    evidence["price"] = ledger.add(
        key=f"price.{slug}", label=f"{token.symbol} price",
        value=price, unit="USD", source=price_source,
        endpoint=price_endpoint, status=price_status,
        fetched_at=price_stamp, note=price_note,
    ).key

    router_liq = as_float(price_row.get("liquidity_usd"))
    if router_liq is not None:
        evidence["router_liq"] = ledger.add(
            key=f"router_liq.{slug}", label=f"{token.symbol} router quote-side liquidity",
            value=router_liq, unit="USD", source="jupiter", endpoint="/price/v3 liquidity",
            status=200, fetched_at=price_stamp,
            note="Jupiter's own liquidity figure; a different quantity from indexer TVL",
        ).key

    if have_list:
        coverage = ("every listed pool (both sides)" if complete else
                    f"the {len(rows)} pool(s) read before the list ended "
                    f"({pool_gap}); a floor, not a complete total")
        if reported is None:
            basis = ("unavailable: no pool in the token's list reported a reserve "
                     "(unknown, not zero)")
        else:
            basis = f"indexer TVL across {coverage}"
        #: v6.7 (W7): the unknown off-quote share is caused by whichever quantity
        #: is actually missing.  The old sentence blamed "no cash-quoted reserve"
        #: in a run where the cash total was a measured $0 and the *other-token*
        #: pools were the unread ones.
        if off_quote is not None:
            #: v6.8 (S13): reported TVL minus a readable cash total is only
            #: exact when both sides were read in full.  An unread page or a
            #: non-cash pool without a reserve leaves the difference a floor, and
            #: the note beside it already says so — the figure itself now carries
            #: the same ``§`` as every other floor in the report.
            off_quote_partial = (not complete) or any(
                p.quote_mint not in MAJORS and p.reserve_usd is None for p in rows)
            off_quote_tail = " §" if off_quote_partial else ""
            off_quote_text = f"pools quoted in another token hold ${off_quote:,.0f}{off_quote_tail}"
        else:
            if cash is None:
                why = "the cash-quoted TVL is unknown"
            elif not known_reserves:
                why = "the pools' reserves were not readable"
            else:
                why = "only part of the reserves was readable"
            off_quote_text = ("pools quoted in another token hold an unknown share "
                              f"({why})")
        basis_note = (f"{len(rows)} pool(s), {len({p.dex for p in rows})} venue(s); "
                      f"{off_quote_text}")
        if reserve_partial:
            basis_note += "; incomplete: " + "; ".join(reserve_notes or [pool_gap])
        ref = ledger.add(key=f"liq.{slug}", label=f"{token.symbol} reported liquidity",
                         value=reported, unit="USD", source=pool_source,
                         endpoint=pool_endpoint, status=pool_status,
                         fetched_at=pools_stamp, note=basis_note)
    else:
        basis = f"unavailable: {pool_gap or 'no pool list'}"
        note = f"{pool_gap}; no total is claimed for this token"
        if router_liq is not None:
            note += f"; Jupiter separately reports ${router_liq:,.0f} of quote-side liquidity"
        ref = ledger.add(key=f"liq.{slug}", label=f"{token.symbol} reported liquidity",
                         value=None, unit="USD", source=pool_source,
                         endpoint=pool_endpoint, status=pool_status,
                         fetched_at=pools_stamp, note=note)
    evidence["liquidity"] = ref.key

    if have_list:
        cash_note = ("TVL of pools quoted in SOL, USDC or USDT: the part a holder can sell "
                     "into for a cash asset")
        if base_side_cash:
            cash_note += (f"; {base_side_cash} pool(s) hold the cash asset on the base side "
                          f"and {token.symbol} on the quote side, and count here too")
        if cash is None and known_cash_reserves and cash_pools:
            #: v6.8 (S1): the zero came from the pools that answered, and the
            #: ones that did not answer are what makes the total unknown.  The
            #: note says both, instead of claiming no pool reported a reserve.
            #: v6.10 (N1): an unread page of the list is the other way the same
            #: sum stays short of a total, and the note names it too.
            cash_note += "; the cash-quoted pool(s) that answered report $0"
            if missing_cash_reserves:
                cash_note += f" and {missing_cash_reserves} reported no reserve"
            if not complete:
                cash_note += (", and page(s) of this token's pool list were not read, so the "
                              "total is unknown (not zero)")
            else:
                cash_note += ", so the total is unknown (not zero)"
        elif cash is None:
            if cash_pools:
                cash_note += ("; the cash-quoted pool(s) in the list reported no reserve, "
                              "so this is unknown (not zero)")
            else:
                cash_note += ("; the list was not read to its end, so whether a cash-quoted "
                              "pool exists is unknown")
        elif not cash_pools:
            #: v6.6 (Z1): the list was read to its end and holds no pool quoted in
            #: SOL/USDC/USDT.  That is a measurement — the answer is $0 — and the
            #: note says which kind of zero it is so a reader cannot mistake it for
            #: a failed read.
            cash_note += ("; no pool in this list is quoted in SOL, USDC or USDT — a measured "
                          "zero, not a missing read")
        elif cash == 0.0 and known_cash_reserves and complete:
            #: v6.7 (W1): a cash-quoted pool exists and reported a $0 reserve.  The
            #: value is a measured zero for the same reason as above, and the note
            #: says so instead of leaving the zero unexplained.
            cash_note += ("; the cash-quoted pool(s) in this list report a $0 reserve — a "
                          "measured zero, not a missing read")
        elif missing_cash_reserves:
            #: v6.7 (W7): only a gap in the **cash-quoted pools' own** reserves makes
            #: the cash total a floor.  A non-cash pool missing its reserve leaves
            #: the cash sum complete, and the reserve note on the TVL row says so.
            cash_note += "; a floor, because a cash-quoted pool reported no reserve"
        evidence["cash"] = ledger.add(
            key=f"cash.{slug}", label=f"{token.symbol} cash-quoted liquidity", value=cash,
            unit="USD", source=pool_source, endpoint=pool_endpoint, status=pool_status,
            fetched_at=pools_stamp, note=cash_note,
        ).key
    else:
        # No pool snapshot at all: the cash-quoted share is *unknown*, not zero
        # — even when the front-page sample happened to contain one pool.
        evidence["cash"] = ledger.add(
            key=f"cash.{slug}", label=f"{token.symbol} cash-quoted liquidity",
            value=None, unit="USD", source=pool_source,
            endpoint=pool_endpoint, status=pool_status,
            fetched_at=pools_stamp,
            note=(pool_gap or "no pool snapshot for this mint")
                 + "; the cash-quoted share is unknown (not zero)",
        ).key
    if have_list and off_quote is not None and off_quote > 0 and reported:
        evidence["offquote"] = ledger.add(
            key=f"offquote.{slug}", label=f"{token.symbol} TVL quoted in another token",
            value=off_quote, unit="USD", source=pool_source, endpoint=pool_endpoint,
            status=pool_status, fetched_at=pools_stamp,
            note="TVL of pools whose quote side is another token; excluded from the cash basis",
        ).key
        if off_quote / reported > 0.5:
            warning_list.append(
                f"{off_quote / reported * 100:.0f}% of reported TVL sits in pools quoted in another "
                f"token, not in SOL/USDC/USDT")
    if (have_list and reported == 0 and known_reserves and len(known_reserves) == len(rows)
            and complete):
        #: A genuine zero is a measurement (a recorded pool with a $0 reserve);
        #: a missing field is not, and is handled above as unknown.  Requiring
        #: every pool to have answered is what separates the two: ``[0.0, None]``
        #: summed to 0.0 and was then announced as "every pool reports $0"
        #: (v6.2, H2).  v6.10.1 (N18): the *list* must also have been read to its
        #: end — a page nobody looked at may hold a pool, so "every pool in this
        #: token's list" was said of the pages read only, and "(a measured zero)"
        #: contradicted the cash note's "unknown (not zero)" on the same card.
        warning_list.append(
            "the indexer reports $0 of reserve for every pool in this token's list "
            "(a measured zero); exit depth may still be measurable")

    volume_note = (f"{len(rows)} pool(s) summed" if complete else
                   f"{len(rows)} pool(s) summed; floor, not a complete total ({pool_gap})")
    if have_list and volume is None:
        volume_note = f"{len(rows)} pool(s); no pool reported a 24h volume (unknown, not zero)"
    if volume_notes and volume is not None:
        volume_note += "; floor: " + "; ".join(volume_notes)
    evidence["volume"] = ledger.add(
        key=f"vol.{slug}", label=f"{token.symbol} 24h volume",
        value=volume, unit="USD", source=pool_source,
        endpoint="pool volume_usd.h24", status=200 if have_list else pool_status,
        fetched_at=pools_stamp,
        note=volume_note if have_list else f"{pool_gap}; no total is claimed",
    ).key

    #: The flow table prints trades and unique wallets, and its row cites the rows
    #: its figures come from.  Those two sums had no row of their own, so the row
    #: cited the volume, pool and supply rows and left two numbers without the
    #: record they were summed from (v6.3, V4).
    trades_row_note = (f"{len(rows)} pool(s); buys+sells per pool, summed"
                       if trades is not None else
                       f"{len(rows)} pool(s); " + ("; ".join(flow_notes) if flow_notes
                                                   else "no complete trade count"))
    evidence["trades"] = ledger.add(
        key=f"flow.{slug}.trades", label=f"{token.symbol} 24h trades",
        value=trades, unit="trades", source=pool_source,
        endpoint="sum of pool transactions.h24", status=200 if have_list else pool_status,
        fetched_at=pools_stamp, note=trades_row_note,
    ).key
    #: A cross-pool wallet count is a ceiling only over a pool list read to its
    #: end; over a partial list it is neither a ceiling nor a floor.
    wallets_row_note = (f"{len(rows)} pool(s); cross-pool sum, a ceiling only if every pool "
                        f"reported"
                        if complete else
                        f"{len(rows)} pool(s) read and the list was not read to its end; the "
                        f"sum is over the pools read, so it is neither a ceiling nor a floor")
    evidence["wallets"] = ledger.add(
        key=f"flow.{slug}.wallets", label=f"{token.symbol} 24h unique wallets",
        value=traders, unit="wallets", source=pool_source,
        endpoint="sum of pool unique wallet counts", status=200 if have_list else pool_status,
        fetched_at=pools_stamp, note=wallets_row_note,
    ).key

    if mcap:
        evidence["market_cap"] = ledger.add(
            key=f"mcap.{slug}", label=f"{token.symbol} market cap", value=mcap, unit="USD",
            source=pool_source, endpoint="pool market_cap_usd", status=pool_status,
            fetched_at=pools_stamp,
            note="indexer value; zero/absent for most new tokens",
        ).key

    supply_fetched = rpc.supply(slug, token.mint)
    supply = (supply_fetched.data or {}).get("amount") if supply_fetched.ok else None
    evidence["supply"] = ledger.add(
        key=f"supply.{slug}", label=f"{token.symbol} total supply", value=supply,
        unit="tokens", source="solana-rpc", endpoint="getTokenSupply",
        status=supply_fetched.status, fetched_at=supply_fetched.fetched_at,
        note=((supply_fetched.error or "") + ("; " if supply_fetched.error else "")
              + "total supply from getTokenSupply, not circulating float"),
    ).key

    quotes: list[QuotePoint] = []
    quote_failures: list[tuple[int, str]] = []
    if token.decimals is None:
        #: v6.2 (H3): without decimals the dollar size cannot be turned into a
        #: token amount, so every rung would be a quote of some other size.  The
        #: ladder is skipped and the reason is a warning, not a guessed 6.
        warning_list.append("decimals unavailable; the ladder could not be sized")
    elif not price:
        warning_list.append("no price: ladder skipped")
    else:
        for size in settings.ladder:
            fetched = jup.quote(slug, token.mint, token.quote_mint, size, price, token.decimals)
            key = f"quote.{slug}.{size_key(size)}"
            if fetched.ok and fetched.data is not None:
                quote: QuotePoint = fetched.data
                note = f"proceeds ${quote.proceeds_usd:,.0f}; route {' > '.join(quote.routes)}"
                if quote.request_note:
                    note += f"; {quote.request_note}"
                quote.evidence = ledger.add(
                    key=key, label=f"{token.symbol}: sell ${size:,.0f}", value=quote.impact,
                    unit="fraction", source=fetched.source, endpoint=fetched.url,
                    status=fetched.status, fetched_at=fetched.fetched_at, note=note,
                ).key
                quotes.append(quote)
                continue
            ledger.add(key=key, label=f"{token.symbol}: sell ${size:,.0f}", value=None,
                       unit="fraction", source=fetched.source, endpoint=fetched.url,
                       status=fetched.status, fetched_at=fetched.fetched_at, note=fetched.error)
            quote_failures.append((fetched.status, fetched.error or ""))
            if fetched.status in (401, 403, 429):
                warning_list.append(f"ladder stopped at ${size:,.0f} ({fetched.status})")
                break
            if fetched.status != 200:
                continue

    if not quotes and quote_failures:
        #: v6.2 (H6): the summary used to list the throttles (401/429) and leave
        #: the real cause unnamed — on 2026-12-06 eight rungs per token were
        #: ``NO_ROUTES_FOUND (HTTP 400)``, which is a dead pool, not a throttle.
        #: The dominant failure is counted and named here.
        grouped: dict[tuple[int, str], int] = {}
        for status, error in quote_failures:
            grouped[(status, error)] = grouped.get((status, error), 0) + 1
        (status, error), count = max(grouped.items(), key=lambda item: item[1])
        asked = len(quote_failures)
        detail = error or "no detail recorded"
        warning_list.append(
            f"no usable quote rung: {count} of {asked} rungs asked failed — {detail} "
            f"({describe_status(status)})")

    depth: Depth | None = None
    if quotes:
        #: v6.1 (G5): one token whose every rung is unusable (all past 100%
        #: impact, all negative) used to end the whole desk with
        #: ``no usable quotes in ladder`` and exit 1, losing the other four
        #: tokens' measurements.  A bad ladder is one token's missing depth, not
        #: a failed report.
        try:
            depth = depth_at(quotes, settings.target_impact)
        except NoQuote as exc:
            depth = None
            warning_list.append(
                f"no usable quote rung for this token ({exc}); depth not measured, the rest "
                f"of the desk is unaffected")
    if depth is not None:
        #: v6.9 (U6): the row is `derived`, and its note names the two quote rows
        #: the crossing sits between — the size was interpolated from them, never
        #: quoted, so no request answered this figure.
        depth_note = depth.describe()
        if depth.lower is not None and depth.upper is not None \
                and depth.lower.evidence in ledger.entries \
                and depth.upper.evidence in ledger.entries:
            depth_note = (f"interpolated between {ledger.ref(depth.lower.evidence)} and "
                          f"{ledger.ref(depth.upper.evidence)}; this size was never quoted")
        ledger.add(key=f"depth.{slug}",
                   label=f"{token.symbol} depth at ≤{settings.target_impact * 100:g}% price impact",
                   value=depth.depth_usd, unit="USD", source="jupiter",
                   #: v6.10 (N2): a computed row has no HTTP status.  `200` on it
                   #: was the machine-readable twin of the claim the Markdown
                   #: refused to make; the JSON now says `derived`.
                   endpoint="derived from measured quotes", status=None,
                   fetched_at=_stamp(ledger, quotes[-1].evidence),
                   note=depth_note)
    evidence["depth"] = f"depth.{slug}" if depth else ""
    if pool_warning_index is not None:
        #: v6.4 (W1): the tail of the pool-snapshot warning follows the run's
        #: actual depth, not an assumption about it.
        #: v6.10 (N5): the tail follows the depth's own kind.  "Still measured"
        #: beside "depth is an estimate … not a measurement" was two sentences
        #: about one figure that could not both be true.
        if depth is None:
            tail = " No exit depth could be sized for this token either (see the warnings)."
        elif depth.kind == "estimate":
            tail = " Its exit depth is still an estimate from the smallest quote's curve."
        elif depth.kind == "lower-bound":
            tail = " Its exit depth is still a lower bound from the largest quoted sale."
        else:
            tail = " Exit depth is still measured."
        warning_list[pool_warning_index] += tail

    if token.quote_mint not in MAJORS:
        #: v6.10 (N6): a token with no ladder has no depth to describe, and the
        #: old sentence told it its depth was measured in another token's terms.
        #: `only` went too: one quote mint does not prove every pool is like it.
        if depth is not None:
            warning_list.append(
                "the quote asset recorded for this token is not SOL/USDC/USDT; this depth is "
                "denominated in that token's terms, not in cash")
        else:
            warning_list.append(
                "the quote asset recorded for this token is not SOL/USDC/USDT, so no "
                "cash-quoted exit exists")

    report = TokenReport(
        token=token,
        price_usd=price,
        reported_liquidity_usd=reported,
        reported_liquidity_basis=basis,
        volume_24h_usd=volume,
        market_cap_usd=mcap,
        supply=supply,
        off_quote_usd=off_quote,
        cash_liquidity_usd=cash,
        cash_zero_reason=cash_zero_reason,
        pool_count=len(rows),
        quotes=quotes,
        depth=depth,
        evidence={k: v for k, v in evidence.items() if v},
        warnings=warning_list,
        pools_complete=complete,
        pools_partial=have_list and listed.partial,
        pools_pages_read=listed.pages,
        liquidity_partial=liquidity_partial,
        reserve_partial=reserve_partial,
        volume_partial=volume_partial,
        pool_source=pool_source,
        pool_status=pool_status,
        router_liquidity_usd=router_liq,
        trades_24h=trades,
        unique_traders_24h=traders,
        top_pool_share=top_pool_share,
    )
    metrics.enrich(report, REFERENCE_SIZE_USD, position_usd)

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
    #: ② A balance is a token amount before it is a dollar figure.  Without a
    #: price this run, `amount * (price or 0.0)` quietly valued a position at
    #: zero — the same category of error as a failed TVL read printed as $0.
    usd = None if report.price_usd is None else amount * report.price_usd
    from .depth import cost_at, cost_is_beyond_ladder
    cost = cost_at(report.quotes, usd) if usd and usd > 0 else None
    beyond = bool(cost is not None and usd and cost_is_beyond_ladder(report.quotes, usd))
    share = (usd / report.depth.depth_usd) if (usd and report.depth and report.depth.depth_usd) else None
    ledger.add(key=f"wallet.{report.token.slug}", label="wallet balance", value=amount,
               unit="tokens", source="solana-rpc", endpoint="getTokenAccountsByOwner",
               status=fetched.status, fetched_at=fetched.fetched_at,
               note=f"fixture note: {fetched.note}" if not fetched.url.startswith("http") else "")
    result: dict[str, Any] = {
        "wallet": wallet,
        "status": fetched.status,
        "amount": amount,
        "usd_value": None if usd is None else round(usd, 2),
        "cost_bps": None if cost is None else round(cost * 10_000, 1),
        "cost_kind": (None if cost is None else
                      ("beyond-ladder" if beyond else "measured")),
        "share_of_depth": None if share is None else round(share, 4),
        "source_note": fetched.note,
    }
    if usd is None:
        result["note"] = ("no price for this token in this run: the token balance is real, "
                          "the dollar value and exit cost are n/a (not zero)")
    return result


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
            "thin_count": thin, "with_reserve": len(reserves),
            "thinnest_reserve_usd": min(reserves) if reserves else None,
            "sample": sample}


def _load_market_context(cg: CoinGecko, ledger: Ledger) -> dict[str, Any]:
    """A second Coingecko endpoint, used for context rather than the desk.

    Every SOL-quoted exit is also a position on SOL, so the report states what
    SOL (and BTC, as the market's risk proxy) did over the same 24 hours.  It is
    one cheap request on a public endpoint and it survives without an API key,
    which the onchain endpoints do not.
    """
    fetched = cg.markets("solana,bitcoin")
    if not fetched.ok or not isinstance(fetched.data, dict) or not fetched.data:
        ledger.add(key="context.markets", label="Coingecko market context", value=None,
                   unit="coins", source="coingecko", endpoint="/coins/markets",
                   status=fetched.status, fetched_at=fetched.fetched_at,
                   note=fetched.error or "no rows returned")
        return {"available": False, "status": fetched.status}
    rows = fetched.data
    ledger.add(key="context.markets", label="Coingecko market context", value=len(rows),
               unit="coins", source=fetched.source, endpoint=fetched.url,
               status=fetched.status, fetched_at=fetched.fetched_at,
               note="SOL and BTC context for reading SOL-quoted exits")
    context: dict[str, Any] = {"available": True, "source": fetched.source,
                               "fetched_at": fetched.fetched_at, "coins": {}}
    for coin_id, symbol in (("solana", "SOL"), ("bitcoin", "BTC")):
        row = rows.get(coin_id) or {}
        context["coins"][coin_id] = {
            "symbol": symbol,
            "price_usd": row.get("price_usd"),
            "change_24h": row.get("change_24h"),
            "market_cap_usd": row.get("market_cap_usd"),
        }
    return context


def _short_money(value: float) -> str:
    if value >= 1_000_000:
        return f"${value / 1_000_000:,.2f}M"
    return f"${value:,.0f}"


def _sum_if_complete(values: list[int | None], what: str) -> tuple[int | None, str]:
    """Sum a pool-level count only when every pool reported one.

    A cross-pool sum of *unique* wallets is a ceiling on distinct people; if a
    pool stays silent, summing the rest with ``or 0`` produces a number that is
    neither a count nor a ceiling.  Missing is then ``None`` plus the sentence
    that says so — never a quietly smaller total (v6, N9).
    """
    if not values:
        return None, ""
    missing = sum(1 for value in values if value is None)
    if missing:
        return None, (f"{missing} of {len(values)} pool(s) reported no {what}; the cross-pool "
                      f"total is unknown (not summed as zero)")
    return sum(int(value) for value in values if value is not None), ""


def _stamp(ledger: Ledger, key: str) -> str:
    return ledger.entries[key].fetched_at if key in ledger.entries else "unknown"


def _collect_warnings(reports: list[TokenReport], universe: _Universe) -> list[str]:
    out: list[str] = []
    for report in reports:
        for warning in report.warnings:
            out.append(f"{report.token.symbol}: {warning}")
        if report.depth is not None and report.depth.kind == "lower-bound":
            out.append(f"{report.token.symbol}: depth is a lower bound — the largest quoted sale "
                       f"({_short_money(report.depth.lower.size_usd if report.depth.lower else 0)}) "
                       f"was still inside the target, so the true depth is at least the figure shown")
        elif report.depth is not None and report.depth.kind == "estimate":
            out.append(f"{report.token.symbol}: depth is an estimate from the smallest quote's "
                       f"curve — not a measurement")
    for report in reports:
        if report.churn is not None and report.churn >= 500:
            #: v6.7 (W13): truncated like the churn cell, so one quantity is not
            #: printed as 5,668× in the table and 5,669× here.
            out.append(f"{report.token.symbol}: 24h volume is {math.floor(report.churn):,.0f}× "
                       f"the exit depth at the {target_pct(report.depth.target)} target — "
                       f"volume is flow, not depth")
        if (report.top_pool_share is not None and report.top_pool_share >= 0.8
                and report.pool_count >= 3):
            #: v6.8 (S7): one decimal, like the card's `97.2% (pools read)`, and
            #: the same qualifier when the share is computed over the pools read
            #: rather than over the whole list — the caveat and the card then
            #: print one string.
            share = f"{report.top_pool_share * 100:.1f}%"
            #: v6.9 (U8): `(pools read)` says the denominator is the pools this run
            #: read, i.e. the list did **not** end.  `liquidity_partial` is also
            #: true when one pool merely lacks a reserve field, so a fully read
            #: list printed the qualifier over a complete denominator.
            if not report.pools_complete:
                share += " (pools read)"
            out.append(f"{report.token.symbol}: one pool carries {share} of the reported TVL "
                       f"across {report.pool_count} pools")
    missing = [r.token.symbol for r in reports if not r.quotes]
    if missing:
        out.append("no ladder for: " + ", ".join(missing))
    return out
