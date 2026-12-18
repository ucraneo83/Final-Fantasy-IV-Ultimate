"""G2 rooms test (tools/gba_field.py Converter.compose, SYNTH_R): SNES maps
holding rooms that Advance's picture leaves out are drawn there from the
SNES layout in the GBA's graphics. For each room below, the party is put in
it (the opening's first command replaced by a map load, as in
test/g2_sweep.py) and the test checks
  - the cell has a picture (live layout $7F:5C71 not 0);
  - the screen: the 128 x 96 pixels around the party are not black (under
    half black: a narrow room shows black beside it);
  - the party can walk there (one of the four steps moves it).
Shots in build/test/v3/rooms/.

  python3 -I test/v3/rooms.py"""
import os
import sys
sys.path.insert(0, 'test')
from retro import Retro, CORES, BUTTONS  # noqa: E402

OUT = 'build/test/v3/rooms'
os.makedirs(OUT, exist_ok=True)
LAYOUT = 0x15C71
OPENING = bytes.fromhex("fa2ce91cfd00fec08c0b00")      # as test/g2_sweep.py
ROM = open('rom/ff4u.sfc', 'rb').read()
I0 = ROM.find(OPENING)
assert I0 > 0
# (map, x, y): a cell inside a room the GBA picture did not have
ROOMS = [(0x08A, 7, 20), (0x08A, 23, 20), (0x08A, 23, 5), (0x074, 27, 7), (0x074, 4, 5),
         (0x100, 16, 16), (0x101, 1, 16), (0x101, 16, 30)]


def boot(mid, x, y):
    scr = bytes([0xFE, mid & 0xFF, x, y, 0x80 if mid >= 256 else 0, 0xFF])
    r = bytearray(ROM)
    r[I0:I0 + len(scr)] = scr
    path = OUT + '/t.sfc'
    open(path, 'wb').write(r)
    e = Retro(CORES['.sfc'], path, 'build/test/v3')
    for f in range(1700):
        if f in (900, 1100, 1300):
            e.press('start' if f < 1300 else 'a')
        e.run()
    return e


ok = True
for mid, x, y in ROOMS:
    e = boot(mid, x, y)
    W = e.wram()
    t = W[LAYOUT + y * 0x100 + x]
    e.frame_png('%s/%03x_%d_%d.png' % (OUT, mid, x, y))
    w, h, px = e.rgb()
    cx, cy = w // 2, h // 2
    dark = n = 0
    for yy in range(cy - 48, cy + 48, 2):
        for xx in range(cx - 64, cx + 64, 2):
            i = (yy * w + xx) * 3
            n += 1
            dark += px[i] + px[i + 1] + px[i + 2] < 24
    moved = False
    for d in ('up', 'down', 'left', 'right'):
        W = e.wram()
        p0 = (W[0x1706], W[0x1707])
        e.press(d, 4)
        e.run(16)
        W = e.wram()
        if (W[0x1706], W[0x1707]) != p0 and (W[0x1701] << 8 | W[0x1702]) == mid:
            moved = True
            break
    good = t != 0 and dark * 2 < n and moved
    ok &= good
    print('%03x %d,%d: metatile $%02x, black %d%%, walks %s %s' % (
        mid, x, y, t, 100 * dark // n, moved, 'ok' if good else 'FAIL'), flush=True)
    del e
print('->', 'ok' if ok else 'FAIL')
sys.exit(0 if ok else 1)
