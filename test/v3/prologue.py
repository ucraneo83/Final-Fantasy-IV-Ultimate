"""The prologue (field/special.asm Special_09: "Cecil was stripped of his
command...") draws its own scenery in BG tiles 0-219 (Advance's since 2026-12-31,
tools/gba_prologue.py; the SNES's before); after a map drawn from the GBA (Cecil's chamber, $034), that map's tile animations
(ex/field9.asm TfrBGAnimGfx9) went on writing its animated tiles over
those (garbled trees and fields, 2026-12-19). From a new game: map $034,
then special $09; after 1,000 frames the scenery's tiles and both maps in
VRAM must still be the prologue's data, and the picture Advance's, dot by dot. Shot prologue.png.
Run from the repo root: python3 -I test/v3/prologue.py
"""
import re
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'tools')
import gba_prologue as gp  # noqa: E402
from retro import Retro, CORES  # noqa: E402

OUT = 'build/test/v3/pool'


def block(name):
    s = open('build/u/prologue9.asm').read().split('Prologue9' + name + ':')[1]
    out = b''
    for q in s.split('\n')[1:]:
        if '.byte' not in q:
            break
        out += bytes(int(x, 16) for x in re.findall(r'\$([0-9a-fA-F]{2})', q))
    return out


OPENING = bytes.fromhex("fa2ce91cfd00fec08c0b00")
r = bytearray(open('rom/ff4u.sfc', 'rb').read())
i0 = r.find(OPENING)
scr = bytes.fromhex("fe34080800fd09ff")          # map $034, then the prologue
r[i0:i0 + len(scr)] = scr
open(OUT + '/prologue_t.sfc', 'wb').write(r)
e = Retro(CORES['.sfc'], OUT + '/prologue_t.sfc', 'build/test/v3')
for f in range(2400):
    if f in (900, 1100, 1300):
        e.press('start' if f < 1300 else 'a')
    e.run()
e.frame_png(OUT + '/prologue.png')
V = e.vram()
T, M, C = (block(k) for k in ('Tiles', 'Map', 'Pal'))
bad = sum(V[i:i + 32] != T[i:i + 32] for i in range(0, len(T), 32))
maps = bytes(V[0x3000:0x3000 + len(M)]) != M
g = open('vanilla_gba/ff4a.gba', 'rb').read()
want, off = gp.advance(g), 0
w, h, d = e.rgb()
for y in range(160):
    for x in range(240):
        c, i = want[y][x], 3 * (w * (y + 64) + x + 8)
        q = tuple(v >> 3 for v in d[i:i + 3])
        off += q != (c & 31, c >> 5 & 31, c >> 10 & 31)
good = not bad and not maps and off < 40
print('tiles not as loaded: %d of %d; map changed: %d; dots not as on Advance: %d %s' % (bad, len(T) // 32, maps, off, 'ok' if good else 'FAIL'))
print('->', 'ok' if good else 'FAIL')
sys.exit(0 if good else 1)
