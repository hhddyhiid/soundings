"""Number formatting that every renderer and the headline text share.

Two rules, both learned from reviews:

* a real positive figure is never rounded into a false zero — ``$0.40`` reads
  ``<$1``, and a provenance value of ``1e-06`` reads ``1e-06``, not ``0.0000``;
* a threshold is printed with the precision it was given — ``--target 2.5``
  reads ``2.5%`` and ``--target 0.3`` reads ``0.3%``, never a rounded ``2%`` or
  ``0%``.

Keeping the formatters in one low-level module lets :mod:`soundings.metrics`
build the headline sentence from the same ``money()`` the tables use, without
importing the renderer.
"""

from __future__ import annotations

import math


#: v6.9 (U11/T17): the one definition of `§` printed by the CLI, the SVG card and
#: the drawn PNG.  Three interfaces used to explain the same mark three different
#: ways, so a reader could not tell whether the mark meant the cell or its input.
FLOOR_LEGEND = ("§ = floor, a floor input, or a total containing one: a pool field or a "
                "pool-list page was missing this run")


def bps(value: float | None) -> str:
    """A price impact in basis points, rounded from the percentage the report prints.

    v6.9 (U9): the dashboard printed `986 bps` beside a Markdown `9.87%` — the
    same rung, two roundings.  ``f"{986.5:,.0f}"`` rounds a half to even (986)
    while ``pct(0.098654, 2)`` rounds the percentage to 9.87 (987 bps).  The
    figure is now derived from that two-decimal percentage, so one conversion
    lands on the other.
    """
    if value is None:
        return "n/a"
    percent = float(f"{value / 100:,.2f}".replace(",", ""))
    return f"{round(percent * 100):,} bps"


def money(value: float | None, digits: int = 0) -> str:
    """Format dollars without rounding a real value down to a false zero."""
    if value is None:
        return "n/a"
    if abs(value) < 1.0:
        return "$0" if value == 0 else "<$1"
    if abs(value) >= 1_000_000:
        return f"${value / 1_000_000:,.{max(digits, 2)}f}M"
    if abs(value) >= 10_000:
        return f"${value:,.0f}"
    return f"${value:,.{digits}f}"


def pct(value: float | None, digits: int = 1) -> str:
    return "n/a" if value is None else f"{value * 100:.{digits}f}%"


def _sub_dollar(value: float, digits: int) -> str:
    """``$0.4`` for a positive figure under one dollar, never ``<$1``.

    A ``≥`` or an "at least" in front of ``<$1`` reads "at least less than a
    dollar", which is not a bound at all.  The printed figure is truncated to
    one decimal, or kept at the precision that still shows a nonzero digit
    (v6.3, V2).
    """
    magnitude = abs(value)
    shown = max(digits, 1)
    while shown < 6:
        step = 10 ** shown
        if math.floor(magnitude * step) >= 1:
            break
        shown += 1
    step = 10 ** shown
    return f"${math.floor(magnitude * step) / step:,.{shown}f}"


def money_floor(value: float | None, digits: int = 0) -> str:
    """A dollar figure that is a **lower bound**, rounded outward (down).

    ``money()`` rounds to nearest, so a ``≥`` on top of it can exclude the value
    it claims to bound: ``≥$22.9`` for a truth of 22.86 is false.  A bound is
    always truncated away from the number it bounds (v6.2, H1).  A positive
    figure under one dollar prints ``$0.4`` (truncated), not ``<$1``: a caller
    prefixes ``≥``, and "at least <$1" bounds nothing (v6.3, V2).
    """
    if value is None:
        return "n/a"
    if abs(value) < 1.0:
        return "$0" if value == 0 else _sub_dollar(value, digits)
    if abs(value) >= 1_000_000:
        scale = max(digits, 2)
        step = 10 ** (6 - scale)
        return f"${math.floor(value / step) * step / 1_000_000:,.{scale}f}M"
    if abs(value) >= 10_000:
        return f"${math.floor(value):,.0f}"
    scale = 10 ** digits
    return f"${math.floor(value * scale) / scale:,.{digits}f}"


def pct_ceil(value: float | None, digits: int = 1) -> str:
    """A percentage that is an **upper bound**, rounded outward.

    A bound may never be rounded towards the number it bounds: ANT's yield
    0.22828623 printed ``≤22.8%`` when the truth is 22.83%, which is a bound
    that excludes the value it claims to cover.  ``ceil`` makes ``≤`` true.
    """
    if value is None:
        return "n/a"
    scale = 10 ** digits
    return f"{math.ceil(value * 100 * scale) / scale:.{digits}f}%"


def pct_floor(value: float | None, digits: int = 1) -> str:
    """A percentage that is a **lower bound**, rounded outward (down)."""
    if value is None:
        return "n/a"
    scale = 10 ** digits
    return f"{math.floor(value * 100 * scale) / scale:.{digits}f}%"


def floor_mark(partial: bool) -> str:
    """The ``§`` that says a figure is a floor, or nothing when it is complete.

    Every renderer of the desk — the Markdown table, the CLI summary and the
    drawn terminal image built from it — asks this one function, so a token
    cannot be ``$122.65M §`` on the page and ``$122.65M`` in the terminal
    (v6.5, Y3).
    """
    return " §" if partial else ""


def depth_mark(depth) -> str:
    """The mark that says what kind of depth figure this is: ``≥``, ``~``, or none.

    An interpolated or measured crossing is a size inside the evidence, so it
    carries no bound mark; a lower bound and an estimate do.  The Markdown
    table, the SVG card and the CLI summary all read the mark from here, so a
    token cannot be ``≥$22,863`` on the page and ``$22,863`` in the terminal
    (v6.4, W5).
    """
    kind = getattr(depth, "kind", None)
    if kind == "lower-bound":
        return "≥"
    if kind == "estimate":
        return "~"
    return ""


def depth_figure(depth) -> str:
    """A depth in dollars with its kind made visible: ``≥$22.9``, ``~$4.4K``, ``$4,400``.

    A lower bound is truncated, never rounded up, so the ``≥`` stays true
    (v6.2, H1).
    """
    if depth is None:
        return "n/a"
    if getattr(depth, "kind", None) == "lower-bound":
        return "≥" + money_floor(depth.depth_usd)
    if getattr(depth, "kind", None) == "estimate":
        return "~" + money(depth.depth_usd)
    return money(depth.depth_usd)


def yield_mark(bound: str | None) -> str:
    """The mark for a depth yield's bound: ``≤``, ``≥``, ``~``, or none."""
    return {"upper": "≤", "lower": "≥", "estimate": "~"}.get(bound or "", "")


def yield_figure(value: float | None, bound: str | None = None) -> str:
    """A depth yield with its bound, rounded outward so the bound stays true.

    ``unknown-direction`` is not a one-ended interval: the numerator and the
    denominator are bounds whose joint direction cannot be established, so the
    figure is printed with the reason instead of a ``≤`` or a ``≥`` it cannot
    support (v6.3, V2).
    """
    if value is None:
        return "n/a"
    if bound == "unknown-direction":
        return f"{pct(value)} (direction unknown)"
    if bound == "upper":
        return "≤" + pct_ceil(value)
    if bound == "lower":
        return "≥" + pct_floor(value)
    return yield_mark(bound) + pct(value)


def price_value(value: float | None) -> str:
    """A price with the significant digits the request returned.

    ``money()`` prints a sub-dollar figure as ``<$1`` so a desk cell cannot
    round a real price to a false zero — but in the provenance table that made
    the price the ladder was sized from unreadable.  This keeps seven
    significant digits (``$0.0638587``) so a reader can recompute a rung from
    the report (v6.7, W11).
    """
    if value is None:
        return "n/a"
    return f"${value:,.7g}"


def token_amount(value: float | None) -> str:
    """A token balance with the digits that make it a balance, not a rounded zero.

    ``{amount:,.0f}`` printed a 0.4-token holding as ``0 tokens`` — a real
    balance rendered as none.  Whole millions and thousands stay readable, and
    anything smaller keeps four significant digits (0.4, 0.0001234).
    """
    if value is None:
        return "n/a"
    if abs(value) >= 1_000_000:
        return f"{value / 1_000_000:,.2f}M"
    if abs(value) >= 1_000:
        return f"{value:,.0f}"
    return f"{value:,.4g}"


def md(text: object) -> str:
    """Escape a value for a Markdown table cell or list line.

    Token symbols, route labels and pool names come from an indexer, and on
    Solana anyone can mint a ticker.  A ``|`` closes a cell, a newline starts a
    new block (a heading, if it begins with ``#``), and ``[``/``]`` start a
    link.  Escaping them keeps third-party text from rewriting the report.
    """
    out = str(text)
    for raw, escaped in (("&", "&amp;"), ("<", "&lt;"), (">", "&gt;"),
                         ("|", "\\|"), ("[", "\\["), ("]", "\\]")):
        out = out.replace(raw, escaped)
    return out.replace("\r\n", " ").replace("\n", " ").replace("\r", " ")


def size_key(size: float) -> str:
    """A stable label for a ladder size, precise to ten decimals.

    ``int(size)`` collapsed 100.1 and 100.9 to the same evidence key, and
    ``:g`` turns 1,000,000 into ``1e+06`` (which is also a fixture filename).
    Four decimals still collapsed near-identical sizes, then eight collapsed
    sizes that differ in the ninth decimal (100.000000001 and 100.000000002
    shared a key, i.e. two quotes on one evidence row) — the label keeps ten
    and only then drops the trailing zeros.  Integers stay ``1000`` and the
    recorded fixture names (whole dollars) keep matching (v6.3, V7).
    """
    try:
        if float(size).is_integer():
            return str(int(size))
    except (TypeError, ValueError):  # pragma: no cover - sizes are numbers
        return str(size)
    return f"{size:.10f}".rstrip("0").rstrip(".")


def target_pct(target: float) -> str:
    """The impact threshold in the precision it was set with.

    ``0.05`` -> ``5%``, ``0.025`` -> ``2.5%``, ``0.003`` -> ``0.3%``.  Six
    significant digits keep ``0.003 * 100`` from carrying its binary noise
    (``0.30000000000000004``) into the page.
    """
    return f"{target * 100:g}%"


def dollars(value: float | None, digits: int = 0) -> str:
    """A full-dollar figure that never rounds a real positive to ``$0``.

    Used in running sentences, where ``$4,400`` reads better than ``$4.40K``
    and a sub-dollar total must still be visible as something rather than zero.
    """
    if value is None:
        return "n/a"
    if 0 < abs(value) < 1.0:
        return "<$1"
    return f"${value:,.{digits}f}"


def dollars_floor(value: float | None, digits: int = 0) -> str:
    """A running-sentence dollar figure that is a lower bound (truncated down).

    Under one dollar it prints ``$0.4`` rather than ``<$1`` so that the "at
    least" in front of it stays true (v6.3, V2).
    """
    if value is None:
        return "n/a"
    if 0 < abs(value) < 1.0:
        return _sub_dollar(value, digits)
    scale = 10 ** digits
    return f"${math.floor(value * scale) / scale:,.{digits}f}"


def sig(value: float, digits: int = 6) -> str:
    """Significant-digit formatting for the provenance table.

    ``f"{1e-06:.4f}"`` printed ``0.0000`` — a nonzero measurement rendered as a
    false zero.  This keeps the significant digits instead.
    """
    return f"{value:.{digits}g}"
