#!/usr/bin/env python3
"""
Render the four images Theme Studio asks for under Preview > "Set preview image":

  store_preview/res.bmp    126 x 238, 16-bit BMP
  store_preview/cover.jpg  506 x 960
  store_preview/icon.jpg   206 x 390
  store_preview/aod.jpg    506 x 960

They are composed from assets/ in the layout built in Theme Studio
(background_v3 with baked labels, battery chip, both clocks, steps,
weather, heart rate; AOD = centred dim time).

  python3 tools/render-store-previews.py
"""
import importlib.util
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
A = ROOT / "assets"
OUT = ROOT / "store_preview"

spec = importlib.util.spec_from_file_location("p2b", ROOT / "tools" / "png-to-bmp.py")
p2b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p2b)


def img(name):
    return Image.open(A / name).convert("RGBA")


def digits(canvas, folder, text, x, y, step=None):
    for ch in text:
        g = img(f"{folder}/{ch}.png")
        canvas.alpha_composite(g, (x, y))
        x += step or g.width


def main_face():
    f = img("background_v3.png")
    f.alpha_composite(img("week/5_fri.png"), (12, 12))
    digits(f, "digits_date", "18", 37, 12, 8)
    f.alpha_composite(img("month/10_oct.png"), (56, 12))
    f.alpha_composite(img("battchip/09_080.png"), (132, 11))
    digits(f, "digits_batt", "80", 156, 12, 6)
    digits(f, "digits_big", "10", 12, 52, 30)
    digits(f, "digits_big", "08", 86, 52, 30)
    digits(f, "digits_sec", "36", 150, 82, 12)
    digits(f, "digits_tz2", "02", 21, 152, 18)
    digits(f, "digits_tz2", "08", 65, 152, 18)
    digits(f, "digits_small", "7842", 20, 230, 12)
    f.alpha_composite(img("stepbar/step_080.png"), (20, 258))
    f.alpha_composite(img("weather/02_partly_cloudy.png"), (110, 233))
    digits(f, "digits_small", "27", 142, 236, 12)
    digits(f, "digits_small", "72", 20, 312, 12)
    return f.convert("RGB")


def aod_face():
    f = img("background_aod_v2.png")
    digits(f, "digits_big_aod", "10", 30, 158, 30)
    digits(f, "digits_big_aod", "08", 104, 158, 30)
    return f.convert("RGB")


def jpg(im, size, name):
    im.resize(size, Image.LANCZOS).save(OUT / name, quality=90)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    face, aod = main_face(), aod_face()
    face.save(OUT / "face_194x368.png")
    p2b.convert(face.resize((126, 238), Image.LANCZOS).convert("RGBA"), OUT / "res.bmp")
    jpg(face, (506, 960), "cover.jpg")
    jpg(face, (206, 390), "icon.jpg")
    jpg(aod, (506, 960), "aod.jpg")
    for p in sorted(OUT.iterdir()):
        print(p.name, p.stat().st_size // 1024, "KB")
