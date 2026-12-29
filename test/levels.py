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
    # the ways back to the map before ($10) that the SNES reaches: one of them, or one
    # beside it, is reached here too. Until 2026-12-28 nobody looked: no way up again
    # from three floors of the last dungeon
    back = {c for c, v in S.items() if v[1] & 0x10 and v[2] is None and not v[1] & 0x80}
    ours = {c for c in us if conv.flags[c] & 0x10 and not conv.flags[c] & 0x80}
    for s in sorted(ent.get(mid, ())):
        if vs.get(s, 0) & 3:
            got = reach(us, s) & ours
            for x, y in sorted(reach(vs, s) & back):
                if not got & {(x, y), (x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)}:
                    lost.setdefault((x, y), s)
    # exits and events answer on the same cells: $80 by the map's list, $10 back
    # to the map before. (Six records on cells without $80 were live until
    # 2026-12-23: a wall of the Tower of Babil sent one to Mysidia; the Sealed
    # Cave's and the dwarves' crystal rooms could not be left on foot.)
    def acts(b1, c, v):                         # what field/trigger.asm does there
        return 'record' if b1 & 0x80 and v[2] else 'lost' if b1 & 0x80 else 'back' if b1 & 0x10 else ''
    odd = [c for c, v in S.items() if v[2] in (None, 'trigger') and us.get(c, 0) & 3 and
           (vs[c] & 3 or conv.flags[c] & 0x90) and
           acts(conv.flags[c], c, v) not in (acts(v[1], c, v), '' if v[1] & 0x80 and not v[2] else None)]
    # ('lost': no record, the SNES reads past its list; scenes' copies of maps
    # have such doors, dead on ours)
    return mid, sorted((s, t) for t, s in lost.items()) + [(None, t) for t in odd]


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
    with Pool(int(os.environ.get('FF4_JOBS', 4))) as pool:
        for mid, lost in sorted(r for g in pool.imap_unordered(group, sorted(sets.values(), key=len)[::-1]) for r in g):
            n += 1
            for s, t in lost:
                if t in KNOWN.get(mid, ()) and '-all' not in sys.argv:
                    continue
                bad += 1
                print('BAD  $%03x: ' % mid + ('from %d,%d no way to %d,%d' % (*s, *t) if s else
                                               '%d,%d leaves the map, or not, unlike the SNES' % t), flush=True)
    print('%d maps' % n)
    print('->', '%d BAD' % bad if bad else 'ok')
    sys.exit(bool(bad))


if __name__ == '__main__':
    main()
