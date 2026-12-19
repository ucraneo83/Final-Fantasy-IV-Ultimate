"""The world map after the menu (field/field.asm FadeInMenu): the menu's
text tiles (ex/menu_vwf.asm, vram $2800-$3fff) cover the high bytes of
mode 7's words there, i.e. the world's tiles 160-255, which the GBA's
world (G3, 256 tiles) uses: the desert's edges and the snowy peaks by
Baron came back black (2026-12-19). A new game warped south of Baron, the
menu opened (X) and closed (B): every mode 7 tile must be as before but
the animated water's (122-125, 128-131). Shot world_menu.png.
Run from the repo root: python3 -I test/v3/world_menu.py
"""
import sys
sys.path.insert(0, 'test')
from retro import Retro, CORES  # noqa: E402

OUT = 'build/test/v3/pool'
OPENING = bytes.fromhex("fa2ce91cfd00fec08c0b00")
r = bytearray(open('rom/ff4u.sfc', 'rb').read())
i0 = r.find(OPENING)
scr = bytes([0xFE, 0xFB, 101, 160, 0, 0xFF])   # the overworld at (101, 160)
r[i0:i0 + len(scr)] = scr
open(OUT + '/world_menu_t.sfc', 'wb').write(r)
e = Retro(CORES['.sfc'], OUT + '/world_menu_t.sfc', 'build/test/v3')
for f in range(1760):
    if f in (900, 1100, 1300):
        e.press('start' if f < 1300 else 'a')
    e.run()
V0 = bytes(e.vram())
e.press('x', 4)
e.run(90)
e.press('b', 4)
e.run(150)
V1 = bytes(e.vram())
e.frame_png(OUT + '/world_menu.png')
ANIM = set(range(122, 126)) | set(range(128, 132))
bad = [t for t in range(256) if t not in ANIM and
       any(V0[(t * 64 + i) * 2 + 1] != V1[(t * 64 + i) * 2 + 1] for i in range(64))]
print('world tiles changed by the menu (not animated): %d %s %s' % (len(bad), bad[:16], 'ok' if not bad else 'FAIL'))
print('->', 'ok' if not bad else 'FAIL')
sys.exit(0 if not bad else 1)
