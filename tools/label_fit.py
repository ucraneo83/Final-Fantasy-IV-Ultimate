"""Report menu labels whose text is wider than their cells in the GBA thin
font (build/u/menu_labels.asm, build/gba/font_thin.wid, menu_glyph.bin).
Usage: python3 -I tools/label_fit.py"""
import re
import struct

wid = open("build/gba/font_thin.wid", "rb").read()
glyph = struct.unpack("<256H", open("build/u/menu_glyph.bin", "rb").read())
src = open("build/u/menu_labels.asm").read()
for m in re.finditer(r"ML_(\w+):\n\s+\.byte\s+([^\n]+)", src):
    b = [int(x, 16) for x in re.findall(r"\$([0-9A-F]{2})", m.group(2))]
    cells = b[1]
    px = used = 0
    over = []
    i = 2
    piece_px = piece_cells = 0
    def flush():
        global used, piece_px, piece_cells
        allowed = min(cells - used, piece_cells)
        if piece_px > allowed * 8:
            over.append((piece_px, allowed * 8))
        used += allowed
        piece_px = piece_cells = 0
    while b[i]:
        c = b[i]
        if c == 0x05:                   # tab: on at cell n
            flush(); used = b[i + 1]; i += 2; continue
        if c == 0xFF and (b[i + 1] == 0xFF or piece_cells == 0):
            flush(); i += 1; continue
        g = 0 if c == 0xFF else glyph[c]
        if c != 0xFF and not g:
            flush(); i += 1; continue
        piece_px += wid[g]; piece_cells += 1; i += 1
    flush()
    if over:
        print("%-26s cells %2d: %s" % (m.group(1), cells, over))
