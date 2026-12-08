#!/usr/bin/env python3
"""
subset.py — turn the raw Apple fonts in ./fonts into web-ready .woff2 in ./web

Uses genuine HarfBuzz (via uharfbuzz) — the same subsetting engine Google Fonts
and Chrome use — then compresses to woff2 with fontTools. Lossless for every
character kept: it drops unused OpenType feature-glyphs, never the outline of a
character you can type, and keeps GSUB/GPOS so kerning and ligatures survive.

Output mirrors the source layout:
    fonts/sf-pro/SF-Pro-Text-Regular.otf  ->  web/sf-pro/SF-Pro-Text-Regular.woff2

Usage:
    pip install uharfbuzz fonttools brotli
    python subset.py
"""
import os
from io import BytesIO

import uharfbuzz as hb
from fontTools.ttLib import TTFont

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "fonts")
DST = os.path.join(HERE, "web")

# Generous coverage: every script + numbers + symbols these fonts carry, so
# nothing visible ever falls back to a system font. Edit ranges to taste.
UNICODE_RANGES = [
    (0x0000, 0x00FF),   # Basic Latin + Latin-1 Supplement
    (0x0100, 0x017F),   # Latin Extended-A
    (0x0180, 0x024F),   # Latin Extended-B
    (0x0250, 0x02AF),   # IPA Extensions
    (0x02B0, 0x02FF),   # Spacing Modifier Letters
    (0x0300, 0x036F),   # Combining Diacritical Marks
    (0x0370, 0x03FF),   # Greek and Coptic
    (0x0400, 0x04FF),   # Cyrillic
    (0x0500, 0x052F),   # Cyrillic Supplement
    (0x0E00, 0x0E7F),   # Thai
    (0x1E00, 0x1EFF),   # Latin Extended Additional
    (0x2000, 0x206F),   # General Punctuation
    (0x2070, 0x209F),   # Superscripts and Subscripts
    (0x20A0, 0x20CF),   # Currency Symbols
    (0x2100, 0x214F),   # Letterlike Symbols
    (0x2150, 0x218F),   # Number Forms (fractions, roman numerals)
    (0x2190, 0x21FF),   # Arrows
    (0x2200, 0x22FF),   # Mathematical Operators
    (0x2300, 0x23FF),   # Miscellaneous Technical
    (0x2460, 0x24FF),   # Enclosed Alphanumerics
    (0x2500, 0x257F),   # Box Drawing
    (0x2580, 0x259F),   # Block Elements
    (0x25A0, 0x25FF),   # Geometric Shapes
    (0x2600, 0x26FF),   # Miscellaneous Symbols
    (0x2700, 0x27BF),   # Dingbats
    (0xFB00, 0xFB4F),   # Alphabetic Presentation Forms (fi, fl ligatures)
    (0xFE20, 0xFE2F),   # Combining Half Marks
]


def subset_to_sfnt(src_path):
    with open(src_path, "rb") as fh:
        face = hb.Face(fh.read())
    inp = hb.SubsetInput()
    us = inp.unicode_set
    us.clear()
    for lo, hi in UNICODE_RANGES:
        us.add_range(lo, hi)
    return inp.subset(face).blob.data


def to_woff2(sfnt_bytes, dst_path):
    font = TTFont(BytesIO(bytes(sfnt_bytes)))
    font.flavor = "woff2"
    os.makedirs(os.path.dirname(dst_path), exist_ok=True)
    font.save(dst_path)


def main():
    total_b = total_a = n = 0
    for dirpath, _dirs, files in os.walk(SRC):
        for fn in sorted(files):
            if not fn.lower().endswith((".otf", ".ttf")):
                continue
            src = os.path.join(dirpath, fn)
            rel = os.path.relpath(src, SRC)
            dst = os.path.join(DST, os.path.splitext(rel)[0] + ".woff2")
            try:
                to_woff2(subset_to_sfnt(src), dst)
            except Exception as e:  # noqa: BLE001
                print(f"  FAIL {rel}: {e}")
                continue
            b, a = os.path.getsize(src), os.path.getsize(dst)
            total_b += b; total_a += a; n += 1
            print(f"  {rel:46s} {b/1024/1024:7.2f} MB -> {a/1024:8.1f} KB  ({100*a/b:4.1f}%)")

    print(f"\n{n} fonts subset via HarfBuzz {hb.__version__}")
    print(f"total: {total_b/1024/1024:.1f} MB -> {total_a/1024/1024:.2f} MB")
    print("output ->", DST)


if __name__ == "__main__":
    main()
