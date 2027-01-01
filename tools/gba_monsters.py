"""FF4 Advance monster sprites for ff4u (P3 M1).

Reads the user's FF4 Advance (USA) ROM; writes nothing tracked (the output
goes under build/u). Tables (docs/notes/gba_data.md "Monsters"):
  graphics properties 0x0F8018: 12 bytes per record (monsters 0-282, then
    extra records): +0 u16 graphics id (>= $20: record id - $20), +2 kind
    (0 normal, 1, 2/3 Lunar summons and Zeromus EG, $FF battle character),
    +3 width, +4 height (8x8 tiles)
  graphics pointers 0x0F6FC8: 8 bytes per graphics record: palette
    pointer, graphics pointer
  palette: u32 3, u32 colour count, BGR555 colours (colour 0 clear)
  graphics: BIOS LZ77 (header $10); decoded: u32 1, u32 tile count, then
    4bpp tiles (low nibble = left pixel), row-major (width x height)

Usage: python3 -I gba_monsters.py <gba> <outdir> [--png id ...]
"""
import os
import struct
import sys

GFX_PROP = 0x0F8018
GFX_PTRS = 0x0F6FC8
ROM_BASE = 0x08000000


def lz77(g, off):
    """GBA BIOS LZ77 (type $10) at file offset off."""
    assert g[off] == 0x10, hex(g[off])
    size = g[off + 1] | g[off + 2] << 8 | g[off + 3] << 16
    out = bytearray()
    p = off + 4
    while len(out) < size:
        flags = g[p]
        p += 1
        for bit in range(8):
            if len(out) >= size:
                break
            if flags & (0x80 >> bit):
                n = (g[p] >> 4) + 3
                d = ((g[p] & 0x0F) << 8 | g[p + 1]) + 1
                p += 2
                for _ in range(n):
                    out.append(out[-d])
            else:
                out.append(g[p])
                p += 1
    return bytes(out[:size])


def gfx_record(g, m):
    """(graphics record index, kind, width, height) of monster m."""
    r = g[GFX_PROP + m * 12:GFX_PROP + m * 12 + 12]
    gid, kind, w, h = struct.unpack_from("<H", r, 0)[0], r[2], r[3], r[4]
    return (gid - 0x20 if gid >= 0x20 else gid), kind, w, h


def palette(g, rec):
    p = struct.unpack_from("<I", g, GFX_PTRS + rec * 8)[0] - ROM_BASE
    three, n = struct.unpack_from("<II", g, p)
    return [struct.unpack_from("<H", g, p + 8 + 2 * k)[0] for k in range(n)]


def tiles(g, rec):
    """4bpp tiles as lists of 64 colour indices."""
    p = struct.unpack_from("<I", g, GFX_PTRS + rec * 8 + 4)[0] - ROM_BASE
    d = lz77(g, p)
    one, n = struct.unpack_from("<II", d, 0)
    out = []
    for t in range(n):
        b = d[8 + t * 32:8 + t * 32 + 32]
        out.append([(b[k >> 1] >> (4 * (k & 1))) & 0x0F for k in range(64)])
    return out


def snes_4bpp(px):
    """64 colour indices -> 32 bytes of an SNES 4bpp tile."""
    out = bytearray(32)
    for y in range(8):
        for x in range(8):
            c = px[y * 8 + x]
            for plane in range(4):
                if c >> plane & 1:
                    out[(plane >> 1) * 16 + y * 2 + (plane & 1)] |= 0x80 >> x
    return bytes(out)


def snes_3bpp(px):
    """64 colour indices (0-7) -> 24 bytes of an SNES 3bpp tile."""
    out = bytearray(24)
    for y in range(8):
        for x in range(8):
            c = px[y * 8 + x]
            for plane in range(3):
                if c >> plane & 1:
                    out[(16 + y) if plane == 2 else (y * 2 + plane)] |= 0x80 >> x
    return bytes(out)


def png(g, m, path):
    from PIL import Image
    rec, kind, w, h = gfx_record(g, m)
    pal = palette(g, rec)
    ts = tiles(g, rec)
    im = Image.new("RGB", (w * 8, h * 8), (0, 128, 128))
    for t in range(min(len(ts), w * h)):
        tx, ty = t % w, t // w
        for k, c in enumerate(ts[t]):
            if c:
                v = pal[c]
                im.putpixel((tx * 8 + k % 8, ty * 8 + k // 8),
                            ((v & 31) << 3, (v >> 5 & 31) << 3, (v >> 10 & 31) << 3))
    im.save(path)
    return w, h, len(ts), len(pal)


def flatten(g, m, ts, pal, w, h):
    """Kinds 2/3: a tilemap (graphics record +8: u32 2, u32 cells, w, h, pad,
    then u16 per cell: tile | palette << 12) over up to 3 palettes ->
    w x h tiles in one 16-colour palette (15 colours + clear, quantized)."""
    from PIL import Image
    p = struct.unpack_from("<I", g, GFX_PROP + m * 12 + 8)[0] - ROM_BASE
    cells = [struct.unpack_from("<H", g, p + 12 + 2 * i)[0] for i in range(w * h)]
    rgb = Image.new("RGB", (w * 8, h * 8), (0, 0, 0))
    mask = Image.new("1", (w * 8, h * 8), 0)
    for i, c in enumerate(cells):
        t, pl = ts[c & 0x3FF], (c >> 12) & 3
        for kx, v in enumerate(t):
            if v:
                col = pal[pl * 16 + v]
                xy = ((i % w) * 8 + kx % 8, (i // w) * 8 + kx // 8)
                rgb.putpixel(xy, ((col & 31) << 3, (col >> 5 & 31) << 3, (col >> 10 & 31) << 3))
                mask.putpixel(xy, 1)
    q = rgb.quantize(colors=15, method=Image.Quantize.MEDIANCUT)
    qp = (q.getpalette() + [0] * 45)[:45]
    newpal = [0] + [(qp[3 * i] >> 3) | (qp[3 * i + 1] >> 3) << 5 | (qp[3 * i + 2] >> 3) << 10
                    for i in range(15)]
    out = []
    for ty in range(h):
        for tx in range(w):
            out.append([(q.getpixel((tx * 8 + x, ty * 8 + y)) + 1) if mask.getpixel((tx * 8 + x, ty * 8 + y)) else 0
                        for y in range(8) for x in range(8)])
    return out, newpal


def picture(g, m):
    """Picture m of kind 2 or 3 as it is: (its tiles, w x h, each 64 colour
    numbers; per tile which of the three palettes)."""
    rec, kind, w, h = gfx_record(g, m)
    ts = tiles(g, rec)
    p = struct.unpack_from("<I", g, GFX_PROP + m * 12 + 8)[0] - ROM_BASE
    out, which = [], []
    for i in range(w * h):
        c = struct.unpack_from("<H", g, p + 12 + 2 * i)[0]
        t = ts[c & 0x3FF]
        if c & 0x400:
            t = [t[k ^ 7] for k in range(64)]
        if c & 0x800:
            t = [t[k ^ 56] for k in range(64)]
        out.append(t)
        which.append(c >> 12 & 3)
    return out, which


# Dark Kain (monster 280): the last of the GBA's 20 battle sets (gba_sprites.py)
DARK_KAIN = 0x0F7B18 + 64 * 19


def dark_kain(g):
    """-> (2 x 3 tiles, he looks right; 16 colours)"""
    u32 = lambda a: struct.unpack_from("<I", g, a)[0] - ROM_BASE  # noqa: E731
    d = lz77(g, u32(DARK_KAIN))[8:]
    ts = [[(d[32 * t + (k >> 1)] >> (4 * (k & 1))) & 15 for k in range(64)] for t in range(6)]
    return [[ts[t ^ 1][k ^ 7] for k in range(64)] for t in range(6)], \
        [struct.unpack_from("<H", g, u32(DARK_KAIN + 60) + 8 + 2 * i)[0] for i in range(16)]


def shadow_extent(ts, w, h):
    """(first column, width, rows up) of a flying monster's shadow, in tiles
    of its w x h rectangle: under the art's visual mass (3% of the pixels
    trimmed at each side, so tails and feelers do not widen it), below its
    last substantial row (the SNES draws the shadow in the row two below
    that; 'up' moves it from the rectangle's bottom)."""
    W, H = w * 8, h * 8
    op = [[bool(ts[(y // 8) * w + x // 8][(y % 8) * 8 + x % 8]) for x in range(W)] for y in range(H)]
    col = [sum(op[y][x] for y in range(H)) for x in range(W)]
    row = [sum(r) for r in op]
    total = sum(col)
    if not total:
        return 0, w, 0
    acc, x0 = 0, 0
    for x in range(W):
        acc += col[x]
        if acc >= 0.03 * total:
            x0 = x
            break
    acc, x1 = 0, W - 1
    for x in range(W - 1, -1, -1):
        acc += col[x]
        if acc >= 0.03 * total:
            x1 = x
            break
    thr = max(3, 0.2 * max(row))
    bottom = max(y for y in range(H) if row[y] >= thr)
    width = max(2, min(w, round((x1 - x0 + 1) / 8)))
    c0 = max(0, min(w - width, round((x0 + x1 + 1) / 16 - width / 2)))
    return c0, width, h - 1 - bottom // 8


NEW_FIRST, NEW_COUNT = 224, 59           # GBA monsters -> ff4u $100-$13A
GFX_BANK0 = 0xB8                        # ff4u banks $B8-$BF (segments ex_mgfx0-7)
KAIN_ENEMY = 0xCA                       # SNES monster "Dragoon" (enemy Kain)


def snes_gfx(g, outdir):
    """monster_gfx9.asm: 4bpp sprites of the new monsters (normal kinds 0/1)
    in segments ex_mgfx0.., and per new monster: MonsterGfxProp9 (4 bytes,
    bytes 2-3: offset / 8, bank $B8 + n), MonsterGfxSize9, MonsterPal9
    (16 colours), MonsterGfx9Own (1 = these, 0 = the proxy's entry)."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import gba_data
    import re
    proxies = gba_data.monster_proxies(g)
    gfxprop = gba_data.rip_records("btlgfx/data/monster_gfx_prop.asm", "MonsterGfxProp")
    banks = [bytearray()]
    import gba_ai
    gba_ai.load(g)
    props, sizes, pals, own, boss = [], [], [], [], []
    pics, whose, more = [1] * NEW_COUNT, {}, {}      # (ex/pose9.asm)
    shadows = []
    for k in range(NEW_COUNT):
        rec, kind, w, h = gfx_record(g, NEW_FIRST + k)
        if kind == 0xFF:                        # a battle character: Dark Kain
            ts, pal = dark_kain(g)
            data = b"".join(snes_4bpp(t) for t in ts)
            if len(banks[-1]) + len(data) > 0x8000:
                banks.append(bytearray())
            word = (len(banks[-1]) >> 3) | (len(banks) - 1) << 12
            banks[-1] += data
            props.append(bytes([k, 2 * k, word & 0xFF, word >> 8]))
            shadows.append((0, 2, 0))
            sizes.append((2, 3))
            pals.append(pal)
            own.append(1)
            continue
        ts = tiles(g, rec)
        pal = palette(g, rec)
        if not any(any(t) for t in ts) and rec != NEW_FIRST + k:
            rec = NEW_FIRST + k                         # a blank placeholder: its own
            ts, pal = tiles(g, rec), palette(g, rec)
        ids = gba_ai.pictures(NEW_FIRST + k)
        if kind in (2, 3) and w * h <= 256:            # Lunar summons: 3 palettes,
            ts, whose[k] = [], []                       # as they are, tile by tile
            for i in ids:
                assert gfx_record(g, i)[2:] == (w, h) and palette(g, gfx_record(g, i)[0]) == pal, i
                a, b = picture(g, i)
                ts += a
                whose[k] += b
            more[k] = pal[16:48]
            pal = pal[:16]
        elif len(ids) > 1:
            ts = []
            for i in ids:
                r2 = gfx_record(g, i)
                assert r2[2:] == (w, h) and palette(g, r2[0]) == pal, i
                ts += tiles(g, r2[0])[:w * h]
        pics[k] = len(ids)
        if kind == 3 and w * h > 256:                   # Zeromus EG: the boss path
            ts, whose[k] = picture(g, NEW_FIRST + k)
            more[k], pal = pal[16:48], pal[:16]
            uniq, cells = [], []
            for t in ts:
                if not any(t):
                    cells.append(None)
                    continue
                if t not in uniq:
                    uniq.append(t)
                cells.append(uniq.index(t))
            assert len(uniq) <= 0xFD, len(uniq)
            tm, i = bytearray(), 0
            while i < len(cells):
                if cells[i] is None:
                    n = 1
                    while i + n < len(cells) and cells[i + n] is None and n < 255:
                        n += 1
                    tm += bytes([0xFE, n]) if n > 1 else b"\xff"
                    i += n
                else:
                    tm.append(cells[i])
                    i += 1
            data = b"".join(snes_4bpp(t) for t in uniq) + bytes(32 * (255 - len(uniq)))
            if len(banks[-1]) + len(data) > 0x8000:
                banks.append(bytearray())
            off = len(banks[-1])
            banks[-1] += data
            word = (off >> 3) | (len(banks) - 1) << 12
            props.append(bytes([0x80, 0, word & 0xFF, word >> 8]))   # boss 0 (BossGfxProp9)
            shadows.append((0, w, 0))
            sizes.append((w, h))
            pals.append(pal[:16])
            own.append(1)
            boss.append((k, tm))
            continue
        if kind not in (0, 1, 2, 3) or len(ts) < w * h or w * h > 256 or len(pal) != 16:
            props.append(gfxprop[proxies[k]])   # Lunar summons, Zeromus EG: later
            shadows.append((0, w, 0))
            sizes.append((w, h))
            pals.append([0] * 16)
            own.append(0)
            continue
        data = b"".join(snes_4bpp(t) for t in ts[:pics[k] * w * h])
        if len(banks[-1]) + len(data) > 0x8000:
            banks.append(bytearray())
        off = len(banks[-1])
        banks[-1] += data
        word = (off >> 3) | (len(banks) - 1) << 12       # bit 15 clear: 4bpp
        props.append(bytes([k, 2 * k, word & 0xFF, word >> 8]))
        shadows.append(shadow_extent(ts[:w * h], w, h))
        sizes.append((w, h))
        pals.append(pal[:16])
        own.append(1)
    assert len(banks) <= 8
    lines = ["; the new monsters' sprites (tools/gba_monsters.py)"]
    for n, b in enumerate(banks):
        lines += ['.segment "ex_mgfx%d"' % n, "MonsterGfx9_%d:" % n]
        lines += ["        .byte   " + ",".join("$%02x" % v for v in b[i:i + 16]) for i in range(0, len(b), 16)]
    lines += ['.segment "ex_items"', "MonsterGfxProp9:"]
    lines += ["        .byte   " + ",".join("$%02x" % v for v in pp) for pp in props]
    lines += ["MonsterGfxSize9:"] + ["        .byte   %d,%d" % sz for sz in sizes]
    lines += [".pushseg", '.segment "ex_evt9e"', "; flying monsters' shadows: first column, width, rows up",
              "MonsterShadow9:"] + ["        .byte   %d,%d,%d" % sh for sh in shadows] + [".popseg",
              ".export MonsterShadow9"]
    lines += ["MonsterPal9:"] + ["        .word   " + ",".join("$%04x" % c for c in pp) for pp in pals]
    lines += ["MonsterGfx9Own:", "        .byte   " + ",".join("%d" % v for v in own)]
    # BossGfxProp9 (5 bytes: position $XY, size index, palette index,
    # palette slot << 4, tilemap) and BossTilemap9 for the boss-path sprites
    lines.append("BossGfxProp9:")
    for k, tm in boss:
        lines.append("        .byte   $20,%d,%d,$00,0" % (k, 2 * k))
    lines.append("BossTilemap9:")
    for k, tm in boss:
        lines += ["        .byte   " + ",".join("$%02x" % v for v in tm[i:i + 16]) for i in range(0, len(tm), 16)]
    lines.append(".export MonsterGfxProp9")
    # the pictures (ex/pose9.asm)
    lines += [".pushseg", '.segment "ex_ai9"', "; per new monster: how many pictures, the tiles of one",
              "MonPics9:", "        .byte   " + ",".join(map(str, pics)),
              "MonCount9:", "        .word   " + ",".join("%d" % (w * h if w * h <= 256 else 0) for w, h in sizes),
              "; which of three palettes each tile has (0: they have one), the two after the first",
              "MonWhose9:", "        .word   " + ",".join(".loword(MonWhose9_%d)" % k if k in whose else "0" for k in range(NEW_COUNT)),
              "MonMore9:", "        .word   " + ",".join(".loword(MonMore9_%d)" % k if k in more else "0" for k in range(NEW_COUNT))]
    for k, b in whose.items():
        lines.append("MonWhose9_%d:" % k)
        lines += ["        .byte   " + ",".join(map(str, b[i:i + 32])) for i in range(0, len(b), 32)]
    for k, b in more.items():
        lines += ["MonMore9_%d:" % k, "        .word   " + ",".join("$%04x" % c for c in b)]
    lines.append(".popseg")
    open(os.path.join(outdir, "monster_gfx9.asm"), "w").write("\n".join(lines) + "\n")
    print("monster sprites: %d converted, %d banks" % (sum(own), len(banks)))


OLD_COUNT = 0xE0                         # the SNES's monsters: GBA monsters of the same number
# the bosses: per SNES monster, its forms (index of BossGfxProp) -> Advance's picture of
# it and where that lies in the SNES's (pixels). The SNES's tilemaps stay: each of its
# tiles becomes what Advance shows there, and no two places of a tile differ but by a few
# pixels. The others are in REDRAWN; $D6 keeps the SNES's (Advance has no picture of it).
BOSSES = {
    0x98: {59: (152, 0, 0)}, 0x9A: {61: (154, 0, 0)}, 0xA3: {12: (163, 0, 0)}, 0xA5: {14: (165, 0, 0)},
    0xA6: {15: (166, 0, 0)}, 0xA7: {33: (167, 0, 0)}, 0xA8: {34: (168, 8, 0)}, 0xA9: {35: (169, 0, 16)},
    0xAA: {18: (170, 0, 0), 19: (290, 0, 0), 20: (289, -8, 0)}, 0xAB: {23: (171, -8, -8)}, 0xAC: {23: (172, -8, -8)},
    0xAD: {24: (173, 0, 0)}, 0xAE: {25: (174, 0, 0)}, 0xAF: {26: (175, 0, 0)}, 0xB1: {21: (177, 0, 0), 22: (291, 0, 0)},
    0xB6: {37: (182, 0, -16)}, 0xB7: {38: (183, 0, 0)}, 0xB8: {37: (184, 0, -16)}, 0xB9: {29: (185, 0, 0)},
    0xBA: {30: (186, 0, 0)}, 0xBC: {42: (188, 0, 0), 43: (295, 0, 0), 44: (296, 0, 0)},
    0xBD: {46: (189, 0, 0), 45: (297, 0, 0)}, 0xBE: {47: (190, -16, 0), 48: (298, 0, 0)},
    0xC2: {51: (194, 0, 0)}, 0xC5: {56: (197, 0, 0)}, 0xC6: {58: (198, 0, 0)}, 0xC8: {63: (200, 0, 0)},
    0xD4: {39: (212, 0, 0)}, 0xD5: {60: (213, 0, 0)}, 0xD8: {63: (216, 0, 0)}}
# bosses whose drawings lie otherwise: tiles and tilemaps (BossMapV9) of our own, on the
# SNES's field of tiles, standing where the SNES's stand: {form: (picture, x, y)}. Those
# Advance made smaller for its screen are so here too (the user's decision, 2026-12-30).
REDRAWN = {
    0xA1: {0: (325, 0, 0), 1: (288, 0, 0)},                              # the Mist Dragon, its mist
    0xA2: {4: (162, 0, -8), 5: (314, 0, 0), 6: (315, 0, -8), 7: (316, 0, -8), 8: (317, 0, -8),
           9: (318, 0, -8), 10: (319, 0, -8), 11: (320, 0, -8)},         # Octomammoth, arm by arm
    0xA4: {13: (324, 4, 8)},                                             # Mombomb (form 36: the bomb's tiles)
    0xB0: {41: (176, 4, 8)}, 0xB4: {41: (180, 4, 8)}, 0xB3: {27: (179, 0, 8)},
    0xBB: {16: (187, 4, 16), 17: (294, 4, 16)}, 0xBF: {28: (299, 0, 0)},
    0xC0: {54: (192, 0, 7), 53: (300, 0, 7), 55: (301, 0, 7)}, 0xC7: {62: (199, 0, 29)}, 0xC9: {57: (201, 20, 32)},
    0xCF: {2: (272, 8, 0), 3: (303, 0, 0)}}
# the Elemental Lord (Scarmiglione, then Rubicante): his forms are others' too (Scarmiglione's 15,
# Rubicante's 17), with tiles at other places: a set and tilemaps for him alone (BossMapAlt9).
# Until w77 Rubicante's own tilemap lay over his old tiles: scraps (found 2026-12-31).
ALONE = {0xC1: {15: (193, 0, 0), 17: (294, 4, 16)}}
# the other Lord (Cagnazzo) turns into Barbariccia's whirl: her tiles, of the same set as his; her colours
# by FORM_PAL (until w77 she had his)
BORROWED = {0xC2: {52: (291, 0xB1)}}
# forms with colours of their own: a picture that has them (17: Rubicante's own row is the same)
FORM_PAL = {1: 288, 17: 294, 31: 292, 32: 293, 36: 164, 40: 326, 52: 291}
# ordinary monsters Advance made smaller: where they stand in the SNES's rectangle (on its
# ground; the flying ones in its middle)
PLACED = {0x05: (4, 0), 0x0A: (8, 4), 0x16: (4, 9), 0x34: (4, 8), 0x3E: (4, 9), 0x40: (4, 8), 0x41: (4, 16),
          0x44: (4, 8), 0x48: (8, 4), 0x4A: (4, 9), 0x4F: (4, 8), 0x53: (0, 16), 0x63: (4, 16), 0x65: (4, 0),
          0x76: (8, 4), 0x77: (4, 0), 0x91: (4, 8), 0xDD: (4, 16)}
# the same two in their own colours again (Eblan's king and queen; forms 31, 32, the
# SNES's palettes 224, 225): Advance painted them anew, so their tiles lie behind the
# others of the set and their tilemaps are ours (BossMapV9). And Dr. Lugae's second form (40), another
# picture altogether (until w77 it had no tiles of its own: scraps)
RECOLOURED = {31: (0xB9, 292), 32: (0xBA, 293), 40: (0xB8, 326)}
RECOLOURED_AT = {40: (0, 0)}            # (the others stand where their first form stands)
OLD_BANKS = 8                           # segments ex_mgfv0-7, the bosses' ex_mgfv8-15


def boss_tiles(g, forms, size, prop, maps):
    """{SNES tile: 64 colours} of these forms from Advance's pictures, and their palette"""
    new, pals = {}, []
    for form, (i, dx, dy) in forms.items():
        rec, _, gw, gh = gfx_record(g, i)
        ts, pal = tiles(g, rec), palette(g, rec)
        if pal not in pals:
            pals.append(pal)
        w, h = size[prop[form][1] & 63]
        cells, tm = [], maps[prop[form][4]]
        k = 0
        while len(cells) < w * h:
            c = tm[k]
            k += 1
            if c == 0xFE:
                cells += [None] * tm[k]
                k += 1
            else:
                cells.append(None if c == 0xFF else c)

        def dot(x, y):
            x, y = x - dx, y - dy
            return ts[y // 8 * gw + x // 8][y % 8 * 8 + x % 8] if 0 <= x < gw * 8 and 0 <= y < gh * 8 else 0
        for k, c in enumerate(cells[:w * h]):
            if c is not None:                   # (the first form's, where two differ)
                new.setdefault(c, [dot(k % w * 8 + q % 8, k // w * 8 + q // 8) for q in range(64)])
    assert len(pals) == 1, (forms, len(pals))
    return new, pals[0]


def on_field(g, i, dx, dy, w, h):
    """Advance's picture i on a field of w x h tiles, at dx, dy -> its tiles"""
    rec, _, gw, gh = gfx_record(g, i)
    ts = tiles(g, rec)

    def dot(x, y):
        x, y = x - dx, y - dy
        return ts[y // 8 * gw + x // 8][y % 8 * 8 + x % 8] if 0 <= x < gw * 8 and 0 <= y < gh * 8 else 0
    return [[dot(k % w * 8 + q % 8, k // w * 8 + q // 8) for q in range(64)] for k in range(w * h)]


def packed(cells):
    """a boss's tilemap: tile numbers, None: an empty cell"""
    tm, k = bytearray(), 0
    while k < len(cells):
        n = 1
        if cells[k] is None:
            while k + n < len(cells) and cells[k + n] is None and n < 255:
                n += 1
            tm += bytes([0xFE, n]) if n > 1 else b"\xff"
        else:
            tm.append(cells[k])
        k += n
    return tm


# what a monster turns into, in the SNES's order: small, a toad, a pig; an egg
TURNED = [323, 322, 321, 304]


def turned(g):
    """-> their 40 tiles and 16 colours: the SNES has one palette for all four, Advance one
    for each (30 colours together). Colour 1 is black: the flying monsters' shadows have it."""
    from gba_lunar import quantize
    px, count = [], {}
    for i in TURNED:
        rec, _, w, h = gfx_record(g, i)
        pal = palette(g, rec)
        ts = [[pal[c] & 0x7FFF if c else None for c in t] for t in tiles(g, rec)[:w * h]]
        px += ts
        for c in (c for t in ts for c in t if c is not None):
            count[c] = count.get(c, 0) + (3 if w == 2 else 1)       # (the small ones have their say)
    to = quantize(count)
    dark = min(to.values(), key=lambda c: (c & 31) + (c >> 5 & 31) + (c >> 10 & 31))
    to = {c: 0 if v == dark else v for c, v in to.items()}
    pal = [0] + sorted(set(to.values()))
    return [[0 if c is None else pal.index(to[c], 1) for c in t] for t in px], pal + [0] * (16 - len(pal))


def old_gfx(g, outdir):
    """monster_gfxv9.asm: the SNES's own monsters as Advance repainted them (the same
    drawings in 16 colours instead of 8). MonsterGfxPropV9: 4 bytes per monster, as
    MonsterGfxProp (its size index stays; byte 1 the palette in MonsterPalV9; bytes 2-3
    offset / 8 and ex_mgfv0 + n), 0,0,0,0: the SNES's picture stays (enemy characters,
    some bosses, and those whose picture has another size)."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import gba_data
    prop = gba_data.rip_records("btlgfx/data/monster_gfx_prop.asm", "MonsterGfxProp")
    size = [tuple(b) for b in gba_data.rip_records("btlgfx/data/monster_size.asm", "MonsterGfxSize")]
    bprop = gba_data.rip_records("btlgfx/data/boss_gfx_prop.asm", "BossGfxProp")
    maps = gba_data.rip_records("btlgfx/data/boss_tilemap.asm", "BossTilemap")
    # Bosses share their tile sets; in some battles only the first one's is loaded, so who
    # fights together stays together. Others may have a set of their own if they differ.
    fights = [set(r[1:4]) for r in gba_data.rip_records("battle/data/battle_prop_jp.asm", "BattleProp")]
    packs, where, apart = [], {}, []
    for m in sorted(BOSSES):
        new, pal = boss_tiles(g, BOSSES[m], size, bprop, maps)
        src = prop[m][2:4]
        for i, (a, ts, who) in enumerate(packs):
            if a != src:
                continue
            other = {c: t for c, t in new.items() if ts.get(c, t) != t}
            if other and not any(m in f and f & who for f in fights):
                continue
            ts.update({c: t for c, t in new.items() if c not in other})
            who.add(m)
            if other:                           # (painted otherwise for this one)
                assert len(BOSSES[m]) == 1, hex(m)
                apart.append((next(iter(BOSSES[m])), i, other))
            break
        else:
            i = len(packs)
            packs.append((src, new, {m}))
        where[m] = i, pal
    for m, f in BORROWED.items():
        assert all(where[m][0] == where[b][0] for _, b in f.values()), hex(m)
    bmaps = {}

    def behind(form, pack, new):
        """These tiles behind the others of their set, and the form's tilemap with them"""
        ts = packs[pack][1]
        at = {c: max(ts) + 1 + n for n, c in enumerate(sorted(new))}
        tm, k, old = bytearray(), 0, maps[bprop[form][4]]
        while k < len(old):
            tm.append(at.get(old[k], old[k]))
            if old[k] == 0xFE:
                k += 1
                tm.append(old[k])
            k += 1
        bmaps[form] = tm
        ts.update({at[c]: t for c, t in new.items()})
        assert max(ts) <= 0xFD, (form, max(ts))
    for form, pack, other in apart:
        assert sum(form in f for f in BOSSES.values()) == 1, form
        behind(form, pack, other)
    for form, (m, i) in sorted(RECOLOURED.items()):
        dx, dy = RECOLOURED_AT.get(form) or next(iter(BOSSES[m].values()))[1:]
        new, pal = boss_tiles(g, {form: (i, dx, dy)}, size, bprop, maps)
        behind(form, where[m][0], new)
    amaps = {}
    for m, forms in sorted(REDRAWN.items()) + sorted(ALONE.items()):
        uniq = []
        for form, (i, dx, dy) in forms.items():
            w, h = size[bprop[form][1] & 63]
            cells = []
            for t in on_field(g, i, dx, dy, w, h):
                if any(t) and t not in uniq:
                    uniq.append(t)
                cells.append(uniq.index(t) if any(t) else None)
            (amaps if m in ALONE else bmaps)[form] = packed(cells)
        assert len(uniq) <= 0xFD, (hex(m), len(uniq))
        where[m] = len(packs), palette(g, gfx_record(g, next(iter(forms.values()))[0])[0])
        packs.append((None, dict(enumerate(uniq)), {m}))
    packs = [b"".join(snes_4bpp(ts.get(c, [0] * 64)) for c in range(max(ts) + 1)) for _, ts, _ in packs]
    banks, at, pals, props, kept = [bytearray() for _ in range(2 * OLD_BANKS)], {}, [], [], []
    for m in range(OLD_COUNT):
        p = prop[m]
        rec, kind, w, h = gfx_record(g, m)
        if m in where:
            data, pal = packs[where[m][0]], where[m][1]
        elif m in PLACED:
            pal = palette(g, rec)
            data = b"".join(snes_4bpp(t) for t in on_field(g, m, *PLACED[m], *size[p[0] & 63]))
        elif p[0] & 0xC0 or kind == 0xFF or size[p[0] & 63] != (w, h):
            props.append(bytes(4))
            kept.append(m)
            continue
        else:
            ts, pal = tiles(g, rec), palette(g, rec)
            assert len(ts) >= w * h and len(pal) == 16, m
            data = b"".join(snes_4bpp(t) for t in ts[:w * h])
        if data not in at:
            n = next(n for n, b in enumerate(banks) if n >= OLD_BANKS * (m in where) and len(b) + len(data) <= 0x8000)
            assert m in where or n < OLD_BANKS
            at[data] = (len(banks[n]) >> 3) | n % OLD_BANKS << 12
            banks[n] += data
        if pal not in pals:
            pals.append(pal)
        props.append(bytes([p[0], pals.index(pal), at[data] & 0xFF, at[data] >> 8]))
    fpal = [0] * 64
    for form, i in FORM_PAL.items():
        pal = palette(g, gfx_record(g, i)[0])
        if pal not in pals:
            pals.append(pal)
        fpal[form] = pals.index(pal) + 1
    assert len(pals) <= 256, len(pals)
    # (the pictures go into btlgfx: ex.asm has nearly as many segments as ca65 allows, 256)
    lines = ["; the SNES's monsters, Advance's pictures (tools/gba_monsters.py)", ".pushseg", ".export MonsterGfxV9_0"]
    for n, b in enumerate(banks):
        lines += ['.segment "ex_mgfv%d"' % n, "MonsterGfxV9_%d:" % n]
        lines += ["        .byte   " + ",".join("$%02x" % v for v in b[i:i + 16]) for i in range(0, len(b), 16)]
    open(os.path.join(outdir, "monster_picv9.asm"), "w").write("\n".join(lines + [".popseg"]) + "\n")
    lines = ["; the SNES's monsters as Advance has them: tables (tools/gba_monsters.py)", ".pushseg", ".import MonsterGfxV9_0: far",
             '.segment "ex_mgfvp"', "MonsterGfxPropV9:"]
    lines += ["        .byte   " + ",".join("$%02x" % v for v in pp) for pp in props]
    lines += ["MonsterPalV9:"] + ["        .word   " + ",".join("$%04x" % c for c in pp) for pp in pals]
    ts, pal = turned(g)
    assert len(ts) == 40
    data = b"".join(snes_4bpp(t) for t in ts)
    lines += [".export TurnedGfx9", "TurnedGfx9:                             ; small, toad, pig, egg"]
    lines += ["        .byte   " + ",".join("$%02x" % v for v in data[i:i + 16]) for i in range(0, len(data), 16)]
    lines += ["TurnedPal9:", "        .word   " + ",".join("$%04x" % c for c in pal)]
    lines += ["BossMapV9:                              ; per form: a tilemap of ours, 0: the SNES's"]
    lines += ["        .word   " + (".loword(BossMapV9_%d)" % b if b in bmaps else "0") for b in range(64)]
    (alone,) = ALONE
    word = props[alone][2] | props[alone][3] << 8
    lines += ["BossAlt9 = $%04x                        ; whose tiles are his alone, his forms and their tilemaps" % word,
              "BossAltForms9:  .byte   " + ",".join(map(str, amaps)),
              "BossMapAlt9:    .word   " + ",".join(".loword(BossMapAlt9_%d)" % b for b in amaps)]
    for b, tm in amaps.items():
        lines += ["BossMapAlt9_%d:" % b, "        .byte   " + ",".join("$%02x" % v for v in tm)]
    assert len(amaps) == 2
    for b, tm in bmaps.items():
        lines += ["BossMapV9_%d:" % b, "        .byte   " + ",".join("$%02x" % v for v in tm)]
    lines += ["BossPalV9:                              ; per form: a palette of its own + 1, 0: the monster's",
              "        .byte   " + ",".join(map(str, fpal)), ".popseg"]
    open(os.path.join(outdir, "monster_gfxv9.asm"), "w").write("\n".join(lines) + "\n")
    print("the SNES's monsters: %d from Advance (%d pictures, %d palettes, %d KB), %d kept" % (
        OLD_COUNT - len(kept), len(at), len(pals), sum(map(len, banks)) // 1024, len(kept)))


def main():
    g = open(sys.argv[1], "rb").read()
    outdir = sys.argv[2]
    os.makedirs(outdir, exist_ok=True)
    if "--png" in sys.argv:
        for m in sys.argv[sys.argv.index("--png") + 1:]:
            print(m, png(g, int(m), os.path.join(outdir, "mon%03d.png" % int(m))))
        return
    snes_gfx(g, outdir)
    old_gfx(g, outdir)


if __name__ == "__main__":
    main()
