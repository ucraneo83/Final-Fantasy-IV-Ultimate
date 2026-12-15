"""Audit smoke test: a real new game on rom/ff4u.sfc (no test patch), A
pressed through the opening; every 1500 frames a screenshot, the map, the
position and whether the game still runs (frame counter $067a moving).
python3 build/audit_newgame.py [frames]"""
import os
import sys
sys.path.insert(0, 'test')
from retro import Retro, CORES  # noqa: E402

N = int(sys.argv[1]) if len(sys.argv) > 1 else 24000
OUT = 'build/test/v3/audit/'
os.makedirs(OUT, exist_ok=True)
e = Retro(CORES['.sfc'], 'rom/ff4u.sfc', 'build/test/v3')
last_ctr, stuck, maps, stuck_run = None, 0, [], False
for f in range(N):
    if f in (900, 1100):
        e.press('start')
    elif f > 1300 and f % 24 == 0:
        e.press('a', 4)
    e.run()
    if f % 1500 == 1499:
        W = e.wram()
        m = (W[0x1700], W[0x1701] << 8 | W[0x1702], W[0x1706], W[0x1707])
        ctr = W[0x67a]
        stuck = stuck + 1 if ctr == last_ctr else 0
        stuck_run = stuck_run or stuck > 0
        last_ctr = ctr
        maps.append(m)
        e.frame_png(OUT + 'ng_%05d.png' % (f + 1))
        print('frame %5d: mode %d map $%03x pos %d,%d  face shown %d  event %d  control %d%s' % (
            f + 1, m[0], m[1], m[2], m[3], W[0x1AF55], W[0x6b1], W[0x6d5],
            '  <== counter not moving' if stuck else ''), flush=True)
print('distinct places:', len(set(maps)))
# the opening reaches Baron castle ($02b) with the player in control, and
# the game never stops (frame counter moving)
ok = any(m[1] == 0x02b for m in maps) and not stuck_run
print('->', 'ok' if ok else 'FAIL')
sys.exit(0 if ok else 1)
