#!/usr/bin/env python3
"""
Convert every PNG in assets/ to BMP in assets_bmp/ (same folder structure),
because Huawei Theme Studio only accepts BMP images for band watch faces.

  python3 tools/png-to-bmp.py

- Fully opaque images (backgrounds)  -> 16-bit BMP, RGB565 (BI_BITFIELDS), with
                                          ordered dithering so gradients don't band.
                                          Theme Studio requires 16-bit for backgrounds.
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


BAYER4 = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def write_rgb565_bmp(img: Image.Image, path: Path) -> None:
    """16-bit BMP: BITMAPINFOHEADER + RGB565 masks, bottom-up rows padded to 4 bytes."""
    img = img.convert("RGB")
    w, h = img.size
    px = img.load()
    row_bytes = (w * 2 + 3) & ~3
    data = bytearray()
    for y in range(h - 1, -1, -1):
        row = bytearray()
        for x in range(w):
            r, g, b = px[x, y]
            t = (BAYER4[y % 4][x % 4] + 0.5) / 16  # dither threshold 0..1
            r5 = min(31, int(r * 31 / 255 + t))
            g6 = min(63, int(g * 63 / 255 + t))
            b5 = min(31, int(b * 31 / 255 + t))
            row += struct.pack("<H", (r5 << 11) | (g6 << 5) | b5)
        row += b"\0" * (row_bytes - len(row))
        data += row
    offset = 14 + 40 + 12
    file_header = struct.pack("<2sIHHI", b"BM", offset + len(data), 0, 0, offset)
    info = struct.pack("<IiiHHIIiiII", 40, w, h, 1, 16, 3, len(data), 2835, 2835, 0, 0)
    masks = struct.pack("<III", 0xF800, 0x07E0, 0x001F)
    path.write_bytes(file_header + info + masks + bytes(data))


def main() -> None:
    count = 0
    for png in sorted(SRC.rglob("*.png")):
        if png.name in SKIP:
            continue
        out = DST / png.relative_to(SRC).with_suffix(".bmp")
        out.parent.mkdir(parents=True, exist_ok=True)
        img = Image.open(png).convert("RGBA")
        if img.getextrema()[3][0] == 255:  # no transparent pixels
            write_rgb565_bmp(img, out)
        else:
            write_argb_bmp(img, out)
        count += 1
    for txt in SRC.rglob("*.txt"):
        (DST / txt.relative_to(SRC)).write_text(txt.read_text().replace(".png", ".bmp"))
    print(f"Wrote {count} BMP files to {DST.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
