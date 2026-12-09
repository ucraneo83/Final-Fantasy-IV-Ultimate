#!/usr/bin/env python3
"""FF4 Ultimate P4: the GBA's new field maps (Cave of Trials, Lunar Ruins)
converted to SNES sub-maps.

  python3 -I tools/gba_field.py <ff4a.gba> <outdir> [--sheet png]

Writes <outdir>/field9.asm (included by ex/field9.asm):
  MapProp9   13-byte SNES map properties per new map (ids $17F-$1FA)
  MapExt9    16 bytes per new map: width, height, graphics, tile set,
             layout, treasure count (see ex/field9.asm)
  and the graphics, tile sets and layouts in segments ex_map0.. (banks $C1+).

Each GBA map gets its own SNES tile set built from the cells it uses:
the GBA's two layers are merged (layer A over layer B; where both are
opaque A covers B fully), and the two GBA attribute planes (lower and upper
level) become SNES tile properties (z-level bits, bridge bit). Metatile 0 is
empty, $77/$78 are the open/closed chest and $70/$71 doors (fixed by the
SNES engine); up to 256 metatiles per map.
Formats: docs/notes/field_formats.md.
"""
import hashlib
import re
import struct
import sys
from collections import Counter

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from gba_tose import decompress  # noqa: E402

MAPT = 0x0E10B4          # 28 bytes per map
TSDESC = 0x0E4748        # tileset descriptor pointers
TREAS = 0x0DC690         # treasure sets: u32 pointer, u32 count
RANGES = [(0, 0x400, 0x0D2168), (0x400, 0x1000, 0x0D5858), (0x1000, 0x2000, 0x0D95A4)]

FIRST_ID = 0x17F         # first new SNES map id (underground half)
TREASURE_BASE = 0xAA     # treasure flags used by the vanilla underground half
NPC_RAM = 0xC00          # NPC map bytes at $7F:4C00 (anim buffer off on new maps)
MAP_BANK0 = 0xC1         # ex_map0
BANK_SIZE = 0x8000
CHEST_OPEN, CHEST_SHUT = 0x77, 0x78
DOORS = (0x70, 0x71)     # the SNES opens a door when the player steps on these
NMETA = 256              # metatiles per map (ex/field9.asm: FORM9, PROP9)

# (GBA map, template SNES map for the properties)
COT = [(m, 0x085) for m in range(424, 433)]                 # Cave of Trials
LR = [(422, 0x167)] + [(m, 0x167) for m in range(351, 422)]  # Lunar Ruins
NEW_MAPS = COT + LR

# G2: vanilla sub-maps drawn with their GBA map: (SNES id, GBA map, dx, dy),
# GBA cell (gx, gy) at SNES (gx - dx, gy - dy) (docs/gba_graphics_plan.md)
REP_MAPS = [(0x000, 30, 1, 1)]          # Baron (first test)


class Rom:
    def __init__(self, data):
        self.g = data
        self.cache = {}

    def u16(self, a):
        return struct.unpack_from("<H", self.g, a)[0]

    def u32(self, a):
        return struct.unpack_from("<I", self.g, a)[0]

    def res(self, i):
        for lo, hi, t in RANGES:
            if lo <= i < hi:
                p = self.u32(t + 4 * (i - lo))
                return p - 0x08000000 if p else None
        return None

    def dec(self, i):
        if i not in self.cache:
            self.cache[i] = decompress(self.g, self.res(i))
        return self.cache[i]


def load_tileset(rom, ts):
    d = rom.u32(TSDESC + 4 * ts) - 0x08000000
    pal_id, cnt, gfx_id, meta_id = rom.u16(d), rom.g[d + 2], rom.u16(d + 4), rom.u16(d + 6)
    pp = rom.res(pal_id)
    pal = [[0] * 16 for _ in range(8)]
    for i in range(cnt):
        pal[1 + i // 16][i % 16] = rom.u16(pp + 2 * i)
    gfx = rom.dec(gfx_id)
    mp = rom.res(meta_id)
    meta = [[rom.u16(mp + 8 * m + 2 * k) for k in range(4)] for m in range(256)]
    return pal, gfx, meta


def load_map(rom, k):
    a = MAPT + 28 * k
    ts, tm, at = rom.g[a], rom.u16(a + 2), rom.u16(a + 4)
    tset, flags = rom.u16(a + 12), rom.u16(a + 20)
    d = rom.dec(tm)
    w, h = struct.unpack_from("<HH", d)
    p = 4
    layers = []
    for bit in (1, 2):
        if flags & bit:
            layers.append([list(d[p + y * w:p + y * w + w]) for y in range(h)])
            p += w * h
        else:
            layers.append([[0] * w for _ in range(h)])
    attr = rom.dec(at) if at != 0xFFFF and rom.res(at) else b""
    attr = attr[:2 * w * h].ljust(2 * w * h, b"\0")   # some maps have one plane
    planes = [[list(attr[pl * w * h + y * w:pl * w * h + y * w + w]) for y in range(h)]
              for pl in (0, 1)]
    chests = []
    tp = rom.u32(TREAS + 8 * tset) - 0x08000000 if tset != 0xFFFF else -1
    if tp > 0:
        for i in range(rom.u32(TREAS + 8 * tset + 4)):
            r = rom.g[tp + 12 * i:tp + 12 * i + 12]
            chests.append(dict(flag=struct.unpack_from("<H", r)[0],
                               item=struct.unpack_from("<H", r, 2)[0],
                               gil=struct.unpack_from("<I", r, 4)[0],
                               open=r[8], layer=r[9]))
    return dict(ts=ts, w=w, h=h, layers=layers, planes=planes, chests=chests)


def tile_px(gfx, t):
    b = gfx[t * 32:t * 32 + 32]
    return tuple(tuple((b[y * 4 + x // 2] >> (4 * (x & 1))) & 15 for x in range(8)) for y in range(8))


def flip(px, h, v):
    rows = [r[::-1] if h else r for r in px]
    return tuple(rows[::-1] if v else rows)


def snes_4bpp(px):
    out = bytearray(32)
    for y, row in enumerate(px):
        for x, c in enumerate(row):
            m = 0x80 >> x
            for pl in range(4):
                if c >> pl & 1:
                    out[(pl >> 1) * 16 + y * 2 + (pl & 1)] |= m
    return bytes(out)


def bbox(m):
    """Crop to the visible area when the map is too big for the NPC map."""
    w, h = m["w"], m["h"]
    if w * h <= NPC_RAM and w <= 64 and h <= 64:
        return 0, 0, w, h
    vis = [[False] * w for _ in range(h)]
    for L in m["layers"]:
        border = [L[0][x] for x in range(w)] + [L[h - 1][x] for x in range(w)] + \
                 [L[y][0] for y in range(h)] + [L[y][w - 1] for y in range(h)]
        fill = Counter(border).most_common(1)[0][0]
        for y in range(h):
            for x in range(w):
                vis[y][x] |= L[y][x] != fill
    ys = [y for y in range(h) if any(vis[y])]
    xs = [x for x in range(w) if any(vis[y][x] for y in range(h))]
    x0, y0, x1, y1 = xs[0], ys[0], xs[-1] + 1, ys[-1] + 1
    assert (x1 - x0) * (y1 - y0) <= NPC_RAM, "map too big"
    return x0, y0, x1 - x0, y1 - y0


def upper_cells(P1, P2):
    """Cells of the GBA upper level: flood fill from the upper stair tops
    (plane 2 = 3) over cells blocked below and open above. A map without
    upper stairs has no upper level (plane 2 is then mostly 0 everywhere)."""
    h, w = len(P1), len(P1[0])

    def ok1(v):
        return v in (0, 2) or v >= 0x20

    def ok2(v):
        return v in (0, 3) or v >= 0x20
    if not any(v == 1 for row in P2 for v in row):
        # no upper walls: no upper level (towns use plane 2 = 3 as stairs
        # without one, e.g. Baron)
        return set()
    todo = [(x, y) for y in range(h) for x in range(w) if P2[y][x] == 3]
    seen = set(todo)
    while todo:
        x, y = todo.pop()
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in seen \
                    and ok2(P2[ny][nx]) and (not ok1(P1[ny][nx]) or P2[ny][nx] == 3):
                seen.add((nx, ny))
                todo.append((nx, ny))
    return seen


def cell_props(p1, p2, two, enc=False):
    """SNES tile properties (2 bytes) from the GBA attribute planes; two:
    the cell is on the upper level (upper_cells)."""
    ok1 = p1 in (0, 2) or p1 >= 0x20
    ok2 = two and (p2 in (0, 3) or p2 >= 0x20)
    chest = 0x20 <= p1 < 0x40 or 0x20 <= p2 < 0x40
    if chest:
        return (0, 0x80)           # impassable trigger, like vanilla chests
    bits = (1 if ok1 else 0) | (2 if ok2 else 0)
    if 0x40 <= p1 < 0x80 or 0x40 <= p2 < 0x80:
        return (bits or 3, 0x80)   # an exit: trigger
    # passable on both levels: bits 0+1 (either level). The SNES bridge bit
    # would hide the player under the tile on the lower level, so it is
    # left for real crossings (TODO: detect them).
    return (bits, 0x40 if enc and bits else 0)


class Converter:
    def __init__(self, rom):
        self.rom = rom
        self.ts_cache = {}

    def tileset(self, ts):
        if ts not in self.ts_cache:
            self.ts_cache[ts] = load_tileset(self.rom, ts)
        return self.ts_cache[ts]

    def convert(self, k, overrides=None):
        rom = self.rom
        m = load_map(rom, k)
        pal, gfx, meta = self.tileset(m["ts"])
        ntiles = len(gfx) // 32
        x0, y0, w, h = bbox(m)
        A, B = m["layers"]
        P1, P2 = m["planes"]
        upper = upper_cells(P1, P2)
        enc = rom.u32(MAPT + 28 * k + 24) != 0     # random battles here
        opq = {}

        def opaque(e):
            t = (e & 0x3FF) - 0x200
            if not e & 0x3FF or t < 0 or t >= ntiles:
                return False
            if t not in opq:
                opq[t] = any(gfx[t * 32:t * 32 + 32])
            return opq[t]

        def quads(a, b):
            return tuple(meta[a][i] if opaque(meta[a][i]) else
                         (meta[b][i] if opaque(meta[b][i]) else 0) for i in range(4))

        # cells -> metatile keys
        keys = [[None] * w for _ in range(h)]
        chest_key = open_key = None
        exit_cells, chest_cells = [], {}
        for y in range(h):
            for x in range(w):
                gy, gx = y + y0, x + x0
                a, b = A[gy][gx], B[gy][gx]
                p1, p2 = P1[gy][gx], P2[gy][gx]
                q = quads(a, b)
                pr = cell_props(p1, p2, (gx, gy) in upper, enc)
                if overrides and (gx, gy) in overrides:
                    pr = overrides[(gx, gy)]
                ci = p1 - 0x20 if 0x20 <= p1 < 0x40 else (p2 - 0x20 if 0x20 <= p2 < 0x40 else -1)
                xi = p1 - 0x40 if 0x40 <= p1 < 0x80 else (p2 - 0x40 if 0x40 <= p2 < 0x80 else -1)
                if xi >= 0:
                    exit_cells.append((xi, x, y))
                if ci >= 0 and ci not in chest_cells:
                    chest_cells[ci] = (x, y)
                if ci >= 0:
                    if chest_key is None:
                        chest_key = (q, pr)
                        c = m["chests"][ci] if ci < len(m["chests"]) else None
                        if c:
                            la, lb = (c["open"], b) if c["layer"] == 1 else (a, c["open"])
                            open_key = (quads(la, lb), pr)
                    keys[y][x] = "chest"
                else:
                    keys[y][x] = (q, pr)
        # metatile ids
        empty = ((0, 0, 0, 0), (0, 0))
        ids = {empty: 0}
        free = [i for i in range(1, NMETA) if i not in (CHEST_OPEN, CHEST_SHUT) + DOORS]
        for row in keys:
            for key in row:
                if key != "chest" and key not in ids:
                    if not free:
                        raise ValueError("map %d: more than %d metatiles" % (k, NMETA - 5))
                    ids[key] = free.pop(0)
        layout = bytes(CHEST_SHUT if key == "chest" else ids[key] for row in keys for key in row)
        mt = [((0, 0, 0, 0), (0, 0))] * NMETA
        for key, i in ids.items():
            mt[i] = key
        if chest_key:
            mt[CHEST_SHUT] = chest_key
            mt[CHEST_OPEN] = open_key or chest_key
        # 8x8 tiles (tile 0 blank), flips deduplicated
        tiles = [bytes(32)]
        seen = {flip(((0,) * 8,) * 8, 0, 0): (0, 0, 0)}
        warn = set()

        def word(e):
            if not e:
                return 0
            t = (e & 0x3FF) - 0x200
            px = flip(tile_px(gfx, t), e >> 10 & 1, e >> 11 & 1)
            if px not in seen:
                n = len(tiles)
                tiles.append(snes_4bpp(px))
                for hf in (0, 1):
                    for vf in (0, 1):
                        seen.setdefault(flip(px, hf, vf), (n, hf, vf))
            n, hf, vf = seen[px]
            p = e >> 12
            if not 1 <= p <= 7:
                warn.add(p)
                p = 1
            return n | p << 10 | hf << 14 | vf << 15

        form = [[0] * NMETA for _ in range(4)]
        props = []
        for i, (q, pr) in enumerate(mt):
            for j in range(4):
                form[j][i] = word(q[j])
            props += pr
        if len(tiles) > 384:
            raise ValueError("map %d: %d tiles" % (k, len(tiles)))
        tset = b"".join(struct.pack("<%dH" % NMETA, *f) for f in form) + bytes(props)
        tset += b"".join(struct.pack("<16H", *pal[r]) for r in range(1, 8))
        a = MAPT + 28 * k
        ep = rom.u32(a + 8) - 0x08000000
        nexit = max([i for i, _, _ in exit_cells], default=-1) + 1
        exits = [(rom.u16(ep + 12 * i), rom.g[ep + 12 * i + 2], rom.g[ep + 12 * i + 3],
                  rom.g[ep + 12 * i + 4]) for i in range(nexit)]
        return dict(k=k, w=w, h=h, gfx=b"".join(tiles), tset=tset, layout=layout,
                    nmeta=len(ids), ntiles=len(tiles), warn=warn, chests=m["chests"],
                    crop=(x0, y0), chest_cells=chest_cells, exit_cells=exit_cells,
                    exits=exits)


# GBA maps outside the new areas that exits lead to: SNES map (overworld
# half), x, y. 423 is the GBA's copy of Mt. Ordeals' entryway (SNES $84).
# TODO A5: the Cave of Trials door on SNES $84 (position to place).
OUTSIDE = {423: (0x84, 13, 11)}
DIRS = {0: 0, 1: 1, 2: 2, 3: 3, 4: 2}


def triggers(c, conv_maps, snes_id, report):
    """SNES trigger records: chests first (x, y, $FE, flags, item), then
    exits (x, y, dest, dir << 6 | x, y)."""
    from gba_data import NEW_ITEM_FIRST, NEW_ITEM_SHIFT
    out, nchest = [], 0
    for ci in sorted(c["chest_cells"]):
        if ci >= len(c["chests"]):
            continue
        x, y = c["chest_cells"][ci]
        ch = c["chests"][ci]
        if ch["item"] == 0xFFFF:
            gil = ch["gil"]
            b4 = 0x80 | min(gil // 1000, 0x7F) if gil >= 1000 else min(gil // 10, 0x7F)
            out += [x, y, 0xFE, 0x00, b4]
        else:
            it = ch["item"] + NEW_ITEM_SHIFT if ch["item"] >= NEW_ITEM_FIRST else ch["item"]
            out += [x, y, 0xFE, 0x80 | (it >> 8 & 1) << 5, it & 0xFF]
        nchest += 1
    for xi, x, y in c["exit_cells"]:
        d, ex, ey, face = c["exits"][xi]
        if d in snes_id:
            x0, y0 = conv_maps[d]["crop"]
            dest, ex, ey = snes_id[d] & 0xFF, ex - x0, ey - y0
        elif d in OUTSIDE:
            dest, ex, ey = OUTSIDE[d]
        else:
            report.append("map %d: exit %d to GBA map %d skipped" % (c["k"], xi, d))
            continue
        out += [x, y, dest, DIRS.get(face, 2) << 6 | (ex & 0x3F), ey]
    return out, nchest


def snes_triggers(root, mid):
    """The vanilla trigger records (x, y, ...) of SNES map mid."""
    path = root + "/field/data/map_triggers%d_jp.asm" % (1 if mid < 256 else 2)
    src = open(path).read()
    m = re.search(r"MapTriggers%d_%04x:\n((?:\s+\.byte[^\n]*\n)+)" % (1 if mid < 256 else 2, mid & 0xFF), src)
    if not m:
        return []
    b = bytes(int(x, 16) for x in re.findall(r"\$([0-9a-fA-F]{2})", m.group(1)))
    return [b[i:i + 5] for i in range(0, len(b) - 4, 5)]


def rep_layout(c, dx, dy):
    """A converted GBA map's layout in the SNES frame."""
    x0, y0 = c["crop"]
    W = min(64, max(32, c["w"] + x0 - dx))
    H = min(64, max(32, c["h"] + y0 - dy))
    lay = bytearray(W * H)
    for y in range(H):
        for x in range(W):
            gx, gy = x + dx - x0, y + dy - y0
            if 0 <= gx < c["w"] and 0 <= gy < c["h"]:
                lay[y * W + x] = c["layout"][gy * c["w"] + gx]
    return W, H, bytes(lay)


def rip_table(path):
    s = open(path).read()
    return bytes(int(x, 16) for x in re.findall(r"\$([0-9a-fA-F]{2})", s[s.index(".byte"):]))


def encounters(rom, root, conv_maps, snes_id):
    """SubBattleRate9 / SubBattleGrp9 (512, by 9-bit map id) and
    SubBattles9 / SubBattlesHi9 (groups x 8 slots): the vanilla tables plus
    one group per new map (its GBA encounter list: the first record).
    Hi: 1 = formation 512 + n (FLD_B10)."""
    rate = bytearray(rip_table(root + "/field/data/sub_battle_rate.asm")[:512])
    grp = bytearray(rip_table(root + "/field/data/sub_battle_grp.asm")[:512])
    groups = rip_table(root + "/field/data/sub_battles.asm")[:80 * 8]
    lo, hi = bytearray(groups), bytearray(len(groups))
    seen = {}
    for k, mid in snes_id.items():
        p = rom.u32(MAPT + 28 * k + 24)
        if not p:
            rate[mid] = 0
            continue
        p -= 0x08000000
        forms = tuple(rom.u16(p + 2 * j) for j in range(8))
        if forms not in seen:
            assert all(f >= 256 for f in forms), (k, forms)   # half 1 maps
            seen[forms] = len(lo) // 8
            lo += bytes(f & 0xFF for f in forms)
            hi += bytes(1 if f >= 512 else 0 for f in forms)
        rate[mid] = rom.u16(p + 16)
        grp[mid] = seen[forms]
    assert len(lo) // 8 <= 256
    out = []
    for name, data in (("SubBattleRate9", rate), ("SubBattleGrp9", grp),
                       ("SubBattles9", lo), ("SubBattlesHi9", hi)):
        out.append("%s:" % name)
        for j in range(0, len(data), 16):
            out.append("        .byte   " + ",".join("$%02x" % v for v in data[j:j + 16]))
    return out


def rip_bytes(path, label):
    s = open(path).read()
    s = s[s.index(label + ":"):]
    return s


def map_prop(path, mid):
    s = open(path).read()
    s = s[s.index("MapProp:") if "MapProp:" in s else 0:]
    b = bytes(int(x, 16) for x in re.findall(r"\$([0-9a-fA-F]{2})", s[s.index(".byte"):]))
    return b[13 * mid:13 * mid + 13]


def empty_npc_list(path):
    s = open(path).read()
    for m in re.finditer(r"NPCProp_(01[0-9a-f]{2}):\s*\n\s*\.byte\s+\$00\s*\n", s):
        return int(m.group(1), 16) & 0xFF
    raise ValueError("no empty NPC list in the underground half")


class Packer:
    """Blobs into banks $C1+ (each blob inside one bank), deduplicated."""

    def __init__(self):
        self.banks = [[]]
        self.used = [0]
        self.labels = {}

    def add(self, kind, data):
        h = hashlib.sha1(data).hexdigest()[:12]
        if h in self.labels:
            return self.labels[h]
        if self.used[-1] + len(data) > BANK_SIZE:
            self.banks.append([])
            self.used.append(0)
        label = "F9%s_%s" % (kind, h)
        self.banks[-1].append((label, data))
        self.used[-1] += len(data)
        self.labels[h] = label
        return label


def main():
    gba, outdir = sys.argv[1], sys.argv[2]
    rom = Rom(open(gba, "rb").read())
    conv = Converter(rom)
    packer = Packer()
    packer_text = Packer()
    root = __file__.rsplit("/", 2)[0]
    mprop = root + "/field/data/map_prop_jp.asm"
    npc_list = empty_npc_list(root + "/field/data/npc_prop_jp.asm")
    props, exts, report, skipped = [], [], [], []
    treasure = TREASURE_BASE
    import gba_events as ev
    conv_maps = {}
    for i, (k, tmpl) in enumerate(NEW_MAPS):
        over = dict(ev.MAP_PROPS.get(k, {}))
        for x, y, _ in ev.MAP_TILES.get(k, []):
            over.setdefault((x, y), (0x03, 0x80))      # event tile: trigger
        try:
            conv_maps[k] = conv.convert(k, over)
        except ValueError as e:       # too many metatiles or tiles: later
            skipped.append(str(e))
    snes_id = {k: FIRST_ID + i for i, (k, _) in enumerate(NEW_MAPS) if k in conv_maps}
    # map dialogue: the GBA strings each map's events show (EF n)
    map_strings = {}

    def string_index(gmap, sid):
        lst = map_strings.setdefault(gmap, [])
        if sid not in lst:
            lst.append(sid)
        return lst.index(sid)
    ev_bytes = ev.compile_events(string_index)
    ev_names = sorted(ev_bytes)
    ev_index = {n: i for i, n in enumerate(ev_names)}
    tr_names = sorted(ev.TRIGGERS)
    tr_index = {n: i for i, n in enumerate(tr_names)}
    for i, (k, tmpl) in enumerate(NEW_MAPS):
        mid = FIRST_ID + i
        assert mid & 0xFF < 0xFB
        c = conv_maps.get(k)
        if c is None:
            props.append(None)
            exts.append(None)
            continue
        trig, nchest = triggers(c, conv_maps, snes_id, report)
        for x, y, tname in ev.MAP_TILES.get(k, []):
            x0, y0 = c["crop"]
            trig += [x - x0, y - y0, 0xFF, tr_index[tname], 0]
        entry = tr_index[ev.MAP_ENTRY[k]] + 1 if k in ev.MAP_ENTRY else 0
        if treasure + nchest > 0x100:
            report.append("map %d: no treasure flags left, chests dropped" % k)
            trig = trig[5 * nchest:]
            nchest = 0
        g = packer.add("Gfx", c["gfx"])
        t = packer.add("Set", c["tset"])
        lay = packer.add("Lay", c["layout"])
        tr = packer.add("Trg", bytes(trig) or b"\0")
        p = bytearray(map_prop(mprop, tmpl))
        p[1] = 1                   # BG1 layout: the new map's (DecodeSub9)
        p[2] = 1                   # tileset id: one without animations
        p[3] = npc_list            # A4 adds the NPCs
        p[4] = 0x80                # outside: metatile 0, impassable
        p[8] = 0                   # BG2: empty
        p[9] = 0
        p[10] = 0
        if (k, tmpl) in COT:
            title = 128 + 2 + (k - 425) if k >= 425 else 0   # B1-B8
        else:
            title = 128                                      # Lunar Ruins
        p[11] = 0x00 if title else 0x80   # title from MapExt9 +23
        p[12] = treasure & 0xFF
        treasure += nchest
        props.append(bytes(p))
        half = 0 if (k, tmpl) in COT else 1
        exts.append((c["w"], c["h"], g, len(c["gfx"]), t, lay, nchest, tr, len(trig), half,
                     entry, k, title))
        report.append("%03x gba %d: %dx%d, %d metatiles, %d tiles, %d chests, %d triggers%s" % (
            mid, k, c["w"], c["h"], c["nmeta"], c["ntiles"], nchest, len(trig) // 5,
            ", palette rows %s used as 1" % sorted(c["warn"]) if c["warn"] else ""))
    report.append("treasure flags used: $%02x-$%02x" % (TREASURE_BASE, treasure - 1))
    # G2: vanilla maps drawn with their GBA maps
    rep_index, rep_lines = bytearray(512), ["RepExt9:"]
    for n, (mid, gk, dx, dy) in enumerate(REP_MAPS):
        over = {}
        for r in snes_triggers(root, mid):
            if r[2] != 0xFE:                  # exits and events (not chests)
                over[(r[0] + dx, r[1] + dy)] = (0x03, 0x80)
        c = conv.convert(gk, over)
        W, H, lay = rep_layout(c, dx, dy)
        g = packer.add("Gfx", c["gfx"])
        t = packer.add("Set", c["tset"])
        la = packer.add("Lay", lay)
        rep_index[mid] = n + 1
        rep_lines += ["        .byte   %d,%d" % (W, H), "        .faraddr %s" % g,
                      "        .word   $%04x" % len(c["gfx"]), "        .faraddr %s" % t,
                      "        .faraddr %s" % la, "        .res    19"]
        report.append("SNES %03x <- GBA %d (+%d,+%d): %dx%d, %d metatiles, %d tiles" % (
            mid, gk, dx, dy, W, H, c["nmeta"], c["ntiles"]))
    lines = ["; generated by tools/gba_field.py from the GBA ROM: do not edit", ""]
    for n, bank in enumerate(packer.banks):
        lines.append('.segment "ex_map%d"' % n)
        for label, data in bank:
            lines.append("%s:" % label)
            for j in range(0, len(data), 16):
                lines.append("        .byte   " + ",".join("$%02x" % v for v in data[j:j + 16]))
    lines += ['', '.segment "ex_field"', "", "F9_COUNT = %d" % len(NEW_MAPS), "", "MapProp9:"]
    for p in props:
        if p is None:                 # skipped map: an empty record
            p = bytes(13)
        lines.append("        .byte   " + ",".join("$%02x" % v for v in p))
    lines.append("")
    lines.append("")
    lines += encounters(rom, root, conv_maps, snes_id)
    lines.append("")
    lines.append("; 32 bytes: w, h, graphics (24-bit), its size, tile set, layout,")
    lines.append("; treasures, 0, 0, triggers (24-bit), their size, exit half,")
    lines.append("; entry trigger script + 1, title (FldMapTitleTbl, 0: none), 0 x 8")
    lines.append("MapExt9:")
    for e in exts:
        if e is None:
            lines.append("        .res    32")
            continue
        w, h, g, gs, t, lay, tc, tr, tl, half, entry, gk, title = e
        lines.append("        .byte   %d,%d" % (w, h))
        lines.append("        .faraddr %s" % g)
        lines.append("        .word   $%04x" % gs)
        lines.append("        .faraddr %s" % t)
        lines.append("        .faraddr %s" % lay)
        lines.append("        .byte   %d,0,0" % tc)
        lines.append("        .faraddr %s" % tr)
        lines.append("        .word   $%04x" % tl)
        lines.append("        .byte   %d,%d,%d,0,0,0,0,0,0,0,0" % (half, entry, title))
    lines.append("MapRep9:")
    for j in range(0, 512, 16):
        lines.append("        .byte   " + ",".join("$%02x" % v for v in rep_index[j:j + 16]))
    lines += rep_lines
    lines += ["", "; extended events and trigger scripts (tools/gba_events.py)", "EvtPtr9:"]
    lines += ["        .faraddr F9Evt_%s" % n for n in ev_names]
    lines.append("ExtTrig9Ptrs:")
    lines += ["        .faraddr F9Trg_%s" % n for n in tr_names]
    for n in ev_names:
        lines.append("F9Evt_%s:" % n)
        lines.append("        .byte   " + ",".join("$%02x" % v for v in ev_bytes[n]))
    for n in tr_names:
        lines.append("F9Trg_%s:" % n)
        lines.append("        .byte   " + ",".join("$%02x" % v for v in ev.trigger_bytes(n, ev_index)))
    # each new map's dialogue table (EF n): 24-bit pointers to GBA strings
    import gba_text
    from gba_dlg import END, put
    ptrs = gba_text.strings(rom.g)
    lines.append("DlgPtrMap9:")
    tables = []
    for k, tmpl in NEW_MAPS:
        lst = map_strings.get(k, [])
        if not lst:
            lines.append("        .faraddr F9DlgNone")
            continue
        lines.append("        .faraddr F9Dlg_%d" % k)
        tables.append("F9Dlg_%d:" % k)
        for sid in lst:
            b = bytearray()
            for code in gba_text.codes(rom.g, ptrs[sid], END):
                put(b, code)
            b.append(END)
            tables.append("        .faraddr %s" % packer_text.add("Txt", bytes(b)))
    lines += tables
    lines.append("F9DlgNone:")
    lines.append("        .faraddr F9DlgNone")
    lines.append(".export EvtPtr9, ExtTrig9Ptrs, DlgPtrMap9")
    # strings (GBA text: build output only), in ex_field after the tables
    for n, bank in enumerate(packer_text.banks):
        for label, data in bank:
            lines.append("%s:" % label)
            for j in range(0, len(data), 16):
                lines.append("        .byte   " + ",".join("$%02x" % v for v in data[j:j + 16]))
    open(outdir + "/field9.asm", "w").write("\n".join(lines) + "\n")
    print("\n".join(report))
    print("skipped: " + ("; ".join(skipped) or "none"))
    print("%d maps, %d banks (%s)" % (len(NEW_MAPS), len(packer.banks),
                                     ", ".join("$%04x" % u for u in packer.used)))


if __name__ == "__main__":
    main()
