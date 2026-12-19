"""W3 B5: the bestiary's pictures -> build/u/bestiary_pic9.asm.

From the GBA ROM at build time (nothing of it is committed). Advance draws
each entry's monster over a battle background in a 120 x 120 window (GBA
screen x 0-119, y 20-139); measured on its screens (docs/bestiary_plan.md):
  - the background is the bestiary record's byte +5 minus 1 (the battle
    background tables of tools/gba_battle_bg.py), from its column 0, the
    window's top line showing its row 4;
  - the monster's top left is x = 56 - 8 * (columns // 2), y = 80 - 8 *
    (rows // 2) (columns, rows: its size in tiles); record byte +4 bit 0
    (fliers) raises it 18 lines, bit 1 puts its top at y = 20; four
    entries are placed apart (EXCEPT).
The SNES picture is 128 x 128 (screen columns 0-15, rows PIC_ROW..+15): the
background's 16 x 16 tiles as they are (exact: its own tiles, flips and 6
palettes), the monster 1:1 over it at the same place on the background,
cut to the picture and re-tiled there (one palette; the multi-palette ones
quantized as for the battle, tools/gba_monsters.flatten).

Layout (menu/bestiary9.asm loads it; tiles at VRAM $4000 + 16 * index):
  B9PicEntry: per entry .byte background, .faraddr monster record
  B9PicBg:    per background .faraddr record
  background record: 6 x 16 colours (palettes 1-6), 16 x 16 map words,
    .word tiles, tiles (32 bytes each; indexes BG_TILE0..)
  monster record: 16 colours (palette 7), 16 x 16 map words, .word tiles,
    tiles (indexes MON_TILE0.. then MON_TILE1..; ZERO_TILE: empty);
  the maps go to VRAM $7000 (background) and $7400 (monster)

  python3 -I tools/gba_bestiary_pic.py <ff4a.gba> <outdir>"""
import os
import struct
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gba_battle_bg as B  # noqa: E402
import gba_monsters as M  # noqa: E402

ORDER = 0x0CBACA
ENTRIES = 253
EXCEPT = {217: (72, 20), 195: (24, 48), 196: (8, 64), 197: (64, 48)}  # measured
BG_TILE0 = 128                  # VRAM $4800: 256 tiles
ZERO_TILE = 384                 # VRAM $5800: empty (zeroed by the loader)
MON_TILE0, MON_N0 = 385, 127    # VRAM $5810-$5fff
MON_TILE1, MON_N1 = 640, 128    # VRAM $6800-$6fff
SEGMENTS = ["ex_bpic%d" % i for i in range(23)]
BANK = 0x8000


def u32(g, a):
    return struct.unpack_from("<I", g, a)[0]


def place(e, w, h, f4):
    if e in EXCEPT:
        return EXCEPT[e]
    x, y = 56 - 8 * (w // 2), 80 - 8 * (h // 2)
    if f4 & 1:
        y -= 18
    if f4 & 2:
        y = 20
    return x, y


def gba_tile(t):
    """32 GBA 4bpp bytes -> 64 colour indices."""
    return [(t[k >> 1] >> (4 * (k & 1))) & 0x0F for k in range(64)]


def background(g, i):
    """(palettes 1-6: 96 colours, 256 map words, tiles) of GBA background i."""
    t = M.lz77(g, u32(g, B.TILES + 4 * i) - 0x08000000)[8:]
    pp = u32(g, B.PALS + 4 * i) - 0x08000000
    pal = [struct.unpack_from("<H", g, pp + 8 + 2 * c)[0] & 0x7FFF for c in range(96)]
    mp = u32(g, B.MAPS + 4 * i) - 0x08000000
    ents = [struct.unpack_from("<H", g, mp + 12 + 2 * k)[0] for k in range(512)]
    ids, tiles, words = {}, [], []
    for r in range(16):
        for c in range(16):
            e = ents[r * 32 + c]
            tid, pl = e & 0x3FF, e >> 12
            assert pl < 6, (i, pl)
            if tid not in ids:
                ids[tid] = len(tiles)
                tiles.append(M.snes_4bpp(gba_tile(t[tid * 32:tid * 32 + 32])))
            words.append((BG_TILE0 + ids[tid]) | (pl + 1) << 10 | (e >> 10 & 1) << 14 | (e >> 11 & 1) << 15)
    assert len(tiles) <= 256
    return pal, words, tiles


def monster(g, e, m, f4):
    """(16 colours, 256 map words, tiles) of entry e's monster m, placed."""
    rec, kind, w, h = M.gfx_record(g, m)
    pal, ts = M.palette(g, rec), M.tiles(g, rec)
    if kind in (2, 3):
        ts, pal = M.flatten(g, m, ts, pal, w, h)
    pal = (list(pal) + [0] * 16)[:16]
    x, y = place(e, w, h, f4)
    px, py = x, y - 16                      # on the background (row 4 at y 20)
    can = np.zeros((128, 128), np.uint8)
    for k in range(min(len(ts), w * h)):
        tx, ty = k % w, k // w
        a = np.array(ts[k], np.uint8).reshape(8, 8)
        X0, Y0 = px + tx * 8, py + ty * 8
        xs, ys = max(0, -X0), max(0, -Y0)
        xe, ye = min(8, 128 - X0), min(8, 128 - Y0)
        if xs < xe and ys < ye:
            sub = a[ys:ye, xs:xe]
            dst = can[Y0 + ys:Y0 + ye, X0 + xs:X0 + xe]
            np.copyto(dst, sub, where=sub != 0)
    tiles, seen, words = [], {}, []
    for ty in range(16):
        for tx in range(16):
            b = can[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]
            if not b.any():
                words.append(ZERO_TILE)
                continue
            for fl, v in ((0, b), (1, b[:, ::-1]), (2, b[::-1]), (3, b[::-1, ::-1])):
                key = v.tobytes()
                if key in seen:
                    k = seen[key]
                    break
            else:
                k, fl = len(tiles), 0
                seen[b.tobytes()] = k
                tiles.append(M.snes_4bpp(list(b.flatten())))
            idx = MON_TILE0 + k if k < MON_N0 else MON_TILE1 + k - MON_N0
            words.append(idx | 7 << 10 | (fl & 1) << 14 | (fl >> 1) << 15)
    assert len(tiles) <= MON_N0 + MON_N1, (e, len(tiles))
    return pal, words, tiles


def record(pal, words, tiles):
    out = b"".join(struct.pack("<H", c) for c in pal)
    out += b"".join(struct.pack("<H", v) for v in words)
    out += struct.pack("<H", len(tiles)) + b"".join(tiles)
    return out


def main():
    g = open(sys.argv[1], "rb").read()
    out = sys.argv[2]
    recs = [g[ORDER + 16 * e:ORDER + 16 * e + 16] for e in range(ENTRIES)]
    bg_ids = sorted({r[5] - 1 for r in recs})
    blobs = []                                   # (label, bytes)
    for i in bg_ids:
        blobs.append(("B9PicBg_%d" % i, record(*background(g, i))))
    mons = {}
    for e, r in enumerate(recs):
        m = r[0] | r[1] << 8
        key = (m, place(e, *M.gfx_record(g, m)[2:4], r[4]))
        if key not in mons:
            mons[key] = "B9PicMon_%d" % e
            blobs.append((mons[key], record(*monster(g, e, m, r[4]))))
    # pack: largest first, first fit, one bank per segment
    segs = [[] for _ in SEGMENTS]
    free = [BANK] * len(SEGMENTS)
    free[0] -= 4 * ENTRIES + 3 * len(bg_ids) + 32 + 2048     # tables, zero tile, empty map
    for lab, b in sorted(blobs, key=lambda x: -len(x[1])):
        k = next(k for k in range(len(SEGMENTS)) if free[k] >= len(b))
        segs[k].append((lab, b))
        free[k] -= len(b)
    lines = ["; generated by tools/gba_bestiary_pic.py: do not edit, do not commit", ""]
    for k, name in enumerate(SEGMENTS):
        lines.append('.segment "%s"' % name)
        if k == 0:
            lines.append("B9PicEntry:")
            for e, r in enumerate(recs):
                m = r[0] | r[1] << 8
                lab = mons[(m, place(e, *M.gfx_record(g, m)[2:4], r[4]))]
                lines.append("        .byte   %d" % bg_ids.index(r[5] - 1))
                lines.append("        .faraddr %s" % lab)
            lines.append("B9PicBg:")
            lines += ["        .faraddr B9PicBg_%d" % i for i in bg_ids]
            lines.append("B9PicZero:")
            lines.append("        .res    32, 0")
            lines.append("B9PicEmptyMap:                          ; (every cell: the empty tile)")
            lines.append("        .repeat 1024")
            lines.append("        .word   %d" % ZERO_TILE)
            lines.append("        .endrep")
        for lab, b in segs[k]:
            lines.append("%s:" % lab)
            for a in range(0, len(b), 16):
                lines.append("        .byte   " + ",".join("$%02x" % x for x in b[a:a + 16]))
        lines.append("")
    open(os.path.join(out, "bestiary_pic9.asm"), "w").write("\n".join(lines) + "\n")
    used = sum(BANK - f for f in free)
    print("bestiary pictures: %d backgrounds, %d monster records, %d bytes in %d banks" % (
        len(bg_ids), len(mons), used, sum(1 for s in segs if s)))


if __name__ == "__main__":
    main()
