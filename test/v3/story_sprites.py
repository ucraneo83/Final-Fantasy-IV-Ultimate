"""The field graphics the outlines alone matched wrongly (tools/gba_sprites.py
FORCED, PIECES, NO_MATCH; found in the Tower of Zot, 2026-12-23: Cecil held an
open chest for Rosa): on every map that has one, the ROM's variant for its slot,
in that map's colours, is Advance's picture, pixel by pixel.
Run from the repo root: python3 -I test/v3/story_sprites.py
"""
import sys
sys.path.insert(0, 'tools')
import gba_field as gf  # noqa: E402
import gba_sprites as gs  # noqa: E402

g = open('vanilla_gba/ff4a.gba', 'rb').read()
ROM = open('rom/ff4u.sfc', 'rb').read()
rom = gf.Rom(g)
rec, var = gs.npc_sets(g, '.')
colour = {k: p for keys, pals in rec.values() for k, p in zip(keys, pals)}
bad = looks = 0


def rgb5(c):
    return tuple(v >> 3 for v in c)


def advance(gr):
    """per tile: 64 colours (0-31) or None"""
    if gr in gs.PIECES:
        return [[rgb5(q[1]) if q else None for q in t] for t in gs.pieces(g, rom, gr)]
    pr, fr = gs.FORCED[gr]
    out, pp = [], rom.res(pr)
    for f in fr:
        p = rom.res(pr + 1 + f)
        for t in range(4):
            px = [g[p + 32 * t + q // 2] >> 4 * (q & 1) & 15 for q in range(64)]
            out.append([tuple(rom.u16(pp + 2 * c) >> s & 31 for s in (0, 5, 10)) if c else None for c in px])
    return out


for gr in sorted(set(gs.PIECES) | set(gs.FORCED)):
    want = advance(gr)
    assert var.get(gr), hex(gr)
    for key, data in var[gr]:
        pal, off, worst = colour[key], 0, 0
        if ROM.find(data) < 0:
            print('BAD  graphic $%02x, set %d: not in the ROM' % (gr, key))
            bad += 1
            continue
        for n, t in enumerate(want):
            for q in range(64):
                b = data[32 * n + q // 8 * 2:32 * n + q // 8 * 2 + 2] + data[32 * n + 16 + q // 8 * 2:32 * n + 18 + q // 8 * 2]
                c = sum((b[k] >> (7 - q % 8) & 1) << k for k in range(4))
                looks += 1
                if (c == 0) != (t[q] is None):
                    off += 1
                elif c:
                    worst = max(worst, max(abs((pal[c] >> s & 31) - v) for s, v in zip((0, 5, 10), t[q])))
        good = not off and worst <= (7 if gr == 0x2E else 6) # (several graphics may share 15 colours;
                                                             # the embrace: two people's)
        bad += not good
        print('%s graphic $%02x, set %d: %d pixels of another shape, colours %d of 31 off at most' % (
            'ok  ' if good else 'BAD ', gr, key, off, worst))
for gr in gs.NO_MATCH:
    good = all(m[1] is None for m in [gs.sprite_match(g, '.')[0][gr]])
    bad += not good
print('%d pixels -> %s' % (looks, '%d BAD' % bad if bad else 'ok'))
sys.exit(bool(bad))
