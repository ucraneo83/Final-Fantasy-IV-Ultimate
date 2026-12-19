"""The prologue (field/special.asm Special_09: "Cecil was stripped of his
command...") draws its own SNES scenery in BG tiles 0-127; after a map
drawn from the GBA (Cecil's chamber, $034), that map's tile animations
(ex/field9.asm TfrBGAnimGfx9) went on writing its animated tiles over
those (garbled trees and fields, 2026-12-19). From a new game: map $034,
then special $09; after 1,000 frames the scenery's tiles and both maps in
VRAM must still be the prologue's data. Shot prologue.png.
Run from the repo root: python3 -I test/v3/prologue.py
"""
import re
import sys
sys.path.insert(0, 'test')
from retro import Retro, CORES  # noqa: E402

OUT = 'build/test/v3/pool'


def data(f, lab):
    s = open('field/gfx/' + f).read()
    s = s[s.index(lab + ':'):]
    return bytes(int(x, 16) for x in re.findall(r'\$([0-9a-fA-F]{2})', s))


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
gfx = data('prologue_bg_gfx.asm', 'PrologueBGGfx')
bad = 0
for t in range(len(gfx) // 24):
    tb = gfx[24 * t:24 * t + 24]
    exp = tb[:16] + bytes(tb[16 + y] if k == 0 else 0 for y in range(8) for k in (0, 1))
    bad += exp != bytes(V[t * 32:t * 32 + 32])
maps = 0
for f, lab, a in (('prologue_bg1_tiles.asm', 'PrologueBG1Tiles', 0x1a00), ('prologue_bg2_tiles.asm', 'PrologueBG2Tiles', 0x31c0)):
    m = data(f, lab)
    maps += bytes(V[a * 2:a * 2 + len(m)]) != m
good = bad == 0 and maps == 0
print('scenery tiles not as loaded: %d of %d; maps changed: %d %s' % (bad, len(gfx) // 24, maps, 'ok' if good else 'FAIL'))
print('->', 'ok' if good else 'FAIL')
sys.exit(0 if good else 1)
