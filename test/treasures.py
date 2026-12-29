"""Every treasure of the maps drawn from Advance stands where Advance has it, with
the same thing in it, and one gets to it as on the SNES. Until 2026-12-28 two chests
of Fabul's store and a pot in Mist were in a wall. No emulator.
Run from the repo root: python3 -I test/treasures.py
"""
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'tools')
import levels as L  # noqa: E402
import gba_field as gf  # noqa: E402

NEAR = ((1, 0), (-1, 0), (0, 1), (0, -1))
# maps the SNES has several of with one layout (the Tower of Babil's guarded rooms, the
# chocobos' woods, scenes' copies): Advance's own are other maps than the one drawn from
TWINS = {0x03D, 0x115, 0x116, 0x117, 0x118, 0x0CF, 0x0D1, 0x0D2, 0x0D3, 0x0D4, 0x0B0, 0x0F3, 0x0F5, 0x0F7, 0x11E}
# the SNES's own, which Advance left out (kept): hidden ones, and $16E's behind a wall on both
OURS = {(0x00E, 1, 3), (0x00E, 5, 3), (0x037, 5, 3), (0x062, 8, 8), (0x06F, 13, 14), (0x102, 10, 3),
        (0x102, 25, 5), (0x16E, 23, 19)}
SHUT = {(0x102, 25, 5): 'its passage is not on Advance'}
bad = n = 0


def note(text):
    global bad
    bad += 1
    print('BAD ', text, flush=True)


for (mid, parts), ts in sorted(L.the_plan()):
    theirs = {}
    for k, dx, dy in parts:
        m = gf.load_map(L.rom, k)
        for P in m['planes']:
            for y, row in enumerate(P):
                for x, v in enumerate(row):
                    if 0x20 <= v < 0x40 and v - 0x20 < len(m['chests']):
                        theirs[(x - dx, y - dy)] = m['chests'][v - 0x20]
    mine = {(r[0], r[1]): r for r in gf.snes_triggers('.', mid) if r[2] == 0xFE}
    n += len(mine)
    if mid not in TWINS:
        for c in sorted(set(theirs) - set(mine)):
            note('$%03x: Advance has a treasure at %d,%d' % (mid, *c))
        for c in sorted(set(mine) - set(theirs)):
            if (mid, *c) not in OURS:
                note('$%03x: none on Advance at %d,%d' % (mid, *c))
        for c in sorted(set(mine) & set(theirs)):
            r, t = mine[c], theirs[c]
            gil = (r[4] & 0x7F) * (1000 if r[4] & 0x80 else 10)
            if r[3] & 0x80 and r[4] != t['item'] or not r[3] & 0x80 and (t['item'], t['gil']) != (0xFFFF, gil):
                note('$%03x %d,%d: %02x, on Advance %04x / %d' % (mid, *c, r[4], t['item'], t['gil']))
    if not mine:
        continue
    S = L.snes.cells(mid)
    vs = {k: v[0] for k, v in S.items()}
    us = L.conv.compose(mid, parts, L.snes, walk_only=True)
    ways = set(L.ent.get(mid, ())) | {k for k, v in S.items() if v[2] == 'trigger' or v[1] & 0x10}
    was = {(m, x, y): c[1:] for c, (x, y, _) in gf.TREASURES.items() for m in c[:1]}
    for c in sorted(mine):
        got = []
        for cells, (x, y) in ((vs, was.get((mid, *c), c)), (us, c)):
            at = [(x + i, y + j) for i, j in NEAR if cells.get((x + i, y + j), 0) & 7]
            got.append((bool(at), bool(at) and bool(set().union(*[L.reach(cells, a) for a in at]) & ways)))
        if (got[0][0] and not got[1][0] or got[0][1] and not got[1][1]) and (mid, *c) not in SHUT:
            note('$%03x: no way to the treasure at %d,%d' % (mid, *c))
print('%d treasures' % n)
print('->', '%d BAD' % bad if bad else 'ok')
sys.exit(bool(bad))
