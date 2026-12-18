"""Render a G2 map as the SNES draws it from tools/gba_field.py's output
(formation, 4bpp tiles, BG palettes 1-7; BG2 then BG1 when the layers are
apart) next to the GBA map's own picture of the same cells, and print the
share of differing pixels per cell. A conversion fault (a tile, flip or
palette wrong) shows as cells that differ in every copy of a metatile.

  python3 -I tools/dev/g2_render.py <ff4a.gba> <out_prefix> <SNES map (hex)>...
writes <out_prefix>_<map>.png (left SNES, right GBA) and prints the worst
metatiles (GBA layer A/B pair, cells, differing pixels)."""
import os
import struct
import sys
from collections import defaultdict
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from PIL import Image  # noqa: E402
import gba_field as gf  # noqa: E402
import lzss9  # noqa: E402,F401


def rgb(c):
    return ((c & 31) << 3, (c >> 5 & 31) << 3, (c >> 10 & 31) << 3)


def snes_tile(gfx, t):
    b = gfx[t * 32:t * 32 + 32]
    out = []
    for y in range(8):
        row = []
        for x in range(8):
            m = 0x80 >> x
            row.append((1 if b[2 * y] & m else 0) | (2 if b[2 * y + 1] & m else 0) |
                       (4 if b[16 + 2 * y] & m else 0) | (8 if b[16 + 2 * y + 1] & m else 0))
        out.append(row)
    return out


def draw_snes(img, gfx, form, pals, mt, cx, cy, ox=0):
    for q in range(4):
        w = form[q][mt]
        t, p, hf, vf = w & 0x3FF, w >> 10 & 7, w >> 14 & 1, w >> 15 & 1
        if t * 32 >= len(gfx):
            continue
        px = snes_tile(gfx, t)
        for y in range(8):
            for x in range(8):
                c = px[7 - y if vf else y][7 - x if hf else x]
                if c and 1 <= p <= 7:
                    img.putpixel((ox + cx * 16 + (q & 1) * 8 + x, cy * 16 + (q >> 1) * 8 + y),
                                 rgb(pals[p - 1][c]))


def main():
    rom = gf.Rom(open(sys.argv[1], 'rb').read())
    out = sys.argv[2]
    conv = gf.Converter(rom)
    snes = gf.SnesMaps(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))
    plan = dict(gf.rep_plan(snes.root, rom, snes, []))
    for a in sys.argv[3:]:
        mid = int(a, 16)
        parts = plan[mid]
        c = None
        for split in (True, False):
            try:
                c = conv.compose(mid, parts, snes, [], gf.BG2_REP.get(mid), split=split)
                break
            except ValueError:
                continue
        W, H = c["W"], c["H"]
        ts = c["tset"]
        form = [[struct.unpack_from("<H", ts, p * 0x200 + 2 * i)[0] for i in range(256)] for p in range(4)]
        pals = [[struct.unpack_from("<H", ts, 0xA00 + 32 * r + 2 * i)[0] for i in range(16)] for r in range(7)]
        gfx = c["gfx"]
        img = Image.new("RGB", (W * 32, H * 16), (0, 0, 0))
        lay2 = c.get("bg2lay")
        for y in range(H):
            for x in range(W):
                if lay2:
                    draw_snes(img, gfx, form, pals, lay2[y * W + x], x, y)
                draw_snes(img, gfx, form, pals, c["layout"][y * W + x], x, y)
        # the GBA's own picture of the same cells (first part), layer A then B
        k, dx, dy = parts[0]
        m = gf.load_map(rom, k)
        gpal, ggfx, gmeta = gf.load_tileset(rom, m["ts"])
        A, B = m["layers"]
        nt = len(ggfx) // 32

        def gdraw(cm, x, y):
            for i, e in enumerate(gmeta[cm]):
                t = (e & 0x3FF) - 0x200
                if not e & 0x3FF or t < 0 or t >= nt:
                    continue
                px = gf.flip(gf.tile_px(ggfx, t), e >> 10 & 1, e >> 11 & 1)
                row = gpal[e >> 12] if 0 <= e >> 12 < 8 else gpal[1]
                for yy in range(8):
                    for xx in range(8):
                        if px[yy][xx]:
                            img.putpixel((W * 16 + x * 16 + (i & 1) * 8 + xx, y * 16 + (i >> 1) * 8 + yy),
                                         rgb(row[px[yy][xx]]))
        bad = defaultdict(lambda: [0, 0])
        for y in range(H):
            for x in range(W):
                gx, gy = x + dx, y + dy
                if 0 <= gx < m["w"] and 0 <= gy < m["h"]:
                    gdraw(A[gy][gx], x, y)
                    gdraw(B[gy][gx], x, y)
                    n = sum(img.getpixel((x * 16 + i, y * 16 + j)) != img.getpixel((W * 16 + x * 16 + i, y * 16 + j))
                            for j in range(16) for i in range(16))
                    if n:
                        key = (A[gy][gx], B[gy][gx])
                        bad[key][0] += 1
                        bad[key][1] += n
        img.save("%s_%03x.png" % (out, mid))
        worst = sorted(bad.items(), key=lambda kv: -kv[1][1])[:8]
        print("%03x: %d cells differ; worst A/B pairs: %s" % (
            mid, sum(v[0] for v in bad.values()),
            ", ".join("%d/%d x%d (%d px)" % (k_[0], k_[1], v[0], v[1] // max(1, v[0])) for k_, v in worst)))


if __name__ == "__main__":
    main()
