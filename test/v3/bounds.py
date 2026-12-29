"""One cannot walk where the original has a wall and leave the map, nor step on
a treasure hidden in the scenery (2026-12-22, played: a step on the one in
Baron's river took its record for an exit; the third time the party stood at
0, 0 of nowhere). Every map drawn from the GBA, by its cells' levels as
field/move.asm reads them; then the river itself.
  python3 -I test/v3/bounds.py [rom]"""
import os
import subprocess
import sys
from multiprocessing import Pool
sys.path.insert(0, 'test')
sys.path.insert(0, 'tools')
import gba_field as gf  # noqa: E402

rom = gf.Rom(open('vanilla_gba/ff4a.gba', 'rb').read())
snes, conv = gf.SnesMaps('.'), gf.Converter(rom)
DOORS = gf.snes_entrances('.')
NEAR = ((1, 0), (-1, 0), (0, 1), (0, -1))


def reach(prop, start, gone):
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
            z = p[0] & 3
        q += [(x + dx, y + dy, z) for dx, dy in NEAR if (prop(x + dx, y + dy) or (0, 0))[0] & 3 & z]
    return {c[:2] for c in seen}


def one(a):
    mid, parts = a
    c, bg = None, gf.BG2_REP.get(mid)
    for b, split in ((bg, True), (bg, False), (None, True), (None, False)):
        try:
            c = conv.compose(mid, parts, snes, (), b, split=split)
            break
        except ValueError:
            pass
    if c is None:
        conv.legacy = True
        try:
            c = conv.compose(mid, parts, snes)
        except ValueError:
            return mid, [], []
        finally:
            conv.legacy = False
    W, H, prop, lay, S = c['W'], c['H'], c['tset'][2048:2560], bytes(c['layout']), snes.cells(mid)

    def our(x, y):
        t = lay[y * W + x] if 0 <= x < W and 0 <= y < H else None
        return None if t is None else (prop[2 * t], prop[2 * t + 1])

    def van(x, y):
        return S[(x, y)][:2] if (x, y) in S else None
    step = [p for p, v in S.items() if v[2] == 'treasure' and not v[0] & 3 and our(*p) and our(*p)[0] & 3]
    ex = {(t[0], t[1]) for t in gf.snes_triggers('.', mid) if t[2] < 0xFE}
    gone = ex | {p for p in S if S[p][1] & 0x10}
    start = {p for p in DOORS.get(mid, ()) if van(*p) and van(*p)[0] & 3} | {
        (x + dx, y + dy) for x, y in ex for dx, dy in NEAR
        if van(x + dx, y + dy) and van(x + dx, y + dy)[0] & 3 and (x + dx, y + dy) not in ex}
    out = {(x, y) for y in range(H) for x in range(W) if (x > 31 or y > 31) and our(x, y)[1] & 0x10}
    new = {p for p in reach(our, start, gone | out) - reach(van, start, gone) if p in S}
    return mid, step, sorted(p for p in new if p[0] in (0, 31) or p[1] in (0, 31))


def river(path):
    from retro import Retro, CORES
    r = 'build/test/v3/pool/bounds.sfc'
    subprocess.run(['python3', '-I', 'test/patch_event.py', path, r, 'fe001d1b00ff'], check=True, stdout=subprocess.DEVNULL)
    e = Retro(CORES['.sfc'], r, 'build/test/v3')
    at = set()
    for f in range(2300):
        if f in (900, 1100):
            e.press('start')
        elif f == 1300:
            e.press('a')
        elif f > 1750:
            e.press('down', 1)
        e.run()
        if f > 1750:
            W = e.wram()
            at.add((W[0x1700], W[0x1701] << 8 | W[0x1702], W[0x1706], W[0x1707]))
    return at


if __name__ == '__main__':
    bad = n = 0
    with Pool(int(os.environ.get('FF4_JOBS', 3))) as p:
        for mid, step, edge in p.imap_unordered(one, list(gf.rep_plan('.', rom, snes, [])), 4):
            n += 1
            for what, cells in (('a hidden treasure one steps on', step), ('ground that leads off the map', edge)):
                if cells:
                    bad += 1
                    print('BAD  $%03x: %s at %s' % (mid, what, cells[:4]))
    print('%d maps' % n)
    at = river(sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc')
    good = at == {(3, 0, 29, 27)}                # (it lies at 29,28, as on Advance: he stops before it)
    bad += not good
    print('%s Baron\'s river, down to its treasure: %s' % ('ok  ' if good else 'BAD ', sorted(at)[:6]))
    print('->', '%d BAD' % bad if bad else 'ok')
    sys.exit(bool(bad))
