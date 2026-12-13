#!/usr/bin/env python3
"""
Build assets/background_v3.png: background_v2 plus static decorations that
fill empty card space without using any Theme Studio layer budget.

- Dual-time card: a globe icon on the right
- Steps card: "DAILY GOAL" under the progress bar
- Weather card: "TODAY" under the icon and temperature
- Heart-rate card: "BPM" under the number and a pulse line on the right

  python3 tools/bake-background-v3.py && python3 tools/png-to-bmp.py
"""
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
A = ROOT / "assets"
S = 4  # supersampling factor
FONT = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
MUTED = (0x8A, 0x93, 0xA6, 255)
ACCENT2 = (0x5B, 0x86, 0xE5)
RED = (0xFF, 0x4D, 0x4F)


def text(d, xy, s, size, fill, spacing=0.12):
    """Draw upper-case label with letter spacing (em) at band pixel xy."""
    f = ImageFont.truetype(FONT, size * S)
    x, y = xy[0] * S, xy[1] * S
    for ch in s:
        d.text((x, y), ch, font=f, fill=fill)
        x += d.textlength(ch, font=f) + spacing * size * S


def main():
    bg = Image.open(A / "background_v2.png").convert("RGBA")
    w, h = bg.size
    deco = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(deco)

    # Globe in the dual-time card (card spans y 128-194)
    cx, cy, r = 158 * S, 161 * S, 17 * S
    g = ACCENT2 + (150,)
    lw = int(1.2 * S)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=g, width=lw)
    for k in (0.45, 0.85):
        rx = int(r * k)
        d.ellipse((cx - rx, cy - r, cx + rx, cy + r), outline=g, width=lw)
    d.line((cx, cy - r, cx, cy + r), fill=g, width=lw)
    for t in (-0.5, 0, 0.5):
        yy = cy + int(r * t)
        half = int(math.sqrt(max(0, 1 - t * t)) * r)
        d.line((cx - half, yy, cx + half, yy), fill=g, width=lw)

    # Captions
    text(d, (20, 266), "DAILY GOAL", 7, MUTED)
    text(d, (110, 263), "TODAY", 7, MUTED)
    text(d, (20, 337), "BPM", 7, MUTED)

    # Pulse line in the heart-rate card (card spans y 284-356)
    base = 322
    pts = [(96, base), (120, base), (124, base - 4), (128, base + 3), (132, base),
           (136, base), (140, base - 18), (145, base + 12), (149, base), (156, base),
           (160, base - 5), (165, base), (178, base)]
    d.line([(x * S, y * S) for x, y in pts], fill=RED + (210,), width=int(1.6 * S), joint="curve")

    deco = deco.resize((w, h), Image.LANCZOS)
    bg.alpha_composite(deco)
    bg.convert("RGB").save(A / "background_v3.png")


if __name__ == "__main__":
    main()
