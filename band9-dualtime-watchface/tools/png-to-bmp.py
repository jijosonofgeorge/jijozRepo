#!/usr/bin/env python3
"""
Convert every PNG in assets/ to BMP in assets_bmp/ (same folder structure),
because Huawei Theme Studio only accepts BMP images for band watch faces.

  python3 tools/png-to-bmp.py

- Fully opaque images (backgrounds)  -> 24-bit BMP
- Images with transparency            -> 32-bit BMP, BITMAPV4HEADER with BGRA
                                          bit masks, so the alpha channel is kept
Needs Pillow (pip install pillow).
"""
import struct
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SRC, DST = ROOT / "assets", ROOT / "assets_bmp"
SKIP = {"cover_with_band.png"}  # promo image only, not part of the watch face


def write_argb_bmp(img: Image.Image, path: Path) -> None:
    """32-bit BMP with explicit alpha mask (BI_BITFIELDS + BITMAPV4HEADER), top-down rows."""
    img = img.convert("RGBA")
    w, h = img.size
    r, g, b, a = img.split()
    pixels = Image.merge("RGBA", (b, g, r, a)).tobytes()  # stored as B,G,R,A
    header_size = 108
    offset = 14 + header_size
    file_size = offset + len(pixels)
    file_header = struct.pack("<2sIHHI", b"BM", file_size, 0, 0, offset)
    info = struct.pack(
        "<IiiHHIIiiII", header_size, w, -h, 1, 32, 3, len(pixels), 2835, 2835, 0, 0
    )
    masks = struct.pack("<IIII", 0x00FF0000, 0x0000FF00, 0x000000FF, 0xFF000000)
    cs = struct.pack("<I", 0x73524742) + b"\0" * 36 + b"\0" * 12  # 'sRGB', endpoints, gamma
    path.write_bytes(file_header + info + masks + cs + pixels)


def main() -> None:
    count = 0
    for png in sorted(SRC.rglob("*.png")):
        if png.name in SKIP:
            continue
        out = DST / png.relative_to(SRC).with_suffix(".bmp")
        out.parent.mkdir(parents=True, exist_ok=True)
        img = Image.open(png).convert("RGBA")
        if img.getextrema()[3][0] == 255:  # no transparent pixels
            img.convert("RGB").save(out, "BMP")
        else:
            write_argb_bmp(img, out)
        count += 1
    for txt in SRC.rglob("*.txt"):
        (DST / txt.relative_to(SRC)).write_text(txt.read_text().replace(".png", ".bmp"))
    print(f"Wrote {count} BMP files to {DST.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
