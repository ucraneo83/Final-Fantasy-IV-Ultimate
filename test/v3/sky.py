"""Ship sky speed (ex/field9.asm SkyStep9): on the opening's airship deck
($0C0, a G2 map with the GBA's sky behind it) the sky moves 3 px every 8
frames (0.375 px a frame, as Advance; vanilla 0.5). The deck is loaded on a
new game (the opening's first command replaced by a map load, as in
test/g2_sweep.py); over 64 frames the BG2 scroll ($065E/$0660: the larger
change) must move 24 px.

  python3 -I test/v3/sky.py"""
import os
import sys
sys.path.insert(0, 'test')
from retro import Retro, CORES  # noqa: E402

OUT = 'build/test/v3/pool'
os.makedirs(OUT, exist_ok=True)
OPENING = bytes.fromhex("fa2ce91cfd00fec08c0b00")
rom = open('rom/ff4u.sfc', 'rb').read()
i0 = rom.find(OPENING)
assert i0 > 0
scr = bytes([0xFE, 0xC0, 16, 16, 0, 0xFF])
r = bytearray(rom)
r[i0:i0 + len(scr)] = scr
path = OUT + '/sky.sfc'
open(path, 'wb').write(r)
e = Retro(CORES['.sfc'], path, 'build/test/v3')
for f in range(1700):
    if f in (900, 1100, 1300):
        e.press('start' if f < 1300 else 'a')
    e.run()


def scroll():
    W = e.wram()
    return W[0x65E] | W[0x65F] << 8, W[0x660] | W[0x661] << 8


x0, y0 = scroll()
e.run(64)
x1, y1 = scroll()
d = max(abs((x1 - x0 + 0x8000) % 0x10000 - 0x8000), abs((y1 - y0 + 0x8000) % 0x10000 - 0x8000))
e.frame_png(OUT + '/sky.png')
good = d == 24
print('sky moved %d px in 64 frames (want 24: 0.375 px a frame) %s' % (d, 'ok' if good else 'FAIL'))
print('->', 'ok' if good else 'FAIL')
sys.exit(0 if good else 1)
