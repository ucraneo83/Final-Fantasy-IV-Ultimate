"""P4G G3: the world maps (overworld, underground, moon) drawn from the GBA.

Usage: python3 -I tools/gba_world.py <GBA ROM> <outdir>   (-> outdir/world9.asm)

The SNES world tilemaps, metatile ids, tile properties, triggers and
events stay; each SNES metatile gets the picture the GBA shows most often
at its cells (the GBA world is the SNES one shifted by a fixed offset).
GBA world records (0x0F2560, 0x54 bytes): +0 / +4 layer A / B graphics
(LZ77: an 8-byte header, then 8bpp 8x8 tiles), +8 palette (8-byte header, 128 colours), +12 / +16
A / B metatiles (4 tile bytes, A $FF = none), +20 / +24 A / B tilemaps
(n x n bytes, n = +$34 / 16: 256, underground 144, moon 64). Layer A is drawn over layer B (pixel 0 = see through);
a world with one layer (underground, moon) has it as A.

SNES side (mode 7, 8bpp): 256 tiles of 64 bytes (row-major pixels, the
high bytes of VRAM $0000-$3FFF), 128 metatiles as 4 planes of 128 tile
ids ($7F:4800: TL, TR, BL, BR), 128 colours ($0CDB). The water (overworld
tiles $7A-$7D, $80-$83) and lava (underground $E0-$E3) animations shift
the pixels of fixed tiles: those tiles keep their index with the GBA
picture of the cells that use them. Over 256 tiles, the two most alike
tiles are merged until it fits.
"""
import re
import struct
import sys
from collections import Counter, defaultdict

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from gba_field import asm_blocks  # noqa: E402
from gba_lz import lz77  # noqa: E402

WREC = 0x0F2560
# SNES world: (GBA record, offset GBA = SNES + (dx, dy) mod 256, animated tiles)
WORLDS = [(0, 5, -13, list(range(0x7A, 0x7E)) + list(range(0x80, 0x84))),
          (1, 10, 6, list(range(0xE0, 0xE4))),
          (2, -6, 12, [])]


# Castles and towers: sprites on Advance (its maps have only their walls, or
# nothing), so they are drawn into the cells here (until 2026-12-22 they were
# missing). World: (tiles: LZ77 after an 8-byte header, 4bpp; palette), then
# per sprite, the front ones first: its middle in GBA cells, tile, w, h
CASTLE, RUIN = 0x70, 0x80
OBJECTS = [
    (0x360E08, 0x3614A4, [(107, 144, CASTLE, 32, 32), (124, 45, CASTLE, 32, 32), (220, 45, CASTLE, 32, 32),
                          (40, 69, CASTLE, 32, 32), (51, 223, RUIN, 32, 32),
                          # the Tower of Babil
                          (39, 207, 0x20, 32, 32), (39, 205, 0x10, 32, 32), (39, 203, 0x10, 32, 32),
                          (39, 201, 0x10, 32, 32), (39, 199, 0x00, 32, 32), (38, 205.5, 0x28, 32, 16),
                          (38, 204, 0x30, 32, 32), (40, 205, 0x20, 32, 32), (40, 203, 0x30, 32, 32)]),
    (0x368C9C, 0x3690E0, [(110, 88, 0x40, 32, 32)] +         # the Dwarf Castle, the tower
     [(x, y - 4 * k, 0x20 if k else 0, 32, 64) for x, y in ((59, 20), (58, 18), (60, 17)) for k in range(5)]),
    (0x36BC64, 0x36BE68, [(22.5, 34, 0, 64, 64), (22.5, 31.6875, 0x40, 16, 16)]),      # the Lunar Palace
]


def objects(g, w, pal, used, only=None):
    """{SNES cell: 256 colour numbers, 0 = see through} of world w's sprites
    (only: that list instead, for the event changes). pal and used (the
    entries in use) gain the sprites' colours."""
    off, poff, spr = OBJECTS[w]
    d = lz77(g, off)[8:]
    _, dx, dy, _ = WORLDS[w]
    cols = struct.unpack_from("<16H", g, poff)
    # its colours: the map's own where it has them, else its unused entries
    # (from 127 down; 64 up are the world's alone), written into pal
    near = [0]
    for t in cols[1:]:
        same = [i for i in used if i and pal[i] == t]            # (0 = see through)
        if not same:
            same = [max(i for i in range(64, 128) if i not in used)]
            pal[same[0]] = t
            used.append(same[0])
        near.append(same[0])
    out = {}
    for cx, cy, t, sw, sh in reversed(only or spr):
        x0, y0 = int((cx - dx) * 16) - sw // 2, int((cy - dy) * 16) - sh // 2
        for y in range(sh):
            for x in range(sw):
                n = t + y // 8 * (sw // 8) + x // 8
                c = d[32 * n + y % 8 * 4 + x % 8 // 2] >> 4 * (x & 1) & 15
                px, py = x0 + x, y0 + y
                if c and px >= 0 and py >= 0:
                    out.setdefault((px // 16, py // 16), bytearray(256))[py % 16 * 16 + px % 16] = near[c]
    return {k: bytes(v) for k, v in out.items()}


# The hole at Agart, once the Magma Rock is in the well: the SNES map has it
# and covers it with mountains until then (MODS). Advance's map has only the
# mountains, and its code puts these tiles (layer A's, $BC all dark) there:
# read from its screen after the event, 2026-12-24. SNES cell: TL, TR, BL, BR
CRATER = {(106, 210): (0x2C, 0x2D, 0xDA, 0xDB),
          (105, 211): (0x2E, 0xDD, 0xDE, 0xBC), (106, 211): (0xBC,) * 4, (107, 211): (0xD4, 0x38, 0xBC, 0xD7),
          (104, 212): (0x24, 0xD1, 0x28, 0xD3), (105, 212): (0xBC,) * 4, (106, 212): (0xBC,) * 4,
          (107, 212): (0xBC,) * 4, (108, 212): (0xCC, 0x23, 0xCE, 0x27),
          (105, 213): (0xC8, 0xBC, 0x20, 0xCB), (106, 213): (0xBC,) * 4, (107, 213): (0xBC, 0xC1, 0xC2, 0x1D),
          (106, 214): (0xC4, 0xC5, 0x1E, 0x1F)}


def crater(W):
    """{SNES cell: 256 colour numbers, 0 = see through} of the overworld W's hole"""
    # its dark grey (6, 6, 5) as black as the pit of Babil: with 256 tiles for
    # the world the two share their edges (else grey squares there)
    dark, black = W["pal"].index(0x14C6), W["pal"].index(0)
    out = {}
    for c, q in CRATER.items():
        t = [W["gA"][64 * v:64 * v + 64].replace(bytes([dark]), bytes([black])) for v in q]
        out[c] = b"".join(t[y // 8 * 2 + h][y % 8 * 8:y % 8 * 8 + 8] for y in range(16) for h in (0, 1))
    return out


def gba_world(g, i):
    r = struct.unpack_from("<21I", g, WREC + 0x54 * i)
    o = lambda v: v - 0x08000000  # noqa: E731
    pal = [struct.unpack_from("<H", g, o(r[2]) + 8 + 2 * c)[0] for c in range(128)]
    A, B = (r[0], r[3], r[5]), (r[1], r[4], r[6])
    if not B[0]:                    # one layer (underground, moon): the base
        A, B = (0, 0, 0), A

    def gfx(v):                     # an 8-byte header, then the tiles
        return lz77(g, o(v))[8:] if v else b""

    def meta(v):
        return [list(g[o(v) + 4 * m:o(v) + 4 * m + 4]) for m in range(256)] if v else None
    n = (r[13] & 0xFFFF) // 16                  # +$34: size in pixels
    return dict(pal=pal, gA=gfx(A[0]), gB=gfx(B[0]), mA=meta(A[1]), mB=meta(B[1]), n=n,
                tA=g[o(A[2]):o(A[2]) + n * n] if A[2] else None,
                tB=g[o(B[2]):o(B[2]) + n * n])


def snes_world(root, w):
    d = root + "/field/data/"
    if w == 0:
        rows = asm_blocks(d + "overworld_tilemap.asm", "OverworldTilemap")
    elif w == 1:
        rows = asm_blocks(d + "underground_tilemap.asm", "UndergroundTilemap")
    else:
        rows = asm_blocks(d + "moon_tilemap.asm", "MoonTilemap")
    width = 64 if w == 2 else 256
    out = []
    for y in range(len(rows)):
        b, r, i = rows[y], [], 0
        while len(r) < width:
            c = b[i]
            i += 1
            if c & 0x80:
                r += [c & 0x7F] * (b[i] + 1)
                i += 1
            elif w == 0 and c in (0, 0x10, 0x20, 0x30):
                base = 0x70 + 3 * (c >> 4)
                r += [c, base, base + 1, base + 2]
            else:
                r.append(c)
        out.append(r[:width])
    if w == 2:                                  # 64 x 64, repeated
        out = [out[y % 64] * 4 for y in range(256)]
    return out


# overworld event changes (ModOverworldTilemap): (x, y) -> SNES id written.
# Their picture is that of GBA record 3 (the overworld after the Mist path
# opens), the base one where it is the same (Damcyan's ruins have no GBA
# picture); their properties those of the SNES id written.
MODS = {(97, 119): 0x12, (98, 119): 0x13, (99, 119): 0x13, (100, 119): 0x13, (101, 119): 0x14}
for _x in range(97, 102):
    MODS[(_x, 118)] = MODS[(_x, 120)] = 0x13
for _y, _xs in ((210, [106]), (211, [105, 106, 107]), (212, [104, 105, 106, 107, 108]),
                (213, [105, 106, 107]), (214, [106])):
    for _x in _xs:
        MODS[(_x, _y)] = 0x13
MODS.update({(118, 57): 0x2D, (119, 57): 0x2E, (118, 58): 0x3D, (119, 58): 0x3E})


# cells that take another cell's properties: (world, x, y) -> (x, y). The
# Lunar Ruins' entrance on the moon (GBA 40,7) gets those of a moon
# entrance (61,23) so that its world trigger runs (field/trigger.asm).
PROP_FROM = {(2, 46, 59): (61, 23)}


def convert(g, root, w):
    rk, dx, dy, pins = WORLDS[w]
    S = snes_world(root, w)
    W = gba_world(g, rk)
    P = asm_blocks(root + "/field/data/world_tile_prop.asm", "WorldTileProp")[w]
    T = asm_blocks(root + "/field/data/world_tileset.asm", "WorldTileset")[w]
    van = {sid: [T[sid], T[128 + sid], T[256 + sid], T[384 + sid]] for sid in range(128)}
    n = W["n"]
    used = sorted(set(W["gA"]) | set(W["gB"]))
    over = objects(g, w, W["pal"], used)
    if w == 0:
        over.update(crater(W))
    # each cell: its GBA (a, b) pair and its SNES metatile's properties
    cell = [[None] * 256 for _ in range(256)]
    by_sid = defaultdict(Counter)
    for y in range(256):
        for x in range(256):
            gx, gy = x + dx, y + dy
            if n == 256 or w == 2:              # wraps (the moon repeats)
                gx, gy = gx % n, gy % n
            elif not (0 <= gx < n and 0 <= gy < n):
                continue
            i = gy * n + gx
            pair = (W["tA"][i] if W["tA"] else 0, W["tB"][i], b"")
            by_sid[S[y][x]][pair] += 1
            cell[y][x] = pair[:2] + (over.get((x % 64, y % 64) if w == 2 else (x, y), b""),)
    consistency = sum(c.most_common(1)[0][1] for c in by_sid.values()) / sum(
        sum(c.values()) for c in by_sid.values())
    best = {sid: c.most_common(1)[0][0] for sid, c in by_sid.items()}
    # new metatile ids: (GBA pair, SNES properties), most used first
    keys, sid_of = Counter(), defaultdict(Counter)
    for y in range(256):
        for x in range(256):
            sid = S[y][x]
            pair = cell[y][x] or best.get(sid)
            if pair is None:
                continue
            psid = S[PROP_FROM[(w, x, y)][1]][PROP_FROM[(w, x, y)][0]] if (w, x, y) in PROP_FROM else sid
            k = (pair, P[2 * psid], P[2 * psid + 1])
            cell[y][x] = k
            keys[k] += 1
            sid_of[k][sid] += 1
    modkey = {}
    if w == 0:
        V = gba_world(g, 3)
        ruin = objects(g, 0, W["pal"], used, [(124, 45, RUIN, 32, 32)])     # Damcyan bombed
        for (x, y), sid in MODS.items():
            i = (y + dy) % 256 * 256 + (x + dx) % 256
            k = ((V["tA"][i], V["tB"][i], ruin.get((x, y), b"")), P[2 * sid], P[2 * sid + 1])
            modkey[(x, y)] = k
            keys[k] += 1
            sid_of[k][sid] += 1
    order = [k for k, _ in keys.most_common()]
    assert len(order) <= 255, len(order)
    nid = {k: i for i, k in enumerate(order)}
    # 8x8 tiles of each new metatile (TL, TR, BL, BR), A over B

    def tile(gfx, t):
        return gfx[t * 64:t * 64 + 64]
    # the cells that lead somewhere (cave mouths, towns)
    trig = bytes(int(v, 16) for v in re.findall(
        r"\$([0-9A-Fa-f]{2})\b", open(root + "/field/data/world_triggers%d.asm" % (w + 1)).read()))
    doors = set()
    for i in range(0, len(trig) - 4, 5):
        if trig[i + 1] < len(cell) and trig[i] < len(cell[0]) and cell[trig[i + 1]][trig[i]]:
            doors.add(cell[trig[i + 1]][trig[i]])
    pic, use = {}, Counter()
    for k in order:
        (a, b, ov), _, _ = k
        q = []
        for j in range(4):
            tb = tile(W["gB"], W["mB"][b][j])
            ta = W["mA"][a][j] if W["mA"] else 0xFF
            if ta != 0xFF:
                ta = tile(W["gA"], ta)
                tb = bytes(pa if pa else pb for pa, pb in zip(ta, tb))
            if ov:
                ob = b"".join(ov[(j >> 1) * 128 + 16 * y + (j & 1) * 8:][:8] for y in range(8))
                tb = bytes(po if po else pb for po, pb in zip(ob, tb))
            q.append(tb)
            use[tb] += keys[k] * (20 if ov or k in doors else 1)       # (looked at: merged last)
        pic[k] = q
    # the animated tiles keep their vanilla index: the GBA tile most used
    # where the vanilla metatile had it
    slot = {}
    for p in pins:
        cand = Counter()
        for k, q in pic.items():
            sid = sid_of[k].most_common(1)[0][0]
            for j in range(4):
                if van[sid][j] == p:
                    cand[q[j]] += keys[k]
        for t, _ in cand.most_common():
            if t not in slot:
                slot[t] = p
                break
    # over 256 tiles: again and again the tile that costs least to replace by
    # another goes: its cells x the cube of the difference (a big change in a
    # few cells shows more than a slight one in many)
    import numpy as np
    tiles = sorted(use, key=lambda t: (-use[t], t))
    pal5 = np.array([[c & 31, c >> 5 & 31, c >> 10 & 31] for c in W["pal"]], np.int32)
    px = pal5[np.frombuffer(b"".join(tiles), np.uint8).reshape(len(tiles), 64)].reshape(len(tiles), -1)
    far = np.stack([((px - q) ** 2).sum(1) for q in px]).astype(np.int64)
    np.fill_diagonal(far, 1 << 40)
    weight = np.array([use[t] for t in tiles], np.int64)
    alive = np.ones(len(tiles), bool)
    merged = {}
    while alive.sum() > 256:
        cost = np.where(alive[None, :], far, 1 << 40).min(1).astype(float) ** 3 * weight
        cost[~alive] = 1 << 60
        cost[[i for i, t in enumerate(tiles) if t in slot]] = 1 << 60
        t = int(cost.argmin())
        u = int(np.where(alive, far[t], 1 << 40).argmin())
        merged[tiles[t]] = tiles[u]
        alive[t] = False
        weight[u] += weight[t]
    free = [t for i, t in enumerate(tiles) if alive[i] and t not in slot]
    idx = iter(i for i in range(256) if i not in slot.values())
    for t in free:
        slot[t] = next(idx)

    def sl(t):
        while t in merged:
            t = merged[t]
        return slot[t]
    gfx = bytearray(256 * 64)
    for t, i in slot.items():
        gfx[i * 64:i * 64 + 64] = t
    planes, props = bytearray(1024), bytearray(512)     # TL, TR, BL, BR
    for k, i in nid.items():
        tl, tr, bl, br = (sl(t) for t in pic[k])
        planes[i], planes[256 + i], planes[512 + i], planes[768 + i] = tl, tr, bl, br
        props[2 * i], props[2 * i + 1] = k[1], k[2]
    # SNES id -> new id, for the event changes (ModOverworldTilemap)
    xlat = bytearray(128)
    for sid in range(128):
        if sid in best:
            k = (best[sid], P[2 * sid], P[2 * sid + 1])
            xlat[sid] = nid.get(k, 0)
    # event changes by position: per changed row, the row and 32 ids for x
    # 96-127 ($FF: use WorldXlat9)
    mods = bytearray()
    for y in sorted({y for _, y in modkey}):
        r = bytearray([0xFF] * 32)
        for (x, yy), k in modkey.items():
            if yy == y:
                r[x - 96] = nid[k]
        mods += bytes([y]) + r
    mods += b"\xff"
    # rows: literal ids, or $FF count-1 id (the moon: 64 x 64, repeated
    # by the decoder)
    size = 64 if w == 2 else 256
    rows = []
    for y in range(size):
        r, x = bytearray(), 0
        ids = [nid[cell[y][x]] if cell[y][x] else 0 for x in range(size)]
        while x < size:
            v, m = ids[x], 1
            while x + m < size and ids[x + m] == v and m < 256:
                m += 1
            if m >= 3:
                r += bytes((0xFF, m - 1, v))
            else:
                r += bytes([v] * m)
            x += m
        rows.append(bytes(r))
    cols = list(W["pal"])
    if 0 not in gfx:            # entry 0 is only the backdrop: black as in
        cols[0] = 0             # vanilla (mode 7's masked edge columns)
    pal = b"".join(struct.pack("<H", c) for c in cols)
    return dict(gfx=bytes(gfx), tileset=bytes(planes), props=bytes(props), pal=pal,
                xlat=bytes(xlat), rows=rows, mods=bytes(mods), consistency=consistency, nmeta=len(order),
                ntiles=len(use), merged=len(merged))


def emit(lines, name, data):
    lines.append("%s:" % name)
    for j in range(0, len(data), 16):
        lines.append("        .byte   " + ",".join("$%02x" % v for v in data[j:j + 16]))


def main():
    g = open(sys.argv[1], "rb").read()
    out = sys.argv[2]
    root = __file__.rsplit("/", 2)[0]
    lines = ["; generated by tools/gba_world.py from the GBA ROM: do not edit", ""]
    for w in range(3):
        c = convert(g, root, w)
        print("world %d: consistency %.3f, %d metatiles, %d tiles, %d merged, rows %d bytes" % (
            w, c["consistency"], c["nmeta"], c["ntiles"], c["merged"], sum(map(len, c["rows"]))))
        lines.append('.segment "ex_world%d"' % w)
        emit(lines, "WorldGfx9_%d" % w, c["gfx"])
        emit(lines, "WorldTileset9_%d" % w, c["tileset"])
        emit(lines, "WorldProp9_%d" % w, c["props"])
        emit(lines, "WorldPal9_%d" % w, c["pal"])
        emit(lines, "WorldXlat9_%d" % w, c["xlat"])
        emit(lines, "WorldMod9_%d" % w, c["mods"])
        lines.append('.segment "ex_wrow%d"' % w)
        lines.append("WorldRows9_%d:" % w)
        lines += ["        .faraddr WorldRow9_%d_%d" % (w, y) for y in range(len(c["rows"]))]
        for y, r in enumerate(c["rows"]):
            emit(lines, "WorldRow9_%d_%d" % (w, y), r)
    open(out + "/world9.asm", "w").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
