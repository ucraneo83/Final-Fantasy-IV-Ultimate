"""Every vanilla map drawn from the GBA can be walked as on the SNES: from each
way in, each exit and event the SNES's own map reaches is reached on ours
(rules: field/move.asm CheckTilePass). Runs the converter
(tools/gba_field.py); no emulator. Until 2026-12-22 Tellah's way on through the
Underground Waterway ($06F) was shut (gba_field.walk_levels).
Run from the repo root: python3 -I test/levels.py [-all]   (-all: known ones too)
"""
import hashlib
import os
import pickle
import sys
from collections import deque
from multiprocessing import Pool
sys.path.insert(0, 'tools')
import gba_field as gf  # noqa: E402

KNOWN = {}                              # {map: cells left out on purpose (why)}


def reach(cells, start):
    """{(x, y)}: cells: {(x, y): property byte 0}"""
    seen, q = set(), deque()

    def enter(x, y, lv):
        p = cells.get((x, y), 0)
        if not p & 7 or not (p & 4 or p & lv):
            return
        s = (x, y, lv if p & 4 else p & 3)
        if s not in seen:
            seen.add(s)
            q.append(s)
    enter(*start, cells.get(start, 0) & 3 or 1)
    while q:
        x, y, lv = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            enter(x + dx, y + dy, lv)
    return {(x, y) for x, y, _ in seen}


rom = gf.Rom(open('vanilla_gba/ff4a.gba', 'rb').read())
snes, ent, conv = gf.SnesMaps('.'), gf.snes_entrances('.'), gf.Converter(rom)


def one(job):
    """a map: [(entrance, exit or event out of reach, does Advance shut it)]"""
    mid, parts = job
    S = snes.cells(mid)
    vs = {k: v[0] for k, v in S.items()}
    us = conv.compose(mid, parts, snes, walk_only=True)
    want, lost = {k for k, v in S.items() if v[2] == 'trigger'}, {}
    for s in sorted(ent.get(mid, ())):
        if vs.get(s, 0) & 3:
            for t in want & reach(vs, s) - reach(us, s):
                lost.setdefault(t, s)
    # the other way round: an exit or event the SNES's map has in a wall (dead
    # there) must not answer on ours (a wall of the Tower of Babil sent one to
    # Mysidia, one on the Moon to no map, until 2026-12-23)
    dead = [t for t in want if not vs[t] & 7 and us.get(t, 0) & 7]
    return mid, sorted((s, t) for t, s in lost.items()) + [(None, t) for t in dead]


def the_plan():
    """rep_plan takes 20 s: kept in build/, named after what it is made from"""
    h = hashlib.sha1()
    for f in ('tools/gba_field.py', 'docs/notes/map_gba_snes.csv'):
        h.update(open(f, 'rb').read())
    path = 'build/test/levels_%s.pkl' % h.hexdigest()[:16]
    if not os.path.exists(path):
        plan = [(tuple(j), gf.load_map(rom, j[1][0][0])['ts']) for j in gf.rep_plan('.', rom, snes, [])]
        os.makedirs('build/test', exist_ok=True)
        with open(path + '.%d' % os.getpid(), 'wb') as f:
            pickle.dump(plan, f)
        os.replace(path + '.%d' % os.getpid(), path)
    return pickle.load(open(path, 'rb'))


def group(jobs):
    return [one(j) for j in jobs]


def main():
    sets = {}                                   # a tile set's maps together: each is read once
    for j, ts in the_plan():
        sets.setdefault(ts, []).append(j)
    bad = n = 0
    with Pool(4) as pool:
        for mid, lost in sorted(r for g in pool.imap_unordered(group, sorted(sets.values(), key=len)[::-1]) for r in g):
            n += 1
            for s, t in lost:
                if t in KNOWN.get(mid, ()) and '-all' not in sys.argv:
                    continue
                bad += 1
                print('BAD  $%03x: ' % mid + ('from %d,%d no way to %d,%d' % (*s, *t) if s else
                                               '%d,%d is a wall on the SNES' % t), flush=True)
    print('%d maps' % n)
    print('->', '%d BAD' % bad if bad else 'ok')
    sys.exit(bool(bad))


if __name__ == '__main__':
    main()
