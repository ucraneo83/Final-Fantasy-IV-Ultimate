"""A walkway over another way: who crosses it is seen, on every map drawn from the GBA and in every
frame, stepping on and off too; who goes under it is not (ex/field9.asm Over9; until 2026-12-27 the
walls of Advance's front layer hid him on both: Baron's gate, the user's play test). The cells come
from the converter: a bridge (property 5) whose picture is over the sprites.

  python3 -I test/v3/over_bridge.py [map (hexadecimal) ..] [-j N] [--shots]
"""
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
sys.path[:0] = ['test', 'tools']
import levels as L  # noqa: E402
import numpy as np  # noqa: E402
from retro import Retro, CORES  # noqa: E402

POOL = 'build/test/v3/pool/over_'
WAY = {'right': (1, 0), 'left': (-1, 0), 'down': (0, 1), 'up': (0, -1)}
DIR = {'up': 0, 'right': 1, 'down': 2, 'left': 3}
MAPS = (0x000, 0x002, 0x005, 0x024, 0x028, 0x06F, 0x070, 0x075, 0x076, 0x077, 0x078, 0x0C7)


def walks(mid):
    """[(from, way, steps, over?)]: the shortest walk over each covered bridge cell and one under each"""
    parts = {j[0]: j[1] for j, _ in L.the_plan()}[mid]
    p = L.conv.compose(mid, parts, L.snes, walk_only=True)
    cov, f1 = L.conv.cover, L.conv.flags
    free = lambda c, lv: p.get(c, 0) & 3 & lv and not p[c] & 4 and not f1[c] & 0x90      # noqa: E731
    cells, out = {c for c in cov if p[c] & 7 == 5}, []
    for lv in (1, 2):
        todo = set(cells)
        for c in sorted(cells):
            if c not in todo:
                continue
            best = None
            for w, (dx, dy) in WAY.items():
                a = b = c
                while p.get(a, 0) & 4:
                    a = a[0] - dx, a[1] - dy
                while p.get(b, 0) & 4:
                    b = b[0] + dx, b[1] + dy
                n = abs(b[0] - a[0]) + abs(b[1] - a[1])
                if free(a, lv) and p[a] & 3 == lv and free(b, lv) and (best is None or n < best[2]):
                    best = a, w, n
            if best:
                out.append(best + (lv == 1,))
                (x, y), w, n = best
                todo -= {(x + WAY[w][0] * k, y + WAY[w][1] * k) for k in range(n)}
            elif lv == 1:
                out.append((c, None, 0, True))
                todo.discard(c)
    return out


def walk(job):
    mid, ((x, y), way, steps, over), cov, shots = job
    t = '$%03x %d,%d' % (mid, x, y)
    if way is None:
        return mid, None, t + ': no straight way over it', None
    rom = POOL + '%03x_%d_%d_%d.sfc' % (mid, x, y, over)
    subprocess.run([sys.executable, '-I', 'test/patch_event.py', 'rom/ff4u.sfc', rom, 'fe%02x%02x%02x%02xff' % (
        mid & 0xFF, DIR[way] << 6 | x, y, 0x80 if mid >> 8 else 0)], check=True, stdout=subprocess.DEVNULL)
    e = Retro(CORES['.sfc'], rom, 'build/test/v3')
    os.remove(rom)
    for f in range(1500):
        if f in (700, 800, 900):
            e.press('start' if f < 900 else 'a', 3)
        e.run()
    W = e.wram()
    if (W[0x1702], W[0x1706], W[0x1707]) != (mid & 0xFF, x, y):
        return mid, False, t + ': he is at $%02x %d,%d' % (W[0x1702], W[0x1706], W[0x1707]), None
    bad, at, pics = [], [], []
    for f in range(20 * steps + 60):
        W = e.wram()
        if abs(W[0x1706] - x) + abs(W[0x1707] - y) < steps:
            e.press(way, 1)
        e.run()
        W = e.wram()
        c = W[0x1706], W[0x1707]
        if not at or at[-1] != c:
            at.append(c)
        high = [W[a] & 0x30 for a in (0x473, 0x477, 0x4F3, 0x4F7)]
        if c in cov and (high != [0x30] * 4 if over else 0x30 in high):
            bad.append((f, c, high))
        if shots and f % 8 == 0:
            w, h, q = e.rgb()
            pics.append(np.frombuffer(bytes(q), np.uint8).reshape(h, w, 3)[80:152, 80:176].copy())
    end = abs(at[-1][0] - x) + abs(at[-1][1] - y) >= steps
    return mid, end and not bad and any(c in cov for c in at), t + ' %s, %d cells, %s: %s' % (
        way, steps, 'over' if over else 'under', 'he did not get there, but to %d,%d' % at[-1] if not end else
        'WRONG in %d frames, first %s' % (len(bad), bad[0]) if bad else 'seen' if over else 'behind it'), pics


def main():
    args = sys.argv[1:]
    jobs = int(args.pop(args.index('-j') + 1)) if '-j' in args else int(os.environ.get('FF4_JOBS', 3))
    shots = '--shots' in args
    todo = []
    for mid in [int(a, 16) for a in args if a[0] != '-'] or MAPS:
        w = walks(mid)
        todo += [(mid, q, set(L.conv.cover), shots) for q in w]
    bad = n = 0
    with ProcessPoolExecutor(jobs) as ex:
        for k, (mid, ok, note, pics) in enumerate(ex.map(walk, todo)):
            print('ok  ' if ok else '--  ' if ok is None else 'BAD ', note, flush=True)
            bad += ok is False
            n += bool(ok)
            if pics:
                from PIL import Image
                Image.fromarray(np.concatenate(pics[:16], 1)).save('build/test/v3/over_%02d_%03x.png' % (k, mid))
    print('%d walks' % n)
    print('->', '%d BAD' % bad if bad else 'ok')
    sys.exit(bool(bad))


if __name__ == '__main__':
    main()
