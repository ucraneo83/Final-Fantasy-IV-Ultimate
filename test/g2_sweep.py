"""G2 sweep: load each SNES map on a walkable cell, screenshot, walk a bit.

Usage: python3 -I test/g2_sweep.py <map id (hex)>... (rom/ff4u.sfc or $SWEEP_ROM;
output in build/test/v3/sweep or $SWEEP_OUT: <id>.png and a line per map: start, position after
loading and after walking, map id, F9_GFX)."""
import sys, os
sys.path.insert(0, 'test'); sys.path.insert(0, 'tools')
from retro import Retro, CORES
import gba_field as g
S = g.SnesMaps('.')
O = bytes.fromhex("fa2ce91cfd00fec08c0b00")
rom = open(os.environ.get('SWEEP_ROM', 'rom/ff4u.sfc'), 'rb').read()
i0 = rom.find(O)
out = os.environ.get('SWEEP_OUT', 'build/test/v3/sweep')
for a in sys.argv[1:]:
    mid = int(a, 16)
    c = S.cells(mid)
    # a walkable cell near the centre, not a trigger
    best = None
    for (x, y), (b0, b1, kind) in c.items():
        if b0 & 3 and not kind and not b1 & 0x90 and 2 < x < 29 and 2 < y < 29:
            d = abs(x - 16) + abs(y - 16)
            if best is None or d < best[0]:
                best = (d, x, y)
    if not best:
        print('%03x no start cell' % mid); continue
    _, x, y = best
    scr = bytes([0xFE, mid & 0xFF, x, y, 0x80 if mid >= 256 else 0, 0xFF])
    r = bytearray(rom); r[i0:i0 + len(scr)] = scr
    path = out + '/t.sfc'; open(path, 'wb').write(r)
    e = Retro(CORES['.sfc'], path, 'build/test/v3')
    seq = {900: 'start', 1100: 'start', 1300: 'a'}
    for f in range(1700):
        if f in seq: e.press(seq[f])
        e.run()
    W = e.wram()
    p0 = (W[0x1706], W[0x1707])
    e.frame_png(out + '/%03x.png' % mid)
    for k in ('up', 'left', 'down', 'right'):
        e.press(k, 4); e.run(24)
    W = e.wram()
    print('%03x start %d,%d at %s after %d,%d map %s gfx %d' % (
        mid, x, y, p0, W[0x1706], W[0x1707], W[0x1700:0x1703].hex(), W[0x1cba4]))
    del e
