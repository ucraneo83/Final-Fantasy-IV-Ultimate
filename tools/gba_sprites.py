"""P4G G5: character sprites from the GBA.

Usage: python3 -I tools/gba_sprites.py <GBA ROM> <outdir>

- battle_char_pal9.asm: the battle characters' palettes (BattleCharPal, 16 x
  16 colours). The GBA's battle sets (0x0F7B18: 20 sets of 16 pointers,
  +60 the palette: an 8-byte header, 16 colours) keep the SNES art and
  colour order with retouched colours; each SNES palette takes the GBA set
  nearest to it.
- battle_char_gfx9.asm: the battle figures. Advance has the SNES's own but for
  seven tiles of three walking poses, which are drawn in wrong colours on the
  SNES (Rosa's legs with the left arm up, the paladin's as he runs, two of
  Kain's): FIGURE_FIX takes Advance's.
- portrait9.asm: the menu portraits (Portrait9: 16 classes x 16 4bpp tiles,
  PortraitPal9: 16 x 16 colours). GBA 0x0F2D48: 15 blocks of 12 images
  (LZ77, an 8-byte header, 16 4bpp tiles: normal, toad, pig, mini, each
  normal, stone, KO) and 12 palettes (an 8-byte header, 16 colours); the
  normal image for each SNES class, colour 0 kept from the SNES palette (the
  window). Classes 14-15 (no character) keep the SNES picture.
  PortraitForms9: 16 classes x 8 forms (normal, stone, KO, toad, pig, mini,
  2 spare), each the far address of its image and a spare byte;
  PortFormPal9: their palettes. The GBA shows toad before mini, pig, KO and
  stone, and toads, pigs and minis without the stone or KO tint.
- sprite9.asm: the field sprites (G5). Each SNES graphic (MapSpriteGfx,
  107) takes the GBA sprite whose frames fit its silhouettes best (GBA
  0x0D6CB8: per entry a palette resource of 16 colours followed by the
  frames, one resource of 4 tiles each); its frames in SNES order as 4bpp,
  and the GBA palette. A fit under 0.8 keeps the SNES art (4bpp, plane 3
  empty) and its palette.
"""
import re
import struct
import sys

# SNES BattleCharPal index -> GBA battle set (nearest palette)
CHAR_PAL = [0, 1, 3, 5, 6, 2, 7, 8, 9, 12, 4, 13, 10, 11, 17, 18]
BSETS = 0x0F7B18
# SNES figure -> (its tile, Advance's frame, the tile of its 2 x 3)
FIGURE_FIX = {1: [(0x0C, 2, 4), (0x1C, 6, 4)],
              5: [(0x1C, 6, 4), (0x1D, 6, 5)],
              9: [(0x0C, 2, 4), (0x0D, 2, 5)]}
PORTRAITS = 0x0F2D48
BUTTONS = 0x3D2D84
# the buttons' colours but white (1) and black (6): greys, 0-31
BTN_GREYS = {2: 28, 3: 23, 4: 15, 5: 9, 9: 26, 10: 25, 11: 21}
# SNES class -> GBA portrait block (None: keep the SNES one)
CLASS_PORTRAIT = [0, 1, 3, 5, 6, 2, 7, 8, 9, 12, 4, 13, 10, 11, 14, None]      # (14: Golbez)


def lz77(g, off):
    sys.path.insert(0, __file__.rsplit("/", 1)[0])
    from gba_lz import lz77 as f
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
# What the outlines get wrong (each graphic looked at beside its match,
# 2026-12-23): the characters' frames past the tenth ...
FORCED = {0x3A: (1048, [10, 11]),            # Rosa tied up (was a boy in blue)
          0x35: (1096, [10, 11]),            # Edward playing his harp (without it)
          0x43: (1035, [10, 11]),            # Kain without his helmet (a black robe)
          0x31: (1999, [0, 1])}              # the campfire (the SNES's)
# ... graphics Advance makes of parts: per frame, (palette resource, frame,
# its 8x8 tiles or None for our four, mirrored) ...
EMBRACE = [[(1048, 12, [0, None, 2, None], 0), (1164, 10, [None, 1, None, 3], 0)],
           [(1048, 13, [0, None, 2, None], 0), (1164, 11, [None, 1, None, 3], 0)]]
PIECES = {0x2E: [EMBRACE[0], EMBRACE[0], EMBRACE[1], EMBRACE[1]],     # Cecil and Rosa (an open chest)
          0x46: [[(1724, 0, [0, 1, 4, 5], 0)]],                  # the Fat Chocobo, 32 x 32
          0x47: [[(1724, 0, [2, 3, 6, 7], 0)]],                  # (three quarters were noise)
          0x48: [[(1724, 0, [8, 9, 12, 13], 0)]],
          0x49: [[(1724, 0, [10, 11, 14, 15], 0)]],
          0x6A: [[(1810, 0, [1, 0, 3, 2], 1)]]}                  # Porom in stone: Palom's, mirrored (Rosa)
# ... and what has no match: the SNES's art ($5C, $5D: full squares, noise)
NO_MATCH = (0x5C, 0x5D)


def pieces(g, rom, gr):
    """per tile of graphic gr (PIECES): 64 (None, colour) or None"""
    out = []
    for frame in PIECES[gr]:
        tiles = [[None] * 64 for _ in range(4)]
        for pr, f, src, flip in frame:
            p, pp = rom.res(pr + 1 + f), rom.res(pr)
            for t, s in enumerate(src):
                if s is None:
                    continue
                tb = g[p + 32 * s:p + 32 * s + 32]
                for q in range(64):
                    x = q % 8 ^ (7 if flip else 0)
                    c = tb[q // 8 * 4 + x // 2] >> (4 * (x & 1)) & 15
                    if c:
                        w = rom.u16(pp + 2 * c)
                        tiles[t][q] = (None, ((w & 31) << 3, (w >> 5 & 31) << 3, (w >> 10 & 31) << 3))
        out += tiles
    return out


def walk_frames(gr, fr, snes):
    """The frames a GBA-art graphic's variant holds: fr (the SNES order:
    front, back, side, side), then for an NPC graphic ($0E up) of 4 SNES
    frames whose GBA sprite has its own second front and back frames (GBA
    1 and 3, after 0 and 2), those two (with 8 SNES frames, the party's
    characters and graphic $10, they come after the slot's 32 tiles and go to
    vram step by step: StepNmi9): tiles $10-$17 of the slot, drawn
    for the walk's second step facing down and up (ex/sprite9.asm NpcPose9;
    the SNES mirrors the first frame's legs there instead, 2026-12-18)."""
    if len(snes[gr]) // 96 in (4, 8) and list(fr[:2]) == [0, 2]:
        return list(fr) + [1, 3]
    return list(fr)


def walk_fix(fr, n):
    """A GBA walk sheet (n >= 6 frames) is 0-1 front, 2-3 back, 4-5 side.
    The silhouettes alone cannot tell a front from a back (Rosa's back was
    the GBA's second front step, so she walked up facing down, 2026-12-19):
    when the match is plainly a walk (front in 0-1, both sides in 4-5), use
    that order: front 0, back 2, sides 4 and 5."""
    fr = list(fr)
    if n >= 6 and len(fr) >= 4 and fr[0] in (0, 1) and fr[2] in (4, 5) and fr[3] in (4, 5):
        fr[0:4] = [0, 2, 4, 5]
    return fr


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
        cands = []
        for pr, G in gm.items():
            fr = walk_fix([max(range(len(G)), key=lambda j: iou(sm[f], G[j])) for f in range(nf)], len(G))
            sc = float(np.mean([iou(sm[f], G[fr[f]]) for f in range(nf)])) if nf else 0
            cands.append((sc, pr, fr))
        cands.sort(key=lambda c: -c[0])
        best = cands[0] if cands else (0, None, [])
        # colour variants (same shape): all within 0.02 of the best
        out[i] = best + ([c for c in cands if c[0] >= best[0] - 0.02],)
        if i in FORCED:
            out[i] = (1.0,) + FORCED[i] + ([(1.0,) + FORCED[i]],)
        elif i in PIECES or i in NO_MATCH:
            out[i] = (0.0, None, [], [])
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
        fit, pr, fr = match[i][:3]
        if fit >= MIN_FIT:
            tiles = bytearray()
            for f in walk_frames(i, fr, snes):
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


PLAYER_PAL = [0, 0, 1, 2, 2, 2, 0, 1, 1, 3, 0, 1, 0, 0, 0, 0, 0, 0]   # PlayerPalTbl
# The leader as a mini or a toad: the GBA draws each class's own (its sprite
# table 0x0D6CB8: entries 0-13 the minis, 14-27 the toads, 28-41 the normal
# sprites, in its class order k). The SNES has one graphic for all ($0E
# mini, $0F toad): virtual graphics MINI9 + class and TOAD9 + class instead
# (ex/sprite9.asm LoadPlayer9), frames in the normal sprites' order.
MINI9, TOAD9, N_CLASS = 0x6B, 0x79, 14
STATUS_FRAMES = [0, 2, 4, 5, 6, 7, 8, 9, 1, 3]


def status_sprites(g, match):
    """{virtual graphic: (GBA palette resource, frames)} for the minis and
    toads, by the class's normal sprite (match[class]) found at 28 + k."""
    sys.path.insert(0, __file__.rsplit("/", 1)[0])
    import gba_field as gf
    rom = gf.Rom(g)
    ent = [rom.u16(SPRITES + 4 * i) for i in range(42)]
    out = {}
    for c in range(N_CLASS):
        k = ent.index(match[c][1], 28) - 28
        assert 0 <= k < 14, (c, k)
        out[MINI9 + c] = (ent[k], STATUS_FRAMES)
        out[TOAD9 + c] = (ent[14 + k], STATUS_FRAMES)
    return out


def sprite_usage(root):
    """{MapSpritePal entry: {SNES graphic}}: the party's (entries 0-3) and
    every map's NPCs (13-30: the map's pairs, by the NPC's palette bits)."""
    sys.path.insert(0, __file__.rsplit("/", 1)[0])
    import gba_field as gf
    d = root + "/field/data/"
    prop = gf.asm_blocks(d + "map_prop_jp.asm", "MapProp")
    npcs = gf.asm_blocks(d + "npc_prop_jp.asm", "NPCProp")
    gid = gf.asm_blocks(d + "npc_gfx_id_jp.asm", "NPCGfxID")
    use = {}
    for c in range(0x0E):
        use.setdefault(PLAYER_PAL[c], set()).add(c)
    for e in range(4):                            # pig: any member
        use.setdefault(e, set()).add(0x10)
    for c in range(N_CLASS):                      # each class's mini and toad
        use.setdefault(PLAYER_PAL[c], set()).update((MINI9 + c, TOAD9 + c))
    for mid, p in prop.items():
        half = 1 if mid >= 256 or p[10] & 0x80 else 0
        rec = npcs.get(p[3] + 256 * half, b"")
        for j in range(0, len(rec) - 3, 4):
            if rec[j] == 0:
                break
            g = gid.get(rec[j] + 256 * half, b"\0")[0]
            if g < 0x0E:
                e = PLAYER_PAL[g]
            else:
                sel = (rec[j + 3] & 0x0C) >> 2
                nib = p[6] & 15 if sel < 2 else p[6] >> 4
                e = 13 + 2 * nib + (sel & 1)
            use.setdefault(e, set()).add(g)
    return use


def palette15(px, k=15, it=30):
    """k colours for pixels px (n x 3): weighted k-means over the distinct
    colours, seeded by farthest points (no empty or repeated centres)."""
    import numpy as np
    cols, cnt = np.unique(px, axis=0, return_counts=True)
    if len(cols) <= k:
        return cols
    w = cnt.astype(float)
    c = [cols[w.argmax()]]
    d = ((cols - c[0]) ** 2).sum(1)
    while len(c) < k:
        j = (d * np.sqrt(w)).argmax()
        c.append(cols[j])
        d = np.minimum(d, ((cols - cols[j]) ** 2).sum(1))
    c = np.array(c, float)
    for _ in range(it):
        a = ((cols[:, None, :] - c[None]) ** 2).sum(-1).argmin(1)
        for j in range(k):
            m = a == j
            if m.any():
                c[j] = np.average(cols[m], axis=0, weights=w[m])
    return c


def sprite_variants(g, root):
    """MapSpritePal9 (37 entries x 16 colours) and per SNES graphic its 4bpp
    variants by palette entry: each used entry's colours by k-means over the
    sprites drawn with it (GBA art and palette, or the SNES art in that
    entry's SNES colours), each sprite re-indexed to them."""
    import re
    import numpy as np
    sys.path.insert(0, __file__.rsplit("/", 1)[0])
    import gba_field as gf
    from gba_battle_bg import kmeans
    rom = gf.Rom(g)
    match, snes = sprite_match(g, root)
    status = status_sprites(g, match)
    src = open(root + "/field/gfx/map_sprite_pal.asm").read()
    spal = bytes(int(x, 16) for x in re.findall(r"\$([0-9a-fA-F]{2})", src[src.index("MapSpritePal_0000:"):]))
    rgb = lambda c: ((c & 31) << 3, (c >> 5 & 31) << 3, (c >> 10 & 31) << 3)  # noqa: E731
    scol = lambda e, i: rgb(spal[e * 16 + 2 * i] | spal[e * 16 + 2 * i + 1] << 8) if e * 16 + 2 * i + 1 < len(spal) else (0, 0, 0)  # noqa: E731

    def source(gr, e):
        """per tile: 64 colours (None: see-through); of the GBA colour
        variants, the one nearest to the SNES colours of entry e"""
        if gr in status:                          # a class's own mini / toad
            pr, fr = status[gr]
            pp = rom.res(pr)
            pal = [rgb(rom.u16(pp + 2 * i)) for i in range(16)]
            tiles = []
            for f in fr:
                p = rom.res(pr + 1 + f)
                for t in range(4):
                    tb = g[p + 32 * t:p + 32 * t + 32]
                    tiles.append([pal[c] if c else None for c in
                                  (tb[y * 4 + x // 2] >> (4 * (x & 1)) & 15 for y in range(8) for x in range(8))])
            return tiles
        fit, pr, fr, alts = match[gr]
        if fit >= MIN_FIT and len(alts) > 1:
            want = [scol(e, i) for i in range(1, 8)]

            def far(c):
                pp = rom.res(c[1])
                have = [rgb(rom.u16(pp + 2 * i)) for i in range(1, 16)]
                return sum(min(sum((a - b) ** 2 for a, b in zip(w, h)) for h in have) for w in want)
            fit, pr, fr = min(alts, key=far)[:3]
        tiles = []
        if fit >= MIN_FIT:
            pp = rom.res(pr)
            pal = [rgb(rom.u16(pp + 2 * i)) for i in range(16)]
            for f in walk_frames(gr, fr, snes):
                p = rom.res(pr + 1 + f)
                for t in range(4):
                    tb = g[p + 32 * t:p + 32 * t + 32]
                    tiles.append([pal[c] if c else None for c in
                                  (tb[y * 4 + x // 2] >> (4 * (x & 1)) & 15 for y in range(8) for x in range(8))])
        else:
            b = snes[gr]
            for t in range(len(b) // 24):
                tb = b[24 * t:24 * t + 24]
                px = []
                for y in range(8):
                    for x in range(8):
                        m = 0x80 >> x
                        c = (1 if tb[2 * y] & m else 0) | (2 if tb[2 * y + 1] & m else 0) | (4 if tb[16 + y] & m else 0)
                        px.append(scol(e, c) if c else None)
                tiles.append(px)
        return tiles
    use = sprite_usage(root)
    pal9 = bytearray()
    pals = {}
    for e in range(37):
        if e not in use:
            cols = [0] + [spal[e * 16 + 2 * i] | spal[e * 16 + 2 * i + 1] << 8 if e * 16 + 2 * i + 1 < len(spal) else 0
                          for i in range(1, 8)] + [0] * 8
            pal9 += b"".join(struct.pack("<H", c) for c in cols)
            continue
        # the normal sprites' colours first; the toads and minis (status)
        # only get the slots left (else Rosa's white went to her toad's
        # green, 2026-12-19); their pixels map to the nearest colour
        px = [c for gr in sorted(use[e]) if gr not in status for t in source(gr, e) for c in t if c is not None]
        sx = [c for gr in sorted(use[e]) if gr in status for t in source(gr, e) for c in t if c is not None]
        cents = palette15(np.array(px, float)) if px else np.zeros((0, 3))
        if len(cents) < 15 and sx:
            cents = np.concatenate([cents, palette15(np.array(sx, float), k=15 - len(cents))])
        pals[e] = cents
        cols = [0] + [(int(r) >> 3) | (int(gg) >> 3) << 5 | (int(b) >> 3) << 10 for r, gg, b in cents]
        cols += [0] * (16 - len(cols))
        pal9 += b"".join(struct.pack("<H", c) for c in cols)
    variants = {}
    for e, grs in use.items():
        P = pals[e]
        for gr in grs:
            data = bytearray()
            for t in source(gr, e):
                idx = []
                for c in t:
                    if c is None:
                        idx.append(0)
                    else:
                        idx.append(int(((P - np.array(c, float)) ** 2).sum(1).argmin()) + 1)
                data += planar([idx[y * 8:y * 8 + 8] for y in range(8)])
            variants.setdefault(gr, []).append((e, bytes(data)))
    return bytes(pal9), variants


def npc_sets(g, root):
    """Per-map NPC palettes (G5, 2026-12-18). The SNES gives a map's NPCs four
    OBJ palettes (4-7: NPCProp +3 bits 2-3), taken from shared entries
    13-30; one entry served up to 48 GBA sprites, each with its own GBA
    palette, so k-means over them all gave wrong colours (the Dwarf Castle
    guards). Here each map's slot gets the colours of the graphics in that
    slot on that map only: one GBA sprite: its own palette and pixels; one
    SNES-art graphic: the vanilla entry's colours; several: k-means over
    them. Returns ({map id: (4 keys, 4 x 16 colours)}, {graphic: [(key,
    4bpp data)]}); key: the graphic's variant for that slot (Sprite9Var):
    $20 + n for slot contents n (n < 220)."""
    import numpy as np
    sys.path.insert(0, __file__.rsplit("/", 1)[0])
    import gba_field as gf
    rom = gf.Rom(g)
    match, snes = sprite_match(g, root)
    d = root + "/field/data/"
    prop = gf.asm_blocks(d + "map_prop_jp.asm", "MapProp")
    npcs = gf.asm_blocks(d + "npc_prop_jp.asm", "NPCProp")
    gid = gf.asm_blocks(d + "npc_gfx_id_jp.asm", "NPCGfxID")
    import re
    src = open(root + "/field/gfx/map_sprite_pal.asm").read()
    spal = bytes(int(x, 16) for x in re.findall(r"\$([0-9a-fA-F]{2})", src[src.index("MapSpritePal_0000:"):]))
    rgb = lambda c: ((c & 31) << 3, (c >> 5 & 31) << 3, (c >> 10 & 31) << 3)  # noqa: E731
    bgr = lambda c: (int(c[0]) >> 3) | (int(c[1]) >> 3) << 5 | (int(c[2]) >> 3) << 10  # noqa: E731
    scol = lambda e, i: rgb(spal[e * 16 + 2 * i] | spal[e * 16 + 2 * i + 1] << 8) if e * 16 + 2 * i + 1 < len(spal) else (0, 0, 0)  # noqa: E731

    def member(gr, e):
        """(graphic, its picture source): the GBA palette resource of the
        colour variant nearest to the vanilla entry e's colours, or None:
        the SNES art in entry e's colours."""
        fit, pr, fr, alts = match[gr]
        if gr in PIECES:
            return (gr, -1, None)
        if fit < MIN_FIT:
            return (gr, None, e)
        if len(alts) > 1:
            want = [scol(e, i) for i in range(1, 8)]

            def far(c):
                pp = rom.res(c[1])
                have = [rgb(rom.u16(pp + 2 * i)) for i in range(1, 16)]
                return sum(min(sum((a - b) ** 2 for a, b in zip(w, h)) for h in have) for w in want)
            pr = min(alts, key=far)[1]
        return (gr, pr, None)

    def frames(gr, pr):
        fr = [f for c in match[gr][3] if c[1] == pr for f in [c[2]]][0] if pr != match[gr][1] \
            else match[gr][2]
        return walk_frames(gr, fr, snes)

    def pixels(gr, pr, e):
        """per tile: 64 (colour index in its own palette, colour) or None"""
        tiles = []
        if pr == -1:
            return pieces(g, rom, gr)
        if pr is not None:
            pp = rom.res(pr)
            pal = [rgb(rom.u16(pp + 2 * i)) for i in range(16)]
            for f in frames(gr, pr):
                p = rom.res(pr + 1 + f)
                for t in range(4):
                    tb = g[p + 32 * t:p + 32 * t + 32]
                    tiles.append([(c, pal[c]) if c else None for c in
                                  (tb[y * 4 + x // 2] >> (4 * (x & 1)) & 15 for y in range(8) for x in range(8))])
        else:
            b = snes[gr]
            for t in range(len(b) // 24):
                tb = b[24 * t:24 * t + 24]
                px = []
                for y in range(8):
                    for x in range(8):
                        m = 0x80 >> x
                        c = (1 if tb[2 * y] & m else 0) | (2 if tb[2 * y + 1] & m else 0) | (4 if tb[16 + y] & m else 0)
                        px.append((c, scol(e, c)) if c else None)
                tiles.append(px)
        return tiles

    sets, records, variants = {}, {}, {}
    for mid, p in sorted(prop.items()):
        half = 1 if mid >= 256 or p[10] & 0x80 else 0
        rec = npcs.get(p[3] + 256 * half, b"")
        slots = [set() for _ in range(4)]
        for j in range(0, len(rec) - 3, 4):
            if rec[j] == 0:
                break
            gr = gid.get(rec[j] + 256 * half, b"\0")[0]
            if gr < 0x0E or gr not in snes:
                continue
            sel = (rec[j + 3] & 0x0C) >> 2
            nib = p[6] & 15 if sel < 2 else p[6] >> 4
            slots[sel].add(member(gr, 13 + 2 * nib + (sel & 1)))
        if not any(slots):
            continue
        keys, pals = [], []
        for s in slots:
            key = frozenset(s)
            if not s:
                keys.append(0)
                pals.append([0] * 16)
                continue
            if key not in sets:
                ms = sorted(s, key=lambda m: (m[0], m[1] or 0, m[2] or 0))
                if len(ms) == 1 and ms[0][1] != -1:      # its own colours, as they are
                    gr, pr, e = ms[0]
                    if pr is not None:
                        pp = rom.res(pr)
                        cols = [0] + [rom.u16(pp + 2 * i) for i in range(1, 16)]
                    else:
                        cols = [0] + [bgr(scol(e, i)) for i in range(1, 8)] + [0] * 8
                    remap = {ms[0]: None}
                else:                            # several: k-means over them
                    px = np.array([c for m in ms for t in pixels(*m) for v in t if v for c in [v[1]]], float)
                    cents = palette15(px)
                    cols = [0] + [bgr(c) for c in cents]
                    cols += [0] * (16 - len(cols))
                    remap = {m: cents for m in ms}
                n = len(sets)
                assert n < 220, "too many NPC palette sets"
                sets[key] = (0x20 + n, cols)
                for m in ms:
                    gr = m[0]
                    data = bytearray()
                    for t in pixels(*m):
                        if remap[m] is None:
                            idx = [v[0] if v else 0 for v in t]
                        else:
                            idx = [int(((remap[m] - np.array(v[1], float)) ** 2).sum(1).argmin()) + 1
                                   if v else 0 for v in t]
                        data += planar([idx[y * 8:y * 8 + 8] for y in range(8)])
                    variants.setdefault(gr, []).append((0x20 + n, bytes(data)))
            keys.append(sets[key][0])
            pals.append(sets[key][1])
        records[mid] = (keys, pals)
    return records, variants


# "Miss" over the two tiles of the battle's "ミス" (MiscBattleGfx $1C-$1D):
# fill (colour 2) with an outline (colour 1), like the damage digits
MISS = ["X...X.X.",              # one row down when drawn: M rows 1-6,
        "XX.XX...",              # x-height (i, s) rows 3-6, i's dot row 1
        "X.X.X.X.",
        "X...X.X.",
        "X...X.X.",
        "X...X.X.",
        "........",
        "........"], ["........",
                      "........",
                      "..XX..XX",
                      ".X...X..",
                      "...X...X",
                      ".XX..XX.",
                      "........",
                      "........"]


def misc_gfx(root):
    """MiscBattleGfx with "Miss" in English (the rest is the SNES data)."""
    import re
    src = open(root + "/btlgfx/gfx/misc_sprite_gfx_jp.asm").read()
    b = bytearray(int(x, 16) for x in re.findall(r"\$([0-9a-fA-F]{2})", src[src.index("MiscBattleGfx:"):]))
    for t, rows in zip((0x1C, 0x1D), MISS):
        fill = [[c == "X" for c in r] for r in ["........"] + list(rows[:7])]   # one row down
        px = [[0] * 8 for _ in range(8)]
        for y in range(8):
            for x in range(8):
                if fill[y][x]:
                    px[y][x] = 2
                elif any(0 <= y + dy < 8 and 0 <= x + dx < 8 and fill[y + dy][x + dx]
                         for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    px[y][x] = 1
        tile = bytearray(24)
        for y in range(8):
            for x in range(8):
                c, m = px[y][x], 0x80 >> x
                if c & 1:
                    tile[2 * y] |= m
                if c & 2:
                    tile[2 * y + 1] |= m
                if c & 4:
                    tile[16 + y] |= m
        b[24 * t:24 * t + 24] = tile
    return bytes(b)


# Advance's common drawing of a battle (an 8-byte header): its numbers (tiles 1-10 white,
# 11-20 green, 28-29 "MISS") and the signs over the figures, in one palette of 16. The SNES has both in
# 3bpp with colours 0-7 of OBJ palettes 0 and 6; Advance's go to colours 8-15 there.
COMMON = 0x1E81D0                       # (0x1E7E20: the same with the Japanese "MISS")
COMMON_PAL = 0x1E8588
SIGNS = {**{t: t for t in range(0x20, 0x2D)}, 0x2D: 46, 0x2E: 48, 0x2F: 49}     # (MiscBattleGfx's tile: Advance's)
SIGN_COLOURS = [1, None, 6, 7, 10, 11, 13, 14]                                  # at 8-15 (9: a number's own)


def misc_gfx9(g, snes):
    """MiscBattleGfx (and what is sent with it, the SNES's ShadowGfx) in 4bpp with Advance's
    numbers and signs, at the end the shadow under its figures; the two palettes' upper halves"""
    d = lz77(g, COMMON)[8:]
    pal = struct.unpack("<16H", g[COMMON_PAL:COMMON_PAL + 32])

    def advance(k, to):
        return [[to[d[32 * k + 4 * y + x // 2] >> (4 * (x & 1)) & 15] for x in range(8)] for y in range(8)]
    out = bytearray()
    for t in range(len(snes) // 24):
        if 0x30 <= t < 0x3A:
            px = advance(t - 0x30 + 1, {0: 0, 1: 8, 13: 9})
        elif t in (0x1C, 0x1D):
            px = advance(t, {0: 0, 1: 8, 13: 9})
        elif t in SIGNS:
            px = advance(SIGNS[t], {0: 0, **{c: 8 + i for i, c in enumerate(SIGN_COLOURS) if c}})
        else:
            b = snes[24 * t:24 * t + 24]
            px = [[(b[2 * y] >> (7 - x) & 1) | (b[2 * y + 1] >> (7 - x) & 1) << 1 | (b[16 + y] >> (7 - x) & 1) << 2
                   for x in range(8)] for y in range(8)]
        out += planar(px)
    for k in (50, 51):                                                          # ($0182: 16 dots wide)
        out += planar(advance(k, {0: 0, 1: 8}))
    white, green = [[pal[c] if c else pal[own] for c in SIGN_COLOURS] for own in (13, 12)]
    lines = ["; generated by tools/gba_sprites.py from the GBA ROM: do not edit", "", "MiscGfx9:"]
    lines += ["        .byte   " + ",".join("$%02x" % v for v in out[j:j + 16]) for j in range(0, len(out), 16)]
    lines += ["MiscGfx9Size = $%04x" % len(out), "MiscPal9:"]
    lines += ["        .word   " + ",".join("$%04x" % v for v in p) for p in (white, green)]
    return "\n".join(lines) + "\n"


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


# form -> image of the block (PortraitForms9)
FORMS = [0, 1, 2, 3, 6, 9]


def portrait_forms(g, root, pal):
    """-> (the images but the normal ones, 16 x 8 names, 16 x 8 palettes)"""
    u32 = lambda a: struct.unpack_from("<I", g, a)[0]  # noqa: E731
    images, names, pals = {}, [], bytearray()
    for cl, blk in enumerate(CLASS_PORTRAIT):
        normal, npal = "Portrait9+%d" % (cl * 512), pal[cl * 32:cl * 32 + 32]
        for f in range(8):
            if f == 0 or f >= len(FORMS) or blk is None:
                names.append(normal)
                pals += npal
                continue
            a = PORTRAITS + 0x60 * blk + 4 * FORMS[f]
            d = lz77(g, u32(a) - 0x08000000)[8:]
            tiles = b"".join(planar([[d[32 * t + y * 4 + x // 2] >> (4 * (x & 1)) & 15 for x in range(8)]
                                     for y in range(8)]) for t in range(16))
            names.append("PortForm9_%d" % images.setdefault(tiles, len(images)))
            pp = u32(a + 48) - 0x08000000
            pals += npal[:2] + g[pp + 10:pp + 40]
    return images, names, bytes(pals)


def battle_figures(g, src):
    """BattleCharGfx (the extracted source) with Advance's tiles where the SNES's are wrong"""
    import re
    out, fig, at = [], None, 0
    new = {}
    for c, fixes in FIGURE_FIX.items():
        for tile, frame, k in fixes:
            p = struct.unpack_from("<I", g, BSETS + 64 * CHAR_PAL[c] + 4 * frame)[0] - 0x08000000
            d = lz77(g, p)[8 + 32 * k:]
            new[c, tile] = planar([[d[4 * y + (x >> 1)] >> 4 * (x & 1) & 15 for x in range(8)] for y in range(8)])
    for line in src.splitlines():
        m = re.match(r"BattleCharGfx_([0-9a-f]{4}):", line)
        if m:
            fig, at = int(m.group(1), 16), 0
        b = re.findall(r"\$([0-9a-f]{2})", line) if ".byte" in line else []
        if b and fig is not None:
            v = [new.get((fig, (at + i) >> 5), None) for i in range(len(b))]
            v = [int(x, 16) if t is None else t[(at + i) & 31] for i, (x, t) in enumerate(zip(b, v))]
            line = "        .byte   " + ",".join("$%02x" % x for x in v)
            at += len(b)
        out.append(line)
    return "\n".join(out) + "\n"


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
    open(out + "/battle_char_gfx9.asm", "w").write(battle_figures(g, open(root + "/btlgfx/gfx/battle_char_gfx.asm").read()))
    pal9, variants = sprite_variants(g, root)
    records, npc_var = npc_sets(g, root)
    for gr, vs in npc_var.items():
        variants.setdefault(gr, []).extend(vs)
    lines = ["; generated by tools/gba_sprites.py from the GBA ROM: do not edit", ""]
    lines += ['.segment "ex_field"', "; 37 entries x 16 colours (MapSpritePal with the GBA's colours)",
              "MapSpritePal9:"]
    for j in range(0, len(pal9), 16):
        lines.append("        .byte   " + ",".join("$%02x" % v for v in pal9[j:j + 16]))
    lines.append("; per SNES graphic: its variants (palette entry, 4bpp tiles, size)")
    lines.append("Sprite9Var:")
    lines += ["        .faraddr %s" % ("Spr9V_%02x" % i if i in variants else "Spr9None") for i in range(TOAD9 + N_CLASS)]
    lines.append("Spr9None:")
    lines.append("        .byte   0")
    # per map (9-bit id): its NPC palette record + 1 (0: the shared entries)
    recs, uniq = [], {}
    for mid in range(512):
        r = records.get(mid)
        if r is None:
            recs.append(0)
            continue
        blob = bytes(r[0]) + b"".join(struct.pack("<16H", *c) for c in r[1])
        if blob not in uniq:
            uniq[blob] = len(uniq)
        recs.append(uniq[blob] + 1)
    lines.append('.segment "ex_npcpal"')
    lines.append("; per map: its NPC palettes (NpcSet9 record + 1, 0: none)")
    lines.append("MapNpc9:")
    for j in range(0, 512, 16):
        lines.append("        .word   " + ",".join("%d" % v for v in recs[j:j + 16]))
    lines.append("; 4 variant keys (Sprite9Var), then OBJ palettes 4-7 (4 x 16 colours)")
    lines.append("NpcSet9:")
    for blob in uniq:
        lines.append("        .byte   " + ",".join("$%02x" % v for v in blob[:4]))
        for j in range(4, len(blob), 16):
            lines.append("        .byte   " + ",".join("$%02x" % v for v in blob[j:j + 16]))
    print("NPC palette records: %d maps, %d unique" % (sum(1 for v in recs if v), len(uniq)))
    for i in sorted(variants):
        lines.append("Spr9V_%02x:" % i)
        lines.append("        .byte   %d" % len(variants[i]))
        for e, data in variants[i]:
            lines.append("        .byte   %d" % e)
            lines.append("        .faraddr Spr9_%02x_%d" % (i, e))
            lines.append("        .word   $%04x" % len(data))
    bank, size = 0, 0
    for i in sorted(variants):
        for e, data in variants[i]:
            if size + len(data) > 0x8000:
                bank, size = bank + 1, 0
            if size == 0:
                lines.append('.segment "ex_spr%d"' % bank)
            size += len(data)
            lines.append("Spr9_%02x_%d:" % (i, e))
            for j in range(0, len(data), 16):
                lines.append("        .byte   " + ",".join("$%02x" % v for v in data[j:j + 16]))
    print("sprite variants: %d, banks %d" % (sum(map(len, variants.values())), bank + 1))
    open(out + "/sprite9.asm", "w").write("\n".join(lines) + "\n")
    lines = ["; generated by tools/gba_sprites.py: do not edit", "", "MiscBattleGfx:"]
    mg = misc_gfx(root)
    for j in range(0, len(mg), 16):
        lines.append("        .byte   " + ",".join("$%02x" % v for v in mg[j:j + 16]))
    open(out + "/misc_battle_gfx9.asm", "w").write("\n".join(lines) + "\n")
    src = open(root + "/btlgfx/gfx/shadow_gfx.asm").read()
    shadows = bytes(int(x, 16) for x in re.findall(r"\$([0-9a-fA-F]{2})", src[src.index("ShadowGfx:"):]))
    open(out + "/misc_gfx9.asm", "w").write(misc_gfx9(g, mg + shadows))
    gfx, pal = portraits(g, root)
    lines = ["; generated by tools/gba_sprites.py from the GBA ROM: do not edit", "",
             '.segment "ex_items"', "Portrait9:"]
    for j in range(0, len(gfx), 16):
        lines.append("        .byte   " + ",".join("$%02x" % v for v in gfx[j:j + 16]))
    lines.append("PortraitPal9:")
    for j in range(0, len(pal), 16):
        lines.append("        .byte   " + ",".join("$%02x" % v for v in pal[j:j + 16]))
    lines.append(".export Portrait9, PortraitPal9")
    images, names, pals = portrait_forms(g, root, pal)
    lines += ["", '.segment "ex_portail"', "PortraitForms9:"]
    lines += ["        .faraddr %s\n        .byte   0" % n for n in names]
    lines.append("PortFormPal9:")
    for j in range(0, len(pals), 16):
        lines.append("        .byte   " + ",".join("$%02x" % v for v in pals[j:j + 16]))
    for tiles, i in images.items():
        lines.append("PortForm9_%d:" % i)
        for j in range(0, len(tiles), 16):
            lines.append("        .byte   " + ",".join("$%02x" % v for v in tiles[j:j + 16]))
    # the faces of Fat Chocobo and Namingway (menu/fat9.asm): palette, 32 x 32
    lines.append("Faces9:")
    for img, col in ((0x263B08, 0x263D40), (0x263DA4, 0x263FB4)):
        d = lz77(g, img)[8:8 + 512]
        px = [[[d[32 * n + 4 * y + x // 2] >> (4 * (x & 1)) & 15 for x in range(8)] for y in range(8)] for n in range(16)]
        data = bytes([0, 0]) + g[col + 2:col + 32]
        for t in px:
            for q in (0, 2):
                for row in t:
                    for b in (q, q + 1):
                        data += bytes([sum((v >> b & 1) << (7 - x) for x, v in enumerate(row))])
        assert len(data) == 544
        for j in range(0, len(data), 16):
            lines.append("        .byte   " + ",".join("$%02x" % v for v in data[j:j + 16]))
    # the buttons (menu/btn9.asm): A, B, L, R, four 8x8 tiles each; in the hand's
    # palette (1 black, 2 white) with its free colours 9-15 for the other greys
    d = lz77(g, BUTTONS)[8:]
    lines.append("BtnGfx9:")
    to = dict([(0, 0), (1, 2), (6, 1)] + [(c, 9 + k) for k, c in enumerate(BTN_GREYS)])
    data = b""
    for t in range(4, 20):
        px = [[to[d[32 * t + 4 * y + x // 2] >> (4 * (x & 1)) & 15] for x in range(8)] for y in range(8)]
        data += planar(px)
    for j in range(0, len(data), 16):
        lines.append("        .byte   " + ",".join("$%02x" % v for v in data[j:j + 16]))
    lines.append("BtnPal9:")
    lines.append("        .word   " + ",".join("$%04x" % (v * 0x421) for v in BTN_GREYS.values()))
    lines.append(".export PortraitForms9, PortFormPal9, Faces9, BtnGfx9, BtnPal9")
    print("portraits with ailments: %d images" % len(images))
    open(out + "/portrait9.asm", "w").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
