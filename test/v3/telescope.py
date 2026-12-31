"""The telescope of Agart (special $34, event $FD): the moon and the stars Advance shows there (its native
$ED), each dot of the moon, in its place in the circle, on Advance's grey; and a button leaves it. (Until
2026-12-31 it was the SNES's small brown moon among red dots that jumped about.)
Run from the repo root: python3 -I test/v3/telescope.py [rom]
"""
import os
import struct
import subprocess
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'tools')
import gba_sky as sky  # noqa: E402
from gba_lz import lz77  # noqa: E402
from retro import CORES, Retro  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
rom = 'build/test/v3/pool/telescope_%d.sfc' % os.getpid()
subprocess.run([sys.executable, '-I', 'test/patch_event.py', ROM, rom, 'f256dafe7c000000fd34fe160e0900ff'], check=True, stdout=subprocess.DEVNULL)
e = Retro(CORES['.sfc'], rom, 'build/test/v3')
os.remove(rom)
G = open('vanilla_gba/ff4a.gba', 'rb').read()
bad = 0


def check(ok, what):
    global bad
    bad += not ok
    print('ok  ' if ok else 'BAD ', what, flush=True)


def rgb(c):
    return c & 31, c >> 5 & 31, c >> 10 & 31


def dots():
    w, h, d = e.rgb()
    d = bytes(d)
    return lambda x, y: tuple(v >> 3 for v in d[3 * (w * y + x):3 * (w * y + x) + 3])


for f in range(9000):
    if f % 40 == 0:
        e.press('a', 3)
    e.run()
    if e.wram()[0x128A] & 0x40 and f % 8 == 0 and max(bytes(e.rgb()[2])[::7]) < 9:
        break
e.run(200)
px = dots()
tiles, pal = lz77(G, sky.TELE_MOON)[8:], struct.unpack_from('<16H', G, sky.MOON_PAL)
wrong = 0
for k, t in enumerate((4, 1, 2, 3)):
    for y, row in enumerate(sky.picture_of(tiles, t)):
        for x, v in enumerate(row):
            wrong += px(116 + 8 * (k & 1) + x, 106 + 8 * (k >> 1) + y) != (rgb(pal[v]) if v else (0, 0, 0))
check(wrong == 0, "the moon is Advance's: %d of 256 dots differ" % wrong)
stars = {(x, y) for y in range(58, 178) for x in range(66, 190) if px(x, y) == rgb(0x724A) and not (114 < x < 134 and 104 < y < 124)}
check(8 <= len(stars) <= 14, '%d stars' % len(stars))
check(px(5, 5) == px(250, 215) == (5, 5, 5), 'grey round it: %s' % (px(5, 5),))
e.run(60)
px = dots()
check(all(px(*s) == rgb(0x724A) for s in stars), 'they stand still')
e.press('a', 4)
e.run(400)
W = e.wram()
check(W[0x1700] == 3 and W[0x1702] == 0x16, 'a button leaves it: map $%02x' % W[0x1702])
print('->', '%d BAD' % bad if bad else 'ok')
sys.exit(bool(bad))
