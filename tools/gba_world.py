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
import struct
import sys
from collections import Counter, defaultdict

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from gba_field import asm_blocks  # noqa: E402

WREC = 0x0F2560
# SNES world: (GBA record, offset GBA = SNES + (dx, dy) mod 256, animated tiles)
WORLDS = [(0, 5, -13, list(range(0x7A, 0x7E)) + list(range(0x80, 0x84))),
          (1, 10, 6, list(range(0xE0, 0xE4))),
          (2, -6, 12, [])]


def lz77(g, off):
    hdr = struct.unpack_from("<I", g, off)[0]
    assert hdr & 0xFF == 0x10, hex(hdr)
    n, out, p = hdr >> 8, bytearray(), off + 4
    while len(out) < n:
        f = g[p]
        p += 1
        for b in range(8):
            if len(out) >= n:
                break
            if f & (0x80 >> b):
                x = g[p] << 8 | g[p + 1]
                p += 2
                d = (x & 0xFFF) + 1
                for _ in range((x >> 12) + 3):
                    out.append(out[-d])
            else:
                out.append(g[p])
                p += 1
    return bytes(out)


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
            pair = (W["tA"][i] if W["tA"] else 0, W["tB"][i])
            cell[y][x] = pair
            by_sid[S[y][x]][pair] += 1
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
        for (x, y), sid in MODS.items():
            i = (y + dy) % 256 * 256 + (x + dx) % 256
            k = ((V["tA"][i], V["tB"][i]), P[2 * sid], P[2 * sid + 1])
            modkey[(x, y)] = k
            keys[k] += 1
            sid_of[k][sid] += 1
    order = [k for k, _ in keys.most_common()]
    assert len(order) <= 255, len(order)
    nid = {k: i for i, k in enumerate(order)}
    # 8x8 tiles of each new metatile (TL, TR, BL, BR), A over B

    def tile(gfx, t):
        return gfx[t * 64:t * 64 + 64]
    pic, use = {}, Counter()
    for k in order:
        (a, b), _, _ = k
        q = []
        for j in range(4):
            tb = tile(W["gB"], W["mB"][b][j])
            ta = W["mA"][a][j] if W["mA"] else 0xFF
            if ta != 0xFF:
                ta = tile(W["gA"], ta)
                tb = bytes(pa if pa else pb for pa, pb in zip(ta, tb))
            q.append(tb)
            use[tb] += keys[k]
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
    rgb = lambda t: [W["pal"][v] for v in t]  # noqa: E731

    def dist(a, b):
        s = 0
        for ca, cb in zip(rgb(a), rgb(b)):
            for sh in (0, 5, 10):
                d = (ca >> sh & 31) - (cb >> sh & 31)
                s += d * d
        return s
    merged = {}
    free = [t for t in sorted(use, key=lambda t: -use[t]) if t not in slot]
    while len(free) + len(slot) > 256:
        t = free.pop()                      # the least used tile goes, for
        merged[t] = min(free + list(slot), key=lambda u: dist(t, u))  # the most alike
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
