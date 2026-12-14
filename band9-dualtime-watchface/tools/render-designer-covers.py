#!/usr/bin/env python3
"""
Render simple watch face cover concepts for the HUAWEI Themes designer
qualification (needs at least 5 distinct covers). Output: designer_covers/

  01_dual_time_pro.jpg   the built face (copied from store_preview/cover.jpg)
  02_minimal.jpg         thin one-line time, date, battery dot
  03_stacked.jpg         hours over minutes, mint accent
  04_analog.jpg          simple analog dial
  05_sunset.jpg          warm gradient, time and step bar

Each is 506 x 960 (Band 9 aspect, the size Theme Studio uses for covers).
Also writes designer_covers.zip.

  python3 tools/render-designer-covers.py
"""
import math
import shutil
import zipfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "designer_covers"
W, H = 506, 960
S = 2  # supersample
FONTS = "/usr/share/fonts/opentype/inter/"


def font(weight, size):
    return ImageFont.truetype(FONTS + f"Inter-{weight}.otf", size * S)


def canvas(top=(0, 0, 0), bottom=(0, 0, 0)):
    im = Image.new("RGB", (W * S, H * S))
    d = ImageDraw.Draw(im)
    for y in range(H * S):
        t = y / (H * S - 1)
        d.line((0, y, W * S, y), fill=tuple(int(a + (b - a) * t) for a, b in zip(top, bottom)))
    return im, ImageDraw.Draw(im)


def ctext(d, y, s, f, fill, x=None, anchor="mt"):
    d.text(((x if x is not None else W / 2) * S, y * S), s, font=f, fill=fill, anchor=anchor)


def save(im, name):
    im.resize((W, H), Image.LANCZOS).save(OUT / name, quality=92)


def minimal():
    im, d = canvas()
    ctext(d, 400, "10:08", font("ExtraLight", 150), (255, 255, 255))
    d.line(((W / 2 - 60) * S, 600 * S, (W / 2 + 60) * S, 600 * S), fill=(60, 66, 80), width=2 * S)
    ctext(d, 630, "FRI 18 OCT", font("Light", 30), (170, 178, 196))
    r = 6
    d.ellipse(((W / 2 - r) * S, 700 * S, (W / 2 + r) * S, (700 + 2 * r) * S), fill=(82, 224, 122))
    save(im, "02_minimal.jpg")


def stacked():
    im, d = canvas((0, 20, 16), (0, 0, 0))
    mint, dim = (124, 255, 178), (43, 217, 160)
    ctext(d, 120, "FRIDAY", font("SemiBold", 30), dim, x=60, anchor="lt")
    ctext(d, 160, "18 October", font("Medium", 34), (200, 210, 205), x=60, anchor="lt")
    ctext(d, 260, "10", font("Bold", 260), mint, x=50, anchor="lt")
    ctext(d, 530, "08", font("Bold", 260), (255, 255, 255), x=50, anchor="lt")
    d.rounded_rectangle((60 * S, 860 * S, 446 * S, 868 * S), radius=4 * S, fill=(30, 45, 40))
    d.rounded_rectangle((60 * S, 860 * S, 330 * S, 868 * S), radius=4 * S, fill=mint)
    save(im, "03_stacked.jpg")


def analog():
    im, d = canvas((8, 10, 18), (0, 0, 0))
    cx, cy, r = W / 2 * S, 470 * S, 220 * S
    for i in range(60):
        a = math.radians(i * 6)
        long = i % 5 == 0
        r1 = r - (34 if long else 16) * S
        w = (6 if long else 2) * S
        col = (255, 255, 255) if long else (90, 98, 115)
        d.line((cx + r1 * math.sin(a), cy - r1 * math.cos(a), cx + r * math.sin(a), cy - r * math.cos(a)), fill=col, width=w)

    def hand(angle, length, width, col):
        a = math.radians(angle)
        d.line((cx, cy, cx + length * math.sin(a), cy - length * math.cos(a)), fill=col, width=width)

    hand((10 + 8 / 60) * 30, 120 * S, 14 * S, (255, 255, 255))
    hand(8 * 6, 185 * S, 9 * S, (255, 255, 255))
    hand(36 * 6, 200 * S, 3 * S, (54, 209, 220))
    d.ellipse((cx - 12 * S, cy - 12 * S, cx + 12 * S, cy + 12 * S), fill=(54, 209, 220))
    ctext(d, 130, "FRI 18", font("SemiBold", 32), (185, 192, 207))
    ctext(d, 790, "7,842 steps", font("Medium", 30), (138, 147, 166))
    save(im, "04_analog.jpg")


def sunset():
    im, d = canvas((60, 20, 40), (12, 4, 10))
    orange, pink = (255, 154, 68), (252, 96, 118)
    ctext(d, 150, "FRI 18 OCT", font("SemiBold", 30), (255, 210, 190))
    ctext(d, 260, "10:08", font("Bold", 150), (255, 255, 255))
    ctext(d, 470, "STEPS", font("SemiBold", 26), orange)
    ctext(d, 510, "7842", font("Bold", 80), (255, 255, 255))
    x0, x1, y = 90, 416, 640
    d.rounded_rectangle((x0 * S, y * S, x1 * S, (y + 12) * S), radius=6 * S, fill=(70, 30, 45))
    fill_to = x0 + (x1 - x0) * 0.78
    for x in range(x0 * S, int(fill_to * S)):
        t = (x - x0 * S) / ((x1 - x0) * S)
        col = tuple(int(a + (b - a) * t) for a, b in zip(pink, orange))
        d.line((x, y * S + 2, x, (y + 12) * S - 2), fill=col)
    ctext(d, 680, "78% of goal", font("Medium", 26), (220, 170, 160))
    save(im, "05_sunset.jpg")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    shutil.copy(ROOT / "store_preview" / "cover.jpg", OUT / "01_dual_time_pro.jpg")
    minimal(); stacked(); analog(); sunset()
    files = sorted(OUT.glob("*.jpg"))
    with zipfile.ZipFile(ROOT / "designer_covers.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(f, f.name)
    for f in files:
        print(f.name, f.stat().st_size // 1024, "KB")
