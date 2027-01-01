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
import os
import re
import heapq
import struct
import sys
from collections import Counter, defaultdict

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from gba_tose import decompress  # noqa: E402
import lzss9  # noqa: E402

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
# G2 doors (ex/field9.asm IsDoor9): pair i is closed $70+i, open $6F-i
DOOR_IDS, DOOR_OPEN = (0x70, 0x71, 0x72, 0x73), (0x6F, 0x6E, 0x6D, 0x6C)
# G2 secret blocks with Advance's open picture: the SNES opens a 2 x 2 block
# of metatiles $60-$63 with event command $D5 (they become $64-$67); where
# Advance opens the same spot with map patches (GBA op 6E: x, y, layer,
# w, h, source) starting at the block's corner, $64-$67 take the patched
# picture (else the closed one again). The GBA map's own script's patches
# of up to 2 x 2 are taken (Converter.secret_patches: 17 blocks on 15
# maps, the Baron Castle hall's stone door among them); patches from story
# scenes, whose map is not recorded, are listed here: SNES map: [(GBA map,
# x, y, layer, w, h, source)]. The Baron Castle courtyard's inner and outer
# gates (GBA scripts 144, 145).
SECRET_PATCH = {0x024: [(5, 17, 18, 1, 2, 2, 8), (5, 17, 29, 1, 2, 2, 8)],
                0x018: [(158, 13, 2, 1, 2, 2, 696)], 0x01A: [(160, 21, 2, 1, 2, 2, 712)]}      # (618, 647)
# things Advance draws as an object on a vanilla map's wall: GBA map: (x, y, its
# object's picture). The dwarves' castle: the developers' sign (script 232);
# read by ex/field9.asm Sign9
SIGN = {236: (5, 15, 0xEA)}
SECRET = 0x60            # event $D5: block $60-$63 becomes $64-$67
SYNTH_R = 7              # G2: cells around a room the GBA leaves out that are
                         # drawn from the SNES layout (Converter.compose)
NMETA = 256              # metatiles per map (ex/field9.asm: FORM9, PROP9)

# (GBA map, template SNES map for the properties)
COT = [(m, 0x085) for m in range(424, 433)]                 # Cave of Trials
LR = [(422, 0x167)] + [(m, 0x167) for m in range(351, 422)]  # Lunar Ruins
# the Lunar Ruins' side rooms (reached by normal exits from pool floors)
SIDE = [(m, 0x167) for m in (454, 455, 469, 470, 471, 472, 491, 492, 493, 494, 475)]
# three places as Advance has them once the Giant has fallen, with its own scripts
# (ex/field9.asm Reroute9 takes the party there): the Hall of Prayers with those who
# wait (SNES $17 / $DA), the foot of Mt. Ordeals ($84) as the path opens, and with it
HALL = [(110, 0x017), (111, 0x084), (423, 0x084)]
# the Lunar Ruins' random floors: pools 0-9 (docs/notes/lunar_ruins.md),
# all behind one virtual id (VIRT_ID): F9_IDX = N_REAL + the floor's index
POOLS = 0x0EBE14
POOL_MAPS = [433, 434, 435, 436, 437, 439, 440, 443, 444, 445, 446, 447, 448, 449, 450,
             451, 441, 452, 438, 453, 459, 458, 442, 457, 456, 477, 476, 466, 480, 465,
             473, 460, 468, 481, 461, 464, 463, 474, 495, 490, 462, 483, 467, 489, 479,
             482, 478]
N_REAL = len(COT) + len(LR) + len(SIDE) + len(HALL)
VIRT_ID = FIRST_ID + N_REAL
NEW_MAPS = COT + LR + SIDE + HALL + [(m, 0x167) for m in POOL_MAPS]
RUN_CHESTS = 256         # per-run chest flags of the pool floors (EXT9, ex/field9.asm)
# floor plans: 24-byte records (docs/notes/lunar_ruins.md section 3)
PLAN_MAIN, PLAN_CECIL = 0x0EBE44, 0x0EC054
CECIL_MAPS = (362, 363, 364)

# G2: vanilla sub-maps drawn with their GBA map: (SNES id, GBA map, dx, dy),
# GBA cell (gx, gy) at SNES (gx - dx, gy - dy) (docs/gba_graphics_plan.md)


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


def load_anims(rom, ts):
    """Tile animations of a GBA tile set (descriptor +8): a list of
    records, each a list of frames (transfers, duration); a transfer is
    (tiles, graphics resource, source tile, destination tile). A frame: its
    duration, 8-byte transfers (resource, source, destination, tiles), then 0
    (another frame) or 3 (the last). (Until 2026-12-23 the duration was taken
    for the tiles and the tiles for the duration: the water at half its speed
    or less, the falls 12 of their 80 tiles.)"""
    d = rom.u32(TSDESC + 4 * ts) - 0x08000000
    lst = rom.u32(d + 8)
    out = []
    if not lst:
        return out
    lst -= 0x08000000
    while True:
        q = rom.u32(lst)
        lst += 4
        if not q:
            break
        p, frames = q - 0x08000000, []
        while len(frames) < 32:
            dur, tr = rom.u16(p), []
            p += 2
            while rom.u16(p) >= 0x100:
                tr.append((rom.u16(p + 6), rom.u16(p), rom.u16(p + 2), rom.u16(p + 4)))
                p += 8
            flag = rom.u16(p)
            p += 2
            assert dur % 2 == 0 and flag in (0, 3), (ts, dur, flag)
            frames.append((tr, dur))
            if flag == 3:
                break
        out.append(frames)
    return out


def load_lights(rom, ts):
    """Palette animations of a GBA tile set (descriptor +12; the towers' two
    sets, 15 and 16): a list of records, each a list of frames ([(entry of
    the palette memory, colours)], duration). A record: 1, its frames'
    duration, their address; $FF: the end. A frame: (resource, source colour,
    entry, colours), then 0 (another frame) or 3 (the last)."""
    d = rom.u32(TSDESC + 4 * ts) - 0x08000000
    lst, out = rom.u32(d + 12), []
    if not lst:
        return out
    lst -= 0x08000000
    while rom.g[lst] != 0xFF:
        dur, p, frames = rom.g[lst + 3], rom.u32(lst + 4) - 0x08000000, []
        lst += 8
        assert dur % 2 == 0
        while True:
            tr = []
            while rom.u16(p) >= 0x100:
                res, src, dst, n = (rom.u16(p + 2 * i) for i in range(4))
                tr.append((dst, [rom.u16(rom.res(res) + 2 * (src + i)) for i in range(n)]))
                p += 8
            flag = rom.u16(p)
            p += 2
            frames.append((tr, dur))
            if flag == 3:
                break
        out.append(frames)
    return out


# Scene maps the SNES has larger than Advance: (GBA map, its cell at 0, 0, the
# cells outside it: "edge" the nearest of its own, "tile" the map again,
# "most" its commonest, or one (A, B) for the whole map), 32 x 32, no exits
WIDE = {
    1052: (52, -8, -8, "edge"),             # the forest after Titan
    1069: (69, 0, 1, "most"),               # the camp in the Waterway, night
    1100: (100, 0, 0, "tile"),              # the beach of Mysidia
    1066: (66, None, None, (0, 159)),       # the way down the waterfall
    1204: (204, None, None, (0, 0)),        # the fall from the crystal room: black
}


def load_map(rom, k):
    if k in WIDE:
        k0, dx, dy, how = WIDE[k]
        m = dict(load_map(rom, k0))
        w, h = m["w"], m["h"]
        most = [Counter(v for row in L for v in row).most_common(1)[0][0] for L in m["layers"]]

        def cell(n, x, y):
            if isinstance(how, tuple):
                return how[n]
            x, y = x + dx, y + dy
            if not (0 <= x < w and 0 <= y < h):
                if how == "most":
                    return most[n]
                x, y = (x % w, y % h) if how == "tile" else (min(max(x, 0), w - 1), min(max(y, 0), h - 1))
            return m["layers"][n][y][x]
        layers = [[[cell(n, x, y) for x in range(32)] for y in range(32)] for n in (0, 1)]
        zero = [[0] * 32 for _ in range(32)]
        m.update(w=32, h=32, layers=layers, planes=[zero, [q[:] for q in zero]], chests=[], exits=[])
        return m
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
    attr = rom.dec(at) if at not in (0, 0xFFFF) and rom.res(at) else b""      # (0: a scene's, 52)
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
    # exits (12 bytes): u16 map, x, y, facing, pad, u16 location name, u16
    # door, u16 0; door: 0 none, else layer << 8 | the open door's metatile,
    # which the GBA puts on that layer's cell when the party steps in
    exits = []
    ep = rom.u32(a + 8)
    if ep:
        ep -= 0x08000000
        n = max([p - 0x40 for P in planes for row in P for p in row if 0x40 <= p < 0x80],
                default=-1) + 1
        for i in range(n):
            exits.append(dict(map=rom.u16(ep + 12 * i), door=rom.u16(ep + 12 * i + 8)))
    return dict(ts=ts, w=w, h=h, layers=layers, planes=planes, chests=chests, flags=flags,
                exits=exits)


# quad entries: a GBA tile word (tile | flips | palette << 12), 0, PRIO | word
# (a layer B tile: SNES priority, over the sprites), or (word A, word B): a
# layer B tile with transparent pixels over a layer A tile, composited.
PRIO = 0x10000

# A cell's property byte 0, bit 7: no wandering townsman steps on it
# (field/npc.asm _00bfe3 compares it with that of the cell he is on). The SNES
# has the bit in that comparison and in none of its tiles; the player's checks
# do not read it. Until 2026-12-22 one could stand behind the wall in the door
# of Baron's inn, not to be seen, and nobody could leave.
NO_WANDER = 0x80


def covered(q):
    """a cell whose picture is all over the sprites"""
    return all(not isinstance(e, tuple) and e & PRIO for e in q)



def make_quads(m, meta, gfx, legacy=False):
    """(layer A cell, layer B cell) -> 4 quad entries. Advance draws layer B
    over layer A and over the sprites (the Baron throne room's pillar tops
    and door wall are layer B): B where it has pixels, with the SNES priority
    bit, composited with A where B is partly transparent. A map with only one
    layer has no foreground: its tiles as they are."""
    ntiles = len(gfx) // 32
    # flags bit 5: layer A is a floor far below (or a forest, lava) that
    # scrolls at half speed; layer B is the ground, under the sprites (until
    # 2026-12-22 over them, as other maps' B: nobody was to be seen on Mt.
    # Ordeals, in the Land of Summons, in the Waterway's last cave)
    par = m["flags"] & 0x20
    # flags bit 2: layer B is under the sprites (every map of bit 5, and the
    # ship from Fabul, 98: its deck over the sea; until 2026-12-22 the deck
    # hid everybody on it)
    both = m["flags"] & 3 == 3 and not m["flags"] & 4
    # a layer the map does not have is empty, whatever metatile 0 looks like
    # (load_map fills it with 0; tile set 9's is solid: Mist's cave, GBA 46,
    # was one flat colour from w4 to w37)
    has = (m["flags"] & 1, m["flags"] & 2)
    cache = {}

    def info(e):
        t = (e & 0x3FF) - 0x200
        if not e & 0x3FF or t < 0 or t >= ntiles:
            return False, False
        if t not in cache:
            b = gfx[t * 32:t * 32 + 32]
            cache[t] = (any(b), all(x & 0x0F and x & 0xF0 for x in b))
        return cache[t]

    def quads(a, b):
        out = []
        for i in range(4):
            ea, eb = meta[a][i], meta[b][i]
            oa = info(ea)[0] and has[0]
            ob, full = info(eb) if has[1] else (False, False)
            if legacy and not par:              # too many metatiles: A over B
                out.append(ea if oa else eb if ob else 0)
            elif ob and both:
                out.append(eb | PRIO if full or not oa else (ea, eb))
            elif ob:
                out.append((ea, eb) if oa and not full and not par else eb)
            elif oa and not par:
                out.append(ea)
            else:
                out.append(0)
        return tuple(out)

    def split(a, b):
        """G2 layers apart: (layer A's quads for SNES BG2, below the
        sprites; layer B's for BG1, with the priority bit where it has
        pixels, as in quads)."""
        qa = tuple(meta[a][i] if has[0] and info(meta[a][i])[0] else 0 for i in range(4))
        qb = tuple((meta[b][i] | PRIO if both else meta[b][i]) if has[1] and info(meta[b][i])[0] else 0
                   for i in range(4))
        return qa, qb
    quads.split = split
    return quads


def quad_words(q):
    """The GBA tile words of a quad entry (for the animation slots)."""
    if isinstance(q, tuple):
        return [w for w in q if w]
    return [q & 0xFFFF] if q else []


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


def patch_src(v):
    """GBA op 6E's source: three fixed blocks, else 0x0D2DB4 + v (0x033BA0)."""
    return {0x2DC: 0x259DB4, 0x2DD: 0x259E50, 0x2DE: 0x259EEC}.get(v, 0x0D2DB4 + v)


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


# GBA attribute values (a survey of every map's planes):
#   plane 1 (lower): 0 floor, 1 wall, 2 stair bottom, 5 stair to the upper
#     level, $12 doorway/gate, $20+i chest i, $40+i exit i
#   plane 2 (upper): 0 nothing (no upper floor), 1 upper wall, 3 stair top,
#     4 opening under a walkway, $10/$11/$12 upper floor, chests/exits
# plane 1: only 1 is a wall. 4/5 bridges, 6 a floor that hurts, $10-$12 ones
# with a part over the party, $13 a passage hidden by the wall over it (all
# walkable on the SNES too: 1077 cells of 1080; until 2026-12-22 6, $10, $11
# and $13 were shut: the lava of $145-$147, the lunar maps' hidden ways)
LOWER_OK = set(range(0x20)) - {1}
UPPER_OK = {3, 4, 0x10, 0x11, 0x12}


# ground that hurts: Advance has a list of maps (0x804dc40: four, then seven), on
# them the metatile 125 of one layer (0 or 1 of load_map's). Until 2026-12-28 the
# four new maps' did not.
HOT_TILE = 125
HOT = {283: 1, 284: 1, 285: 1, 457: 1, 277: 0, 278: 0, 279: 0, 280: 0, 389: 0, 449: 0, 460: 0}


def hot_cell(k, m, gx, gy):
    return k in HOT and m["layers"][HOT[k]][gy][gx] == HOT_TILE


def cell_props(p1, p2, enc=False):
    """SNES tile properties (2 bytes) from the GBA attribute planes."""
    ok1 = p1 in LOWER_OK or p1 >= 0x20
    ok2 = p2 in UPPER_OK or p2 >= 0x20
    chest = 0x20 <= p1 < 0x40 or 0x20 <= p2 < 0x40
    if chest:
        return (0, 0x80)           # impassable trigger, like vanilla chests
    bits = (1 if ok1 else 0) | (2 if ok2 else 0)
    if p1 in (2, 5) or p2 == 3:
        bits = 3                   # stairs: change level here
    if 0x40 <= p1 < 0x80 or 0x40 <= p2 < 0x80:
        return (bits or 3, 0x80)   # an exit: trigger
    # passable on both levels: bits 0+1 (either level). The SNES bridge bit
    # would hide the player under the tile on the lower level, so it is
    # left for real crossings (TODO: detect them).
    return (bits, 0x40 if enc and bits else 0)


# The SNES's maps whose picture went on where Advance's ends, in the lines only the SNES's
# screen shows (40 above Advance's, 24 below): black bands there until 2026-12-31. None: the
# first or last row goes on (water, rock, stairs); or the rows above it, upwards, of the map's
# own metatiles: the caves' plain rock, the airship's deck with its three barrels.
ROCK = [[11] * 40] * 3
DECK = [[44, a, 15, 2, 15, 2, 15, 2, 15, b, 45] for a, b in ((40, 41), (42, 43), (40, 41))]
GOES_ON = {0x071: None, 0x073: None, 0x076: None, 0x07E: None, 0x172: None, 0x0C3: DECK,
           **dict.fromkeys((0x08D, 0x08E, 0x090, 0x092, 0x0A1, 0x14C, 0x14D, 0x157), ROCK)}


def far_keys(m, quads, w, h):
    """Layer A of a map with flags bit 5, in the GBA's own cells (it scrolls at
    half speed: ex/par9.asm Bg2Split9), as the w x h metatile keys of BG2."""
    A = [r[:] for r in m["layers"][0]]
    # The SNES's screen begins 40 lines higher: near a map's top edge it shows what lies above
    # the picture's first line, that is its last rows (32 around). Nobody sees those at the
    # bottom (half speed: row 26 at the most), Advance never shows them: until 2026-12-31 there
    # was ground over the sky (Mt. Hobs, Mt. Ordeals, Kain in the ending) and loose pieces.
    if A[0][:3] == [224, 225, 226]:             # a sky: its clouds (two rows) go on
        above = [A[y & 1] for y in range(32)]
    else:
        above = [[0] * m["w"] for _ in range(32)]
        if m["w"] > 23 and A[0][10] == A[0][13] == A[0][23] == 210:     # Antlion's way: three trunks, two rivers
            for y, cells in ((31, {5: 217, 15: 209, 18: 219}), (30, {5: 219, 8: 209, 17: 217, 21: 209}), (29, {4: 217, 17: 219})):
                for x, v in {10: 210, 13: 210, 23: 210, **cells}.items():
                    above[y][x] = v
    A += [[0] * m["w"] for _ in range(32 - len(A))]
    A[27:32] = above[27:]
    return [(quads.split(A[y][x], 0)[0] if y < len(A) and x < m["w"] else (0, 0, 0, 0), (0, 0))
            for y in range(h) for x in range(w)]


def par_bytes(par, fill=0):
    """(ox, oy) -> ox, $40 + oy; fill, 0: BG2 scrolls with BG1, and is this
    metatile outside the map (a room's sky)"""
    return (par[0] & 0xFF, 0x40 + par[1]) if par else (fill, 0)


def walk_levels(m, seeds, arrive=False, moves=()):
    """A map of two levels (flags bit 3): Advance keeps the party's level;
    plane 1 is what stops it on level 1, plane 2 on level 2 (1: a wall; 0 and
    the rest: free); a 2 in plane 1 leads to level 2, a 3 in plane 2 back to
    level 1. {(x, y): levels it is walked on, 1 | 2}, from the seeds (map
    cells) and the map's exits. (Read as "0 in plane 2 is a wall" until
    2026-12-22: upper paths were shut, Tellah's in the Underground Waterway,
    and the walls beside them open.)"""
    from collections import deque
    P1, P2 = m["planes"]
    A, B = m["layers"]
    w, h = m["w"], m["h"]
    seen, q = set(), deque()
    fill = Counter((A[y][x], B[y][x]) for y in range(h) for x in range(w)
                   if x in (0, w - 1) or y in (0, h - 1)).most_common(1)[0][0]

    def enter(x, y, lv, start=False):
        if not (0 <= x < w and 0 <= y < h):
            return
        a, b = P1[y][x], P2[y][x]
        if (a == 1 if lv == 1 else b == 1) or 0x20 <= a < 0x40 or 0x20 <= b < 0x40:
            return
        if arrive and not start and b < 0x10 and (A[y][x], B[y][x]) == fill:    # (round the map: nothing there)
            return
        if lv == 1 and a == 2:
            lv = 2
        elif lv == 2 and b == 3:
            lv = 1
        if (x, y, lv) not in seen:
            seen.add((x, y, lv))
            if (x, y) not in swept:
                q.append((x, y, lv))
    swept = {c for c, _ in moves}               # (from there the script takes him on)
    first = set()
    for x, y in seeds:
        if not (0 <= x < w and 0 <= y < h):
            continue
        near = [(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) if 0 <= x + dx < w and 0 <= y + dy < h]
        if arrive and P1[y][x] == 1 and any(P1[b][a] != 1 for a, b in near):
            first.add((x, y))                   # a scene puts him on a wall: he steps
            for a, b in near:                   # off it on level 1 (Edge's castle)
                enter(a, b, 1)
        else:
            enter(x, y, 2 if P1[y][x] == 1 else 1, True)
    for (x, y), steps in moves:                 # a script takes him on, walls or not
        lv = 2 if P1[y][x] in (1, 2) else 1
        for dx, dy in steps:
            x, y = x + dx, y + dy
            if 0 <= x < w and 0 <= y < h:
                lv = 2 if P1[y][x] == 2 else 1 if P2[y][x] == 3 else lv
        if 0 <= x < w and 0 <= y < h:           # (down a waterfall from a 2: on level 2
            enter(x, y, 2 if P1[y][x] == 1 or lv == 2 and P2[y][x] >= 0x10 else 1)      # where there is
                                                # an upper floor, else on 1: seen on Advance)
    for y in range(h):
        for x in range(w):
            if 0x40 <= P1[y][x] < 0x80:
                enter(x, y, 1)
            if 0x40 <= P2[y][x] < 0x80:
                enter(x, y, 2)
    while q:
        x, y, lv = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            enter(x + dx, y + dy, lv)
    out = {}
    for x, y, lv in seen:
        out[(x, y)] = out.get((x, y), 0) | (3 if P1[y][x] == 2 or P2[y][x] == 3 else lv)
    for c in first:
        out[c] = out.get(c, 0) | 1
    for x, y in out if arrive else ():          # the stairs: one stands on 2 upstairs, on 3
        if P1[y][x] == 2 or P2[y][x] == 3:      # downstairs, whichever way he came (vehicle.asm
            out[(x, y)] = (P1[y][x] != 1) | (P2[y][x] != 1) << 1 | (0x10 if P1[y][x] == 2 else 0x20)    # StairLevel9)
    if arrive:                                  # a walkway over a path: he keeps his level
        both = {c for c, b in out.items() if b == 3 and P1[c[1]][c[0]] != 2 and P2[c[1]][c[0]] != 3}
        while both:                             # on it (the SNES's bridge bit)
            run = [both.pop()]
            for x, y in run:
                for c in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if c in both:
                        both.discard(c)
                        run.append(c)
            near = {out.get((x + dx, y + dy), 0) for x, y in run for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))}
            if {1, 2} <= near:
                for c in run:                   # (5: his is the upper way on level 1,
                    out[c] = 5 if P1[c[1]][c[0]] == 5 else 7    # before the front layer: field9.asm Over9)
    return out


def script_walks(rom, k):
    """[(a trigger's cell, the steps its script then walks the leader)] of new map k."""
    import gba_script as gs
    sid = gs.map_script_id(rom.g, k)
    if not sid:
        return []
    ops, out = gs.Script(rom.g, sid).ops, []
    u16 = lambda b, i: b[i] | b[i + 1] << 8  # noqa: E731

    def run(p):                                 # to the end of what runs at once
        while p in ops:
            op, a, p = ops[p]
            yield op, a
            if op in (0xA5, 0x05, 0x1E, 0x1F):
                return
    way = {0: (0, -1), 2: (1, 0), 4: (0, 1), 6: (-1, 0)}
    for op, a, _ in ops.values():
        if op != 0x67:
            continue
        steps = []
        for op2, a2 in run(u16(a, 4)):
            if op2 == 0x41 and u16(a2, 0) == 0x8000 and u16(a2, 4) == 0xFFFF:
                for op3, a3 in run(u16(a2, 2)):
                    if op3 == 0x3B:
                        steps += [way[a3[1] & 6]] * a3[2]
        if steps:
            out.append(((a[0], a[1]), steps))
    return out


def arrivals(rom, _seen={}):
    """{new map: the cells the party comes in at}: the ruins' own way in (exit 0's
    record), the exits of the other new maps, the scripts' warps."""
    if not _seen:
        import gba_events as ev
        for k, _ in NEW_MAPS:
            _seen.setdefault(k, set())
        for k, _ in NEW_MAPS:
            for to, x, y in {e[:3] for e in map_exits(rom, k)[0]}:
                if to in _seen:
                    _seen[to].add((x, y))
        for to, cells in ev.warp_dests().items():
            if to in _seen:
                _seen[to] |= cells
        _seen[474].add((11, 10))
    return _seen


def snes_entrances(root):
    """{SNES map: its trigger cells and the cells other maps' exits lead to}"""
    d, ent = root + "/field/data/", {}
    for n in (1, 2):
        for k, b in asm_blocks(d + "map_triggers%d_jp.asm" % n, "MapTriggers%d" % n).items():
            half = 256 if n == 2 or k >= 256 else 0
            for i in range(0, len(b) - 4, 5):
                ent.setdefault(half | k & 255, set()).add((b[i], b[i + 1]))
                if b[i + 2] < 0xFB:
                    ent.setdefault(half | b[i + 2], set()).add((b[i + 3] & 63, b[i + 4] & 63))
    for n in (1, 2, 3):
        b = bytes(int(x, 16) for x in re.findall(r"\$([0-9a-fA-F]{2})\b", open(d + "world_triggers%d.asm" % n).read()))
        for i in range(0, len(b) - 4, 5):
            for half in (0, 256):
                ent.setdefault(half | b[i + 2], set()).add((b[i + 3] & 63, b[i + 4] & 63))
    return ent


class Converter:
    def __init__(self, rom):
        self.rom = rom
        self.ts_cache = {}
        self.legacy = False         # make_quads: A over B (metatile limit)
        self.legacy_maps = []
        self.shut = {}              # shut_out's: map -> (cells, cells lost)

    def tileset(self, ts):
        if ts not in self.ts_cache:
            self.ts_cache[ts] = load_tileset(self.rom, ts)
        return self.ts_cache[ts]

    def anims(self, ts):
        if ("anim", ts) not in self.ts_cache:
            self.ts_cache[("anim", ts)] = load_anims(self.rom, ts), load_lights(self.rom, ts)
        return self.ts_cache[("anim", ts)]

    def assemble(self, k, keys, chest_key, open_key, gfx, pal, fixed=None, reserve=(),
                 anims=((), ()), extra=()):
        """Metatile ids, 8x8 tiles and the SNES tile set of a grid of cell keys
        ((quads, props), "chest", or an int: a fixed id); fixed: {id: key}
        for those; reserve: more ids no other key gets."""
        # metatile ids
        empty = ((0, 0, 0, 0), (0, 0))
        ids = {empty: 0}
        taken = (CHEST_OPEN, CHEST_SHUT) + DOORS + tuple(reserve) + tuple(fixed or ())
        free = [i for i in range(1, NMETA) if i not in taken]
        for row in list(keys) + [list(extra)]:     # extra: patched cells' keys
            for key in row:
                if key != "chest" and not isinstance(key, int) and key not in ids:
                    if not free:
                        raise ValueError("map %d: more than %d metatiles" % (k, NMETA - len(taken) - 1))
                    ids[key] = free.pop(0)
        layout = bytes(CHEST_SHUT if key == "chest" else key if isinstance(key, int) else ids[key]
                       for row in keys for key in row)
        self.ids = ids
        mt = [((0, 0, 0, 0), (0, 0))] * NMETA
        for key, i in ids.items():
            mt[i] = key
        if getattr(self, "sky", None):
            mt[0] = (self.sky, (0, 0))
        for i, key in (fixed or {}).items():
            mt[i] = key
        if chest_key:
            mt[CHEST_SHUT] = chest_key
            mt[CHEST_OPEN] = open_key or chest_key
        # 8x8 tiles (tile 0 blank), flips deduplicated
        tiles = [bytes(32)]
        seen = {flip(((0,) * 8,) * 8, 0, 0): (0, 0, 0)}
        warn = set()
        # animated tiles (GBA tile set +8): their own slots, in order, for
        # the animations this map uses (a frame's transfer is then one run)
        used = {w & 0x3FF for q, _ in mt for e in q for w in quad_words(e)}
        tile_anims, lights = anims
        recs, slot = [], {}
        for frames in tile_anims:
            dst = sorted({d + i for tr, _ in frames for c, _, _, d in tr for i in range(c)} & used)
            if dst:
                recs.append((frames, set(dst)))
                for g in dst:
                    assert g not in slot, "map %d: tile %03x in two animations" % (k, g)
                    slot[g] = len(tiles)
                    tiles.append(snes_4bpp(tile_px(gfx, g - 0x200)))
        self.anim_out = []
        for frames, dst in recs:
            fr, cur = [], {g: tile_px(gfx, g - 0x200) for g in sorted(dst)}
            for tr, dur in frames:
                for c, res, src, to in tr:
                    rp = self.rom.res(res)
                    for i in range(c):
                        if to + i in cur:
                            cur[to + i] = tile_px(self.rom.g[rp:rp + 32 * (src + c)], src + i)
                fr.append((dur, [(slot[min(dst)] * 16, b"".join(snes_4bpp(px) for px in cur.values()))]))
            self.anim_out.append(fr)
        # its lights: colours (palette row r is Advance's); two copies a frame
        track = {}                          # (row, colour): its colours, one frame after another
        for frames in lights:
            for tr, _ in frames:
                for dst, cs in tr:
                    for i, c in enumerate(cs):
                        track.setdefault(divmod(dst + i, 16), []).append(c)
            for n in range(0, len(frames[0][0]), 2):
                self.anim_out.append([(dur, [(0x8000 | 2 * dst, struct.pack("<%dH" % len(cs), *cs))
                                             for dst, cs in tr[n:n + 2]]) for tr, dur in frames])

        def colour(r, c):
            """what a palette entry shows: its colour, or a light's colours"""
            return tuple(track.get((r, c), ())) or pal[r][c]

        def near(src, c, dst):
            """the entry of row dst nearest to row src's c: a light only for
            the same light, a still colour never by a light"""
            def dist(c1, c2):
                return sum(((c1 >> s & 31) - (c2 >> s & 31)) ** 2 for s in (0, 5, 10))
            j = next((j for j in range(1, 16) if colour(dst, j) == colour(src, c)), None)
            if j is None:
                if (src, c) in track:
                    self.dark_lights = getattr(self, "dark_lights", 0) + 1
                j = min((j for j in range(1, 16) if (dst, j) not in track),
                        key=lambda j: (dist(pal[dst][j], pal[src][c]), j))
            return j

        def row(e):
            return e >> 12 if 1 <= e >> 12 <= 7 else 1

        def to_row(px, src, dst):
            """px's colours from palette row src to row dst: the same colour
            where dst has it, else the nearest."""
            m = {0: 0}
            for c in {c for r in px for c in r} - {0}:
                m[c] = near(src, c, dst)
            return tuple(tuple(m[c] for c in r) for r in px)

        # animated layer B tiles over layer A tiles: each pair gets a tile of
        # its own, refreshed by a companion animation (same frames and
        # durations) with B's frame composited over A, in B's orientation
        anim_comp = {}
        for ri, (frames, dstset) in enumerate(recs):
            pairs = sorted({e for q, _ in mt for e in q if isinstance(e, tuple) and
                            e[1] & 0x3FF in dstset and e[0] & 0x3FF not in slot})
            if not pairs or len(self.anim_out) >= 8:   # ex/field9.asm: 8 timers
                if pairs:
                    self.anim_full = getattr(self, "anim_full", 0) + 1
                continue
            n0 = len(tiles)
            under = []
            for ea, eb in pairs:
                pa = flip(tile_px(gfx, (ea & 0x3FF) - 0x200),
                          (ea ^ eb) >> 10 & 1, (ea ^ eb) >> 11 & 1)
                under.append(to_row(pa, row(ea), row(eb)))
                anim_comp[(ea, eb)] = (len(tiles), row(eb))
                pb = tile_px(gfx, (eb & 0x3FF) - 0x200)
                tiles.append(snes_4bpp(tuple(tuple(b or a for a, b in zip(r1, r2))
                                             for r1, r2 in zip(under[-1], pb))))
            cur = {}                            # g -> its latest frame's pixels
            fr = []
            for tr, dur in frames:
                for c, res, src, dst in tr:
                    rp = self.rom.res(res)
                    for i in range(c):
                        cur[dst + i] = tile_px(self.rom.g[rp:rp + 32 * (src + c)], src + i)
                data = b""
                for (ea, eb), pa in zip(pairs, under):
                    pb = cur.get(eb & 0x3FF) or tile_px(gfx, (eb & 0x3FF) - 0x200)
                    data += snes_4bpp(tuple(tuple(b or a for a, b in zip(r1, r2))
                                            for r1, r2 in zip(pa, pb)))
                fr.append((dur, [(n0 * 16, data)]))
            self.anim_out.append(fr)

        def composite(ea, eb):
            """Layer B tile eb over layer A tile ea: (pixels, palette row), or
            None when A's colours are not all in B's row nor B's in A's."""
            pa = flip(tile_px(gfx, (ea & 0x3FF) - 0x200), ea >> 10 & 1, ea >> 11 & 1)
            pb = flip(tile_px(gfx, (eb & 0x3FF) - 0x200), eb >> 10 & 1, eb >> 11 & 1)
            ra, rb = row(ea), row(eb)

            def remap(px, src, dst):
                m = {0: 0}
                for c in {c for r in px for c in r} - {0}:
                    j = next((j for j in range(1, 16) if colour(dst, j) == colour(src, c)), None)
                    if j is None:
                        return None
                    m[c] = j
                return tuple(tuple(m[c] for c in r) for r in px)
            if ra == rb:
                return tuple(tuple(b or a for a, b in zip(r1, r2)) for r1, r2 in zip(pa, pb)), rb
            qa = remap(pa, ra, rb)
            if qa is not None:
                return tuple(tuple(b or a for a, b in zip(r1, r2)) for r1, r2 in zip(qa, pb)), rb
            qb = remap(pb, rb, ra)
            if qb is not None:
                return tuple(tuple(b or a for a, b in zip(r1, r2)) for r1, r2 in zip(pa, qb)), ra

            # no exact match: A's colours to the nearest of B's row
            m = {0: 0}
            for c in {c for r in pa for c in r} - {0}:
                m[c] = near(ra, c, rb)
            self.comp_near = getattr(self, "comp_near", 0) + 1
            return tuple(tuple(b or m[a] for a, b in zip(r1, r2)) for r1, r2 in zip(pa, pb)), rb

        def put(px):
            if px not in seen:
                n = len(tiles)
                tiles.append(snes_4bpp(px))
                for hf in (0, 1):
                    for vf in (0, 1):
                        seen.setdefault(flip(px, hf, vf), (n, hf, vf))
            return seen[px]

        def word(e):
            if not e:
                return 0
            if isinstance(e, tuple):            # layer B over layer A
                ea, eb = e
                if e in anim_comp:              # animated B: its own tile
                    n, r = anim_comp[e]
                    return n | r << 10 | self.over | (eb >> 10 & 1) << 14 | (eb >> 11 & 1) << 15
                c = None
                if ea & 0x3FF not in slot and eb & 0x3FF not in slot:
                    c = composite(ea, eb)
                if c is None:
                    self.comp_fail = getattr(self, "comp_fail", 0) + 1
                    return word(eb | PRIO if self.over else eb)
                n, hf, vf = put(c[0])
                return n | c[1] << 10 | self.over | hf << 14 | vf << 15
            prio = 0x2000 if e & PRIO else 0
            e &= 0xFFFF
            if e & 0x3FF in slot:
                p = row(e)
                return slot[e & 0x3FF] | p << 10 | prio | (e >> 10 & 1) << 14 | (e >> 11 & 1) << 15
            return plain(e) | prio

        def plain(e):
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
        return layout, b"".join(tiles), tset, len(ids), len(tiles), warn

    def part(self, k):
        """A GBA map with its tile set and a (layer A, layer B) -> 4 quad
        entries function (make_quads: B over A and the sprites)."""
        m = load_map(self.rom, k)
        for x0, y0, x1, y1 in STRIPS.get(k, ()):
            for grid in m["layers"] + m["planes"]:
                for row in grid[y0:y1 + 1]:
                    row[x0 - 1:x1] = row[x0:x1 + 1]
        pal, gfx, meta = self.tileset(m["ts"])
        return m, pal, gfx, make_quads(m, meta, gfx, self.legacy)

    @staticmethod
    def border_void(m, quads, gfx):
        """The (layer A, layer B) pair that fills a GBA map's border, if it is
        one flat colour: the GBA camera never shows it, the SNES screen does
        (it becomes empty). None otherwise (grass, trees: kept)."""
        A, B = m["layers"]
        w, h = m["w"], m["h"]
        border = [(A[y][x], B[y][x]) for y in range(h) for x in range(w)
                  if x in (0, w - 1) or y in (0, h - 1)]
        pair = Counter(border).most_common(1)[0][0]
        q = quads(*pair)
        if len(set(q)) != 1 or not q[0] or isinstance(q[0], tuple):
            return None
        px = tile_px(gfx, (q[0] & 0x3FF) - 0x200)
        return pair if len({c for row in px for c in row}) == 1 else None

    def shut_out(self, mid, keys, fixed, info, W, H):
        """Ground that Advance leaves free and one reaches only since the map is
        drawn from it (a level of its own there, or a wall of the SNES's): if
        it leads to the map's edge, which is a way out too, the SNES's walls
        come back. Until 2026-12-22 one walked from Baron's river to its bank
        and off the map."""
        def our(x, y):
            if not (0 <= x < W and 0 <= y < H):
                return None
            k = keys[y][x]
            k = fixed.get(k) if not isinstance(k, tuple) else k
            return k[1] if k else (0, 0)

        def van(x, y):
            return info[(x, y)][:2] if (x, y) in info else None
        gone = {(t[0], t[1]) for t in snes_triggers(self.snes_root, mid) if t[2] < 0xFE} | \
            {c for c, v in info.items() if v[1] & 0x10}
        near = ((1, 0), (-1, 0), (0, 1), (0, -1))
        start = {c for c in self.entrances.get(mid, ()) if van(*c) and van(*c)[0] & 3} | {
            (x + dx, y + dy) for x, y in gone for dx, dy in near
            if van(x + dx, y + dy) and van(x + dx, y + dy)[0] & 3 and (x + dx, y + dy) not in gone}

        def reach(prop):
            seen, q = set(), [(x, y, (prop(x, y) or (0, 0))[0] & 3 or 3) for x, y in start]
            while q:
                x, y, z = q.pop()
                p = prop(x, y)
                if (x, y, z) in seen or p is None:
                    continue
                seen.add((x, y, z))
                if (x, y) in gone and (x, y) not in start:
                    continue
                if p[0] & 3 and not p[0] & 4:
                    z = p[0] & 3                # (field/move.asm: the level taken)
                q += [(x + dx, y + dy, z) for dx, dy in near if (prop(x + dx, y + dy) or (0, 0))[0] & 3 & z]
            return {c[:2] for c in seen}
        for y in range(H):                      # past the SNES's edge: out, as there
            for x in range(W):
                k = keys[y][x]
                if (x > 31 or y > 31) and isinstance(k, tuple) and k[1][0] & 3 and not k[1][1] & 0x90:
                    keys[y][x] = (k[0], (k[1][0], k[1][1] | 0x10))
                    gone.add((x, y))
        was, now = reach(van), reach(our)
        new = {c for c in now - was if c in info}
        if not any(c[0] in (0, 31) or c[1] in (0, 31) for c in new):
            return
        shut = [(x, y) for x, y in new if not info[(x, y)][0] & 3 and info[(x, y)][2] is None and
                isinstance(keys[y][x], tuple)]
        old = {c: keys[c[1]][c[0]] for c in shut}
        for (x, y), (q, (b0, b1)) in old.items():
            keys[y][x] = (q, (b0 & ~0x87, b1))
        for _ in range(60):                     # a way the SNES has and Advance
            got = reach(our)                    # leads elsewhere: the cells of the
            lost = sorted((now & was) - got)    # shortest such way stay open
            if not lost:
                break
            cost, prev, q = {lost[0]: 0}, {}, [(0, lost[0])]
            while q:
                d, c = heapq.heappop(q)
                if c in got:
                    while c in prev:
                        if c in old:
                            keys[c[1]][c[0]] = old.pop(c)
                        c = prev[c]
                    break
                if d > cost[c]:
                    continue
                for dx, dy in near:
                    n = (c[0] + dx, c[1] + dy)
                    if n in old or n in now and (our(*n) or (0, 0))[0] & 3:
                        e = d + (100 if n in old else 1)
                        if e < cost.get(n, 1 << 30):
                            cost[n], prev[n] = e, c
                            heapq.heappush(q, (e, n))
            else:
                break
        self.shut[mid] = (len(old), len(shut) - len(old), len(lost))

    def secret_patches(self, mid, k):
        """GBA map patches that may open a secret block of SNES map mid on
        GBA map k: (x, y, layer, w, h, source): SECRET_PATCH's, and k's own
        script's of up to 2 x 2 (cached): those of its objects too, op 6C
        counting from the object (the crossed swords of Baron's inn, a switch:
        its wall stayed shut to the eye until 2026-12-22)."""
        own = getattr(self, "_own_patches", {})
        self._own_patches = own
        if k not in own:
            import contextlib
            import io
            import gba_script as gs
            own[k] = []                     # (no script: none)
            objs = [] if k in WIDE else gs.map_objects(self.rom.g, k)          # (a scene: none)
            for sid in dict.fromkeys(o[0] for o in objs):
                try:
                    with contextlib.redirect_stdout(io.StringIO()):
                        sc = gs.Script(self.rom.g, sid)
                except (ValueError, IndexError, KeyError, struct.error):
                    continue
                for _, (op, a, _n) in sorted(sc.ops.items()):
                    if op not in (0x6E, 0x6C) or len(a) < 7 or a[3] > 2 or a[4] > 2:
                        continue
                    at = [(a[0], a[1])] if op == 0x6E else [
                        (ox + (a[0] ^ 128) - 128, oy + (a[1] ^ 128) - 128) for i, ox, oy in objs if i == sid]
                    own[k] += [(x, y, a[2], a[3], a[4], a[5] | a[6] << 8) for x, y in at
                               if (x, y, a[2], a[3], a[4], a[5] | a[6] << 8) not in own[k]]
        return [e[1:] for e in SECRET_PATCH.get(mid, ()) if e[0] == k] + own[k]

    def hang(self, k, q, pal, gfx, srcs):
        """The sign of GBA map k over its wall's cell q -> (the cell, the
        graphics with its four tiles), in the wall's own colours. They take the
        place of tiles no room of the map has."""
        used = {(w & 0x3FF) - 0x200 for _, _, _, m, quads in srcs for ra, rb in zip(*m["layers"])
                for a, b in zip(ra, rb) for e in quads(a, b) for w in quad_words(e)}
        for rec in load_anims(self.rom, srcs[0][3]["ts"]):
            for tr, _ in rec:
                for n, _, _, dst in tr:
                    used |= {t for d in (dst, dst - 0x200) for t in range(d, d + n)}
        spare = [t for t in range(len(gfx) // 32 - 1, 0, -1) if t not in used]
        g, r = self.rom.g, self.rom.u16(0x0D6CB8 + 4 * (28 + SIGN[k][2]))
        p = self.rom.res(r)
        own = struct.unpack("<16H", g[p:p + 32])
        out, gfx = [], bytes(gfx)
        rgb = lambda c: (c & 31, c >> 5 & 31, c >> 10 & 31)
        for i, e in enumerate(q):
            e = e[1] if isinstance(e, tuple) else e
            under = flip(tile_px(gfx, (e & 0x3FF) - 0x200), e >> 10 & 1, e >> 11 & 1)
            wall = pal[e >> 12 & 7]
            over = tile_px(g[self.rom.res(r + 1) + 32 * i:][:32], 0)
            near = lambda c: min(range(1, 16), key=lambda n: sum((a - b) ** 2 for a, b in zip(rgb(wall[n]), rgb(own[c]))))
            px = [[near(o) if o else u for o, u in zip(ro, ru)] for ro, ru in zip(over, under)]
            t = spare[i]
            gfx = gfx[:32 * t] + bytes(row[x] | row[x + 1] << 4 for row in px for x in range(0, 8, 2)) + gfx[32 * t + 32:]
            out.append(0x200 + t | e & 0xF000 | (e & PRIO if e & PRIO else 0))
        return tuple(out), gfx

    def compose(self, mid, parts, snes, extra=(), bg=None, split=False, walk_only=False):
        """G2: the picture of vanilla map mid from GBA maps. parts: (k, dx,
        dy), GBA cell (gx, gy) at SNES (gx - dx, gy - dy), the first part's
        tile set for all (parts with another are dropped); snes: the SNES
        side (SnesMaps.cells). Returns the layout in the SNES frame (at
        least 32 x 32), its graphics and tile set. split: layer A apart on
        BG2 (bg2lay, the same metatile ids) where the map has both layers
        (over 32 x 32 it streams: ex/field9.asm Bg2Stream9); else bg2lay
        is None."""
        info = snes.cells(mid)
        self.snes_root = snes.root
        if not hasattr(self, "entrances"):
            self.entrances = snes_entrances(snes.root)
        for x, y in extra:                  # extra triggers (gba_events)
            b0, b1, _ = info.get((x, y), (0, 0, None))
            info[(x, y)] = (b0, b1, "trigger")
        srcs, ts0, dropped = [], None, []
        self.sky = None
        for k, dx, dy in parts:
            m, pal, gfx, quads = self.part(k)
            if ts0 is None:
                ts0, pal0, gfx0 = m["ts"], pal, gfx
            if m["ts"] != ts0:
                dropped.append(k)
                continue
            srcs.append((k, dx, dy, m, quads))
        W = H = 32
        for k, dx, dy, m, _ in srcs:
            W = max(W, min(64, m["w"] - dx))
            H = max(H, min(64, m["h"] - dy))
        while W * H > NPC_RAM:
            W, H = W - (W > 32), H - (H > 32)
        empty = ((0, 0, 0, 0), (0, 0))
        keys = [[empty] * W for _ in range(H)]
        chest_key = open_key = None
        opens = {}                          # door cells: the open picture
        secret_open = {}                    # secret block cells: GBA patches
        drawn, open_pic = {}, {}            # cell: (part, A, B); its open door
        voids = []                          # cells outside the rooms, one flat colour
        split_of = {}                       # cell: (A's quads, B's quads)
        hidden = {}                         # cells with no picture free on both: a way
                                            # through the black (after the rooms below)
        for si, (k, dx, dy, m, quads) in enumerate(srcs):
            A, B = m["layers"]
            P1, P2 = m["planes"]
            void = None if m["flags"] & 0x20 else self.border_void(m, quads, gfx0)
            void = void and quads(*void)        # (whatever layer A has under it)
            if void and si == 0:                # not black (a sky, dark rock): metatile 0, which
                e = void[0]                     # is also all that is outside the map
                c = pal0[e >> 12 & 7][tile_px(gfx0, (e & 0x3FF) - 0x200)[0][0]]
                if c & 0x7FFF:
                    self.sky = tuple(q & ~PRIO for q in void)
            two = None
            if m["flags"] & 8:
                two = walk_levels(m, [(x + dx, y + dy) for x, y in self.entrances.get(mid, ())])

            def way_back(gx, gy, b0, b1, kind, m=m):
                """The SNES's way back a step behind Advance's exit, which is a
                wall there. Until 2026-12-28 it was one here too: no way up again
                from $16C's lower half, $16E and $16F."""
                return b0 & 3 and b1 & 0x10 and kind is None and any(
                    0x40 <= P[gy + j][gx + i] < 0x80 for P in m["planes"]
                    for i, j in ((0, 1), (0, -1), (1, 0), (-1, 0)) if 0 <= gy + j < m["h"] and 0 <= gx + i < m["w"])
            for gy in range(m["h"]):
                for gx in range(m["w"]):
                    x, y = gx - dx, gy - dy
                    if not (0 <= x < W and 0 <= y < H) or keys[y][x] != empty:
                        continue
                    p1, p2 = P1[gy][gx], P2[gy][gx]
                    if void and quads(A[gy][gx], B[gy][gx]) == void:
                        # outside the room: empty; a hidden way through it
                        # (free on both) stays one
                        v0, v1, vk = info.get((x, y), (0, 0, None))
                        if v0 & 3 and (p1 != 1 or p2 != 1 and two is not None) or way_back(gx, gy, v0, v1, vk):
                            hidden[(x, y)] = (v0 & 7 | NO_WANDER, v1 & 0x71 | (0x80 if vk else 0))
                        voids.append((x, y))
                        continue
                    q = quads(A[gy][gx], B[gy][gx])
                    if SIGN.get(k, ())[:2] == (gx, gy):
                        q, gfx0 = self.hang(k, q, pal0, gfx0, srcs)
                    for px, py, pl, pw, ph, src in self.secret_patches(mid, k):
                        if 0 <= gx - px < pw and 0 <= gy - py < ph:
                            nm = self.rom.g[patch_src(src) + (gy - py) * pw + gx - px]
                            secret_open.setdefault((x, y), [A[gy][gx], B[gy][gx], quads, []])[3].append(
                                (px - dx, py - dy, pl, nm))   # (its corner, SNES frame)
                    for p in (p1, p2):
                        xi = p - 0x40
                        if 0 <= xi < min(0x40, len(m["exits"])) and m["exits"][xi]["door"] >> 8 in (1, 2):
                            v = m["exits"][xi]["door"]
                            a, b = A[gy][gx], B[gy][gx]
                            opens[(x, y)] = quads(v & 0xFF, b) if v >> 8 == 1 else quads(a, v & 0xFF)
                            open_pic[(si, a, b)] = opens[(x, y)]
                    drawn[(x, y)] = (si, A[gy][gx], B[gy][gx])
                    split_of[(x, y)] = quads.split(A[gy][gx], B[gy][gx])
                    if SIGN.get(k, ())[:2] == (gx, gy):     # (on the upper layer there is)
                        qa, qb = split_of[(x, y)]
                        split_of[(x, y)] = (tuple(a if b else s & ~PRIO for a, b, s in zip(qa, qb, q)),
                                            tuple(b and s | b & PRIO for b, s in zip(qb, q)))
                    b0, b1 = cell_props(p1, p2)
                    b1 &= 0x7F                  # GBA exits/chests: no trigger
                    pot = False
                    if 0x20 <= p1 < 0x40 or 0x20 <= p2 < 0x40:
                        ci = (p1 if 0x20 <= p1 < 0x40 else p2) - 0x20
                        c = m["chests"][ci] if ci < len(m["chests"]) else None
                        pot = bool(c) and not c["open"]     # (it looks the same afterwards)
                        if chest_key is None and not pot:
                            chest_key = (q, (0, 0x80))
                            if c:
                                a, b = A[gy][gx], B[gy][gx]
                                la, lb = (c["open"], b) if c["layer"] == 1 else (a, c["open"])
                                open_key = (quads(la, lb), (0, 0x80))
                    sb0, sb1, kind = info.get((x, y), (0, 0, None))
                    if pot and kind == "chest":     # a pot of Advance's where the SNES has
                        kind = "treasure"           # a chest: its own picture, for good
                    b0 |= sb0 & 0x08            # save point
                    if two is not None:         # two levels: free on one is
                        b0 = b0 & ~7 | (3 if (p1 != 1 or p2 != 1) and sb0 & 3   # free if
                                        else two.get((gx, gy), 0))      # the SNES's is
                    if b0 & 3 and sb0 & 3:      # walkable in both: the SNES
                        b0 = b0 & ~7 | sb0 & 7  # levels and bridge (events and
                                                # the level switch rely on them:
                                                # Baron's raised central path)
                    elif not b0 & 3 and way_back(gx, gy, sb0, sb1, kind):
                        b0 = b0 & ~7 | sb0 & 7 | NO_WANDER
                    if not any(q) and kind is None and not sb1 & 0x10:
                        if b0 & 3 and sb0 & 3:
                            hidden[(x, y)] = (b0 | NO_WANDER, sb1 & 0x71)
                        b0 &= ~7                # no picture: outside the room
                                                # (GBA floor value 0; its exits,
                                                # which led out, are SNES ones now)
                    # nobody wanders where he is not to be seen (the passage of a
                    # door behind the wall; Advance has its exits there) and shuts it
                    if b0 & 3 and (covered(q) or 0x10 <= p1 < 0x20 or p1 >= 0x40):
                        b0 |= NO_WANDER
                    b1 |= sb1 & 0x71            # damage, exit to the previous
                    if kind == "trigger":       # map, talk across (a counter), encounters
                        b0, b1 = b0 or 3, b1 | 0x80
                    elif kind == "treasure":    # hidden in the scenery: faced, not
                        b0 = b0 & ~7 | sb0 & 7  # stepped on, where the SNES has it so
                        b1 |= 0x80              # (a step took its record for an exit:
                                                # Baron's river, played 2026-12-22, a
                                                # warp to nowhere)
                    if k in HOT:                # (one cell of $147 hurt on the SNES only)
                        b1 = b1 & ~1 | (b0 & 3 and hot_cell(k, m, gx, gy))
                    keys[y][x] = "chest" if kind == "chest" else (q, (b0, b1))
        # rooms the GBA picture leaves out (an SNES map of several rooms of
        # which Advance draws only some, e.g. $08A, $074): a reachable SNES
        # room with no picture (8+ cells, 2+ wide and high: a 1-cell strip
        # is a path or wall top Advance took out, left shut), and every
        # empty cell within SYNTH_R of it, takes the GBA picture its SNES
        # metatile has most often elsewhere on this map, with the SNES
        # properties; a door keeps its open picture.
        # Not on the ship decks (BG2_REP: the sky shows there).
        slay = snes.layout(snes.bg1(mid))
        self.synth = 0
        if bg is None or bg == CRUSH:
            corr = defaultdict(Counter)
            for (x, y), src in drawn.items():
                if x < 32 and y < 32 and isinstance(keys[y][x], tuple):
                    corr[slay[y * 32 + x]][src] += 1
            for x, y in voids:                  # (solid rock stays that: the Antlion's
                if x < 32 and y < 32:           # den had a corner's piece all over it)
                    corr[slay[y * 32 + x]][None] += 1
            walk = {p for p, (b0, b1, kind) in info.items() if b0 & 3 or kind}
            stack = [p for p in walk if info[p][2] == "trigger" or info[p][1] & 0x80]
            reach = set(stack)
            while stack:
                x, y = stack.pop()
                for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if n in walk and n not in reach:
                        reach.add(n)
                        stack.append(n)
            black = {(x, y) for x, y in reach if x < W and y < H and keys[y][x] == empty}
            near, seen = set(), set()
            for s in sorted(black):
                if s in seen:
                    continue
                stack, room = [s], []
                seen.add(s)
                while stack:
                    x, y = stack.pop()
                    room.append((x, y))
                    for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                        if n in black and n not in seen:
                            seen.add(n)
                            stack.append(n)
                xs, ys = {p[0] for p in room}, {p[1] for p in room}
                if len(room) < 8 or len(xs) < 2 or len(ys) < 2:
                    continue
                for x, y in room:
                    near.update((xx, yy) for xx in range(x - SYNTH_R, x + SYNTH_R + 1)
                                for yy in range(y - SYNTH_R, y + SYNTH_R + 1)
                                if 0 <= xx < min(W, 32) and 0 <= yy < min(H, 32))
            for x, y in sorted(near, key=lambda p: (p[1], p[0])):
                t = slay[y * 32 + x]
                sb0, sb1, kind = info.get((x, y), (0, 0, None))
                if keys[y][x] != empty or t == 0 or not corr[t] or kind == "chest":
                    continue                # (SNES metatile 0: nothing there)
                src = corr[t].most_common(1)[0][0]
                if src is None:
                    continue
                si, a, b = src
                b0, b1 = sb0, sb1
                if kind == "trigger":
                    b0, b1 = b0 or 3, b1 | 0x80
                elif kind == "treasure":
                    b1 |= 0x80
                keys[y][x] = (srcs[si][4](a, b), (b0, b1))
                split_of[(x, y)] = srcs[si][4].split(a, b)
                if src in open_pic:
                    opens[(x, y)] = open_pic[src]
                self.synth += 1
        for (x, y), pr in hidden.items():
            if isinstance(keys[y][x], tuple) and not any(keys[y][x][0]):
                keys[y][x] = ((0, 0, 0, 0), pr)
        for (x, y), (_, _, kind) in info.items():
            if kind == "chest" and x < W and y < H and keys[y][x] == empty:
                keys[y][x] = "chest"
        # event $D5 (secret and event doors) looks for metatile $60 and puts
        # $64-$67 over the 2x2 block $60-$63: those ids are kept for the
        # SNES blocks (the first block's GBA pictures; $64-$67 the same
        # pictures with the SNES tile set's properties)
        lay = snes.layout(snes.bg1(mid))
        tp = snes.tprop[snes.prop[mid][2] & 0x0F]
        fixed = {}
        for i, t in enumerate(lay):
            x, y = i % 32, i // 32
            if t != SECRET or x > 30 or y > 30 or \
                    [lay[i + 1], lay[i + 32], lay[i + 33]] != [SECRET + 1, SECRET + 2, SECRET + 3]:
                continue
            cells = [(x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)]
            if any(not isinstance(keys[cy][cx], tuple) for cx, cy in cells):
                continue
            if fixed and any(fixed[SECRET + j] != keys[cy][cx] for j, (cx, cy) in enumerate(cells)):
                continue                    # another picture: not this block
            for j, (cx, cy) in enumerate(cells):
                q, pr = keys[cy][cx]
                oq = q                      # open: the patches at this block
                if (cx, cy) in secret_open:
                    a, b, qf, pats = secret_open[(cx, cy)]
                    hit = [(pl, nm) for ox, oy, pl, nm in pats if (ox, oy) == (x, y)]
                    for pl, nm in hit:
                        a, b = (nm, b) if pl == 1 else (a, nm)
                    if hit:
                        oq = qf(a, b)
                fixed[SECRET + j] = (q, pr)
                fixed[SECRET + 4 + j] = (oq, (tp[2 * (SECRET + 4 + j)], tp[2 * (SECRET + 4 + j) + 1]))
                keys[cy][cx] = SECRET + j
        # doors: vanilla OpenDoor puts metatile $6F on a $70/$71 cell when the
        # party steps in (up or down) and plays the door sound, as the GBA
        # puts its exit's open door there (GBA exit +8). An SNES door cell
        # with a GBA door takes its closed picture as $70 and the open one
        # as $6F; each other pair of pictures the next of DOOR_IDS /
        # DOOR_OPEN (RepExt9 +29: their number, for IsDoor9).
        pairs, self.door_skip = [], []
        for (x, y), oq in sorted(opens.items(), key=lambda c: (c[0][1], c[0][0])):
            if not (x < 32 and y < 32 and lay[y * 32 + x] in DOORS and
                    isinstance(keys[y][x], tuple)):
                continue
            pair = (keys[y][x], (oq, keys[y][x][1]))
            if pair not in pairs:
                pairs.append(pair)
            i = pairs.index(pair)
            if i < len(DOOR_IDS):
                keys[y][x] = DOOR_IDS[i]
                fixed[DOOR_IDS[i]], fixed[DOOR_OPEN[i]] = pair
            else:
                self.door_skip.append((x, y))
        self.door_pairs = min(len(pairs), len(DOOR_IDS))
        if chest_key is None and any(key == "chest" for row in keys for key in row):
            chest_key = ((0, 0, 0, 0), (0, 0x80))   # no GBA chest: invisible
        if walk_only:                           # (test/levels.py)
            self.shut_out(mid, keys, fixed, info, W, H)    # (what ships: until 2026-12-23
                                                # the test looked before this)
            pr = {(x, y): k[1] if isinstance(k, tuple) else fixed[k][1] if k in fixed else (0, 0)
                  for y, row in enumerate(keys) for x, k in enumerate(row)}
            self.flags = {c: v[1] for c, v in pr.items()}
            pics = {(x, y): k[0] if isinstance(k, tuple) else fixed[k][0] if k in fixed else ()
                    for y, row in enumerate(keys) for x, k in enumerate(row)}
            self.cover = {c for c, q in pics.items() if len(q) == 4 and covered(q)}     # (over the sprites)
            return {c: v[0] for c, v in pr.items()}
        # layers apart: every cell drawn from the GBA (not a door, chest or
        # secret block: the engine redraws those on BG1, they stay merged)
        # puts layer B on BG1 with its properties, layer A on BG2. A sprite
        # then hides only behind B's own pixels, not behind a whole merged
        # tile (Advance: B is BG2 priority 2 over the sprites, A is BG3).
        if mid in GOES_ON:
            _, dx, dy, m, _ = srcs[0]
            top, low, rows = -dy, m["h"] - dy - 1, GOES_ON[mid]
            A, B = m["layers"]
            at = {A[gy][gx]: (gx - dx, gy - dy) for gy in range(m["h"]) for gx in range(m["w"])
                  if not B[gy][gx] and 0 <= gx - dx < W and 0 <= gy - dy < H and isinstance(keys[gy - dy][gx - dx], tuple)}
            for n, y, src in ((0, top - 1, top), (1, top - 2, top), (2, top - 3, top), (None, low + 1, low), (None, low + 2, low)):
                for x in range(W) if 0 <= y < H and 0 <= src < H else ():
                    a = (x, src)
                    if rows and n is not None:
                        a = at.get(rows[n][x + dx]) if 0 <= x + dx < min(m["w"], len(rows[n])) else None
                    key = a and keys[a[1]][a[0]]
                    if keys[y][x] == empty and isinstance(key, tuple) and key != empty:
                        keys[y][x] = (key[0], (0, 0))
                        if a in split_of:
                            split_of[(x, y)] = split_of[a]
        split = split and bg is None and \
            any(m["flags"] & 3 == 3 for _, _, _, m, _ in srcs)
        bg2_keys = []
        if split:
            for y in range(H):
                for x in range(W):
                    k = keys[y][x]
                    qs = split_of.get((x, y))
                    if isinstance(k, tuple) and qs:
                        keys[y][x] = (qs[1], k[1])
                        bg2_keys.append((qs[0], (0, 0)))
                    else:                       # (no cell of the GBA's: its sky)
                        bg2_keys.append((self.sky, (0, 0)) if self.sky else empty)
        behind = (self.sky, (0, 0)) if split and self.sky else None
        if behind:                              # (BG1's metatile 0 stays see-through)
            self.sky = None
        if self.sky:                            # one layer: a hidden way's cells too
            for (x, y), pr in hidden.items():
                if keys[y][x] == ((0, 0, 0, 0), pr):
                    keys[y][x] = (self.sky, pr)
        par = None
        if split and srcs[0][3]["flags"] & 0x20:    # layer A apart, in the GBA's cells
            _, dx, dy, m, quads = srcs[0]
            bg2_keys, par = far_keys(m, quads, W, H), (dx, dy)
        # the background on BG2 (BG2_REP): a GBA tilemap resource in the same
        # tile set, its layer A only, metatiles shared with the map
        bg_keys, bg_dim = [], None
        if bg == CRUSH:                         # the closing walls: three more rooms
            bq = make_quads({"flags": 1}, self.tileset(ts0)[2], gfx0)
            grid = {}
            for (qx, qy), src in CRUSH_ROOMS:
                at = patch_src(src)
                for gy in range(CRUSH_H):
                    for gx in range(CRUSH_W):
                        a, y = self.rom.g[at + gy * CRUSH_W + gx], gy - parts[0][2]
                        if a and 0 <= y < 16:
                            grid[qx + gx - parts[0][1], qy + y] = (bq(a, 0), (0, 0))
            bg_keys, bg_dim = [grid.get((x, y), empty) for y in range(32) for x in range(32)], (32, 32)
        elif bg is not None:
            d = self.rom.dec(bg)
            bw, bh = struct.unpack_from("<HH", d)
            bq = make_quads({"flags": 1}, self.tileset(ts0)[2], gfx0)
            bg_keys = [(bq(d[4 + i], 0), (0, 0)) for i in range(bw * bh)]
            bg_dim = (bw, bh)
        self.shut_out(mid, keys, fixed, info, W, H)
        self.over = 0 if srcs[0][3]["flags"] & 4 else 0x2000     # (layer B's priority)
        layout, gfx, tset, nmeta, ntiles, warn = self.assemble(
            mid, keys, chest_key, open_key, gfx0, pal0, fixed, range(SECRET, SECRET + 8),
            self.anims(ts0), extra=bg_keys + bg2_keys + ([behind] if behind else []))
        bg2 = bytes(bg_dim) + bytes(self.ids[key] for key in bg_keys) if bg_dim else None
        bg2lay = bytes(self.ids[key] for key in bg2_keys) if split else None
        return dict(W=W, H=H, layout=layout, gfx=gfx, tset=tset, nmeta=nmeta,
                    ntiles=ntiles, warn=warn, dropped=dropped, anim=self.anim_out, bg2=bg2,
                    doors=self.door_pairs, door_skip=self.door_skip, synth=self.synth,
                    bg2lay=bg2lay, par=par, fill=self.ids[behind] if behind else 0)

    def convert(self, k, overrides=None, patches=(), split=False):
        """A new map (Cave of Trials, Lunar Ruins). split: layer A apart on
        BG2 (bg2lay; doors, chests and the cells GBA op 6E patches stay
        merged on BG1), as Converter.compose."""
        self.sky = None
        rom = self.rom
        m = load_map(rom, k)
        pal, gfx, meta = self.tileset(m["ts"])
        ntiles = len(gfx) // 32
        x0, y0, w, h = bbox(m)
        A, B = m["layers"]
        P1, P2 = m["planes"]
        enc = rom.u32(MAPT + 28 * k + 24) != 0     # random battles here
        quads = make_quads(m, meta, gfx, self.legacy)
        two = walk_levels(m, arrivals(rom)[k], True, script_walks(rom, k)) if m["flags"] & 8 else {}

        # cells -> metatile keys
        where1 = {v: (gx, gy) for gy, row in enumerate(P1) for gx, v in enumerate(row) if 0x20 <= v < 0x40}
        keys = [[None] * w for _ in range(h)]
        chest_key = open_key = None
        exit_cells, chest_cells = [], {}
        split_of = {}
        for y in range(h):
            for x in range(w):
                gy, gx = y + y0, x + x0
                a, b = A[gy][gx], B[gy][gx]
                p1, p2 = P1[gy][gx], P2[gy][gx]
                q = quads(a, b)
                if 0x20 <= p2 < 0x40 and (gx, gy) != where1.get(p2, (gx, gy)):
                    p2 = 0                      # (451: its chest stands in plane 1; the same number on
                                                # bare floor in plane 2 made both look like floor)
                if not m["flags"] & 8 and p2 < 0x20:    # (one level: what a map keeps of
                    p2 = 0                      # another in plane 2 is nothing: 465)
                pr = cell_props(p1, p2, enc)
                if (gx, gy) in two and pr[1] & 0x80 == 0:
                    pr = (two[(gx, gy)], 0x40 if enc else 0)
                if overrides and (gx, gy) in overrides:
                    pr = overrides[(gx, gy)]
                if pr[0] & 3 and hot_cell(k, m, gx, gy):
                    pr = (pr[0], pr[1] | 1)
                ci = p1 - 0x20 if 0x20 <= p1 < 0x40 else (p2 - 0x20 if 0x20 <= p2 < 0x40 else -1)
                xi = p1 - 0x40 if 0x40 <= p1 < 0x80 else (p2 - 0x40 if 0x40 <= p2 < 0x80 else -1)
                if xi >= 0:
                    exit_cells.append((xi, x, y))
                    pr = (pr[0] | NO_WANDER, pr[1]) # (nobody strolls into a way out)
                if ci >= 0 and ci not in chest_cells:
                    chest_cells[ci] = (x, y)
                c = m["chests"][ci] if 0 <= ci < len(m["chests"]) else None
                if c and not c["open"]:                 # a pot: no other picture later
                    keys[y][x] = (q, (0, 0x80))
                    split_of[(x, y)] = quads.split(a, b)
                elif ci >= 0:
                    if chest_key is None:
                        chest_key = (q, pr)
                        if c:
                            la, lb = (c["open"], b) if c["layer"] == 1 else (a, c["open"])
                            open_key = (quads(la, lb), pr)
                    keys[y][x] = "chest"
                else:
                    keys[y][x] = (q, pr)
                    split_of[(x, y)] = quads.split(a, b)
        # GBA op 6E patches (tools/gba_events.py PATCHES): each patched cell's
        # key; a patch that takes the upper layer's tile off an exit opens a
        # door: shut (impassable) until then
        patched = []
        for patch in patches:                   # (x, y, layer, w, h, source) or
            subs = patch[1] if patch[0] == "combo" else [("T",) + tuple(patch)]   # a
            A2, B2 = [r[:] for r in A], [r[:] for r in B]        # combination (GBA op
            Q1, Q2 = [r[:] for r in P1], [r[:] for r in P2]      # 6F: attributes)
            order, attr = [], set()
            for kind, px, py, layer, pw, ph, src in subs:
                L = (A2 if layer == 1 else B2) if kind == "T" else (Q1 if layer == 1 else Q2)
                data = rom.g[patch_src(src):patch_src(src) + pw * ph]
                for i, v in enumerate(data):
                    L[py + i // pw][px + i % pw] = v
                    c = (px + i % pw, py + i // pw)
                    if c not in order:
                        order.append(c)
                    if kind == "A":
                        attr.add(c)
            cells = []
            for gx, gy in order:
                x, y = gx - x0, gy - y0
                if not (0 <= x < w and 0 <= y < h) or keys[y][x] == "chest":
                    continue
                pr = keys[y][x][1]
                if (gx, gy) in attr:                        # its collision too
                    pr = (cell_props(Q1[gy][gx], Q2[gy][gx], enc)[0], pr[1])
                cells.append((x, y, (quads(A2[gy][gx], B2[gy][gx]), pr)))
                exit_ = 0x40 <= P1[gy][gx] < 0x80 or 0x40 <= P2[gy][gx] < 0x80
                tl2 = any(k_ == "T" and l_ == 2 for k_, _, _, l_, _, _, _ in subs)
                if tl2 and B[gy][gx] and not B2[gy][gx] and exit_:
                    keys[y][x] = (keys[y][x][0], (0, 0))
            patched.append(cells)
        # doors, as in compose: an exit with a door (GBA exit +8, layer 1 or
        # 2) is $70 + i with its closed picture, $6F - i the open one; on new
        # maps $72 / $73 are always kept for doors (IsDoor9 takes four). A
        # door cell that runs a translated script (overrides) stays shut, as the
        # SNES opens a door before the script decides, but for those that always
        # lead on (gba_events.py OPEN_DOORS: the Lunar Ruins hubs' trial doors)
        from gba_events import OPEN_DOORS
        pairs, fixed = [], {}
        for xi, x, y in exit_cells:
            v = m["exits"][xi]["door"] if xi < len(m["exits"]) else 0
            if v >> 8 not in (1, 2) or not isinstance(keys[y][x], tuple) or \
                    overrides and (x + x0, y + y0) in overrides and (k, x + x0, y + y0) not in OPEN_DOORS:
                continue
            a, b = A[y + y0][x + x0], B[y + y0][x + x0]
            oq = quads(v & 0xFF, b) if v >> 8 == 1 else quads(a, v & 0xFF)
            pair = (keys[y][x], (oq, keys[y][x][1]))
            if pair not in pairs:
                pairs.append(pair)
            i = pairs.index(pair)
            if i < len(DOOR_IDS):
                keys[y][x] = DOOR_IDS[i]
                fixed[DOOR_IDS[i]], fixed[DOOR_OPEN[i]] = pair
        # layers apart (as compose): not a door, chest or patched cell
        empty = ((0, 0, 0, 0), (0, 0))
        split = split and m["flags"] & 3 == 3
        bg2_keys = []
        if split:
            pc = {(x, y) for cells in patched for x, y, _ in cells}
            for y in range(h):
                for x in range(w):
                    key = keys[y][x]
                    qs = split_of.get((x, y))
                    if isinstance(key, tuple) and qs and (x, y) not in pc:
                        keys[y][x] = (qs[1], key[1])
                        bg2_keys.append((qs[0], (0, 0)))
                    else:
                        bg2_keys.append(empty)
        par = None
        if split and m["flags"] & 0x20:
            bg2_keys, par = far_keys(m, quads, w, h), (x0, y0)
        bg_keys, bg_dim = [], None              # the sky behind it (as compose)
        if k in NEW_SKY:
            d = rom.dec(NEW_SKY[k])
            bg_dim = struct.unpack_from("<HH", d)
            bq = make_quads({"flags": 1}, meta, gfx)
            bg_keys = [(bq(d[4 + i], 0), (0, 0)) for i in range(bg_dim[0] * bg_dim[1])]
        self.over = 0 if m["flags"] & 4 else 0x2000
        layout, gfx_out, tset, nmeta, ntiles, warn = self.assemble(
            k, keys, chest_key, open_key, gfx, pal, fixed, DOOR_IDS[2:], anims=self.anims(m["ts"]),
            extra=[key for cells in patched for _, _, key in cells] + bg2_keys + bg_keys)
        bg2lay = bytes(self.ids[key] for key in bg2_keys) if split else None
        bg2 = bytes(bg_dim) + bytes(self.ids[key] for key in bg_keys) if bg_dim else None
        patched = [[(x, y, self.ids[key]) for x, y, key in cells] for cells in patched]
        a = MAPT + 28 * k
        ep = rom.u32(a + 8) - 0x08000000
        nexit = max([i for i, _, _ in exit_cells], default=-1) + 1
        exits = [(rom.u16(ep + 12 * i), rom.g[ep + 12 * i + 2], rom.g[ep + 12 * i + 3],
                  rom.g[ep + 12 * i + 4]) for i in range(nexit)]
        return dict(k=k, w=w, h=h, gfx=gfx_out, tset=tset, layout=layout, anim=self.anim_out,
                    nmeta=nmeta, ntiles=ntiles, warn=warn, chests=m["chests"], patched=patched,
                    crop=(x0, y0), chest_cells=chest_cells, exit_cells=exit_cells,
                    exits=exits, doors=len(pairs), bg2lay=bg2lay, par=par, bg2=bg2)


DIRS = {0: 0, 1: 1, 2: 2, 3: 3, 4: 2}


def trig_record(x, y, script):
    """An extended trigger record: x, y, $FF, script (low byte), $80 + high
    byte (field/trigger.asm: bit 7 marks it on vanilla maps)."""
    assert script < 0x8000
    return [x, y, 0xFF, script & 0xFF, 0x80 | script >> 8]


def triggers(c, conv_maps, snes_id, report):
    """SNES trigger records: chests first (x, y, $FE, flags, item), then
    exits (x, y, dest, dir << 6 | x, y)."""
    from gba_data import NEW_ITEM_FIRST, NEW_ITEM_SHIFT
    out, nchest = [], 0
    for ci in sorted(c["chest_cells"], reverse=c["k"] in (111, 423)):    # (as SNES $84 has them)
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
    # exit 0's cells first (the Lunar Ruins' "next floor": ex/field9.asm)
    import gba_events as ev
    for xi, x, y in sorted(c["exit_cells"], key=lambda e: e[0] != 0):
        if (c["k"], xi) in ev.SKIP_EXITS:            # an event's door instead
            continue
        d, ex, ey, face = c["exits"][xi]
        if d in snes_id:
            x0, y0 = conv_maps[d]["crop"]
            dest, ex, ey = snes_id[d] & 0xFF, ex - x0, ey - y0
        else:
            report.append("map %d: exit %d to GBA map %d skipped" % (c["k"], xi, d))
            continue
        out += [x, y, dest, DIRS.get(face, 2) << 6 | (ex & 0x3F), ey]
    return out, nchest


def map_exits(rom, k):
    """GBA map k: its exit records, and {cell: record}."""
    m = load_map(rom, k)
    ep = rom.u32(MAPT + 28 * k + 8) - 0x08000000
    ex = [struct.unpack_from("<HBBBB", rom.g, ep + 12 * i) for i in range(min(64, len(m["exits"])))]
    P = m["planes"][0]
    return ex, {(x, y): ex[P[y][x] - 0x40] for y in range(m["h"]) for x in range(m["w"])
                if 0 <= P[y][x] - 0x40 < len(ex)}


def landings(rom, snes, plan):
    """Where one stands after leaving a room, as on Advance: [(SNES map, x, y,
    x', y')], the square the SNES has and Advance's. Most are the same: on
    the door (the room only says "back"), or a step from it (a record)."""
    plan, exits, out = dict(plan), {}, []

    def gba(k):
        if k not in exits:
            exits[k] = map_exits(rom, k) if k not in WIDE else ([], {})
        return exits[k]
    for n, parts in sorted(plan.items()):
        half, doors = n & 0x100, snes_triggers(snes.root, n)
        for x, y, to, *_ in doors:
            m = half | to
            if to >= 0xFB or m not in plan:
                continue
            back = [(r[3] & 63, r[4] & 63) for r in snes_triggers(snes.root, m) if r[2] < 0xFB and half | r[2] == n]
            back = [c for c in back if abs(c[0] - x) + abs(c[1] - y) < 4]
            if not back and not any(v[1] & 0x10 and v[0] & 3 for v in snes.cells(m).values()):
                continue
            here = back[0] if back else (x, y)
            for k, dx, dy in parts:
                q = gba(k)[1].get((x + dx, y + dy))
                if not q:
                    continue
                there = [(e[1] - dx, e[2] - dy) for e in gba(q[0])[0] if e[0] == k]
                there = [c for c in there if abs(c[0] - x) + abs(c[1] - y) < 4]
                if there and here not in there:
                    c, v = there[0], snes.cells(n).get(there[0])
                    if v and v[0] & 3 and (c == (x, y) or v[2] is None):
                        out.append((n,) + here + c)
                break
    assert len({r[:3] for r in out}) == len(out)
    return out


def snes_triggers(root, mid):
    """The vanilla trigger records (x, y, ...) of SNES map mid."""
    path = root + "/field/data/map_triggers%d_jp.asm" % (1 if mid < 256 else 2)
    src = open(path).read()
    m = re.search(r"MapTriggers%d_%04x:\n((?:\s+\.byte[^\n]*\n)+)" % (1 if mid < 256 else 2, mid & 0xFF), src)
    if not m:
        return []
    b = treasures(mid, bytes(int(x, 16) for x in re.findall(r"\$([0-9a-fA-F]{2})", m.group(1))))
    return [b[i:i + 5] for i in range(0, len(b) - 4, 5)]


# Original maps without Advance's picture (2026-12-29: every trigger, the world's too, every
# event's $FE and the code that sets $1702 looked through): nobody gets there. $0FB-$0FF are
# the worlds' numbers; $17E's only door is in a wall and the map is blank; $07C and $09B are
# the black screen of some scenes.
NO_WAY = {0x01B, 0x022, 0x023, 0x029, 0x06B, 0x06D, 0x06E, 0x07C, 0x07D, 0x082, 0x095, 0x09B, 0x0AE, 0x0AF, 0x0B1,
          0x0B2, 0x0B3, 0x0B4, 0x0B8, 0x0BB, 0x0BE, 0x0BF, 0x0C5, 0x0DB, 0x0DC, 0x0DD, 0x0DE, 0x0DF, 0x0F8, 0x0F9,
          0x0FA, 0x0FB, 0x0FC, 0x0FD, 0x0FE, 0x0FF, 0x10C, 0x11C, 0x130, 0x134, 0x135, 0x139, 0x15D, 0x15E, 0x15F,
          0x162, 0x166, 0x17D, 0x17E}

# G2: SNES maps G0 did not match, from a reverse match (per SNES map, the
# GBA map whose metatiles map consistently onto its layout, checked by
# walkable cells and screenshots): SNES id: [(GBA map, dx, dy)] with GBA
# cell (gx, gy) at SNES (gx - dx, gy - dy)
EXTRA_REP = {
    0x084: [(111, 0, 1)],       # Mt. Ordeals, foot
    0x07e: [(81, 3, -1)],       # Mt. Ordeals
    0x080: [(84, 0, -1)],       # Mt. Hobs, the far side
    0x081: [(82, 4, 0)],
    0x085: [(112, 3, 0)],       # Mt. Ordeals
    # rooms and scenes, by eye and by their cells (one alignment each)
    0x014: [(104, 1, 1)], 0x015: [(115, 0, 0)], 0x02F: [(13, 1, 1)], 0x038: [(23, 1, 1)],
    0x04B: [(90, 1, 1)], 0x04D: [(94, 1, 1)], 0x04E: [(95, 1, 1)], 0x04F: [(96, 1, 1)],
    0x133: [(326, 1, 1)],
    0x053: [(1052, 0, 0)], 0x068: [(1100, 0, 0)], 0x06A: [(1066, 0, 0)], 0x096: [(1069, 0, 0)],
    0x0ad: [(1204, 0, 0)],
    0x136: [(283, 0, -1)],
    0x13a: [(286, -1, 4)],
    # low-confidence G0 matches (small rooms), checked against vanilla
    0x0c0: [(3, -7, -4)], 0x032: [(16, 1, 1)], 0x034: [(18, 1, 1)],
    0x050: [(91, 1, 1)], 0x017: [(110, 1, 1)], 0x0da: [(110, 1, 1)],
    0x119: [(243, 1, 1)], 0x11a: [(246, 1, 1)], 0x132: [(250, 1, 1)],
    0x17a: [(319, 0, 0)],
}

# Cells (x0, y0, x1, y1) of a GBA map one column to the right of the SNES's
# against the rest of it: the door to the Falcon's dock and its catwalk ($11F,
# the Tower of Babil). The event is on the SNES's cell, which was a wall: no way
# to the Falcon until 2026-12-23. They go one to the left; the wall's next
# column fills in.
STRIPS = {k: [(8, 19, 12, 28)] for k in (204, 214)}

# G2: the Enterprise's deck (SNES layout 195) is one GBA map per state: 27
# docked at the stone pier (SNES $C3), 28 in flight (layer B only, flags
# $10: the engine draws a sky behind it). Each flying SNES map takes 28.
REP_OVERRIDE = {m: [(28, -7, -3)] for m in (0x0a3, 0x0a4, 0x0a5, 0x0c6, 0x0d0, 0x0d6,
                                           0x0d7, 0x0d8, 0x0d9)}
# The Land of Summons' town: 286 (its upper floor, $13A) scored higher on
# tiles, but 288 has the town's five doors and its walkable cells
REP_OVERRIDE[0x13C] = [(288, -2, 0)]
# The caves before it: G0 matched them by layer A, which on these maps is the
# floor below (283's shows 284): each got the floor above its own, and the
# first none
REP_OVERRIDE[0x137] = [(284, -1, -1)]
REP_OVERRIDE[0x138] = [(285, 1, 0)]

# G2: the background behind a ship's deck (vanilla: BG2), as the GBA draws
# it on BG3 for its flags-$10 maps: a tilemap resource in tile set 0, layer
# A, repeated (ex/field9.asm Bg2Sky9). Per SNES map, from what the vanilla
# BG2 shows there (GBA event code picks the picture): 0x10A8 the blue sky
# (16 x 16), 0x1265 the underworld seen from above (16 x 32; 0x1277 is one other scene's). Vanilla's
# black ones ($C3 docked, $D6, $D9) stay black. (0x1286 is a darker sky in
# tile set 27, which no map uses.)
SKY, UNDERWORLD = 0x10A8, 0x1265
# The corridor behind Baron's throne, $08A: its walls close in (specials $19 to
# $1B): the SNES jumps to three narrower rooms on BG2, in the quarters its
# layout does not use; Advance puts three pictures over the room (op 6E in
# script 153, 13 x 12 cells of layer A). Until 2026-12-22 BG2 had layer A
# there: the walls stood still and the doors were holes.
CRUSH, CRUSH_W, CRUSH_H = 0x102DC, 13, 12
CRUSH_ROOMS = (((0, 16), 0x2DC), ((16, 16), 0x2DD), ((16, 0), 0x2DE))
BG2_REP = {0x08a: CRUSH, 0x0c0: SKY, 0x0c4: SKY, 0x0a3: SKY, 0x0a4: SKY, 0x0a5: SKY, 0x0d0: SKY,
           0x0d7: SKY, 0x0c6: UNDERWORLD, 0x0d8: UNDERWORLD}

NEW_SKY = {383: SKY}     # new maps with one: Cid's airship (its script's op 6B)

COPIES_FROM = 327        # GBA maps from here on are later copies of places
                         # (Lunar Ruins illusions, epilogue): only used for a
                         # layout that has no original


def rep_plan(root, rom, snes, report):
    """G2: (SNES map, GBA parts) from docs/notes/map_gba_snes.csv (G0's
    match of GBA maps to SNES layouts; its offset is GBA (x, y) = SNES
    (x + dx, y + dy)), high and medium matches. Per SNES layout: copies
    dropped when an original exists, one GBA map per identical picture,
    then non-overlapping GBA maps are parts of one picture; of overlapping
    ones (story states) the version most GBA maps share, then the best
    match, is used for every SNES map of the layout."""
    import csv
    groups = {}
    for r in csv.DictReader(open(root + "/docs/notes/map_gba_snes.csv")):
        if r["confidence"] != "low":
            groups.setdefault(int(r["snes_layout"]), []).append(r)
    new = {k for k, _ in NEW_MAPS}
    plan = []
    for L, rs in sorted(groups.items()):
        maps = [int(m) for m in rs[0]["snes_maps"].split()]
        maps = [m for m in maps if m in snes.prop and snes.bg1(m) == L]
        if not maps:
            report.append("layout %d: no SNES map with it as BG1" % L)
            continue
        rs = [r for r in rs if int(r["gba"]) not in new]
        if any(int(r["gba"]) < COPIES_FROM for r in rs):
            rs = [r for r in rs if int(r["gba"]) < COPIES_FROM]
        rs.sort(key=lambda r: (-float(r["score"]), int(r["gba"])))
        sigs, uniq = {}, []
        for r in rs:
            m = load_map(rom, int(r["gba"]))
            sig = (m["ts"], str(m["layers"]), r["dx"], r["dy"])
            if sig not in sigs:
                sigs[sig] = [r, m, 0]
                uniq.append(sigs[sig])
            sigs[sig][2] += 1
        # the version most GBA maps share first (a shared SNES layout is the
        # same for all its maps), then the best match
        uniq.sort(key=lambda u: (-u[2], -float(u[0]["score"])))
        parts, variants = [], []
        for r, m, _ in uniq:
            box = (int(r["dx"]), int(r["dy"]), m["w"], m["h"])
            if any(overlap(box, b) for _, b in parts):
                variants.append(r["gba"])
            else:
                parts.append(((int(r["gba"]), -int(r["dx"]), -int(r["dy"])), box))
        if not parts:
            continue
        if variants:
            report.append("layout %d (maps %s): GBA %s, variants %s not used" % (
                L, " ".join("%03x" % m for m in maps), " ".join(str(p[0][0]) for p in parts),
                " ".join(variants)))
        plan += [(m, [p for p, _ in parts]) for m in maps]
    done = {m for m, _ in plan}
    plan += [(m, p) for m, p in EXTRA_REP.items() if m not in done]
    plan = [(m, REP_OVERRIDE.get(m, p)) for m, p in plan]
    return sorted(plan)


def overlap(a, b):
    """GBA maps placed at SNES (dx, dy) with size (w, h): overlap of over a
    quarter of the smaller one."""
    x0, y0 = max(a[0], b[0]), max(a[1], b[1])
    x1, y1 = min(a[0] + a[2], b[0] + b[2]), min(a[1] + a[3], b[1] + b[3])
    inter = max(0, x1 - x0) * max(0, y1 - y0)
    return inter * 4 > min(a[2] * a[3], b[2] * b[3])


class AnimTable:
    """Anim9Data (ex/field9.asm TfrBGAnimGfx9): per map, the number of
    animations, then per animation its number of frames and 16 bytes per
    frame: duration, transfers (1-2), then 2 x (vram word address, 24-bit
    graphics, size); a "vram address" from $8000: colours, $8000 | byte in the
    palettes. The duration in calls: every second frame. A map refers to its
    table by offset + 1 (record +24)."""

    def __init__(self, packer):
        self.packer, self.data, self.seen = packer, bytearray(), {}

    def add(self, anim):
        if not anim:
            return 0
        t = bytearray([len(anim)])
        refs = []
        for frames in anim:
            t.append(len(frames))
            for dur, xs in frames:
                assert 1 <= len(xs) <= 2, len(xs)
                t += bytes((dur // 2, len(xs)))
                for vram, data in xs + [(0, b"")] * (2 - len(xs)):
                    label = self.packer.add("Anm", data) if data else None
                    refs.append((len(t) + 2, label))
                    t += vram.to_bytes(2, "little") + bytes(3) + len(data).to_bytes(2, "little")
        key = (bytes(t), tuple(refs))
        if key not in self.seen:
            self.seen[key] = len(self.data)
            self.data += t
            self.refs = getattr(self, "refs", []) + [(self.seen[key] + o, l) for o, l in refs if l]
        return self.seen[key] + 1

    def lines(self):
        out = ["Anim9Data:"]
        fix = dict(self.refs) if hasattr(self, "refs") else {}
        i = 0
        while i < len(self.data):
            if i in fix:
                out.append("        .faraddr %s" % fix[i])
                i += 3
            else:
                out.append("        .byte   $%02x" % self.data[i])
                i += 1
        out.append("        .byte   0")
        return out


# Treasures Advance has elsewhere or with something else in them: {(SNES map, x, y):
# (x, y, item or None)}. Its rooms are drawn here, so until 2026-12-28 two chests of
# Fabul's store and a pot in Mist were in a wall. (test/treasures.py)
TREASURES = {
    (0x000, 29, 29): (29, 28, None), (0x001, 29, 20): (27, 20, None), (0x049, 28, 7): (30, 7, None),
    (0x049, 28, 8): (30, 8, None), (0x049, 28, 9): (30, 9, None), (0x075, 12, 27): (12, 28, None),
    (0x075, 16, 27): (16, 28, None), (0x14C, 16, 7): (15, 7, None),
    (0x000, 12, 10): (12, 10, 0xD4), (0x006, 9, 15): (9, 15, 0xB2), (0x064, 1, 6): (1, 6, 0xCF),
    (0x064, 11, 6): (11, 6, 0xCF), (0x078, 23, 4): (23, 4, 0xCE), (0x119, 6, 3): (6, 3, 0xD1),
    (0x119, 1, 7): (1, 7, 0xAA), (0x128, 6, 3): (6, 3, 0xCF), (0x14D, 29, 26): (29, 26, 0xCB)}


def treasures(mid, b):
    """map mid's trigger records with TREASURES in them (their order, which is
    their flags', stays)"""
    b = bytearray(b)
    for i in range(0, len(b) - 4, 5):
        to = TREASURES.get((mid, b[i], b[i + 1])) if b[i + 2] == 0xFE else None
        if to:
            b[i:i + 2] = bytes(to[:2])
            b[i + 4] = b[i + 4] if to[2] is None else to[2]
    return bytes(b)


def asm_blocks(path, prefix):
    """{index: bytes} of the labels prefix_xxxx in a data .asm file."""
    src = open(path).read()
    out = {}
    for m in re.finditer(r"^%s_([0-9a-f]{4}):\n((?:\s+\.byte[^\n]*\n)+)" % prefix, src, re.M):
        k = int(m.group(1), 16)
        out[k] = bytes(int(x, 16) for x in re.findall(r"\$([0-9a-fA-F]{2})", m.group(2)))
        if prefix.startswith("MapTriggers"):
            out[k] = treasures((256 if prefix[-1] == "2" else 0) | k & 255, out[k])
    return out


class SnesMaps:
    """The vanilla side of G2: map records, BG1 layouts, tile properties
    and trigger lists, from the disassembly's data files."""

    def __init__(self, root):
        d = root + "/field/data/"
        self.root = root
        self.prop = asm_blocks(d + "map_prop_jp.asm", "MapProp")
        self.lay = {i: b for i, b in asm_blocks(d + "sub_tilemap1_jp.asm", "SubTilemap1").items()}
        self.lay.update({256 + i: b for i, b in asm_blocks(d + "sub_tilemap2_jp.asm", "SubTilemap2").items()})
        self.tprop = asm_blocks(d + "tile_prop_jp.asm", "MapTileProp")

    def bg1(self, mid):
        p = self.prop[mid]
        return p[1] + (256 if p[10] & 1 or mid >= 256 else 0)

    def layout(self, L):
        b, out, i = self.lay.get(L, b""), [], 0      # absent: size 0
        while i < len(b) and len(out) < 1024:
            c = b[i]
            i += 1
            if c & 0x80:
                out += [c & 0x7F] * (b[i] + 1)
                i += 1
            else:
                out.append(c)
        return (out + [0] * 1024)[:1024]

    def cells(self, mid):
        """{(x, y): (prop byte 0, prop byte 1, kind)} of the SNES map: kind
        'chest', 'treasure' (a hidden one: the cell keeps its picture and
        passability) or 'trigger' (exits, events), else None."""
        p = self.prop[mid]
        tp = self.tprop[p[2] & 0x0F]
        lay = self.layout(self.bg1(mid))
        out = {}
        for i, t in enumerate(lay):
            out[(i % 32, i // 32)] = (tp[2 * t], tp[2 * t + 1], None)
        was = {(m, x, y): c[1:] for c, (x, y, _) in TREASURES.items() for m in c[:1]}
        for r in snes_triggers(self.root, mid):
            b0, b1, _ = out.get((r[0], r[1]), (0, 0, None))
            ox, oy = was.get((mid, r[0], r[1]), (r[0], r[1]))   # (its picture on the SNES)
            if r[2] != 0xFE:                # an exit or event answers only on a cell
                if not b1 & 0x80:           # with flag $80 (six do not: until 2026-12-23
                    continue                # the Sealed Cave's last two rooms led to
                kind = "trigger"            # each other for ever)
            elif oy < 32 and lay[oy * 32 + ox] in (CHEST_OPEN, CHEST_SHUT):
                kind = "chest"
            else:
                kind = "treasure"           # hidden in a pot, barrel, ...
            if (ox, oy) != (r[0], r[1]):    # one that has moved: shut where it is now, as it
                o0, o1, ok = out[(ox, oy)]  # was; the ground it lay on is what this was. (One
                if kind == "treasure":      # stepped on Baron's river's again, and was nowhere)
                    out[(ox, oy)] = (o0 & ~7 | b0 & 7, o1, ok)
                b0 = b0 & ~7 | o0 & 7
            out[(r[0], r[1])] = (b0, b1, kind)
        return out


def rip_table(path):
    s = open(path).read()
    return bytes(int(x, 16) for x in re.findall(r"\$([0-9a-fA-F]{2})", s[s.index(".byte"):]))


def encounters(rom, root, conv_maps, snes_id):
    """SubBattleRate9 / SubBattleGrp9 (512, by 9-bit map id) and
    SubBattles9 / SubBattlesHi9 (groups x 8 slots): the vanilla tables plus
    one group per new map (its GBA encounter list: the first record).
    Hi: 1 = formation 512 + n (FLD_B10), 2 = n itself on a new map."""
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
            assert all(f >= 256 for f in forms) or max(forms) < 256, (k, forms)
            seen[forms] = len(lo) // 8
            lo += bytes(f & 0xFF for f in forms)
            hi += bytes(1 if f >= 512 else 2 if f < 256 else 0 for f in forms)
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


def read_pool(rom, n):
    """GBA Lunar Ruins pool n: its maps (u16 list ending in FFFF)."""
    p = rom.u32(POOLS + 4 * n) - 0x08000000
    out = []
    while rom.u16(p) != 0xFFFF:
        out.append(rom.u16(p))
        p += 2
    return out


def read_plan(rom, a):
    """A GBA floor plan -> per floor (1-based order): ("map", m) or ("pool", p)."""
    floors = {}
    while True:
        kind, v = rom.u16(a), rom.u16(a + 2)
        if v == 0xFFFF:
            break
        if kind == 0:
            floors[rom.u16(a + 4)] = ("map", v)
        else:
            b = a + 4
            while rom.u16(b) != 0xFFFF:
                floors[rom.u16(b)] = ("pool", v)
                b += 2
        a += 24
    assert sorted(floors) == list(range(1, len(floors) + 1))
    return [floors[f] for f in sorted(floors)]


def ruin_tables(rom, conv_maps):
    """The Lunar Ruins' plans and pools for RuinBuild9 (ex/field9.asm).
    List entries: a new map's index (< $80) or $80 + pool floor j (the
    virtual id); plan bytes: an entry, or $C0 + pool."""
    index = {k: i for i, (k, _) in enumerate(NEW_MAPS)}

    def entry(m):
        return 0x80 | POOL_MAPS.index(m) if m in POOL_MAPS else index[m]
    pools = [read_pool(rom, n) for n in range(11)]
    lines = []
    for name, a in (("RuinPlan9", PLAN_MAIN), ("RuinCPlan9", PLAN_CECIL)):
        plan = read_plan(rom, a)
        b = [entry(v) if t == "map" else 0xC0 | v for t, v in plan]
        lines += ["%s:" % name, "        .byte   %d" % len(b),
                  "        .byte   " + ",".join("$%02x" % v for v in b)]
    data, ofs = [], []
    for p in pools:
        ofs.append(len(data))
        data += [entry(m) for m in p]
    lines += ["F9_FORTUNE = %d" % index[475]]
    lines += ["RuinPoolOfs9:", "        .byte   " + ",".join("%d" % v for v in ofs),
              "RuinPoolLen9:", "        .byte   " + ",".join("%d" % len(p) for p in pools),
              "RuinPoolData9:", "        .byte   " + ",".join("$%02x" % v for v in data),
              "RUIN_POOL_BYTES = %d" % len(data)]
    # which list exit 0 follows: 1 main, 2 Cecil's trial
    main, cecil = read_plan(rom, PLAN_MAIN), read_plan(rom, PLAN_CECIL)
    kind = {}
    for plan, kd in ((main, 1), (cecil, 2)):
        for t, v in plan:
            for m in ([v] if t == "map" else pools[v]):
                kind[m] = kd
    kind[475] = 1                       # (the end of floor 474: ex/field9.asm)
    # arrival on each new map: its own exit 0's target (x, y, dir)
    arr = ["RuinArrive9:"]
    for k, _ in NEW_MAPS:
        c = conv_maps.get(k)
        if c is None:
            x, y, d = 0, 0, 0
        elif not c["exits"]:            # its record is there, no cell uses it: 474, 364 (the end of
            ep = rom.u32(MAPT + 28 * k + 8)         # Cecil's trial), 420 (the bottom: until 2026-12-29
            to, ex, ey, face = struct.unpack_from("<HBBB", rom.g, ep - 0x08000000) if ep else (0, 0, 0, 0)
            if ep and (to == k or k == 420):        # one stood below it, in the void, the last boss out
                x, y, d = ex - c["crop"][0], ey - c["crop"][1], DIRS.get(face, 2)   # of reach)
            else:
                x, y, d = c["w"] // 2, c["h"] - 3, 0
        else:
            _, ex, ey, face = c["exits"][0]
            x, y, d = ex - c["crop"][0], ey - c["crop"][1], DIRS.get(face, 2)
        arr.append("        .byte   %d,%d,%d" % (x, y, d))
    return lines + arr, kind


def encounter_groups(rom, conv_maps):
    """GBA map -> (rate, group) for the new maps, groups numbered as
    encounters() numbers them (after the vanilla 80)."""
    seen, out = {}, {}
    for k in conv_maps:
        p = rom.u32(MAPT + 28 * k + 24)
        if not p:
            continue
        p -= 0x08000000
        forms = tuple(rom.u16(p + 2 * j) for j in range(8))
        seen.setdefault(forms, 80 + len(seen))
        out[k] = (rom.u16(p + 16), seen[forms])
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


# the song of each new map (Advance's numbers, read from it as it plays on the
# map, 2026-12-25; the maps' own scripts start them): gba_actors.song
MAP_SONG = {k: s for s, ks in {
    0x98: (*range(361, 365),),
    0x99: (370, 371, 413, 480,),
    0x9A: (*range(353, 360), 375, *range(378, 383), 414, 465, 468, 481, 490, 495,),
    0xA0: (372,),
    0xA1: (373,),
    0xA2: (366, 395, 396, 417, 422, *range(425, 432), 438, 439, 444, 445, 447, *range(451, 456), *range(459, 465), 466, 467, 478, 489,),
    0xA6: (*range(391, 395),),
    0xA7: (351,),
    0xA8: (390, *range(398, 401), 402, 403, 405, 406, *range(408, 411), 412, 432, 474,),
    0xA9: (365, 448, 458,),
    0xAA: (418, 419,),
    0xAB: (374, 376, 415,),
    0xAC: (352, 368, 433, *range(469, 473), 476, *range(491, 495),),
    0xAE: (377, 383,),
    0xAF: (367, 369, *range(385, 389), 477,),
    0xB1: (475,),
    0xB2: (397, 401, 404,),
    0xB5: (384,),
    0xB7: (441, 450,),
    0xB9: (483,),
    0xBA: (440,),
    0xBC: (407, 411, 479,),
    0xBE: (389, 416, 449, 457,),
    0xC1: (360, 424, *range(434, 438),),
    0xC2: (442, 443, 446, 456, 482,),
    0xC8: (420, 421, 473,),
}.items() for k in ks}
MAP_SONG.update({110: 0xB0, 111: 0xA9, 423: 0xA9})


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

    PACKED = ("Gfx", "Set", "Lay")      # LZSS (tools/lzss9.py, Unpack9)
    packed = {}                         # what was packed before (main keeps it)

    def add(self, kind, data):
        if kind in self.PACKED:
            k = hashlib.sha1(data).digest()
            data = self.packed.get(k) or self.packed.setdefault(k, lzss9.compress(data))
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


def keep(conv, name, store, stamp):
    """Remember what conv.name(arguments) gave (or its ValueError) in the files of
    store: a map that did not change is not converted again. stamp: the ROM and
    this file's text, so another converter starts afresh."""
    import hashlib
    import pickle
    work = getattr(conv, name)
    counters = ("comp_near", "anim_full")

    def f(*a, **kw):
        key = hashlib.sha1(stamp + repr((name, conv.legacy, [type(v).__name__ if isinstance(v, SnesMaps) else v
                                                     for v in a], sorted(kw.items()))).encode()).hexdigest()
        path = os.path.join(store, key)
        if os.path.exists(path):
            r, err, more = pickle.load(open(path, "rb"))
            for c, n in more.items():
                setattr(conv, c, getattr(conv, c, 0) + n)
        else:
            had, r, err = {c: getattr(conv, c, 0) for c in counters}, None, None
            try:
                r = work(*a, **kw)
            except ValueError as e:
                err = str(e)
            more = {c: getattr(conv, c, 0) - had[c] for c in counters}
            pickle.dump((r, err, more), open(path + ".new", "wb"))
            os.replace(path + ".new", path)
        if err is not None:
            raise ValueError(err)
        return r
    setattr(conv, name, f)


def main():
    gba, outdir = sys.argv[1], sys.argv[2]
    rom = Rom(open(gba, "rb").read())
    conv = Converter(rom)
    store = __file__.rsplit("/", 2)[0] + "/build/gba/maps"
    os.makedirs(store, exist_ok=True)
    import hashlib
    stamp = hashlib.sha1(rom.g).digest() + hashlib.sha1(open(__file__, "rb").read()).digest()
    for n in ("convert", "compose"):
        keep(conv, n, store, stamp)
    import gba_tose
    import pickle
    kept = [(rom.cache, "unpacked", gba_tose.__file__), (Packer.packed, "packed", lzss9.__file__)]
    kept = [(d, store + "/%s_%s" % (n, hashlib.sha1(rom.g + open(f, "rb").read()).hexdigest()[:12])) for d, n, f in kept]
    for d, path in kept:
        if os.path.exists(path):
            d.update(pickle.load(open(path, "rb")))
    packer = Packer()
    packer_text = Packer()
    animtab = AnimTable(packer)
    root = __file__.rsplit("/", 2)[0]
    mprop = root + "/field/data/map_prop_jp.asm"
    npc_list = empty_npc_list(root + "/field/data/npc_prop_jp.asm")
    props, exts, report, skipped = [], [], [], []
    treasure = TREASURE_BASE
    import gba_events as ev
    ev.add_translated(rom.g)                # R5: the trials' scripts
    conv_maps = {}
    dests = ev.warp_dests()
    for i, (k, tmpl) in enumerate(NEW_MAPS):
        over = dict(ev.MAP_PROPS.get(k, {}))
        for x, y, _ in ev.MAP_TILES.get(k, []):
            over.setdefault((x, y), (0x03, 0x80))      # event tile: trigger
        if dests.get(k):                                # a warp onto a wall
            gm = load_map(rom, k)                       # cell (the GBA puts
            P1, P2 = gm["planes"]                       # the party there): its
            for x, y in sorted(dests[k]):               # neighbours' levels
                if (x, y) in over or cell_props(P1[y][x], P2[y][x])[0] & 3:
                    continue
                bits = 0
                for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < gm["w"] and 0 <= ny < gm["h"]:
                        p = cell_props(P1[ny][nx], P2[ny][nx])
                        if not p[1] & 0x80:
                            bits |= p[0] & 3
                if bits:
                    over[(x, y)] = (bits, 0)
        try:                          # layers apart, else merged
            conv_maps[k] = conv.convert(k, over, ev.PATCHES.get(k, ()),
                                        split=not os.environ.get("FF4U_G2_MERGED"))
            continue
        except ValueError:
            pass
        try:
            conv_maps[k] = conv.convert(k, over, ev.PATCHES.get(k, ()))
        except ValueError:            # B over A: too many metatiles or tiles
            conv.legacy = True
            try:
                conv_maps[k] = conv.convert(k, over, ev.PATCHES.get(k, ()))
                conv.legacy_maps.append(k)
            except ValueError as e:   # later
                skipped.append(str(e))
            conv.legacy = False
    snes_id = {k: FIRST_ID + min(i, N_REAL) for i, (k, _) in enumerate(NEW_MAPS) if k in conv_maps}
    pools = [read_pool(rom, n) for n in range(10)]
    assert sorted(m for p in pools for m in p) == sorted(POOL_MAPS), pools
    # map dialogue: the GBA strings each map's events show (EF n)
    map_strings = {}

    def string_index(gmap, sid):
        lst = map_strings.setdefault(gmap, [])
        if sid not in lst:
            lst.append(sid)
        return lst.index(sid)
    def warp_resolve(gm, gx, gy):              # GBA map, cell -> SNES warp
        x0, y0 = conv_maps[gm]["crop"]
        return snes_id[gm] & 0xFF, gx - x0, gy - y0, int(snes_id[gm] >= 0x100)
    ev.WARP_RESOLVE = warp_resolve
    ev_bytes = ev.compile_events(string_index)
    ev_names = sorted(ev_bytes)
    ev_index = {n: i for i, n in enumerate(ev_names)}
    tr_names = sorted(ev.TRIGGERS)
    tr_index = {n: i for i, n in enumerate(tr_names)}
    run_chest = 0
    enc = encounter_groups(rom, conv_maps)
    ruin_lines, ruin_kind = ruin_tables(rom, conv_maps)
    new_bg2 = []                    # per new map: its layer A layout (BG2)
    new_sky = []                    # and the sky behind it (SkyAt9)
    new_par = []                    # and where a floor far below lies (par9.asm)
    for i, (k, tmpl) in enumerate(NEW_MAPS):
        mid = FIRST_ID + min(i, N_REAL)
        assert mid & 0xFF < 0xFB
        pool = i >= N_REAL
        c = conv_maps.get(k)
        if c is None:
            props.append(None)
            exts.append(None)
            new_bg2.append("0")
            new_sky.append("0")
            continue
        new_bg2.append(packer.add("Lay", c["bg2lay"]) if c.get("bg2lay") else "0")
        new_sky.append(packer.add("Bg2", c["bg2"]) if c.get("bg2") else "0")
        new_par.append(par_bytes(c.get("par")))
        trig, nchest = triggers(c, conv_maps, snes_id, report)
        for x, y, tname in ev.MAP_TILES.get(k, []):
            x0, y0 = c["crop"]
            trig += trig_record(x - x0, y - y0, tr_index[tname])
        entry = tr_index[ev.MAP_ENTRY[k]] + 1 if k in ev.MAP_ENTRY else 0
        old = k in (111, 423)                   # its chests are SNES $84's (HALL)
        if not old and (run_chest if pool else treasure) + nchest > (RUN_CHESTS if pool else 0x100):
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
        p[7] = __import__('gba_actors').song(MAP_SONG[k])
        p[8] = 0                   # BG2: empty
        p[9] = 0x80 if c.get("bg2") else 0     # (a sky moves by itself, as SNES $C0's)
        p[10] = 0
        if (k, tmpl) in COT:
            title = 128 + 2 + (k - 425) if k >= 425 else 0   # B1-B8
        else:
            title = 128                                      # Lunar Ruins
        # title from MapExt9 +23; none on the way through a trial (Advance, 2026-12-25)
        if (k, tmpl) in HALL:
            title = 0
        p[11] = 0x00 if title and (k < 351 or k > 421 or k in __import__('gba_actors').HUBS) else 0x80
        if old:
            p[12] = map_prop(mprop, tmpl)[12]
        elif pool:                    # per-run flags (EXT9)
            p[12] = run_chest
            run_chest += nchest
        else:
            p[12] = treasure & 0xFF
            treasure += nchest
        props.append(bytes(p))
        half = 0 if (k, tmpl) in COT else 1
        n0 = sum(1 for xi, _, _ in c["exit_cells"] if xi == 0)
        assert len(trig) <= 0x400, "map %d: %d trigger records (TRIG_MAX)" % (k, len(trig) // 5)
        exts.append((c["w"], c["h"], g, len(c["gfx"]), t, lay, nchest, tr, len(trig), half,
                     entry, k, title, animtab.add(c["anim"])) + enc.get(k, (0, 0)) + (2 if old else int(pool),)
                    + ((ruin_kind[k], nchest, n0) if k in ruin_kind and n0 else (0, 0, 0)))
        report.append("%03x gba %d: %dx%d, %d metatiles, %d tiles, %d chests, %d triggers%s%s" % (
            mid, k, c["w"], c["h"], c["nmeta"], c["ntiles"], nchest, len(trig) // 5,
            ", %d door pairs" % c["doors"] if c["doors"] else "",
            ", palette rows %s used as 1" % sorted(c["warn"]) if c["warn"] else "") +
            (", layers apart (A on BG2)" if c.get("bg2lay") else ""))
    report.append("treasure flags used: $%02x-$%02x, run chests %d" % (TREASURE_BASE, treasure - 1, run_chest))
    report.append("translated scripts: %s" % "; ".join(w for w in ev.TRANSLATE_WARN if "op 25" not in w))
    # G2: vanilla maps drawn with their GBA maps
    snes = SnesMaps(root)
    rep_index, rep_lines = [0] * 512, ["RepExt9:"]
    n = 0
    only = os.environ.get("FF4U_G2_ONLY")     # debug builds: these SNES maps only (hex)
    only = {int(x, 16) for x in only.split(",")} if only else None
    for mid, parts in rep_plan(root, rom, snes, report):
        if only is not None and mid not in only:
            continue
        extra = ev.SNES_TILES.get(mid, [])

        def compose_any(bg):
            try:                            # layers apart (BG2), then merged
                return conv.compose(mid, parts, snes, [(x, y) for x, y, _ in extra], bg,
                                    split=not os.environ.get("FF4U_G2_MERGED"))
            except ValueError:              # (FF4U_G2_MERGED: debug builds merged)
                pass
            try:
                return conv.compose(mid, parts, snes, [(x, y) for x, y, _ in extra], bg)
            except ValueError:
                conv.legacy = True
                try:
                    c = conv.compose(mid, parts, snes, [(x, y) for x, y, _ in extra], bg)
                    conv.legacy_maps.append("SNES %03x" % mid)
                    return c
                except ValueError as e:
                    return e
                finally:
                    conv.legacy = False
        c = compose_any(BG2_REP.get(mid))
        if isinstance(c, ValueError) and mid in BG2_REP:
            report.append("SNES %03x: background dropped (%s)" % (mid, c))
            c = compose_any(None)
        if isinstance(c, ValueError):
            report.append("SNES %03x: skipped (%s)" % (mid, c))
            continue
        g = packer.add("Gfx", c["gfx"])
        t = packer.add("Set", c["tset"])
        la = packer.add("Lay", c["layout"])
        rep_index[mid] = n + 1
        n += 1
        rep_lines += ["        .byte   %d,%d" % (c["W"], c["H"]), "        .faraddr %s" % g,
                      "        .word   $%04x" % len(c["gfx"]), "        .faraddr %s" % t,
                      "        .faraddr %s" % la,
                      "        .faraddr %s" % (packer.add("Lay", c["bg2lay"]) if c["bg2lay"] else "0"),
                      "        .faraddr %s" % (packer.add("Trg", b"".join(bytes(trig_record(x, y, tr_index[n])) for x, y, n in extra)) if extra else "0"),
                      "        .word   $%04x" % (5 * len(extra)), "        .res    3",
                      "        .word   $%04x" % animtab.add(c["anim"]),
                      "        .faraddr %s" % (packer.add("Bg2", c["bg2"]) if c["bg2"] else "0"),
                      "        .byte   %d" % c["doors"],    # +26: BG2 background (Bg2Sky9),
                      "        .byte   %d,%d" % par_bytes(c["par"], c["fill"])]     # +29: door pairs (IsDoor9), +30 far floor
        report.append("SNES %03x <- GBA %s: %dx%d, %d metatiles, %d tiles%s%s%s" % (
            mid, " ".join("%d(%+d,%+d)" % p for p in parts), c["W"], c["H"], c["nmeta"],
            c["ntiles"], ", dropped %s (other tile set)" % c["dropped"] if c["dropped"] else "",
            ", background $%04x" % BG2_REP[mid] if c["bg2"] else "",
            ", %d door pairs%s" % (c["doors"], ", doors left shut at %s" % c["door_skip"]
                                   if c["door_skip"] else "") if c["doors"] else "") +
            (", layers apart (A on BG2)" if c["bg2lay"] else "") +
            (", %d cells drawn from the SNES layout" % c["synth"] if c["synth"] else ""))
    report.append("G2: %d vanilla maps drawn from the GBA" % n)
    lines = ["; generated by tools/gba_field.py from the GBA ROM: do not edit", ""]

    def binary(name, banks, segment):           # (as text it was 9 MB to assemble)
        blob = bytearray()
        for n, bank in enumerate(banks):
            if segment:
                lines.append('.segment "%s%d"' % (segment, n))
            for label, data in bank:
                lines.append('%s: .incbin "../build/u/%s", %d, %d' % (label, name, len(blob), len(data)))
                blob.extend(data)
        open(outdir + "/" + name, "wb").write(blob)
    binary("field9_map.bin", packer.banks, "ex_map")
    lines += ['', '.segment "ex_field"', "",
              "F9_IDS = %d                     ; ids $17F + 0 .. F9_IDS - 1" % (N_REAL + 1),
              "F9_VIRT = %d                    ; the pool floors' id: index F9_VIRT + floor" % N_REAL,
              "", "MapProp9:"]
    for p in props:
        if p is None:                 # skipped map: an empty record
            p = bytes(13)
        lines.append("        .byte   " + ",".join("$%02x" % v for v in p))
    lines.append("")
    lines.append("")
    lines += encounters(rom, root, conv_maps, snes_id)
    lines += ruin_lines
    lines.append("")
    lines.append("; 32 bytes: w, h, graphics (24-bit), its size, tile set, layout,")
    lines.append("; treasures, entry trigger script + 1 (high byte), 0, triggers (24-bit),")
    lines.append("; their size, exit half, entry trigger script + 1 (low byte), title")
    lines.append("; (FldMapTitleTbl, 0: none), Anim9Data + 1,")
    lines.append("; encounter rate, encounter group, 1 = per-run chests (pool floor), 2 = the overworld half's,")
    lines.append("; Lunar Ruins list (1 main, 2 Cecil's), exit 0: first record, records")
    lines.append("MapExt9:")
    for e in exts:
        if e is None:
            lines.append("        .res    32")
            continue
        w, h, g, gs, t, lay, tc, tr, tl, half, entry, gk, title, an, erate, egrp, runc, rk, r0, rn = e
        lines.append("        .byte   %d,%d" % (w, h))
        lines.append("        .faraddr %s" % g)
        lines.append("        .word   $%04x" % gs)
        lines.append("        .faraddr %s" % t)
        lines.append("        .faraddr %s" % lay)
        lines.append("        .byte   %d,%d,0" % (tc, entry >> 8))   # +14: entry high byte
        lines.append("        .faraddr %s" % tr)
        lines.append("        .word   $%04x" % tl)
        lines.append("        .byte   %d,%d,%d" % (half, entry & 0xFF, title))
        lines.append("        .word   $%04x" % an)             # +24: Anim9Data + 1
        lines.append("        .byte   %d,%d,%d" % (erate, egrp, runc))   # +26
        lines.append("        .byte   %d,%d,%d" % (rk, r0, rn))   # +29: ruins list, exit 0 records
    lines += ['.segment "ex_rep"', "; per new map (F9_IDX): its layer A layout on BG2 (0: merged)",
              "NewBg2_9:"]
    lines += ["        .faraddr %s" % v for v in new_bg2]
    lines += ["NewSky9:"] + ["        .faraddr %s" % v for v in new_sky]
    lines += ["NewPar9:"] + ["        .byte   %d,%d" % v for v in new_par]
    lines += ["MapRep9:"]
    for j in range(0, 512, 16):
        lines.append("        .word   " + ",".join("$%04x" % v for v in rep_index[j:j + 16]))
    lines += rep_lines
    lines += animtab.lines()
    lines += ['.segment "ex_dlgptr"']           # (ex_field got full)
    lines += ["", "; extended events and trigger scripts (tools/gba_events.py)", "EvtPtr9:"]
    lines += ["        .faraddr F9Evt_%s" % n for n in ev_names]
    lines += ["EV9_%s = %d" % (n.upper(), i) for n, i in ev_index.items()]
    lines.append("PatchPtr9:")                      # GBA op 6E (ex/field9.asm Patch9)
    patch_lines = []
    for i, (k, tmpl) in enumerate(NEW_MAPS):
        c = conv_maps.get(k)
        if not c or not c.get("patched"):
            lines.append("        .faraddr 0")
            continue
        lines.append("        .faraddr F9Patch_%d" % k)
        patch_lines.append("F9Patch_%d:" % k)
        for cells in c["patched"]:
            patch_lines.append("        .byte   %d" % len(cells) + "".join(
                ",%d,%d,$%02x" % cell for cell in cells))
    lines += patch_lines + ['.segment "ex_field"']
    lines.append("TwinPreset9:")                    # the twins' swap (ex/sram9.asm)
    for gm, gx, gy in ev.TWIN_PRESETS:
        m, x, y, half = warp_resolve(gm, gx, gy)
        lines.append("        .byte   $%02x,%d,%d,%d,0" % (m, half, x, y))
    lines.append("TWIN_SW = $%02x" % ev.TWIN_SW)
    import gba_switches
    perm = gba_switches.load()[0]
    for name, v in (("HALL", snes_id[110]), ("FOOT_SHUT", snes_id[111]), ("FOOT_OPEN", snes_id[423]),
                    ("SW_FALLEN", ev.SW_GIANT), ("SW_CLOUD", perm[0x8E9]), ("SW_PATH", perm[0x8EA])):
        lines.append("RR_%s = $%02x" % (name, v & 0xFF))
    lines.append("ExtTrig9Ptrs:")
    lines += ["        .faraddr F9Trg_%s" % n for n in tr_names]
    # the scripts (24-bit pointers): events in ex_evt9e, trigger scripts in
    # ex_trg9 (R5's translated trials outgrew ex_evt9); equal ones shared
    for seg, prefix, names, data in (("ex_evt9e", "F9Evt_", ev_names, lambda n: ev_bytes[n]),
                                     ("ex_trg9", "F9Trg_", tr_names,
                                      lambda n: ev.trigger_bytes(n, ev_index))):
        lines.append('.segment "%s"' % seg)
        first = {}
        for n in names:
            if prefix == "F9Evt_" and n in ev.RAM_EVENTS:   # built at run time
                lines.append("%s%s = $%06x" % (prefix, n, ev.RAM_EVENTS[n]))
                continue
            b = bytes(data(n))
            if b in first:
                lines.append("%s%s = %s%s" % (prefix, n, prefix, first[b]))
                continue
            first[b] = n
            lines.append("%s%s:" % (prefix, n))
            for j in range(0, len(b), 32):
                lines.append("        .byte   " + ",".join("$%02x" % v for v in b[j:j + 32]))
    lines.append('.segment "ex_evt9"')
    # each new map's dialogue table (EF n): 24-bit pointers to GBA strings
    import gba_text
    from gba_dlg import CMD_NOKEY, END, put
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
            if sid in ev.ASKED:         # (a key was awaited first, 2026-12-24)
                put(b, CMD_NOKEY)
            b.append(END)
            tables.append("        .faraddr %s" % packer_text.add("Txt", bytes(b)))
    lines += tables
    lines.append("F9DlgNone:")
    lines.append("        .faraddr F9DlgNone")
    lines.append(".export EvtPtr9, ExtTrig9Ptrs, DlgPtrMap9")
    # strings (GBA text: build output only), in ex_txt9_* (R5: ex_evt9 is full)
    # (two banks since 2026-12-25)
    binary("field9_text.bin", packer_text.banks, "ex_txt9_")
    lines.append('.segment "ex_evt9"')        # (ex/ex.asm goes on in this segment)
    lines += [".pushseg", '.segment "ex_portail"']
    lines.append("Land9:                  ; map, half, x, y -> x, y (ex/land9.asm)")
    land = landings(rom, snes, rep_plan(root, rom, snes, []))
    lines += ["        .byte   $%02x,%d,%d,%d,%d,%d" % (n & 255, n >> 8, x, y, a, b) for n, x, y, a, b in land]
    lines.append("Land9End:")
    lines.append(".popseg")
    print("%d exits land as on Advance, not as on the SNES" % len(land))
    open(outdir + "/field9.asm", "w").write("\n".join(lines) + "\n")
    import gba_actors
    vm, note = gba_actors.assemble(rom.g, NEW_MAPS, ev_index, lambda k: conv_maps[k]["crop"], ev.PATCHES)
    vm += gba_actors.battle_bgs(rom.g, NEW_MAPS)
    open(outdir + "/vm9.asm", "w").write("\n".join(vm) + "\n")
    for d, path in kept:
        pickle.dump(d, open(path + ".new", "wb"))
        os.replace(path + ".new", path)
    report.append(note)
    import progress
    notes = progress.Notes("ff4", "gba_field")
    notes.total("new_map", [k for k, _ in NEW_MAPS])
    for k, _ in NEW_MAPS:
        if k in conv_maps:
            notes.set("new_map", k, "imported")
        else:
            notes.set("new_map", k, "missing", "too many metatiles or tiles")
    notes.total("map_art", range(FIRST_ID))
    for mid in range(FIRST_ID):
        if rep_index[mid]:
            notes.set("map_art", mid, "imported")
        else:
            notes.set("map_art", mid, *(("unused", "no door, event or code leads there; $07C, $09B: a black screen")
                                        if mid in NO_WAY else ("kept_snes", "SNES art")))
    for gm in sorted(map_strings):
        for sid in map_strings[gm]:
            notes.set("map_string", sid, "imported")
    notes.save()
    print("\n".join(report))
    print("skipped: " + ("; ".join(skipped) or "none"))
    print("animations without room for their composites: %d" % getattr(conv, "anim_full", 0))
    print("layer B over A: %d composite tiles to the nearest colours; A over B (metatile "
          "limit): %s" % (getattr(conv, "comp_near", 0),
                          " ".join(str(k) for k in conv.legacy_maps) or "none"))
    print("%d maps, %d banks (%s)" % (len(NEW_MAPS), len(packer.banks),
                                     ", ".join("$%04x" % u for u in packer.used)))


if __name__ == "__main__":
    main()
