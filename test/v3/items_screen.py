"""Advance's Items screen (menu/items9.asm, W3 L3), driven by the buttons in
Baron Castle: the SNES's Sort / Trash entries are dropped; the list opens
at once; A twice on a potion opens the party (each A uses one, B goes back);
A on two items swaps them; B, right, A sorts in Advance's order; Trash
throws an item away but not a key item; a long description fits; leaving
keeps the inventory. Shots items9_*.png.
Run from the repo root: python3 -I test/v3/items_screen.py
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
assert i0 > 0
scr = bytes([0xFE, 0x2A, 8, 10, 0, 0xFF])
r[i0:i0 + len(scr)] = scr
open(OUT + '/items9_t.sfc', 'wb').write(r)
e = Retro(CORES['.sfc'], OUT + '/items9_t.sfc', 'build/test/v3')
for f in range(1760):
    if f in (900, 1100, 1300):
        e.press('start' if f < 1300 else 'a')
    e.run()
fresh = bytes(e.wram()[0x1440:0x14A0])
ids = [0xCE, 0x19, 0xDD, 0x01, 0xEC, 0xE2, 0x152, 0x62, 0xD4]
b = bytearray(96)
for i, x in enumerate(ids):
    b[2 * i], b[2 * i + 1] = x & 0xFF, 3 | (x >> 8) << 7
b[92:96] = bytes([0xFE, 1, 0xFF, 1])
e.poke(0x1440, b)
e.poke(0x1007, bytes([50, 0]))


def press(k, n=1, wait=24):
    for _ in range(n):
        e.press(k, 2)
        e.run(wait)


def inv():
    W = e.wram()
    w = [(W[0x1440 + 2 * i], W[0x1441 + 2 * i]) for i in range(48)]
    return [(a | (q >> 7) << 8, q & 127) for a, q in w]


def hp():
    W = e.wram()
    return W[0x1007] | W[0x1008] << 8


res = []


def check(name, good):
    res.append(good)
    print('%-34s %s' % (name, 'ok' if good else 'FAIL'))


check('a new game has no Sort / Trash', 0xFE not in fresh[::2] and 0xFF not in fresh[::2])
press('x', wait=90)
press('a', wait=60)
e.frame_png(OUT + '/items9_list.png')
broken = menu_frames.broken(e.vram())
check('Sort / Trash entries dropped', inv()[46] == (0, 0) and inv()[47] == (0, 0))
press('down', 2)                                  # row 2: $EC, right: $E2
press('up')                                       # row 1: $DD, the long text
e.frame_png(OUT + '/items9_desc.png')
W = e.wram()
desc = [W[0xA600 + 24 * 64 + c * 2] | (W[0xA601 + 24 * 64 + c * 2] & 3) << 8 for c in range(3, 29)]
check('the long description: > 17 cells', sum(1 for t in desc if t >= 0x100) > 17)
press('up')
press('a')
press('a', wait=60)
e.frame_png(OUT + '/items9_target.png')
h0 = hp()
press('a', wait=60)
check('a potion used: HP up, 2 left', hp() > h0 and inv()[0] == (0xCE, 2))
press('a', wait=60)
check('again without leaving: 1 left', inv()[0] == (0xCE, 1))
press('b', wait=60)
press('a')
press('down')
press('a', wait=60)
check('swap', [i for i, q in inv()[:3]] == [0xDD, 0x19, 0xCE])
press('b')
press('right')
press('a', wait=90)
e.frame_png(OUT + '/items9_sort.png')
check("Sort: Advance's order", [i for i, q in inv() if i] == [0xCE, 0xD4, 0xDD, 0x152, 0xE2, 0xEC, 0x01, 0x19, 0x62])
press('right')
press('a')
press('up', 4)
press('a')
press('a', wait=60)
check('Trash: thrown away', inv()[0] == (0, 0) and inv()[1] == (0xD4, 3))
press('down', 3)
press('right')                                    # slot 7: the Legend Sword
press('a')
press('a', wait=60)
check('Trash: not the Legend Sword', inv()[7] == (0x19, 3))
n = inv()
press('b')
press('b', wait=90)
e.frame_png(OUT + '/items9_main.png')
W = e.wram()
loc = W[0xD600 + 19 * 64 + 44] | (W[0xD601 + 19 * 64 + 44] & 3) << 8
check('main menu: the location is there', loc >= 0x100)
press('b', wait=200)
check('the field; the bag as left', e.wram()[0x6D5] == 1 and inv() == n)
print('broken window frames:', broken or 'none')
good = all(res) and not broken
print('->', 'ok' if good else 'FAIL')
sys.exit(0 if good else 1)
