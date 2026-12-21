"""The menu's text tiles ($7F:C000-$DFFF, ex/menu_vwf.asm MV_STAGE) lie over
the sub-map's flags and record (F9_ON to F9_ROW, $7F:CBA0-$CC5F) and its
trigger list ($7F:D400): with a long item list the field came back at
(0, 0) with broken exits (found 2026-12-21; since the G2 maps). For a hall,
Baron (33 x 33) and a new map: 48 different items, X, Items, the list's end,
B until the field: map, position, the record and the triggers as before.
Run from the repo root: python3 -I test/v3/menu_ram.py
"""
import sys
sys.path.insert(0, 'test')
from retro import Retro, CORES  # noqa: E402

OUT = 'build/test/v3/pool'
OPENING = bytes.fromhex("fa2ce91cfd00fec08c0b00")
ROM = open('rom/ff4u.sfc', 'rb').read()
I0 = ROM.find(OPENING)
assert I0 > 0


def state(e, n=None):
    """What the field reads: map and place; F9_ON, F9_IDX (new maps), SUB_W,
    SUB_H, F9_GFX; the record and B2PTR; the rows; the triggers (n: their
    bytes, up to the zeros after them before the menu)."""
    W = e.wram()
    f9 = bytearray(W[0x1CBA0:0x1CBA5])
    if not f9[0]:
        f9[1] = 0
    trig = bytes(W[0x1D400:0x1D800])
    n = len(trig.rstrip(b'\0')) if n is None else n
    return ((W[0x1700], W[0x1701], W[0x1702], W[0x1706], W[0x1707]), bytes(f9),
            bytes(W[0x1CBB0:0x1CBD3]) if f9[4] else b'', bytes(W[0x1CBE0:0x1CC60]), trig[:n])


ok = True
for mid, x, y in ((0x02A, 8, 10), (0x000, 16, 22), (0x190, 8, 8)):
    scr = bytes([0xFE, mid & 0xFF, x, y, 0x80 if mid >= 256 else 0, 0xFF])
    r = bytearray(ROM)
    r[I0:I0 + len(scr)] = scr
    open(OUT + '/menu_ram_t.sfc', 'wb').write(r)
    e = Retro(CORES['.sfc'], OUT + '/menu_ram_t.sfc', 'build/test/v3')
    for f in range(1700):
        if f in (900, 1100, 1300):
            e.press('start' if f < 1300 else 'a')
        e.run()
    e.run(60)
    e.poke(0x1440, bytes(v for i in range(48) for v in (0x60 + i, 1)))
    before = state(e)
    e.press('x', 2)
    e.run(100)
    e.press('a', 2)
    e.run(100)
    for _ in range(4):
        e.press('down', 2)
        e.run(16)
    n = len(before[4])
    clobbered = state(e, n) != before
    for _ in range(3):
        e.press('b', 2)
        e.run(120)
    e.run(120)
    after = state(e, n)
    names = ('map and place', 'flags', 'record', 'rows', 'triggers')
    diff = [n for n, a, b in zip(names, before, after) if a != b]
    good = not diff and clobbered and before[0][0] == 3 and n > 0
    ok &= good
    print('map %03x: over it in the menu %s, changed after: %s %s' % (
        mid, clobbered, diff or 'nothing', 'ok' if good else 'FAIL'))
print('->', 'ok' if ok else 'FAIL')
sys.exit(0 if ok else 1)
