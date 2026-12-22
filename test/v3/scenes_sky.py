"""Places drawn from the GBA since 2026-12-22, and the sky round a tower's rooms:
  - scene maps and rooms G0 did not match (gba_field.py EXTRA_REP) have the
    GBA's picture (F9_GFX), and their middle is not black;
  - outside a room Advance surrounds with sky (or pale yellow) is that colour,
    and no hole of it is in the room (a two-layer room: BG2 carries it).
  python3 -I test/v3/scenes_sky.py [rom]"""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, 'test')
import numpy as np  # noqa: E402
from retro import Retro, CORES  # noqa: E402

ARGS = [a for a in sys.argv[1:] if a != '-one']
OUT = 'build/test/v3/pool/scene_'
SKY, SAND = (14, 18, 30), (31, 28, 14)
# map, x, y, the colour outside (at the picture's upper right) or None
MAPS = [(0x014, 14, 8, None), (0x015, 5, 7, None), (0x02F, 2, 3, None), (0x038, 1, 4, None), (0x04B, 4, 6, None),
        (0x04D, 1, 5, None), (0x053, 15, 14, None), (0x068, 16, 16, None), (0x06A, 16, 16, None), (0x080, 20, 28, None),
        (0x081, 20, 9, None), (0x085, 21, 7, None), (0x096, 7, 6, None), (0x017, 8, 10, SKY), (0x033, 7, 6, SKY),
        (0x036, 8, 5, SKY), (0x04E, 8, 6, SKY), (0x04F, 8, 7, SKY), (0x051, 7, 7, SKY), (0x0B0, 6, 4, SKY),
        (0x0DA, 8, 10, SKY), (0x0F5, 6, 4, SKY), (0x133, 8, 10, SKY), (0x119, 8, 8, SAND), (0x11A, 8, 8, SAND)]


def one(rom, m, x, y, sky):
    r = '%s%03x.sfc' % (OUT, m)
    subprocess.run(['python3', '-I', 'test/patch_event.py', rom, r, 'fe%02x%02x%02x%02xff' % (
        m & 255, x, y, 128 if m > 255 else 0)], check=True, stdout=subprocess.DEVNULL)
    e, bad = Retro(CORES['.sfc'], r, 'build/test/v3'), []
    for f in range(1720):
        if f in (900, 1100):
            e.press('start')
        if f == 1300:
            e.press('a')
        e.run()
    W = e.wram()
    if W[0x1702] != m & 255:
        bad.append('not there')
    if not W[0x1CBA4]:
        bad.append('still the SNES\'s picture')
    w, h, px = e.rgb()
    a = np.frombuffer(bytes(px), np.uint8).reshape(h, w, 3) >> 3
    if a[80:144, 80:160].max(-1).mean() < 2:
        bad.append('black')
    if sky:
        s = (np.abs(a[:224, :240].astype(int) - np.array(sky)).max(-1) <= 1)
        if not s[8:40, 224:238].all():
            bad.append('no sky: %s' % a[20, 230])
        if s[88:136, 88:152].mean() > 0.02:
            bad.append('the sky shows through the room')
    print('%s $%03x %s' % ('BAD ' if bad else 'ok  ', m, '; '.join(bad)), flush=True)


if '-one' in sys.argv:
    one(ARGS[0], *next(t for t in MAPS if '%03x' % t[0] == ARGS[1]))
    sys.exit()
ROM = ARGS[0] if ARGS else 'rom/ff4u.sfc'
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with ThreadPoolExecutor(4) as ex:
    R = list(ex.map(lambda t: subprocess.run(['python3', '-I', __file__, ROM, '%03x' % t[0], '-one'], capture_output=True, text=True), MAPS))
bad = 0
for t, r in zip(MAPS, R):
    l = [q for q in r.stdout.split('\n') if q[:4] in ('BAD ', 'ok  ')]
    bad += not l or l[0][:3] == 'BAD'
    print(l[0] if l else 'BAD  $%03x: %s' % (t[0], r.stderr[-200:]))
print('->', '%d BAD' % bad if bad else 'ok')
sys.exit(bool(bad))
