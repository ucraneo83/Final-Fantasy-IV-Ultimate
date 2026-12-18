"""Cave maps drawn from the GBA (field/field.asm TfrCaveWaterGfx): vanilla
copies its animated cave water into BG tiles $43-$4A every frame on the
SNES cave tile set ($0E); on a G2 map those tiles are the GBA picture's
(the Eblan cave's floor showed a grid of water squares). For each map
below, on a new game warped there (as test/g2_sweep.py), after 60 frames
the vram tiles $43-$4A must be the map's own graphics
(tools/gba_field.py Converter.compose, as the build makes them).

  python3 -I test/v3/cave_water.py"""
import os
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'tools')
from retro import Retro, CORES  # noqa: E402
import gba_field as gf  # noqa: E402
import gba_events as ev  # noqa: E402

OUT = 'build/test/v3/pool'
os.makedirs(OUT, exist_ok=True)
OPENING = bytes.fromhex("fa2ce91cfd00fec08c0b00")
ROM = open('rom/ff4u.sfc', 'rb').read()
I0 = ROM.find(OPENING)
assert I0 > 0
grom = gf.Rom(open('vanilla_gba/ff4a.gba', 'rb').read())
ev.add_translated(grom.g)
conv = gf.Converter(grom)
S = gf.SnesMaps('.')
plan = dict(gf.rep_plan('.', grom, S, []))
MAPS = [(0x0C8, 10, 10), (0x074, 27, 7), (0x03B, 16, 16)]


def gfx_of(mid):
    extra = [(x, y) for x, y, _ in ev.SNES_TILES.get(mid, [])]
    for split in (True, False):
        try:
            return conv.compose(mid, plan[mid], S, extra, gf.BG2_REP.get(mid), split=split)["gfx"]
        except ValueError:
            continue


ok = True
for mid, x, y in MAPS:
    want = gfx_of(mid)[0x43 * 32:0x4B * 32]
    scr = bytes([0xFE, mid & 0xFF, x, y, 0x80 if mid >= 256 else 0, 0xFF])
    r = bytearray(ROM)
    r[I0:I0 + len(scr)] = scr
    path = OUT + '/cave_t.sfc'
    open(path, 'wb').write(r)
    e = Retro(CORES['.sfc'], path, 'build/test/v3')
    for f in range(1700):
        if f in (900, 1100, 1300):
            e.press('start' if f < 1300 else 'a')
        e.run()
    e.run(60)
    e.frame_png('%s/cave_%03x.png' % (OUT, mid))
    have = bytes(e.vram()[0x430 * 2:0x4B0 * 2])
    good = have[:len(want)] == want
    ok &= good
    print('%03x: tiles $43-$4A %s %s' % (mid, 'the map\'s own' if good else 'overwritten',
                                       'ok' if good else 'FAIL'), flush=True)
    del e
print('->', 'ok' if ok else 'FAIL')
sys.exit(0 if ok else 1)
