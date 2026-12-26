"""Advance's 15-cell field view (user's choice, 2026-12-18): the field masks
x 240-255 (field/hardware.asm InitHWRegs, window 1 = x 1-239 on BG1, BG2
and sprites), so the party (x 112-127) is centred as on Advance. A new game
warped onto the Baron throne room's carpet (x 8, as the story scene puts
Cecil): columns 240-255 must be black on every line of the map, and the
room must be drawn at both edges of the view (x 1-15 and 224-239: the
pillars left and right, symmetric; before, the right wall showed and the
left one did not). Shot in build/test/v3/pool/screen_bar.png.

  python3 -I test/v3/screen_bar.py [rom]"""
import os
import sys
sys.path.insert(0, 'test')
from retro import Retro, CORES  # noqa: E402
from PIL import Image  # noqa: E402

OUT = 'build/test/v3/pool'
os.makedirs(OUT, exist_ok=True)
ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
OPENING = bytes.fromhex("fa2ce91cfd00fec08c0b00")
r = bytearray(open(ROM, 'rb').read())
I0 = r.find(OPENING)
assert I0 > 0
scr = bytes([0xFE, 0x2C, 8, 10, 0, 0xFF])
r[I0:I0 + len(scr)] = scr
path = OUT + '/screen_bar_t.sfc'
open(path, 'wb').write(r)
e = Retro(CORES['.sfc'], path, 'build/test/v3')
for f in range(1700):
    if f in (900, 1100, 1300):
        e.press('start' if f < 1300 else 'a')
    e.run()
e.run(30)
e.frame_png(OUT + '/screen_bar.png', flat=True)
im = Image.open(OUT + '/screen_bar.png').convert('RGB')
lines = range(16, 160)
lit = lambda xs: sum(1 for y in lines for x in xs if sum(im.getpixel((x, y))) > 24)  # noqa: E731
bar, left, right = lit(range(240, 256)), lit(range(1, 16)), lit(range(224, 240))
n = len(lines) * 15
good = bar == 0 and left > n // 2 and right > n // 2
print('x 240-255: %d lit pixels (0 wanted); room drawn at x 1-15: %d, x 224-239: %d (of %d) %s' % (
    bar, left, right, n, 'ok' if good else 'FAIL'))
print('->', 'ok' if good else 'FAIL')
sys.exit(0 if good else 1)
