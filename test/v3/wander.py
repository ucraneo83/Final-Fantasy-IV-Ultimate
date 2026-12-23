"""No wandering townsman goes where he is not to be seen (the passage of a door
behind the wall): he would shut the way out (2026-12-22: Baron's inn, played).
In each room, for a while: who moved never stands on a cell drawn all over the
sprites; and the cells of the doors' passages have the bit that keeps them out
(tools/gba_field.py NO_WANDER).
  python3 -I test/v3/wander.py [rom]"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, 'test')
import numpy as np  # noqa: E402
from retro import Retro, CORES  # noqa: E402

A = [a for a in sys.argv[1:] if a != '-one']
OUT = 'build/test/v3/pool/wander_'
# map, x, y (where the party stands); the passage's cell
ROOMS = [(0x0B, 10, 8, (14, 18)), (0x00, 16, 24, None), (0x02, 14, 20, None), (0x18, 5, 9, None),
         (0x05, 15, 20, None), (0x13, 8, 10, None)]


def solid(v, n):
    """how much of BG1's tile n is drawn"""
    b = np.unpackbits(np.frombuffer(v[32 * n:32 * n + 32], np.uint8)).reshape(32, 8)
    return float((b[0:16:2] | b[1:16:2] | b[16:32:2] | b[17:32:2]).mean())


def one(rom, m, x, y, way):
    r = OUT + '%03x.sfc' % m
    subprocess.run(['python3', '-I', 'test/patch_event.py', rom, r, 'fe%02x%02x%02x00ff' % (m, x, y)], check=True,
                   stdout=subprocess.DEVNULL)
    e = Retro(CORES['.sfc'], r, 'build/test/v3')
    first, bad, moved = None, set(), set()
    for f in range(5600):
        if f in (900, 1100):
            e.press('start')
        if f == 1300:
            e.press('a')
        e.run()
        if f < 1700 or f % 12:
            continue
        W = e.wram()
        w = W[0x1CBA2] or 32
        lay = np.frombuffer(bytes(W[0x15C71:0x19C71]), np.uint8).reshape(64, 256)
        t = np.frombuffer(bytes(W[0x14400:0x14C00]), '<u2').reshape(4, 256)
        prop = bytes(W[0x19C80:0x19E80])
        v = bytes(e.vram())
        npc = np.frombuffer(bytes(W[0x14C00:0x14C00 + 64 * w]), np.uint8).reshape(64, w)
        at = {int(npc[j, i]): (int(i), int(j)) for j, i in zip(*np.nonzero(npc)) if 0x80 <= npc[j, i] < 0xFF and j < 64}
        if first is None:
            first = dict(at)
            if way and not prop[2 * lay[way[1], way[0]]] & 0x80:
                bad.add(('open to wanderers', way))
        for k, p in at.items():
            if p != first.get(k, p):
                moved.add(k)
                q = t[:, lay[p[1], p[0]]]
                if (q & 0x2000).all() and min(solid(v, int(z) & 0x3FF) for z in q) > 0.9:
                    bad.add((k & 0x7F, p))              # (a tree's top lets him be seen)
    print('%s $%03x %d people, %d walk%s' % ('BAD ' if bad else 'ok  ', m, len(first or {}), len(moved),
                                             ': ' + ', '.join('%s at %d,%d' % (a, *b) for a, b in sorted(bad, key=str)[:5]) if bad else ''))


if '-one' in sys.argv:
    one(A[0], *ROOMS[int(A[1])])
    sys.exit()
ROM = A[0] if A else 'rom/ff4u.sfc'
with ThreadPoolExecutor(3) as ex:
    R = list(ex.map(lambda i: subprocess.run(['python3', '-I', __file__, ROM, str(i), '-one'], capture_output=True, text=True),
                    range(len(ROOMS))))
bad = walk = 0
for i, r in enumerate(R):
    line = next((q for q in r.stdout.split('\n') if q[:4] in ('BAD ', 'ok  ')), 'BAD  ' + r.stderr[-200:])
    bad += line[:3] == 'BAD'
    walk += int(line.split(' people, ')[1].split()[0]) if ' people, ' in line else 0
    print(line)
print('->', '%d BAD' % max(1, bad) if bad or walk < 8 else 'ok')
sys.exit(bool(bad))
