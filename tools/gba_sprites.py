"""P4G G5: character sprites from the GBA.

Usage: python3 -I tools/gba_sprites.py <GBA ROM> <outdir>

- battle_char_pal9.asm: the battle characters' palettes (BattleCharPal, 16 x
  16 colours). The GBA's battle sets (0x0F7B18: 20 sets of 16 pointers,
  +60 the palette: an 8-byte header, 16 colours) keep the SNES art and
  colour order with retouched colours; each SNES palette takes the GBA set
  nearest to it.
- portrait9.asm: the menu portraits (Portrait9: 16 classes x 16 4bpp tiles,
  PortraitPal9: 16 x 16 colours). GBA 0x0F2D48: 15 blocks of 12 images
  (LZ77, an 8-byte header, 16 4bpp tiles: normal, stone, ..., toad, pig,
  mini) and 12 palettes (an 8-byte header, 16 colours); the normal image
  for each SNES class, colour 0 kept from the SNES palette (the window).
  Classes 14-15 (no character) keep the SNES picture.
- sprite9.asm: the field sprites (G5). Each SNES graphic (MapSpriteGfx,
  107) takes the GBA sprite whose frames fit its silhouettes best (GBA
  0x0D6CB8: per entry a palette resource of 16 colours followed by the
  frames, one resource of 4 tiles each); its frames in SNES order as 4bpp,
  and the GBA palette. A fit under 0.8 keeps the SNES art (4bpp, plane 3
  empty) and its palette.
"""
import struct
import sys

# SNES BattleCharPal index -> GBA battle set (nearest palette)
CHAR_PAL = [0, 14, 3, 5, 6, 2, 7, 8, 9, 12, 4, 13, 10, 11, 17, 18]
BSETS = 0x0F7B18
PORTRAITS = 0x0F2D48
# SNES class -> GBA portrait block (None: keep the SNES one)
CLASS_PORTRAIT = [0, 1, 3, 5, 6, 2, 7, 8, 9, 12, 4, 13, 10, 11, None, None]


def lz77(g, off):
    sys.path.insert(0, __file__.rsplit("/", 1)[0])
    from gba_world import lz77 as f
    return f(g, off)


def planar(tile_rows):
    """8 rows of 8 colour indexes -> SNES 4bpp (32 bytes)."""
    out = bytearray(32)
    for y, row in enumerate(tile_rows):
        for x, c in enumerate(row):
            for pl in range(4):
                if c >> pl & 1:
                    out[(pl >> 1) * 16 + y * 2 + (pl & 1)] |= 0x80 >> x
    return bytes(out)


SPRITES = 0x0D6CB8
MIN_FIT = 0.8


def sprite_match(g, root):
    """{SNES graphic: (fit, GBA palette resource, [GBA frame per SNES frame])}"""
    import re
    import numpy as np
    sys.path.insert(0, __file__.rsplit("/", 1)[0])
    import gba_field as gf
    rom = gf.Rom(g)
    src = open(root + "/field/gfx/map_sprite_gfx_jp.asm").read()
    labs = [(int(m.group(1), 16), m.start()) for m in re.finditer(r"^MapSpriteGfx_([0-9a-f]{4}):", src, re.M)]
    snes = {i: bytes(int(x, 16) for x in re.findall(r"\$([0-9a-fA-F]{2})", src[st:(labs[k + 1][1] if k + 1 < len(labs) else len(src))]))
            for k, (i, st) in enumerate(labs)}

    def smask(b, f):
        m = np.zeros((16, 16), bool)
        for q in range(4):
            tb = b[24 * (4 * f + q):24 * (4 * f + q) + 24]
            for y in range(8):
                for x in range(8):
                    bit = 0x80 >> x
                    if tb[2 * y] & bit or tb[2 * y + 1] & bit or tb[16 + y] & bit:
                        m[(q // 2) * 8 + y, (q % 2) * 8 + x] = True
        return m

    def gmask(pr, f):
        p, m = rom.res(pr + 1 + f), np.zeros((16, 16), bool)
        if p is None:
            return m
        for t in range(4):
            b = g[p + 32 * t:p + 32 * t + 32]
            if len(b) < 32:
                break
            for y in range(8):
                for x in range(8):
                    if b[y * 4 + x // 2] >> (4 * (x & 1)) & 15:
                        m[(t // 2) * 8 + y, (t % 2) * 8 + x] = True
        return m
    ents = sorted(set((rom.u16(SPRITES + 4 * i), rom.u16(SPRITES + 4 * i + 2)) for i in range(271)))
    pals = sorted(set(r for r, _ in ents))
    four = {r for r, n in ents if n == 4}
    gm = {}
    for k, pr in enumerate(pals):
        nf = min((pals[k + 1] if k + 1 < len(pals) else pr + 11) - pr - 1, 10)
        if pr in four and nf > 0:
            gm[pr] = [gmask(pr, f) for f in range(nf)]
    iou = lambda a, b: (a & b).sum() / ((a | b).sum() or 1)  # noqa: E731
    out = {}
    for i, b in sorted(snes.items()):
        nf = len(b) // 96
        sm = [smask(b, f) for f in range(nf)]
        best = (0, None, [])
        for pr, G in gm.items():
            fr = [max(range(len(G)), key=lambda j: iou(sm[f], G[j])) for f in range(nf)]
            sc = float(np.mean([iou(sm[f], G[fr[f]]) for f in range(nf)])) if nf else 0
            if sc > best[0]:
                best = (sc, pr, fr)
        out[i] = best
    return out, snes


def sprites(g, root):
    """(per SNES graphic: 4bpp tiles, 16-colour palette, from the GBA?)"""
    import re
    sys.path.insert(0, __file__.rsplit("/", 1)[0])
    import gba_field as gf
    rom = gf.Rom(g)
    match, snes = sprite_match(g, root)
    src = open(root + "/field/gfx/map_sprite_pal.asm").read()
    spal = bytes(int(x, 16) for x in re.findall(r"\$([0-9a-fA-F]{2})", src[src.index("MapSpritePal_0000:"):]))
    out = {}
    for i, b in sorted(snes.items()):
        fit, pr, fr = match[i]
        if fit >= MIN_FIT:
            tiles = bytearray()
            for f in fr:
                p = rom.res(pr + 1 + f)
                for t in range(4):
                    tb = g[p + 32 * t:p + 32 * t + 32]
                    tiles += planar([[tb[y * 4 + x // 2] >> (4 * (x & 1)) & 15 for x in range(8)] for y in range(8)])
            pp = rom.res(pr)
            out[i] = (bytes(tiles), g[pp:pp + 32], True)
        else:
            tiles = bytearray()
            for t in range(len(b) // 24):
                tb = b[24 * t:24 * t + 24]
                tiles += tb[:16] + bytes(tb[16 + y] if k == 0 else 0 for y in range(8) for k in (0, 1))
            out[i] = (bytes(tiles), None, False)
    return out


def portraits(g, root):
    import re
    u32 = lambda a: struct.unpack_from("<I", g, a)[0]  # noqa: E731
    src = open(root + "/menu/gfx/portrait_gfx.asm").read()
    sgfx = bytes(int(x, 16) for x in re.findall(r"\$([0-9a-fA-F]{2})", src[src.index("PortraitGfx_0000:"):]))
    src = open(root + "/menu/gfx/portrait_pal.asm").read()
    spal = bytes(int(x, 16) for x in re.findall(r"\$([0-9a-fA-F]{2})", src[src.index("PortraitPal_0000:"):]))
    gfx, pal = bytearray(), bytearray()
    for cl, blk in enumerate(CLASS_PORTRAIT):
        if blk is None:
            for t in range(16):
                b = sgfx[cl * 384 + 24 * t:cl * 384 + 24 * t + 24]
                gfx += b[:16] + bytes(b[16 + y] if k == 0 else 0 for y in range(8) for k in (0, 1))
            pal += spal[cl * 16:cl * 16 + 16] + bytes(16)
            continue
        a = PORTRAITS + 0x60 * blk
        d = lz77(g, u32(a) - 0x08000000)[8:]
        for t in range(16):
            tb = d[32 * t:32 * t + 32]
            gfx += planar([[tb[y * 4 + x // 2] >> (4 * (x & 1)) & 15 for x in range(8)] for y in range(8)])
        pp = u32(a + 48) - 0x08000000
        pal += spal[cl * 16:cl * 16 + 2] + g[pp + 10:pp + 40]
    return bytes(gfx), bytes(pal)


def main():
    g = open(sys.argv[1], "rb").read()
    out = sys.argv[2]
    u32 = lambda a: struct.unpack_from("<I", g, a)[0]  # noqa: E731
    lines = ["; generated by tools/gba_sprites.py from the GBA ROM: do not edit", "",
             "BattleCharPal:"]
    for i, s in enumerate(CHAR_PAL):
        pp = u32(BSETS + 64 * s + 60) - 0x08000000
        lines.append("BattleCharPal_%04x:" % i)
        lines.append("        .byte   " + ",".join("$%02x" % v for v in g[pp + 8:pp + 40]))
    open(out + "/battle_char_pal9.asm", "w").write("\n".join(lines) + "\n")
    root = __file__.rsplit("/", 2)[0]
    spr = sprites(g, root)
    lines = ["; generated by tools/gba_sprites.py from the GBA ROM: do not edit", ""]
    lines += ['.segment "ex_spr9"', "; per SNES graphic: 4bpp tiles, size, 16 colours (0: the SNES palette)",
              "Sprite9Ptrs:"]
    lines += ["        .faraddr Sprite9_%02x" % i for i in sorted(spr)]
    lines.append("Sprite9Size:")
    lines += ["        .word   $%04x" % len(spr[i][0]) for i in sorted(spr)]
    lines.append("Sprite9PalPtrs:")
    lines += ["        .faraddr %s" % ("Sprite9Pal_%02x" % i if spr[i][1] else "0") for i in sorted(spr)]
    for i in sorted(spr):
        tiles, pal, _ = spr[i]
        lines.append("Sprite9_%02x:" % i)
        for j in range(0, len(tiles), 16):
            lines.append("        .byte   " + ",".join("$%02x" % v for v in tiles[j:j + 16]))
        if pal:
            lines.append("Sprite9Pal_%02x:" % i)
            lines.append("        .byte   " + ",".join("$%02x" % v for v in pal))
    open(out + "/sprite9.asm", "w").write("\n".join(lines) + "\n")
    gfx, pal = portraits(g, root)
    lines = ["; generated by tools/gba_sprites.py from the GBA ROM: do not edit", "",
             '.segment "ex_items"', "Portrait9:"]
    for j in range(0, len(gfx), 16):
        lines.append("        .byte   " + ",".join("$%02x" % v for v in gfx[j:j + 16]))
    lines.append("PortraitPal9:")
    for j in range(0, len(pal), 16):
        lines.append("        .byte   " + ",".join("$%02x" % v for v in pal[j:j + 16]))
    lines.append(".export Portrait9, PortraitPal9")
    open(out + "/portrait9.asm", "w").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
