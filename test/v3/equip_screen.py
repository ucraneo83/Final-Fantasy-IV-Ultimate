"""Advance's Equipment screen (menu/equip9.asm, W3 L4), driven by the buttons
in Baron Castle, with Cecil and a left-handed dragoon and a white mage made
from his record: the list holds what fits, best first; looking at an item
changes nothing; an item from a pile of two over one that is worn (a BRK
before 2026-12-21, ex/items.asm DecInv), the old one joins its own kind;
Remove; Best Equip. (spear and shield; arrows and bow for the mage; refused
with no room); L / R; nothing lost or made; the main menu and the field after.
Shots equip9_*.png.
Run from the repo root: python3 -I test/v3/equip_screen.py
"""
import sys
sys.path.insert(0, 'test')
from retro import Retro, CORES  # noqa: E402

OUT = 'build/test/v3/pool'
OPENING = bytes.fromhex("fa2ce91cfd00fec08c0b00")
r = bytearray(open('rom/ff4u.sfc', 'rb').read())
i0 = r.find(OPENING)
assert i0 > 0
scr = bytes([0xFE, 0x2A, 8, 10, 0, 0xFF])
r[i0:i0 + len(scr)] = scr
open(OUT + '/equip9_t.sfc', 'wb').write(r)
e = Retro(CORES['.sfc'], OUT + '/equip9_t.sfc', 'build/test/v3')
for f in range(1760):
    if f in (900, 1100, 1300):
        e.press('start' if f < 1300 else 'a')
    e.run()
CECIL = bytes(e.wram()[0x1000:0x1040])


def member(slot, cid, cls, hand, worn, qty=1):
    m = bytearray(CECIL)
    m[0], m[1] = hand | cid, cls
    m[0x30:0x33] = bytes(worn[2:])
    m[0x33:0x37] = bytes([worn[0], qty if worn[0] else 0, worn[1], 1 if worn[1] else 0])
    e.poke(0x1000 + 64 * slot, m)


def bag(items):
    b = bytearray(96)
    for i, (x, q) in enumerate(items):
        b[2 * i], b[2 * i + 1] = x & 0xFF, q | (x >> 8) << 7
    e.poke(0x1440, b)


def worn(slot):
    m = e.wram()[0x1000 + 64 * slot:0x1040 + 64 * slot]
    return [m[0x33], m[0x35], m[0x30], m[0x31], m[0x32]]


def count():
    """every item: bag and worn"""
    W, out = e.wram(), {}
    for i in range(48):
        x, q = W[0x1440 + 2 * i], W[0x1441 + 2 * i]
        if x or q:
            out[x | (q >> 7) << 8] = out.get(x | (q >> 7) << 8, 0) + (q & 127)
    for s in range(4):
        m = W[0x1000 + 64 * s:0x1040 + 64 * s]
        for x, q in ((m[0x33], m[0x34]), (m[0x35], m[0x36]), (m[0x30], 1), (m[0x31], 1), (m[0x32], 1)):
            if x:
                out[x] = out.get(x, 0) + (q & 127)
    return out


def press(k, n=1, wait=24):
    for _ in range(n):
        e.press(k, 2)
        e.run(wait)


def shown():
    """the list: ids, best first"""
    W = e.wram()
    n = W[0x1B2A]
    at = [W[0x1A800 + 2 * i] for i in range(n)]
    return [W[0x1440 + a] for a in at]


res = []


def check(name, good, *why):
    res.append(good)
    print('%-44s %s %s' % (name, 'ok' if good else 'FAIL', '' if good else why))


member(1, 2, 1, 0x40, [0x61, 0x23, 0x6D, 0x81, 0x9C])       # shield, spear, iron
member(3, 6, 5, 0x80, [0x54, 0x4D, 0x77, 0x8E, 0xA7], 50)   # 50 arrows, bow
bag([(0xCE, 9), (0xAF, 2), (0x9C, 2), (0xA8, 2), (0xAC, 2), (0xAE, 2), (0x24, 1), (0x25, 1), (0x63, 1),
     (0x65, 1), (0x55, 20), (0x4E, 1), (0x0F, 1), (0x8D, 1), (0x73, 1)])
everything = count()
press('x', wait=90)
press('down', 2)
press('a', wait=40)                                         # the dragoon: first shown
press('a', wait=60)
e.frame_png(OUT + '/equip9_open.png')
press('a')
press('up')                                                 # Arms
check('arms list: what fits, best first', shown() == [0xAC, 0xAE, 0x9C, 0xA8, 0xAF], shown())
before = (bytes(e.wram()[0x1040:0x1080]), bytes(e.wram()[0x1440:0x14A0]))
press('a', wait=40)
press('right')
press('down')
e.frame_png(OUT + '/equip9_list.png')
W = e.wram()
check('looking changes nothing', before == (bytes(W[0x1040:0x1080]), bytes(W[0x1440:0x14A0])))
check('the values it would give', bytes(W[0x1AEE0:0x1AEE3]) != bytes([W[0x105D], W[0x106A], W[0x1064]]))
press('a', wait=40)                                         # the Ruby Ring, one of two
check('one of a pile of two, over a worn one', worn(1) == [0x61, 0x23, 0x6D, 0x81, 0xA8] and count() == everything,
      worn(1))
W = e.wram()
check('the old one with its own kind', sum(1 for i in range(48) if W[0x1440 + 2 * i] == 0x9C) == 1)
press('a', wait=40)
press('down', 2)
press('right')
press('a', wait=40)                                         # Remove
check('Remove', worn(1)[4] == 0 and count() == everything, worn(1))
press('b')
press('right')
press('a', wait=60)
e.frame_png(OUT + '/equip9_best.png')
check('Best Equip.: spear, shield, armor', worn(1) == [0x65, 0x25, 0x73, 0x81, 0xAC] and count() == everything,
      [hex(x) for x in worn(1)])
press('r', wait=60)
check('R: the next character', e.wram()[0x1E8] == 3)
press('a', wait=60)
check('Best Equip.: arrows and bow', worn(3)[:2] == [0x55, 0x4E] and count() == everything, [hex(x) for x in worn(3)])
press('l', wait=60)
check('L: back', e.wram()[0x1E8] == 1)
e.poke(0x1440, bytes(v for i in range(48) for v in (0xB0 + i % 20, 99)))
w = worn(1)
press('a', wait=60)
check('Best Equip.: no room, nothing changes', worn(1) == w, worn(1))
press('a', wait=60)                                      # (its message goes on: equip_full.py)
press('b', wait=90)
e.frame_png(OUT + '/equip9_main.png')
W = e.wram()
check('main menu: the location is there', (W[0xD600 + 19 * 64 + 44] | (W[0xD601 + 19 * 64 + 44] & 3) << 8) >= 0x100)
press('b', wait=200)
check('the field', e.wram()[0x6D5] == 1)
print('->', 'ok' if all(res) else 'FAIL')
sys.exit(0 if all(res) else 1)
