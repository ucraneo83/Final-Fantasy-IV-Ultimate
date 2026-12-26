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
clustered to 160 (k-means on the tiles' pixels, brightness-weighted, each
tile matched in its best h/v flip) and re-indexed.
Backgrounds are chosen by palette id (the SNES id, or its alternate
palette id 17-22), matched to the GBA pictures by eye.
"""
import struct
import sys

import numpy as np

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from gba_lz import lz77  # noqa: E402

TILES, PALS, MAPS = 0x0F6EB8, 0x0F6F14, 0x0F6F70
# SNES palette id (0-16 the backgrounds, 17-22 the alternate palettes) ->
# GBA background (GBA 21, a house, has no SNES counterpart)
SNES_TO_GBA = [0, 4, 5, 16, 1, 12, 15, 3, 6, 2, 20, 9, 18, 11, 13, 7, 14,
               1, 3, 10, 8, 19, 17]
SLOTS = list(range(0x201, 0x229)) + list(range(0x253, 0x280)) + list(range(0x290, 0x2DB))
RUNS = [(0x201, 40), (0x253, 45), (0x290, 75)]           # vram word = tile * 16
# tiers: the 160 own tiles, plus 128 or 256 monster tiles ($180/$100-$1FF)
# when the formation leaves them free (ex/battle_bg9.asm)
TIERS = [160, 288, 416]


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


# brightness-weighted distance (the eye sees luminance steps first)
LUMA = np.sqrt(np.array([0.30, 0.59, 0.11]) * 3)


def flips(t):
    """(n, 64, 3) tiles -> (n, 4, 64, 3): as is, h-flip, v-flip, both."""
    a = t.reshape(-1, 8, 8, 3)
    return np.stack([a, a[:, :, ::-1], a[:, ::-1], a[:, ::-1, ::-1]], 1).reshape(len(t), 4, 64, 3)


def tile_kmeans(x, k, it=12, seed=7):
    """k-means on tiles, each tile matched in its best flip: returns the
    centroids and, per tile, its cluster and flip (0-3)."""
    n = len(x)
    xf = flips(x) * LUMA
    rng = np.random.default_rng(seed)
    c = [xf[rng.integers(n), 0]]                                   # k-means++
    d = ((xf[:, 0] - c[0]) ** 2).sum((1, 2))
    for _ in range(k - 1):
        j = rng.choice(n, p=d / d.sum()) if d.sum() > 0 else rng.integers(n)
        c.append(xf[j, 0])
        d = np.minimum(d, ((xf[:, 0] - c[-1]) ** 2).sum((1, 2)))
    c = np.array(c)
    flat = xf.reshape(n * 4, -1)
    for _ in range(it + 1):
        cf = c.reshape(k, -1)
        dist = ((flat ** 2).sum(1)[:, None] - 2 * flat @ cf.T + (cf ** 2).sum(1)[None]).reshape(n, 4, k)
        best = dist.reshape(n, -1).argmin(1)
        flip, lab = best // k, best % k
        if _ == it:
            break
        for j in range(k):
            m = lab == j
            c[j] = xf[m, flip[m]].mean(0) if m.any() else xf[dist.min(1).min(1).argmax(), 0]
    return c / LUMA, lab, flip


def convert(img, nslots=None):
    """GBA picture -> two 15-colour palettes, nslots tiles (colour indices
    1-15) and per map entry tile | palette << 16 | flip << 17."""
    nslots = nslots or len(SLOTS)
    tiles = img.reshape(16, 8, 32, 8, 3).transpose(0, 2, 1, 3, 4).reshape(512, 64, 3)
    # two palettes of 15 colours
    _, grp = kmeans(tiles.mean(1), 2)
    for _ in range(3):
        pals = [kmeans(tiles[grp == p].reshape(-1, 3), 15, seed=p)[0] if (grp == p).any()
                else np.zeros((1, 3)) for p in (0, 1)]
        err = np.stack([((tiles[:, :, None, :] - P[None, None]) ** 2).sum(-1).min(-1).sum(-1)
                        for P in pals], 1)
        grp = err.argmin(1)
    # the tiles clustered per palette, in proportion, flips allowed
    n0 = int(round(nslots * (grp == 0).sum() / 512))
    n0 = min(max(n0, 1 if (grp == 0).any() else 0), nslots - (1 if (grp == 1).any() else 0))
    out_tiles, entry = [], np.zeros(512, int)
    for p, n in ((0, n0), (1, nslots - n0)):
        idx = np.nonzero(grp == p)[0]
        if not len(idx):
            continue
        cents, lab, flip = tile_kmeans(tiles[idx], min(n, len(idx)))
        P = pals[p]
        base = len(out_tiles)
        for c in cents:
            q = ((c[:, None, :] - P[None]) ** 2).sum(-1).argmin(1) + 1      # colours 1-15
            out_tiles.append(q)
        for j, t, f in zip(idx, lab, flip):
            entry[j] = (base + t) | p << 16 | int(f) << 17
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


def subset(src, cand, m):
    """Pick m of the candidate tiles (rgb, (n, 64, 3)) that best cover the
    source tiles: k-means on the sources, then the candidate nearest each
    centroid (each candidate once)."""
    if m >= len(cand):
        return list(range(len(cand)))
    cents, _, _ = tile_kmeans(src, m)
    cf = flips(cand) * LUMA
    keep = []
    for c in cents * LUMA:
        d = ((cf - c) ** 2).sum((2, 3)).min(1)
        d[keep] = np.inf
        keep.append(int(d.argmin()))
    return keep


def best_map(src, cand):
    """Each source tile -> (candidate, flip) of least error."""
    cf = (flips(cand) * LUMA).reshape(len(cand) * 4, -1)
    sf = (src * LUMA).reshape(len(src), -1)
    d = (sf ** 2).sum(1)[:, None] - 2 * sf @ cf.T + (cf ** 2).sum(1)[None]
    b = d.argmin(1)
    return b // 4, b % 4


def snes_bg(g, i):
    """One background: palettes, the 416 tiles in order (the first 160 and
    288 are the smaller tiers) and the 18 x 32 map of each tier."""
    img = load(g, i)
    src = img.reshape(16, 8, 32, 8, 3).transpose(0, 2, 1, 3, 4).reshape(512, 64, 3)
    pals, tiles, entry = convert(img, TIERS[-1])
    tp = np.zeros(len(tiles), int)
    for e in entry:
        tp[e & 0xFFFF] = e >> 16 & 1
    rgb = np.array([pals[tp[k]][np.array(t) - 1] for k, t in enumerate(tiles)])
    # nested tiers: each a subset of the next
    order = list(range(len(tiles)))
    sets = {TIERS[-1]: order}
    for t in reversed(TIERS[:-1]):
        big = sets[min(x for x in sets)]
        keep = subset(src, rgb[big], t)
        sets[t] = [big[k] for k in keep]
    seq = []
    for t in TIERS:
        seq += [k for k in sets[t] if k not in seq]
    tiles = [tiles[k] for k in seq]
    tp, rgb = tp[seq], rgb[seq]
    # vram tile of the k-th tile: the background's own 160, then monster
    # tiles borrowed from $1FF down
    slot = SLOTS + [0x1FF - k for k in range(TIERS[-1] - len(SLOTS))]
    maps = []
    for t in TIERS:
        lab, flip = best_map(src, rgb[:t])
        words = []
        for k in range(18 * 32):
            row = k // 32 if k < 16 * 32 else 14 + (k // 32 - 16)     # rows 16-17: 14-15
            n = row * 32 + k % 32
            f = int(flip[n])
            words.append(slot[lab[n]] | (1 + tp[lab[n]]) << 10 | (f & 1) << 14 | (f >> 1) << 15)
        maps.append(b"".join(struct.pack("<H", w) for w in words))
    # graphics: the 160, then the borrowed ones in vram order ($1FF last), so
    # that a tier's borrowed tiles are the end of the block
    nb = TIERS[-1] - len(SLOTS)
    gfx = b"".join(snes4(q) for q in tiles[:len(SLOTS)])
    gfx += b"".join(snes4(tiles[len(SLOTS) + k]) for k in reversed(range(nb)))
    pal = b""
    for P in pals:
        cols = [0] + [((int(r) >> 3) | (int(gg) >> 3) << 5 | (int(b) >> 3) << 10) for r, gg, b in P]
        cols += [0] * (16 - len(cols))
        pal += b"".join(struct.pack("<H", c) for c in cols)
    err = [float(np.sqrt(((rgb[:t][best_map(src, rgb[:t])[0]] - src) ** 2).mean())) for t in TIERS]
    return gfx, maps, pal, err


def snes_bg2(g, i):
    """W3b: one background as a progressive tile set (tools/gba_battle_bg2.py):
    the tiles in order (no exact repeats at the end), the 18 x 32 map (tile
    by order | h-flip << 14 | v-flip << 15), the tile table (parent by order
    | palette 1 or 2 << 10 | flips to the parent << 14), the palettes, and
    the error at 160 / 288 / 416 / all tiles."""
    import gba_battle_bg2 as b2
    e = b2.encode(g, i)
    order, parent, rel, rgb = e["order"], e["parent"], e["rel"], e["rgb"]
    pos = np.empty(len(order), int)
    pos[order] = np.arange(len(order))
    fl = flips(rgb)
    n = len(order)
    while n > b2.OWN:                    # exact repeats need not be stored
        t = order[n - 1]
        if not np.array_equal(fl[t, 0], fl[parent[t], rel[t]]) or e["grp"][t] != e["grp"][parent[t]]:
            break
        n -= 1
    res = b2.resolve(order, parent, rel, n)
    words = [int(pos[t]) | (f & 1) << 14 | (f >> 1) << 15 for t, f in res]
    mp = b"".join(struct.pack("<H", w) for w in words)
    inf = b""
    for k in range(n):
        t = order[k]
        w = (1 + int(e["grp"][t])) << 10
        if k >= b2.OWN:
            w |= int(pos[parent[t]]) | (int(rel[t]) & 1) << 14 | (int(rel[t]) >> 1) << 15
        inf += struct.pack("<H", w)
    gfx = b"".join(snes4(e["idx"][t]) for t in order[:n])
    pal = b""
    for P in e["pals"]:
        cols = [0] + [((int(r) >> 3) | (int(gg) >> 3) << 5 | (int(b) >> 3) << 10) for r, gg, b in P]
        cols += [0] * (16 - len(cols))
        pal += b"".join(struct.pack("<H", c) for c in cols)
    err = [b2.rms(b2.shown(rgb, b2.resolve(order, parent, rel, min(t, n))), e["src"]) for t in (160, 288, 416, 512)]
    return gfx, mp, inf, n, pal, err


def emit(lines, name, data):
    lines.append("%s:" % name)
    for j in range(0, len(data), 16):
        lines.append("        .byte   " + ",".join("$%02x" % v for v in data[j:j + 16]))


# segments for the data (ff4u.lnk; the ex_map/ex_dlg reserves they share
# are empty: an overflow fails the link)
SEGS = [("ex_bbg%d" % k, 0x8000) for k in range(12)]     # fb-ff, f3-f7, b3-b4
SEGS[0] = ("ex_bbg0", 0x7f00)                            # (and BtlBG9Ptrs)
# W3b: free room in banks shared with other data (2026-12-15, with a margin;
# if those grow, the link fails)
SEGS += [("ex_bbg12", 0x6e00), ("ex_bbg13", 0x5d00), ("ex_bbg14", 0x5900), ("ex_bbg15", 0x4f00)]
CHUNK = 128                                               # tiles a chunk


def main():
    g = open(sys.argv[1], "rb").read()
    out = sys.argv[2]
    room = dict(SEGS)
    seg = {name: [] for name, _ in SEGS}

    def put(name, size, lines):                     # first fit
        for sname, _ in SEGS:
            if room[sname] >= size:
                room[sname] -= size
                seg[sname] += lines
                return
        raise SystemExit("gba_battle_bg: out of room for " + name)
    for i in sorted(set(SNES_TO_GBA)):
        gfx, mp, inf, n, pal, err = snes_bg2(g, i)
        chunks = [gfx[k:k + CHUNK * 32] for k in range(0, len(gfx), CHUNK * 32)]
        assert len(chunks) <= 5
        for k, c in enumerate(chunks):
            lines = []
            emit(lines, "BtlBG9Gfx_%d_%d" % (i, k), c)
            put("BtlBG9Gfx_%d_%d" % (i, k), len(c), lines)
        lines = ["BtlBG9_%d:" % i, "        .byte   0"]
        emit(lines, "BtlBG9Pal_%d" % i, pal)
        lines += ["        .faraddr BtlBG9Map_%d" % i, "        .faraddr BtlBG9Inf_%d" % i,
                  "        .word   %d" % n]
        lines += ["        .faraddr BtlBG9Gfx_%d_%d" % (i, min(k, len(chunks) - 1)) for k in range(5)]
        emit(lines, "BtlBG9Map_%d" % i, mp)
        emit(lines, "BtlBG9Inf_%d" % i, inf)
        put("BtlBG9_%d" % i, 1 + len(pal) + 8 + 15 + len(mp) + len(inf), lines)
        print("GBA bg %d: %d tiles, error %s" % (i, n, ", ".join(
            "%s %.1f" % te for te in zip(("160", "288", "416", "all"), err))))
    import progress
    notes = progress.Notes("ff4", "gba_battle_bg")
    notes.total("battle_bg", range(22))
    for i in range(22):
        if i in SNES_TO_GBA:
            notes.set("battle_bg", i, "imported")
        else:
            notes.set("battle_bg", i, "unused", "a house: no map, tile or battle of Advance has it (0x0F6780, 0x0FC740)")
    notes.save()
    lines = ["; generated by tools/gba_battle_bg.py from the GBA ROM: do not edit", ""]
    for sname, _ in SEGS:
        if seg[sname]:
            lines += ['.segment "%s"' % sname] + seg[sname]
    lines += ['.segment "ex_bbg0"', "; by palette id: the GBA background's data", "BtlBG9Ptrs:"]
    lines += ["        .faraddr BtlBG9_%d" % i for i in SNES_TO_GBA]
    open(out + "/battle_bg9.asm", "w").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
