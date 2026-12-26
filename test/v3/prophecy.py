"""The Elder's prophecy (special $32): a line is not to be seen before its turn,
letters or shadow (until 2026-12-22 the shadows of all seven were, in colours
left by the map), and in the end all look the same.
  python3 -I test/v3/prophecy.py [rom]"""
import subprocess
import sys
sys.path.insert(0, 'test')
import numpy as np  # noqa: E402
from retro import Retro, CORES  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
OUT = 'build/test/v3/pool/prophecy'
subprocess.run(['python3', '-I', 'test/patch_event.py', ROM, OUT + '.sfc', 'fe160e0900fd32ff'], check=True, stdout=subprocess.DEVNULL)
e = Retro(CORES['.sfc'], OUT + '.sfc', 'build/test/v3')
e.flat = False                                               # (its ground is one of the windows' shades)
counts, last, shot = [], None, False
for f in range(5200):
    if f in (900, 1100):
        e.press('start')
    if f == 1300:
        e.press('a')
    e.run()
    if f < 1400 or f % 4:
        continue
    w, h, px = e.rgb()
    a = np.frombuffer(bytes(px), np.uint8).reshape(h, w, 3)
    g = a[8, 8]
    if tuple(g) != (0, 0, 132) or (a[200, ::8] != g).any():  # (its own screen, not in a fade)
        if counts:
            break
        continue
    seen = [bool((a[57 + 16 * k:71 + 16 * k] != g).any()) for k in range(7)]
    counts.append(sum(seen))
    last = [sorted({tuple(int(v) for v in q) for q in a[57 + 16 * k:71 + 16 * k].reshape(-1, 3)}) for k in range(7)]
    if sum(seen) == 4 and not shot:
        shot = e.frame_png(OUT + '.png') or True
steps = [n for n, m in zip(counts, [None] + counts) if n != m]
good = steps[-7:] == [1, 2, 3, 4, 5, 6, 7] and len(steps) <= 8 and all(q == last[0] for q in last)
print('lines to be seen, one after another:', steps, '; in the end', len({str(q) for q in last or []}), 'look')
print('->', 'ok' if good else '1 BAD')
sys.exit(not good)
