"""W3: the leader as a toad, a mini or a pig on the field, as Advance.

Advance draws each class's own toad and mini (its sprite table 0x0D6CB8:
entries 0-13 the minis, 14-27 the toads, in its class order k, the normal
sprites at 28 + k) and one pig (1287); the SNES had one graphic for all
($0F toad, $0E mini, $10 pig), and with the GBA's party palettes its toad
and mini came out in wrong colours (a blue blob). From the opening's
castle, for Cecil (class 0), Kain (1) and Rosa (5): set the leader's
status, open and close the menu (the field reloads the leader's graphics),
then the leader's front frame in VRAM ($4000, 4 tiles) must have exactly
the silhouette of the GBA's sprite for that class. Shots status_*.png.
Run from the repo root.
"""
import ctypes as C
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'tools')
from retro import Retro, CORES  # noqa: E402
import gba_field as gf  # noqa: E402
import gba_sprites as S  # noqa: E402

OUT = 'build/test/v3/pool'
g = open('vanilla_gba/ff4a.gba', 'rb').read()
rom = gf.Rom(g)
match, snes = S.sprite_match(g, '.')
status = S.status_sprites(g, match)
PIG = match[0x10][1]


def gba_mask(pr):
    """16 x 16 opaque mask of the GBA sprite pr's frame 0."""
    p = rom.res(pr + 1)
    m = [[False] * 16 for _ in range(16)]
    for t in range(4):
        b = g[p + 32 * t:p + 32 * t + 32]
        for y in range(8):
            for x in range(8):
                if b[y * 4 + x // 2] >> (4 * (x & 1)) & 15:
                    m[(t // 2) * 8 + y][(t % 2) * 8 + x] = True
    return m


def vram_mask(V):
    m = [[False] * 16 for _ in range(16)]
    for t in range(4):
        a = (0x4000 + 16 * t) * 2
        for y in range(8):
            planes = [V[a + 2 * y], V[a + 2 * y + 1], V[a + 16 + 2 * y], V[a + 17 + 2 * y]]
            for x in range(8):
                if any(p & (0x80 >> x) for p in planes):
                    m[(t // 2) * 8 + y][(t % 2) * 8 + x] = True
    return m


OPENING = bytes.fromhex("fa2ce91cfd00fec08c0b00")
r = bytearray(open('rom/ff4u.sfc', 'rb').read())
i0 = r.find(OPENING)
scr = bytes([0xFE, 0x2A, 8, 10, 0, 0xFF])
r[i0:i0 + len(scr)] = scr
open(OUT + '/status_t.sfc', 'wb').write(r)
e = Retro(CORES['.sfc'], OUT + '/status_t.sfc', 'build/test/v3')
for f in range(1760):
    if f in (900, 1100, 1300):
        e.press('start' if f < 1300 else 'a')
    e.run()
ram = e.lib.retro_get_memory_data(2)
w1001 = e.wram()[0x1001]
bad = 0
for cls in (0, 1, 5):
    for bit, name in ((0x20, 'toad'), (0x10, 'mini'), (0x08, 'pig')):
        C.memmove(ram + 0x1001, bytes([(w1001 & 0xE0) | cls]), 1)
        C.memmove(ram + 0x1003, bytes([bit]), 1)
        e.press('x')
        e.run(90)
        e.press('b')
        e.run(120)
        pr = PIG if name == 'pig' else status[(S.TOAD9 if name == 'toad' else S.MINI9) + cls][0]
        want, got = gba_mask(pr), vram_mask(e.vram())
        diff = sum(want[y][x] != got[y][x] for y in range(16) for x in range(16))
        bad += diff != 0
        if cls == 0:
            e.frame_png(OUT + '/status_%s.png' % name)
        print('class %2d %-4s: GBA sprite %d, %d pixels of the silhouette differ' % (cls, name, pr, diff))
C.memmove(ram + 0x1003, bytes([0]), 1)
print('->', 'ok' if bad == 0 else 'FAIL')
sys.exit(0 if bad == 0 else 1)
