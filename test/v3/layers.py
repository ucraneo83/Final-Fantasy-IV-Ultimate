"""G2 layers apart (tools/gba_field.py compose split, ex/field9.asm
DecodeSub9 / Bg2Split9): Advance's layer A on SNES BG2 below the sprites,
layer B on BG1 with the priority bit where it has pixels. A character on a
cell whose layer B is partly see-through (bars, a counter's edge) shows
through B's transparent pixels; with one merged tile it was hidden for the
whole 8x8 tile.

For each cell below (walkable on the lower level, layer B partly
transparent over layer A): a new game warped there (as test/g2_sweep.py),
the screen; again with the party two cells down (the cell is then 32 px
higher on screen, empty); the cell's 16 x 24 pixels that differ are the
party's visible pixels: at least 40 (the merged build: 0-10).
Shots in build/test/v3/pool/layers_<map>_*.png.

  python3 -I test/v3/layers.py [rom]"""
import os
import sys
sys.path.insert(0, 'test')
from retro import Retro, CORES  # noqa: E402

OUT = 'build/test/v3/pool'
os.makedirs(OUT, exist_ok=True)
OPENING = bytes.fromhex("fa2ce91cfd00fec08c0b00")
RP = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
ROM = open(RP, 'rb').read()
I0 = ROM.find(OPENING)
assert I0 > 0
CELLS = [(0x042, 8, 6), (0x030, 11, 5), (0x089, 6, 5),
         (0x000, 28, 19),                    # Baron (33 x 33: BG2 streams)
         (0x189, 20, 18), (0x190, 8, 6)]     # new maps: a Lunar Ruins hub
                                             # (25 x 48), Kain's trial


def shot(mid, x, y, tag):
    scr = bytes([0xFE, mid & 0xFF, x, y, 0x80 if mid >= 256 else 0, 0xFF])
    r = bytearray(ROM)
    r[I0:I0 + len(scr)] = scr
    path = OUT + '/layers_t.sfc'
    open(path, 'wb').write(r)
    e = Retro(CORES['.sfc'], path, 'build/test/v3')
    for f in range(1700):
        if f in (900, 1100, 1300):
            e.press('start' if f < 1300 else 'a')
        e.run()
    for f in range(40):                 # an entry script's lines (new maps)
        W = e.wram()
        if W[0x6D5] == 1 and W[0x6B1] == 0 and W[0x6AB] == 0:
            break
        e.press('a', 4)
        e.run(20)
    e.run(30)
    e.frame_png('%s/layers_%03x_%s.png' % (OUT, mid, tag))
    w, h, px = e.rgb()
    del e
    return w, px


ok = True
for mid, x, y in CELLS:
    w, a = shot(mid, x, y, 'on')
    _, b = shot(mid, x, y + 2, 'off')
    diff = 0
    for yy in range(104, 128):
        for xx in range(112, 128):
            i = (yy * w + xx) * 3
            j = ((yy - 32) * w + xx) * 3
            diff += a[i:i + 3] != b[j:j + 3]
    good = diff >= 40
    ok &= good
    print('%03x %d,%d: party pixels seen on the cell %d %s' % (mid, x, y, diff, 'ok' if good else 'FAIL'),
          flush=True)
print('->', 'ok' if ok else 'FAIL')
sys.exit(0 if ok else 1)
