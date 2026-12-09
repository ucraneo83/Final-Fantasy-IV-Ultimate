"""P4G G4: the battle backgrounds from the GBA, reduced to the SNES budget.

Usage: python3 -I tools/gba_battle_bg.py <GBA ROM> <outdir>   (-> battle_bg9.asm)

GBA (22 backgrounds): tiles 0x0F6EB8 (LZ77: an 8-byte header, 512 4bpp
tiles), palettes 0x0F6F14 (8-byte header, 96 colours = 6 rows), maps
0x0F6F70 (a 12-byte header, 32 x 16 BG entries).

SNES budget (docs/notes/battle_gfx.md): BG2 tiles $201-$228, $253-$27F and
$290-$2DA (160 tiles) and BG palettes 1-2 (15 colours each, colour 0 is
see-through), 18 rows of 32 (the GBA's 16 rows, rows 14-15 repeated).
Each background: its tiles split between two palettes (k-means on
colours, each tile to the palette that fits it best), then the tiles
clustered to 160 (k-means on the tiles' colours) and re-indexed.
Backgrounds are chosen by palette id (the SNES id, or its alternate
palette id 17-22), matched to the GBA pictures by eye.
"""
import struct
import sys

import numpy as np

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from gba_world import lz77  # noqa: E402

TILES, PALS, MAPS = 0x0F6EB8, 0x0F6F14, 0x0F6F70
# SNES palette id (0-16 the backgrounds, 17-22 the alternate palettes) ->
# GBA background (GBA 21, a house, has no SNES counterpart)
SNES_TO_GBA = [0, 4, 5, 16, 1, 12, 15, 3, 6, 2, 20, 9, 18, 11, 13, 7, 14,
               1, 3, 10, 8, 19, 17]
SLOTS = list(range(0x201, 0x229)) + list(range(0x253, 0x280)) + list(range(0x290, 0x2DB))
RUNS = [(0x201, 40), (0x253, 45), (0x290, 75)]           # vram word = tile * 16


def rgb_of(c):
    return ((c & 31) << 3, (c >> 5 & 31) << 3, (c >> 10 & 31) << 3)


def kmeans(x, k, w=None, it=25, seed=0):
    x = np.asarray(x, float)
    k = min(k, len(np.unique(x, axis=0)))
    rng = np.random.default_rng(seed)
    c = x[rng.choice(len(x), k, replace=False)]
    for _ in range(it):
        d = ((x[:, None, :] - c[None, :, :]) ** 2).sum(-1)
        a = d.argmin(1)
        for j in range(k):
            m = a == j
            if m.any():
                c[j] = np.average(x[m], axis=0, weights=None if w is None else w[m])
    d = ((x[:, None, :] - c[None, :, :]) ** 2).sum(-1)
    return c, d.argmin(1)


def load(g, i):
    u32 = lambda a: struct.unpack_from("<I", g, a)[0]  # noqa: E731
    t = lz77(g, u32(TILES + 4 * i) - 0x08000000)[8:]
    pp = u32(PALS + 4 * i) - 0x08000000
    pal = [struct.unpack_from("<H", g, pp + 8 + 2 * c)[0] for c in range(96)]
    mp = u32(MAPS + 4 * i) - 0x08000000
    ents = [struct.unpack_from("<H", g, mp + 12 + 2 * k)[0] for k in range(512)]
    img = np.zeros((128, 256, 3))
    for k, e in enumerate(ents):
        b = t[(e & 0x3FF) * 32:(e & 0x3FF) * 32 + 32]
        for y in range(8):
            for x in range(8):
                c = b[y * 4 + x // 2] >> (4 * (x & 1)) & 15
                xx = 7 - x if e >> 10 & 1 else x
                yy = 7 - y if e >> 11 & 1 else y
                img[k // 32 * 8 + yy, k % 32 * 8 + xx] = rgb_of(pal[(e >> 12) * 16 + c])
    return img


def convert(img):
    tiles = img.reshape(16, 8, 32, 8, 3).transpose(0, 2, 1, 3, 4).reshape(512, 64, 3)
    # two palettes of 15 colours
    _, grp = kmeans(tiles.mean(1), 2)
    for _ in range(3):
        pals = [kmeans(tiles[grp == p].reshape(-1, 3), 15, seed=p)[0] if (grp == p).any()
                else np.zeros((1, 3)) for p in (0, 1)]
        err = np.stack([((tiles[:, :, None, :] - P[None, None]) ** 2).sum(-1).min(-1).sum(-1)
                        for P in pals], 1)
        grp = err.argmin(1)
    # 160 tiles: clustered per palette, in proportion
    n0 = int(round(len(SLOTS) * (grp == 0).sum() / 512))
    n0 = min(max(n0, 1 if (grp == 0).any() else 0), len(SLOTS) - (1 if (grp == 1).any() else 0))
    out_tiles, entry = [], np.zeros(512, int)
    for p, n in ((0, n0), (1, len(SLOTS) - n0)):
        idx = np.nonzero(grp == p)[0]
        if not len(idx):
            continue
        cents, lab = kmeans(tiles[idx].reshape(len(idx), -1), n, seed=7)
        P = pals[p]
        base = len(out_tiles)
        for c in cents:
            px = c.reshape(64, 3)
            q = ((px[:, None, :] - P[None]) ** 2).sum(-1).argmin(1) + 1      # colours 1-15
            out_tiles.append(q)
        for j, t in zip(idx, lab):
            entry[j] = (base + t) | p << 16
    return pals, out_tiles, entry


def snes4(q):
    out = bytearray(32)
    for y in range(8):
        for x in range(8):
            c, m = int(q[y * 8 + x]), 0x80 >> x
            for pl in range(4):
                if c >> pl & 1:
                    out[(pl >> 1) * 16 + y * 2 + (pl & 1)] |= m
    return bytes(out)


def snes_bg(g, i):
    pals, tiles, entry = convert(load(g, i))
    gfx = b"".join(snes4(q) for q in tiles)
    words = []
    for k in range(18 * 32):
        row = k // 32 if k < 16 * 32 else 14 + (k // 32 - 16)     # rows 16-17: 14-15
        e = entry[row * 32 + k % 32]
        tile, pal = SLOTS[e & 0xFFFF], 1 + (e >> 16)
        words.append(tile | pal << 10)
    tmap = b"".join(struct.pack("<H", w) for w in words)
    pal = b""
    for P in pals:
        cols = [0] + [((int(r) >> 3) | (int(gg) >> 3) << 5 | (int(b) >> 3) << 10) for r, gg, b in P]
        cols += [0] * (16 - len(cols))
        pal += b"".join(struct.pack("<H", c) for c in cols)
    return gfx, tmap, pal, len(tiles)


def emit(lines, name, data):
    lines.append("%s:" % name)
    for j in range(0, len(data), 16):
        lines.append("        .byte   " + ",".join("$%02x" % v for v in data[j:j + 16]))


def main():
    g = open(sys.argv[1], "rb").read()
    out = sys.argv[2]
    lines = ["; generated by tools/gba_battle_bg.py from the GBA ROM: do not edit", ""]
    used = sorted(set(SNES_TO_GBA))
    bank, size = 0, 0
    for i in used:
        gfx, tmap, pal, n = snes_bg(g, i)
        blob = len(gfx) + len(tmap) + len(pal) + 1
        if size + blob > 0x8000:
            bank, size = bank + 1, 0
        if size == 0:
            lines.append('.segment "ex_bbg%d"' % bank)
        size += blob
        lines.append("BtlBG9_%d:" % i)
        lines.append("        .byte   %d" % n)
        emit(lines, "BtlBG9Pal_%d" % i, pal)
        emit(lines, "BtlBG9Map_%d" % i, tmap)
        emit(lines, "BtlBG9Gfx_%d" % i, gfx)
        print("GBA bg %d: %d tiles, bank %d" % (i, n, bank))
    lines += ['.segment "ex_bbg0"', "; by palette id: the GBA background's data", "BtlBG9Ptrs:"]
    lines += ["        .faraddr BtlBG9_%d" % i for i in SNES_TO_GBA]
    open(out + "/battle_bg9.asm", "w").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
