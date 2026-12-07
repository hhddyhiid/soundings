#!/usr/bin/env python3
"""Draw the README assets from a real run — no mock-ups.

Everything in docs/assets is rendered from bytes this project actually
produced: the terminal images are the CLI's own stdout, and the card is drawn
from the same numbers as the SVG.  If the numbers change, re-run this script;
nothing here is hand-edited.

    python3 scripts/render_assets.py
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    #: The drawn card uses the same formatters as the report, so a bound on the
    #: image cannot be rounded differently from the bound in the table.
    sys.path.insert(0, str(ROOT))

from soundings.format import FLOOR_LEGEND, money_floor, pct, pct_ceil, pct_floor  # noqa: E402
from soundings.report import card_basis_note, card_cash_basis_text  # noqa: E402
ASSETS = ROOT / "docs" / "assets"
MONO = "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf"
MONO_BOLD = "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf"
SANS = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
SANS_BOLD = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"

BG = (11, 18, 32)
PANEL = (15, 26, 43)
INK = (232, 238, 252)
MUTED = (143, 163, 196)
GOLD = (244, 213, 141)
TEAL = (111, 211, 199)


def font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def terminal(text: str, name: str, title: str, size: int = 15, note: str = "",
             columns: int = 118) -> Path:
    """Draw a run's stdout as a terminal image.

    The headline is one paragraph, so at full length it made a 6,900-pixel-wide
    image in which nothing could be read at README width.  Long lines are
    wrapped at ``columns`` here, the way a terminal of that width would wrap
    them; the text itself is the CLI's own stdout, character for character.
    """
    mono = font(MONO, size)
    char_w = mono.getlength("M")
    line_h = int(size * 1.45)
    raw = text.rstrip("\n").split("\n")
    lines: list[str] = []
    for line in raw:
        if len(line) <= columns:
            lines.append(line)
            continue
        #: Wrap on a space where there is one near the limit, so a wrapped line
        #: does not cut a word in half; the continuation is indented.
        rest = line
        first = True
        while len(rest) > columns:
            cut = rest.rfind(" ", 0, columns + 1)
            cut = cut if cut > columns // 2 else columns
            lines.append(rest[:cut].rstrip())
            rest = "    " + rest[cut:].lstrip()
            first = False
        lines.append(rest)
    pad_x, pad_y, bar = 26, 54, 40
    note_h = 30 if note else 0
    width = int(max(max(len(line) for line in lines) * char_w + pad_x * 2, 760))
    height = bar + pad_y + line_h * len(lines) + 18 + note_h

    image = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(image)
    draw.rectangle([0, 0, width, bar], fill=PANEL)
    for i, colour in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        draw.ellipse([18 + i * 22, 14, 30 + i * 22, 26], fill=colour)
    draw.text((width / 2 - len(title) * 3.6, 12), title, font=font(MONO, 13), fill=MUTED)

    y = bar + pad_y - 12
    for line in lines:
        colour = INK
        if "Soundings ·" in line or line.startswith("=" * 20):
            colour = TEAL
        elif line.startswith("token") or line.startswith("!"):
            colour = GOLD
        elif line.startswith("wrote"):
            colour = MUTED
        draw.text((pad_x, y), line, font=mono, fill=colour)
        y += line_h
    if note:
        draw.text((pad_x, y + 12), note, font=font(MONO, 12), fill=(109, 127, 156))
    ASSETS.mkdir(parents=True, exist_ok=True)
    path = ASSETS / name
    image.save(path)
    return path


def card(payload: dict, name: str = "card.png") -> Path:
    width, height = 1200, 630
    image = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(image)
    tokens = [t for t in payload["tokens"] if t.get("depth")]
    tokens.sort(key=lambda t: t["depth"]["depth_usd"], reverse=True)
    #: v6.5 (Y4): the scale is the widest **reported** TVL in the sample — the
    #: quantity the bars are drawn from.  It used to fall back to a token's
    #: cash-quoted figure when that was larger, so ANT ($6.46M reported) and
    #: STONK ($122.65M reported) were both clipped at the chart's edge and read
    #: as the same size, under a footnote that claimed one scale rule.
    scale = max((t.get("reported_liquidity_usd") or 0) for t in tokens) or 1

    draw.text((60, 54), "Soundings", font=font(SANS_BOLD, 44), fill=INK)
    draw.text((60, 108), "How deep is Solana's long tail, really?", font=font(SANS, 22), fill=MUTED)
    draw.text((60, 146), "reported TVL (dark) vs. depth at a price impact of ≤5% (light) "
                         "— cash-quoted basis for the headline; bars are scaled to reported TVL",
              font=font(SANS, 18), fill=MUTED)

    agg = payload["aggregate"]
    draw.text((60, 196), f"${agg['total_depth_usd']:,.0f}", font=font(SANS_BOLD, 34), fill=GOLD)
    floor_mark = " §" if any(t.get("liquidity_partial") for t in tokens
                             if t.get("cash_liquidity_usd") is not None) else ""
    #: v6.8 (S2): the sentence and its denominator come from
    #: ``soundings.report.card_cash_basis_text`` — the function the SVG card uses —
    #: so the two public cards cannot quote reported and cash-quoted bases as if
    #: they were the same figure.  It is drawn in full dollars, which is why it
    #: starts at x=250 rather than the old x=280 (measured at 919px on the
    #: Liberation Sans face used here).
    #: v6.9 (U1): the sentence's numerator comes from the same intersection the
    #: denominator sums, and a token with a depth but no cash figure is named
    #: beneath it instead of being silently divided by the wrong total.
    extra = [t["symbol"] for t in tokens if t.get("cash_liquidity_usd") is None]
    sentence = card_cash_basis_text(agg['total_basis_with_depth_usd'], floor_mark,
                                    numerator=agg.get('total_depth_on_cash_basis_usd'),
                                    both=agg.get('basis_with_depth_count'),
                                    extra=extra)
    if extra:
        #: v6.9 (U1): the sentence with its own numerator is 1406px at 20px, so
        #: in this case it gets its own line at 16px (1104px) and the note
        #: follows at 15px; the rows still start at y=280.
        draw.text((60, 236), sentence, font=font(SANS, 16), fill=INK)
        draw.text((60, 260), card_basis_note(extra), font=font(SANS, 15), fill=MUTED)
    else:
        draw.text((250, 204), sentence, font=font(SANS, 20), fill=INK)

    top = 280
    #: Set when any bar is longer than the widest reported TVL and has to be cut
    #: at the chart's edge; the footnote then says so rather than silently
    #: drawing two different lengths as one (v6.5, Y4).
    cut = False
    #: The percentage beside each bar is depth ÷ cash-quoted TVL, not depth ÷
    #: reported TVL — the bars are drawn from reported TVL, so the column says
    #: which denominator it uses (v6.3, V6).
    draw.text((1010, top - 22), "cash basis", font=font(SANS, 14), fill=MUTED)
    for index, token in enumerate(tokens):
        y = top + index * 58
        reported = token.get("reported_liquidity_usd") or 0
        #: v6.9 (U1): a token with no readable cash-quoted TVL has no cash bar —
        #: drawing the reported figure there claimed a measurement the run did not
        #: make, in the column the sentence beside it says is `n/a`.
        cash = token.get("cash_liquidity_usd") or 0
        depth = token["depth"]["depth_usd"]
        draw.text((60, y), token["symbol"], font=font(SANS_BOLD, 20), fill=INK)
        reported_w = min(int(600 * reported / scale), 600)
        draw.rectangle([210, y + 2, 210 + reported_w, y + 14], fill=(38, 54, 79))
        cash_w = int(600 * cash / scale)
        depth_w = int(600 * depth / scale)
        cut = cut or cash > scale or depth > scale
        draw.rectangle([210, y + 18, 210 + max(min(cash_w, 600), 2), y + 30],
                       fill=(43, 62, 92))
        draw.rectangle([210, y + 18, 210 + max(min(depth_w, 600), 3), y + 30], fill=TEAL)
        draw.text((850, y), f"${depth:,.0f}", font=font(SANS_BOLD, 20), fill=INK)
        #: The percentage is depth ÷ cash-quoted TVL, with the direction of a
        #: bound kept: a floor denominator makes it an upper bound (v6.3, V2/V6).
        #: v6.6 (Z3): the common case now prints `(direction unknown)`, which is
        #: wider than the card's right column — it is right-aligned at the margin
        #: and set smaller, so it cannot run off the card.
        bound = token.get("depth_yield_bound")
        value = token.get("depth_yield") or 0.0
        if token.get("depth_yield") is None:
            #: v6.9 (U1): no cash-quoted TVL, no ratio — `0.0%` is a measured
            #: zero the run never measured (the SVG prints `n/a` here).
            yield_text = "n/a"
        elif bound == "upper":
            yield_text = "≤" + pct_ceil(value)
        elif bound == "lower":
            yield_text = "≥" + pct_floor(value)
        elif bound == "unknown-direction":
            yield_text = f"{pct(value)} (direction unknown)"
        elif bound == "estimate":
            yield_text = "~" + pct(value)
        else:
            yield_text = pct(value)
        yield_font = font(SANS, 15 if bound == "unknown-direction" else 18)
        width_text = draw.textlength(yield_text, font=yield_font)
        draw.text((1180 - width_text, y + (4 if bound == "unknown-direction" else 2)),
                  yield_text, font=yield_font, fill=MUTED)

    draw.text((60, 584),
              "source: Coingecko API · GeckoTerminal · Jupiter quotes · Solana RPC — every figure cited in the report",
              font=font(SANS, 15), fill=(109, 127, 156))
    #: v6.4 (W5 minor): the bars are scaled to the widest reported TVL and the
    #: thinnest depth bar is drawn at a minimum width, so two small bars can look
    #: the same length.  The card says so, like the SVG does.  v6.5 (Y4): the
    #: sentence now describes the scale the drawing actually uses, and adds the
    #: cutting case when one occurs.
    footnote = ("thinnest bar at a minimum width, not to scale; " + FLOOR_LEGEND)
    if cut:
        footnote += "; bars longer than the chart are cut at its edge"
    #: v6.9 (U11/T17): the same `§` sentence the CLI and the SVG card print, from
    #: ``format.FLOOR_LEGEND``; at 14px it fits, and at 13px when the cut clause
    #: is appended (measured on Liberation Sans).
    draw.text((60, 608), footnote, font=font(SANS, 13 if cut else 14),
              fill=(109, 127, 156))
    ASSETS.mkdir(parents=True, exist_ok=True)
    path = ASSETS / name
    image.save(path)
    return path


def ladder_title(token: dict) -> str:
    """The ladder image's title, with the depth's own kind in it.

    v6.8 (S8): the PNG said ``Buffett — $2,060 at a price impact of ≤5%`` beside a
    Markdown figure of "an estimated $2,060".  The title now carries the same
    qualifier the report does — ``estimated`` for an interpolation or an estimate
    scaled from the smallest quote, ``at least`` (truncated) for a lower bound —
    so the image cannot claim a precision the number does not have.
    """
    depth = token.get("depth") or {}
    depth_usd = depth.get("depth_usd") or 0.0
    kind = depth.get("kind") or depth.get("method") or ""
    if kind in ("interpolated", "estimate", "estimated-below"):
        mark, figure = "estimated ", f"${depth_usd:,.0f}"
    elif kind in ("lower-bound", "above-ladder"):
        #: A lower bound is truncated, never rounded up, so "at least" stays true.
        mark, figure = "at least ", money_floor(depth_usd)
    else:
        mark, figure = "", f"${depth_usd:,.0f}"
    return f"{token['symbol']} — {mark}{figure} at a price impact of ≤5%"


def ladder_panel(payload: dict, symbol: str = "Buffett", name: str = "ladder.png") -> Path:
    """A drawn version of one token's measured ladder, from the report JSON."""
    token = next(t for t in payload["tokens"] if t["symbol"] == symbol)
    quotes = token["quotes"]
    width, height = 900, 560
    image = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(image)
    draw.text((40, 34), ladder_title(token), font=font(SANS_BOLD, 30), fill=INK)
    draw.text((40, 76), f"estimated from Jupiter quotes on Solana · reported TVL "
                        f"${token['reported_liquidity_usd']:,.0f} "
                        f"· 24h volume ${token['volume_24h_usd']:,.0f}",
              font=font(SANS, 16), fill=MUTED)
    header_y = 122
    for x, label in ((40, "sale"), (170, "measured impact"), (560, "proceeds"), (700, "route")):
        draw.text((x, header_y), label, font=font(SANS_BOLD, 15), fill=MUTED)
    draw.line([40, header_y + 26, width - 40, header_y + 26], fill=(38, 54, 79), width=1)

    y = header_y + 40
    for quote in quotes:
        impact = quote["impact"]
        draw.text((40, y), f"${quote['size_usd']:,.0f}", font=font(SANS_BOLD, 17), fill=INK)
        bar_w = int(300 * min(impact / 0.25, 1.0))
        colour = TEAL if impact <= 0.05 else (232, 180, 120) if impact <= 0.25 else (214, 120, 110)
        draw.rectangle([170, y + 4, 170 + max(bar_w, 2), y + 18], fill=colour)
        draw.text((480, y), f"{impact * 100:5.2f}%", font=font(SANS, 17), fill=INK)
        draw.text((560, y), f"${quote['proceeds_usd']:,.0f}", font=font(SANS, 17), fill=INK)
        draw.text((700, y), " → ".join(quote["routes"])[:26], font=font(SANS, 14), fill=MUTED)
        y += 44

    draw.text((40, height - 52),
              "teal ≤5% · amber ≤25% · red above — every rung is a live router quote, cited in the report",
              font=font(SANS, 14), fill=(109, 127, 156))
    path = ASSETS / name
    image.save(path)
    return path


def main() -> int:
    ASSETS.mkdir(parents=True, exist_ok=True)
    demo = subprocess.run(
        [sys.executable, "-m", "soundings", "demo", "--out", str(ROOT / "demo_output")],
        cwd=ROOT, capture_output=True, text=True, check=True,
    )
    desk = terminal(demo.stdout, "desk.png", "python -m soundings demo",
                    note="this image is the CLI's own stdout, drawn as text with PIL and "
                         "wrapped at 118 columns -- not a screen capture")

    import json
    payload = json.loads((ROOT / "demo_output" / "report.json").read_text(encoding="utf-8"))
    share = card(payload)
    ladder = ladder_panel(payload, "Buffett")

    for path in (desk, ladder, share):
        print(f"wrote {path.relative_to(ROOT)}  ({path.stat().st_size / 1024:.0f} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
