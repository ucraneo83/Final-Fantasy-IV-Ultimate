"""Menu window frames: the main menu, Item, Magic, Equip (and its
character), Status (and its character), Config and Save screens drawn with
every window frame unbroken (test/v3/menu_frames.py: text over a side, or
the blank mark row of two-row text over a top edge, breaks one). Run from
the repo root: python3 -I test/v3/menu_borders.py
"""
import sys
sys.path.insert(0, 'test')
from retro import Retro, CORES  # noqa: E402
sys.path.insert(0, 'test/v3')
import menu_frames  # noqa: E402

OUT = 'build/test/v3/pool'
OPENING = bytes.fromhex("fa2ce91cfd00fec08c0b00")
r = bytearray(open('rom/ff4u.sfc', 'rb').read())
i0 = r.find(OPENING)
scr = bytes([0xFE, 0x2A, 8, 10, 0, 0xFF])
r[i0:i0 + len(scr)] = scr
open(OUT + '/borders_t.sfc', 'wb').write(r)
e = Retro(CORES['.sfc'], OUT + '/borders_t.sfc', 'build/test/v3')
for f in range(1760):
    if f in (900, 1100, 1300):
        e.press('start' if f < 1300 else 'a')
    e.run()


def press(b, n=1, wait=24):
    for _ in range(n):
        e.press(b)
        e.run(wait)


BAD = []


def shot(name):
    br = menu_frames.broken(e.vram())
    BAD.extend(br)
    print('%-14s broken frames: %s' % (name, br or 'none'))


press('x', wait=90)
shot('main')
e.save_state(OUT + '/borders_main.state')
names = ['item', 'magic', 'equip', 'status', 'form', 'change', 'config', 'save']
for r, n in enumerate(names):
    if n in ('form', 'change'):
        continue
    e.load_state(OUT + '/borders_main.state')
    e.run(2)
    press('down', r)
    press('a', wait=120)
    shot(n)
    if n in ('equip', 'status'):
        press('a', wait=120)
        shot(n + '2')
print('->', 'ok' if not BAD else 'FAIL')
sys.exit(0 if not BAD else 1)
