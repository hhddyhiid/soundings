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


def terminal(text: str, name: str, title: str, size: int = 15, note: str = "") -> Path:
    mono = font(MONO, size)
    char_w = mono.getlength("M")
    line_h = int(size * 1.45)
    lines = text.rstrip("\n").split("\n")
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
    scale = max((t.get("cash_liquidity_usd") or t.get("reported_liquidity_usd") or 0) for t in tokens)

    draw.text((60, 54), "Soundings", font=font(SANS_BOLD, 44), fill=INK)
    draw.text((60, 108), "How deep is Solana's long tail, really?", font=font(SANS, 22), fill=MUTED)
    draw.text((60, 146), "reported TVL (dark) vs. selling capacity before a 5% drop (light)",
              font=font(SANS, 18), fill=MUTED)

    agg = payload["aggregate"]
    draw.text((60, 196), f"${agg['total_depth_usd']:,.0f}", font=font(SANS_BOLD, 34), fill=GOLD)
    draw.text((280, 204), f"of ${agg['total_basis_liquidity_usd']:,.0f} cash-quoted liquidity can leave",
              font=font(SANS, 20), fill=INK)

    top = 280
    for index, token in enumerate(tokens):
        y = top + index * 58
        reported = token.get("reported_liquidity_usd") or 0
        cash = token.get("cash_liquidity_usd") or reported
        depth = token["depth"]["depth_usd"]
        draw.text((60, y), token["symbol"], font=font(SANS_BOLD, 20), fill=INK)
        reported_w = min(int(600 * reported / scale), 600)
        draw.rectangle([210, y + 2, 210 + reported_w, y + 14], fill=(38, 54, 79))
        draw.rectangle([210, y + 18, 210 + max(int(600 * cash / scale), 2), y + 30],
                       fill=(43, 62, 92))
        draw.rectangle([210, y + 18, 210 + max(int(600 * depth / scale), 3), y + 30], fill=TEAL)
        draw.text((850, y), f"${depth:,.0f}", font=font(SANS_BOLD, 20), fill=INK)
        draw.text((1010, y + 2), f"{(token.get('depth_yield') or 0) * 100:.1f}%",
                  font=font(SANS, 18), fill=MUTED)

    draw.text((60, 590),
              "source: Coingecko API · GeckoTerminal · Jupiter quotes · Solana RPC — every figure cited in the report",
              font=font(SANS, 15), fill=(109, 127, 156))
    ASSETS.mkdir(parents=True, exist_ok=True)
    path = ASSETS / name
    image.save(path)
    return path


def ladder_panel(payload: dict, symbol: str = "Buffett", name: str = "ladder.png") -> Path:
    """A drawn version of one token's measured ladder, from the report JSON."""
    token = next(t for t in payload["tokens"] if t["symbol"] == symbol)
    quotes = token["quotes"]
    width, height = 900, 560
    image = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(image)
    draw.text((40, 34), f"{symbol} — {token['depth']['depth_usd']:,.0f} before −5%",
              font=font(SANS_BOLD, 30), fill=INK)
    draw.text((40, 76), f"measured on Solana · reported TVL ${token['reported_liquidity_usd']:,.0f} "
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
                    note="this image is the CLI's own stdout, drawn as text with PIL -- not a screen capture")

    import json
    payload = json.loads((ROOT / "demo_output" / "report.json").read_text(encoding="utf-8"))
    share = card(payload)
    ladder = ladder_panel(payload, "Buffett")

    for path in (desk, ladder, share):
        print(f"wrote {path.relative_to(ROOT)}  ({path.stat().st_size / 1024:.0f} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
