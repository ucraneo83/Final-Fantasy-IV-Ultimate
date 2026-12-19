"""W3 B5: the bestiary's pictures, pixel for pixel.

Goblin, Helldiver (a flier: raised), Octomammoth (wider than the picture:
cut) and Lunar Dragon (several palettes: quantized as in battle) slain,
Config -> Bestiary, A on Goblin, then R through the others: each entry's
128 x 128 picture (BG lines 48-175, screen lines 47-174: the SNES shows
BG line y + 1 on line y at scroll 0; x 0-127; the L / R buttons' cells left
out) must be exactly the image drawn here from the GBA ROM: the battle
background's top-left 16 x 16 tiles (its own tiles, flips, palettes) and
the monster at Advance's place on it (tools/gba_bestiary_pic.place, measured
on Advance's screens). Then B: the list again on the last entry's page.
Shot bestiary_pic.png. Run from the repo root.
"""
import ctypes as C
import struct
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'tools')
from retro import Retro, CORES  # noqa: E402
import gba_monsters as M  # noqa: E402
import gba_battle_bg as B  # noqa: E402
import gba_bestiary_pic as P  # noqa: E402

OUT = 'build/test/v3/pool'
g = open('vanilla_gba/ff4a.gba', 'rb').read()
u32 = lambda a: struct.unpack_from('<I', g, a)[0]  # noqa: E731
SLAIN = [0, 2, 162, 266]                       # GBA monster ids


def expected(m):
    """128 x 128 of 15-bit colours (None: transparent) for monster m's entry."""
    e = next(k for k in range(253) if struct.unpack_from('<H', g, P.ORDER + 16 * k)[0] == m)
    r = g[P.ORDER + 16 * e:P.ORDER + 16 * e + 16]
    i = r[5] - 1
    t = M.lz77(g, u32(B.TILES + 4 * i) - 0x08000000)[8:]
    pp = u32(B.PALS + 4 * i) - 0x08000000
    pal = [struct.unpack_from('<H', g, pp + 8 + 2 * c)[0] & 0x7FFF for c in range(96)]
    mp = u32(B.MAPS + 4 * i) - 0x08000000
    img = [[None] * 128 for _ in range(128)]
    for y in range(128):
        for x in range(128):
            ent = struct.unpack_from('<H', g, mp + 12 + 2 * ((y // 8) * 32 + x // 8))[0]
            tx, ty = x % 8, y % 8
            if ent >> 10 & 1:
                tx = 7 - tx
            if ent >> 11 & 1:
                ty = 7 - ty
            b = t[(ent & 0x3FF) * 32 + ty * 4 + tx // 2]
            c = b >> (4 * (tx & 1)) & 15
            img[y][x] = pal[(ent >> 12) * 16 + c] if c else None
    rec, kind, w, h = M.gfx_record(g, m)
    mpal, ts = M.palette(g, rec), M.tiles(g, rec)
    if kind in (2, 3):
        ts, mpal = M.flatten(g, m, ts, mpal, w, h)
    x0, y0 = P.place(e, w, h, r[4])
    y0 -= 16                                    # the picture's row 0 = the background's
    for k in range(min(len(ts), w * h)):
        for p, c in enumerate(ts[k]):
            X, Y = x0 + (k % w) * 8 + p % 8, y0 + (k // w) * 8 + p // 8
            if c and 0 <= X < 128 and 0 <= Y < 128:
                img[Y][X] = mpal[c] & 0x7FFF
    return e, img


OPENING = bytes.fromhex("fa2ce91cfd00fec08c0b00")
rom = bytearray(open('rom/ff4u.sfc', 'rb').read())
i0 = rom.find(OPENING)
scr = bytes([0xFE, 0x2A, 8, 10, 0, 0xFF])
rom[i0:i0 + len(scr)] = scr
open(OUT + '/bpic_t.sfc', 'wb').write(rom)
e = Retro(CORES['.sfc'], OUT + '/bpic_t.sfc', 'build/test/v3')
for f in range(1760):
    if f in (900, 1100, 1300):
        e.press('start' if f < 1300 else 'a')
    e.run()
sram = e.lib.retro_get_memory_data(0)
for gid in SLAIN:
    off = 0x4400 + 2 * gid if gid < 256 else 0x4710 + 2 * (gid - 256)
    C.memmove(sram + off, bytes([1, 0]), 2)


def press(b, n=1, wait=24):
    for _ in range(n):
        e.press(b)
        e.run(wait)


def shot():
    """The frame's picture: 128 x 128 of 15-bit colours."""
    w, h, px = e.rgb()
    sy = h // 224
    out = []
    for y in range(128):
        row = []
        for x in range(128):
            a = ((47 + y) * sy * w + x * (w // 256)) * 3   # (BG line y + 1 on screen line y)
            r_, g_, b_ = px[a] >> 3, px[a + 1] >> 3, px[a + 2] >> 3
            row.append(r_ | g_ << 5 | b_ << 10)
        out.append(row)
    return out


press('x', wait=90)
press('down', 6)
press('a', wait=90)                    # Config
press('down', 6)
press('a', wait=90)                    # Bestiary
bad_all = 0
for k, m in enumerate(SLAIN):
    press('a' if k == 0 else 'r', wait=120)
    if k == 0:
        e.frame_png(OUT + '/bestiary_pic.png')
    ent, want = expected(m)
    got = shot()
    bad = 0
    for y in range(128):
        for x in range(128):
            if y < 8 and (8 <= x < 16 or 112 <= x < 120):
                continue                       # the L / R buttons
            wv = want[y][x]
            if wv is None:
                wv = 0                         # the backdrop (black)
            bad += got[y][x] != wv
    bad_all += bad
    print('entry %3d (GBA monster %3d): %d of %d pixels differ' % (ent + 1, m, bad, 128 * 128 - 128))
press('b', wait=120)
W = e.wram()
cur, top = W[0x1b80] | W[0x1b81] << 8, W[0x1b82] | W[0x1b83] << 8
page_ok = top <= cur < top + 9
print('back on the list: entry %d, page from %d %s' % (cur, top, 'ok' if page_ok else 'FAIL'))
good = bad_all == 0 and page_ok
print('->', 'ok' if good else 'FAIL')
sys.exit(0 if good else 1)
