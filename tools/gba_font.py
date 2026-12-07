"""Read the three FF4 Advance (GBA, US) fonts from the user's own ROM.

The output is copyrighted data: write it under build/ (untracked), never
commit it.

FONT block (TOSE engine; like the TEXT bank it starts 4 bytes before its tag):
  +0   u32 0
  +4   "FONT"
  +8   u8 height (12 or 8), u8 2 (bits per pixel), u16 glyph count (341)
  +C   u16 ASCII -> code map, 0x7F entries, 0xFFFF after the last
       (gba_text.py reads it as the decode table)
  +10C u32 offset of each glyph record, from the block start
Glyph record: u8 advance width, u8 bytes per row, then <height> rows of
2bpp pixels, 4 per byte, the leftmost pixel in the low bits.
Pixel values: 0 clear, 1 ink, 2 drop shadow, 3 second colour (item icons).
Glyph codes are the text codes: 0x000-0x154 draw a glyph, 0x155 and up are
control codes (see gba_text.py).

Fonts (block start, height): dialogue 0x3D37C0 (12), and two 8-pixel fonts,
thin 0x3D69D0 and bold 0x3D865C (which one the menus and battle use is still
to be checked).

Output per font, in <outdir>:
  <name>.wid   one byte per glyph: advance width in pixels
  <name>.gly   per glyph, <height> rows of two u16 (little endian): plane 0
               (bit 0 of the pixel) then plane 1 (bit 1), bit 15 = leftmost
               pixel. The SNES VWF shifts a row right and writes the high
               byte to the left tile, the low byte to the right one.
               32 bytes a glyph for 8-pixel fonts, 48 for the dialogue font.

Usage: python3 -I gba_font.py <gba> <outdir>
"""
import os
import struct
import sys

GAME_CODE = b"BZ4E"
FONTS = {"font_dlg": 0x3D37C0, "font_thin": 0x3D69D0, "font_bold": 0x3D865C}


def read_font(g, base):
    assert g[base + 4:base + 8] == b"FONT", hex(base)
    h, bpp, n = g[base + 8], g[base + 9], struct.unpack_from("<H", g, base + 10)[0]
    assert bpp == 2
    offs = struct.unpack_from(f"<{n}I", g, base + 0x10C)
    glyphs = []
    for c in range(n):
        p = base + offs[c]
        w, rb = g[p], g[p + 1]
        assert rb * 4 <= 16, (c, rb)
        rows = []
        for r in range(h):
            row = g[p + 2 + r * rb:p + 2 + (r + 1) * rb]
            rows.append([(row[i // 4] >> (2 * (i % 4))) & 3 for i in range(rb * 4)])
        glyphs.append((w, rows))
    return h, glyphs


def snes_rows(rows):
    out = bytearray()
    for px in rows:
        p0 = p1 = 0
        for i, v in enumerate(px):
            p0 |= (v & 1) << (15 - i)
            p1 |= (v >> 1) << (15 - i)
        out += struct.pack("<HH", p0, p1)
    return out


def main():
    g = open(sys.argv[1], "rb").read()
    assert g[0xAC:0xB0] == GAME_CODE, "not FF4 Advance (USA)"
    outdir = sys.argv[2]
    os.makedirs(outdir, exist_ok=True)
    for name, base in FONTS.items():
        h, glyphs = read_font(g, base)
        with open(os.path.join(outdir, name + ".wid"), "wb") as f:
            f.write(bytes(w for w, _ in glyphs))
        with open(os.path.join(outdir, name + ".gly"), "wb") as f:
            for _, rows in glyphs:
                f.write(snes_rows(rows))
        print(f"{name}: {len(glyphs)} glyphs, {h} px high")


if __name__ == "__main__":
    main()
