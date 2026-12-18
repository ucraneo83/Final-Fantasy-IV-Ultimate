"""The menu's return (field/field.asm FadeInMenu -> ex/field9.asm
Bg2Restore9): the main menu draws over BG2's map in vram ($3000-$3FFF);
since layer A of the GBA maps is on BG2 (2026-12-18) the map came back
with half of it gone. For each map below: a new game warped there (as
test/g2_sweep.py), BG2's tile words of the metatiles on screen; the menu
opened (X) and closed (B); the same words again.

  python3 -I test/v3/menu_return.py"""
import os
import sys
sys.path.insert(0, 'test')
from retro import Retro, CORES  # noqa: E402

OUT = 'build/test/v3/pool'
os.makedirs(OUT, exist_ok=True)
OPENING = bytes.fromhex("fa2ce91cfd00fec08c0b00")
ROM = open('rom/ff4u.sfc', 'rb').read()
I0 = ROM.find(OPENING)
assert I0 > 0
# a hall (32 x 32: BG2 drawn at once), Baron (33 x 33: BG2 streams),
# the airship deck (the sky on BG2)
MAPS = [(0x02B, 14, 5), (0x000, 16, 22), (0x0C0, 12, 11)]


def window(e):
    W, V = e.wram(), e.vram()
    x, y = W[0x1706], W[0x1707]
    out = []
    for my in range(y - 7, y + 7):
        for mx in range(x - 7, x + 9):
            for q in range(4):
                tx, ty = 2 * (mx & 31) + (q & 1), 2 * (my & 31) + (q >> 1)
                a = 0x3000 + (0x800 if ty & 32 else 0) + (0x400 if tx & 32 else 0) + (ty & 31) * 32 + (tx & 31)
                out.append(V[2 * a] | V[2 * a + 1] << 8)
    return out


ok = True
for mid, x, y in MAPS:
    scr = bytes([0xFE, mid & 0xFF, x, y, 0x80 if mid >= 256 else 0, 0xFF])
    r = bytearray(ROM)
    r[I0:I0 + len(scr)] = scr
    path = OUT + '/menu_t.sfc'
    open(path, 'wb').write(r)
    e = Retro(CORES['.sfc'], path, 'build/test/v3')
    for f in range(1700):
        if f in (900, 1100, 1300):
            e.press('start' if f < 1300 else 'a')
        e.run()
    e.run(30)
    before = window(e)
    e.press('x', 4)
    e.run(90)
    e.press('b', 4)
    e.run(120)
    after = window(e)
    e.frame_png('%s/menu_return_%03x.png' % (OUT, mid))
    diff = sum(a != b for a, b in zip(before, after))
    good = diff == 0 and any(before)
    ok &= good
    print('%03x: BG2 words on screen changed by the menu: %d of %d %s' % (
        mid, diff, len(before), 'ok' if good else 'FAIL'), flush=True)
    del e
print('->', 'ok' if ok else 'FAIL')
sys.exit(0 if ok else 1)
