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


def main():
    g = open(sys.argv[1], "rb").read()
    outdir = sys.argv[2]
    os.makedirs(outdir, exist_ok=True)
    if "--png" in sys.argv:
        for m in sys.argv[sys.argv.index("--png") + 1:]:
            print(m, png(g, int(m), os.path.join(outdir, "mon%03d.png" % int(m))))
        return
    snes_gfx(g, outdir)


if __name__ == "__main__":
    main()
