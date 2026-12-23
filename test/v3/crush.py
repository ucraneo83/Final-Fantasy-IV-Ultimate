"""The walls that close in behind Baron's throne (map $08A, specials $19-$1B;
until 2026-12-22 they stood still and the doors were holes): the room is
narrower at each step, both its doors there, as Advance's three pictures.
  python3 -I test/v3/crush.py [rom]"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, 'test')
import numpy as np  # noqa: E402
from retro import Retro, CORES  # noqa: E402

A = [a for a in sys.argv[1:] if a != '-one']
OUT = 'build/test/v3/pool/crush_'


def one(rom, k):
    r = OUT + '%d.sfc' % k
    ev = 'fe8a070400' + ''.join('fd%02xe904' % (0x19 + i) for i in range(k)) + 'ff'
    subprocess.run(['python3', '-I', 'test/patch_event.py', rom, r, ev], check=True, stdout=subprocess.DEVNULL)
    e = Retro(CORES['.sfc'], r, 'build/test/v3')
    for f in range(2000):
        if f in (900, 1100):
            e.press('start')
        if f == 1300:
            e.press('a')
        e.run()
    e.frame_png(OUT + '%d.png' % k)
    w, h, px = e.rgb()
    a = np.frombuffer(bytes(px), np.uint8).reshape(h, w, 3).astype(int)
    lit = (a.sum(-1) > 60).mean(0) > 0.3                     # the room's columns
    xs = np.nonzero(lit)[0]
    mid = a[:, 112:128]                                      # the doors: orange wood, twice
    wood = (mid[..., 0] > 150) & (mid[..., 0] - mid[..., 2] > 90) & (mid[..., 1] > 60)
    doors = sum(int(wood[y:y + 24].sum()) > 30 for y in (64, 176))      # (its cells: two rows up, five down)
    print('GOT', int(xs.max() - xs.min() + 1) if len(xs) else 0, doors)


if '-one' in sys.argv:
    one(A[0], int(A[1]))
    sys.exit()
ROM = A[0] if A else 'rom/ff4u.sfc'
with ThreadPoolExecutor(4) as ex:
    R = list(ex.map(lambda k: subprocess.run(['python3', '-I', __file__, ROM, str(k), '-one'], capture_output=True, text=True), range(4)))
got = []
for r in R:
    g = next((q.split()[1:] for q in r.stdout.split('\n') if q.startswith('GOT')), None)
    got.append(tuple(map(int, g)) if g else r.stderr[-200:])
good = [g[0] for g in got if isinstance(g, tuple)] == [176, 144, 112, 80] and all(g[1] == 2 for g in got)
print('the room, then each step (width, doors):', got)
print('->', 'ok' if good else '1 BAD')
sys.exit(not good)
