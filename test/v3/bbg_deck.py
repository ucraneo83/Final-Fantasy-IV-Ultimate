"""The ship deck's battle background (GBA 15, SNES background 6) against
Advance's picture: a battle on it (formation 0, as test/v3/bbgform.py), the
screen's sky-and-rail band (lines 4-27, above the monsters) compared with
the GBA picture resampled to the SNES rows (tools/gba_battle_bg2.py). Its
palettes are fitted from all the GBA rows' best splits (2026-12-18: the
rail had lost its shading and showed dark squares, play-test).
Shot in build/test/v3/bbg/deck.png.

  python3 -I test/v3/bbg_deck.py [rom]"""
import os
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'tools')
import numpy as np  # noqa: E402
from retro import Retro, CORES  # noqa: E402
import gba_battle_bg2 as b2  # noqa: E402

OUT = 'build/test/v3/bbg'
os.makedirs(OUT, exist_ok=True)
ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
BG, GBA_BG, Y0, Y1 = 6, 15, 4, 28
LIMIT = 16.8                    # rms of the band (ff4u_w11: 17.6; now 16.1)
REC = bytes.fromhex("00000400800410092251002400")   # MapProp_0000
OPENING = bytes.fromhex("fa2ce91cfd00fec08c0b00")
r = bytearray(open(ROM, 'rb').read())
i0 = r.find(OPENING)
s = bytes.fromhex('fe00101c00ec08ff')
r[i0:i0 + len(s)] = s
r[0x070040:0x070048] = r[0x070000:0x070008]        # formation 0 as formation 8
j0 = r.find(REC)
r[j0] = (r[j0] & 0xb0) | BG
path = OUT + '/deck_t.sfc'
open(path, 'wb').write(r)
e = Retro(CORES['.sfc'], path, 'build/test/v3')
seq = {900: 'start', 1100: 'start', 1300: 'a'}
for f in range(2500):
    if f in seq:
        e.press(seq[f])
    e.run()
e.frame_png(OUT + '/deck.png', flat=True)
from PIL import Image  # noqa: E402
scr = np.asarray(Image.open(OUT + '/deck.png').convert('RGB'), float)
g = open('vanilla_gba/ff4a.gba', 'rb').read()
pic = b2.picture(g, GBA_BG)
best = None
for dy in range(-4, 5):                 # the battle bg's place on screen
    for dx in range(-4, 5):            # (the screen's edges are masked)
        a = scr[Y0 + dy:Y1 + dy, 20 + dx:244 + dx]
        err = float(np.sqrt((((a - pic[Y0:Y1, 20:244]) * b2.LUMA) ** 2).sum(-1).mean()))
        if best is None or err < best[0]:
            best = (err, dy, dx)
good = best[0] < LIMIT
print('deck band lines %d-%d (offset x %+d, y %+d): rms %.1f (limit %.1f) %s' % (
    Y0, Y1, best[2], best[1], best[0], LIMIT, 'ok' if good else 'FAIL'))
print('->', 'ok' if good else 'FAIL')
sys.exit(0 if good else 1)
