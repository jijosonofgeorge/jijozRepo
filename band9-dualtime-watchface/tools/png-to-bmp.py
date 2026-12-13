#!/usr/bin/env python3
"""
Convert every PNG in assets/ to BMP in assets_bmp/ (same folder structure),
because Huawei Theme Studio only accepts BMP images for band watch faces.

  python3 tools/png-to-bmp.py

Files are written the way Photoshop's BMP "Advanced Modes" writes them
(56-byte BITMAPV3INFOHEADER, BI_BITFIELDS, bottom-up rows, 72 dpi), which is
the layout Theme Studio's specification refers to:

- Fully opaque images (backgrounds) -> 16-bit R5G6B5, with ordered dithering
                                       so gradients don't band.
- Images with transparency          -> 16-bit A4R4G4B4 (alpha kept).
Theme Studio requires 16-bit BMPs with even width and height for every layer,
so odd sizes are padded with one transparent column/row on the right/bottom.

It also writes assets_bmp/_background_variants/ with the background in three
header layouts, for troubleshooting if Theme Studio ignores a file.
Needs Pillow (pip install pillow).
"""
import struct
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SRC, DST = ROOT / "assets", ROOT / "assets_bmp"
SKIP = {"cover_with_band.png"}  # promo image only, not part of the watch face
PPM = 2834  # 72 dpi, as Photoshop writes
BAYER4 = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def rgb565_rows(img):
    """Bottom-up rows of dithered R5G6B5 pixels, each padded to 4 bytes."""
    img = img.convert("RGB")
    w, h = img.size
    px = img.load()
    row_bytes = (w * 2 + 3) & ~3
    data = bytearray()
    for y in range(h - 1, -1, -1):
        row = bytearray()
        for x in range(w):
            r, g, b = px[x, y]
            t = (BAYER4[y % 4][x % 4] + 0.5) / 16
            r5 = min(31, int(r * 31 / 255 + t))
            g6 = min(63, int(g * 63 / 255 + t))
            b5 = min(31, int(b * 31 / 255 + t))
            row += struct.pack("<H", (r5 << 11) | (g6 << 5) | b5)
        data += row + b"\0" * (row_bytes - len(row))
    return bytes(data)


def argb4444_rows(img):
    """Bottom-up rows of A4R4G4B4 pixels (rounded), each padded to 4 bytes."""
    img = img.convert("RGBA")
    w, h = img.size
    px = img.load()
    row_bytes = (w * 2 + 3) & ~3
    q = lambda v: (v * 15 + 127) // 255
    data = bytearray()
    for y in range(h - 1, -1, -1):
        row = bytearray()
        for x in range(w):
            r, g, b, a = px[x, y]
            row += struct.pack("<H", (q(a) << 12) | (q(r) << 8) | (q(g) << 4) | q(b))
        data += row + b"\0" * (row_bytes - len(row))
    return bytes(data)


def argb_rows(img):
    """Bottom-up rows of B,G,R,A bytes (32-bit rows need no padding)."""
    img = img.convert("RGBA").transpose(Image.FLIP_TOP_BOTTOM)
    r, g, b, a = img.split()
    return Image.merge("RGBA", (b, g, r, a)).tobytes()


def write_bmp(path, w, h, bpp, masks, data, style="ps56"):
    """style: ps56 = Photoshop (56-byte V3 header + 2 trailing bytes),
              v4   = 108-byte BITMAPV4HEADER,
              v1   = 40-byte BITMAPINFOHEADER followed by RGB masks."""
    r, g, b, a = masks
    if style == "ps56":
        hdr = struct.pack("<IiiHHIIiiII", 56, w, h, 1, bpp, 3, len(data) + 2, PPM, PPM, 0, 0)
        hdr += struct.pack("<IIII", r, g, b, a)
        tail = b"\0\0"
    elif style == "v4":
        hdr = struct.pack("<IiiHHIIiiII", 108, w, h, 1, bpp, 3, len(data), PPM, PPM, 0, 0)
        hdr += struct.pack("<IIII", r, g, b, a) + struct.pack("<I", 0x73524742) + b"\0" * 48
        tail = b""
    else:
        hdr = struct.pack("<IiiHHIIiiII", 40, w, h, 1, bpp, 3, len(data), PPM, PPM, 0, 0)
        hdr += struct.pack("<III", r, g, b)
        tail = b""
    offset = 14 + len(hdr)
    fh = struct.pack("<2sIHHI", b"BM", offset + len(data) + len(tail), 0, 0, offset)
    path.write_bytes(fh + hdr + data + tail)


M565 = (0xF800, 0x07E0, 0x001F, 0)
M8888 = (0x00FF0000, 0x0000FF00, 0x000000FF, 0xFF000000)
M4444 = (0x0F00, 0x00F0, 0x000F, 0xF000)


def even(img):
    """Pad to even width/height with transparent pixels (right/bottom)."""
    w, h = img.size
    if w % 2 == 0 and h % 2 == 0:
        return img
    out = Image.new("RGBA", (w + w % 2, h + h % 2), (0, 0, 0, 0))
    out.paste(img, (0, 0))
    return out


def convert(img, out, style="ps56"):
    img = even(img)
    w, h = img.size
    if img.getextrema()[3][0] == 255:  # fully opaque
        write_bmp(out, w, h, 16, M565, rgb565_rows(img), style)
    else:
        write_bmp(out, w, h, 16, M4444, argb4444_rows(img), style)


def main():
    count = 0
    for png in sorted(SRC.rglob("*.png")):
        if png.name in SKIP:
            continue
        out = DST / png.relative_to(SRC).with_suffix(".bmp")
        out.parent.mkdir(parents=True, exist_ok=True)
        convert(Image.open(png).convert("RGBA"), out)
        count += 1
    var = DST / "_background_variants"
    var.mkdir(parents=True, exist_ok=True)
    bg = Image.open(SRC / "background.png").convert("RGBA")
    for name, style in [("A_photoshop", "ps56"), ("B_v4", "v4"), ("C_basic", "v1")]:
        convert(bg, var / f"background_{name}.bmp", style)
    for txt in SRC.rglob("*.txt"):
        (DST / txt.relative_to(SRC)).write_text(txt.read_text().replace(".png", ".bmp"))
    print(f"Wrote {count} BMP files (+3 background variants) to {DST.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
