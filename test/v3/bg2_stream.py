"""BG2 streaming on G2 maps over 32 x 32 (ex/field9.asm Bg2Stream9 /
TfrBg2Stream9 / Bg2Big): layer A on BG2 must follow the party as BG1 does.
For each map: a new game warped to a start cell, the party walks a route
(dashing: each step streams a column or a row); then a new game warped
straight to where the walk ended. BG2's tile words in vram for the 16 x 14
metatiles on screen must be the same both ways (the walk's streamed
columns and rows against the ring drawn at once).

  python3 -I test/v3/bg2_stream.py"""
import os
import sys
sys.path.insert(0, 'test')
from retro import Retro, CORES, BUTTONS  # noqa: E402

OUT = 'build/test/v3/pool'
os.makedirs(OUT, exist_ok=True)
OPENING = bytes.fromhex("fa2ce91cfd00fec08c0b00")
ROM = open('rom/ff4u.sfc', 'rb').read()
I0 = ROM.find(OPENING)
assert I0 > 0
# map, start cell, route (direction, frames held)
WALKS = [(0x000, (16, 22), [('down', 40), ('left', 56), ('up', 24)]),
         (0x024, (16, 18), [('up', 40), ('left', 40), ('right', 72)])]


def boot(mid, x, y):
    scr = bytes([0xFE, mid & 0xFF, x, y, 0x80 if mid >= 256 else 0, 0xFF])
    r = bytearray(ROM)
    r[I0:I0 + len(scr)] = scr
    path = OUT + '/bg2s_t.sfc'
    open(path, 'wb').write(r)
    e = Retro(CORES['.sfc'], path, 'build/test/v3')
    for f in range(1700):
        if f in (900, 1100, 1300):
            e.press('start' if f < 1300 else 'a')
        e.run()
    e.run(10)
    return e


def window(e):
    """BG2 tile words of the metatiles on screen (ring positions)."""
    W, V = e.wram(), e.vram()
    x, y = W[0x1706], W[0x1707]
    if (W[0x1701] << 8 | W[0x1702]) != MID:
        return None, []
    out = []
    for my in range(y - 7, y + 7):
        for mx in range(x - 7, x + 9):
            for q in range(4):
                tx, ty = 2 * (mx & 31) + (q & 1), 2 * (my & 31) + (q >> 1)
                a = 0x3000 + (0x800 if ty & 32 else 0) + (0x400 if tx & 32 else 0) + (ty & 31) * 32 + (tx & 31)
                out.append(V[2 * a] | V[2 * a + 1] << 8)
    return (x, y), out


ok = True
for mid, (x, y), route in WALKS:
    MID = mid
    e = boot(mid, x, y)
    for d, n in route:
        e.held = {BUTTONS[d]}
        e.run(n)
        e.held = set()
        e.run(12)
    pos, walked = window(e)
    e.frame_png('%s/bg2s_%03x_walk.png' % (OUT, mid))
    del e
    e = boot(mid, *pos)
    pos2, direct = window(e)
    e.frame_png('%s/bg2s_%03x_warp.png' % (OUT, mid))
    del e
    diff = sum(a != b for a, b in zip(walked, direct))
    good = pos is not None and pos2 == pos and diff == 0 and pos != (x, y) and any(walked)
    ok &= good
    print('%03x: walked to %s, BG2 words differing %d of %d %s' % (
        mid, pos, diff, len(walked), 'ok' if good else 'FAIL'), flush=True)
print('->', 'ok' if ok else 'FAIL')
sys.exit(0 if ok else 1)
