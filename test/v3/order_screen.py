"""Order as on Advance (menu/order9.asm, W3 L6), driven by the buttons in Baron
Castle with a full party: the waiting hands (the command's; the first pick's)
blink 2 frames on, 2 off, together, also for Magic, Equipment and Status, not
for Items; B takes back the pick only and returns to it, B again leaves; left
and right change nothing; the swap: records and controllers change places,
the hands stay behind the walking characters (sprites 100, 101) and are gone
after it; the pads' other commands leave no hand. Shot order9.png.
Run from the repo root: python3 -I test/v3/order_screen.py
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
open(OUT + '/order9_t.sfc', 'wb').write(r)
e = Retro(CORES['.sfc'], OUT + '/order9_t.sfc', 'build/test/v3')
for f in range(1760):
    if f in (900, 1100, 1300):
        e.press('start' if f < 1300 else 'a')
    e.run()
CECIL = bytes(e.wram()[0x1000:0x1040])
for slot, (cid, cls) in enumerate([(1, 0), (2, 1), (6, 5), (4, 3), (7, 6)]):
    m = bytearray(CECIL)
    m[0:2] = bytes([0x40 | cid, cls])
    m[7:11] = (100 + slot).to_bytes(2, 'little') * 2          # HP: tells them apart
    e.poke(0x1000 + 64 * slot, bytes(m))
e.poke(0x16b9, bytes([0, 1, 0, 1, 0]))                        # controllers
e.press('x')
e.run(90)
bad = 0


def ok(c, t):
    global bad
    print('ok  ' if c else 'BAD ', t)
    bad += not c


def press(k, n=1, wait=24):
    for _ in range(n):
        e.press(k, 2)
        e.run(wait)


def spr(a):
    return tuple(e.wram()[a:a + 3])


def shown(a, x, tile=0x0A):
    s = spr(a)
    return s[0] == x and s[2] == tile and s[1] < 0xE0


def series(a, x, n=24):
    s = ''
    for _ in range(n):
        e.run()
        s += '01'[shown(a, x)]
    return s


BLINK = ('0011' * 9)


def blinks(s):
    return s in BLINK


CMD, CUR, PICK, B1, B2 = 0x304, 0x300, 0x310, 0x490, 0x494
ORDER = [1, 3, 0, 4, 2]                                       # places, top down


def hp():
    W = e.wram()
    return [W[0x1007 + 64 * k] for k in range(5)]


# the command's hand
for n, name, waits in ((1, 'Magic', 1), (3, 'Status', 1), (2, 'Equipment', 1), (4, 'Order', 1)):
    press('down', n)
    press('a')
    s = series(CMD, 0xA8)
    ok(blinks(s) and e.wram()[CMD + 1] in (16 + 16 * n, 0xE0), '%s: the command hand blinks %s' % (name, s))
    press('b')
    ok(not any(shown(CMD, 0xA8) for _ in range(6) if e.run() is None) and shown(CUR, 0xA8), '%s, B: one hand, at the command' % name)
    press('up', n)
press('down', 4)

# left / right, B on the pick
press('a')
row, before = e.wram()[0x16A8], hp()
press('left')
press('right')
press('right')
ok(e.wram()[0x16A8] == row, 'left and right change no row')
press('down', 1)
press('a')
c, p = [], []
for _ in range(24):
    e.run()
    c.append(shown(CMD, 0xA8))
    p.append(shown(PICK, 4))
ok(c == p and blinks(''.join('01'[x] for x in c)), 'both waiting hands blink together')
press('down', 2)
ok(e.wram()[0x301] == 3 * 40 + 16, 'the cursor moves on')
press('b')
ok(e.wram()[0x301] == 1 * 40 + 16 and shown(CUR, 2), 'B: back at the pick')
ok(not any(shown(PICK, 4) for _ in range(6) if e.run() is None) and blinks(series(CMD, 0xA8)), "B: the pick's hand gone, still in Order")
press('b')
ok(shown(CUR, 0xA8) and hp() == before, 'B again: the command; nobody moved')

# the same one twice: still picked
press('a')
press('down', 1)
press('a')
press('a')
ok(blinks(series(PICK, 4)), 'the same character twice: still picked')

# the swap: places 1 and 3
press('down', 2)
e.press('a', 1)
hands, front, n = set(), 0, 0
for k in range(120):
    e.run()
    if shown(B2, 4) or shown(B1, 2):
        n += 1
        hands.add((spr(B1)[1], spr(B2)[1]))
        front += shown(CUR, 2) or shown(PICK, 4)
        ok(e.wram()[0x519] & 0x0A == 0x0A, 'large sprites') if e.wram()[0x519] & 0x0A != 0x0A else None
    if k == 30:
        e.frame_png('build/test/v3/order9.png')
ok(45 < n < 70 and front == 0, 'the hands wait behind the characters (%d frames)' % n)
ok({h[0] for h in hands} == {3 * 40 + 16} and {h[1] for h in hands} == {1 * 40 + 20, 0xE0}, 'the cursor steady, the pick blinking')
ok(not (e.wram()[0x519] & 0x0A) and not shown(B1, 2) and not shown(B2, 4) and not shown(PICK, 4), 'no hand left after it')
a, b = ORDER[1], ORDER[3]
want = list(before)
want[a], want[b] = want[b], want[a]
ok(hp() == want, 'records %s -> %s' % (before, hp()))
ctl = [0, 1, 0, 1, 0]
ctl[a], ctl[b] = ctl[b], ctl[a]
ok(list(e.wram()[0x16B9:0x16BE]) == ctl, 'controllers too')
ok(shown(CUR, 0xA8) and e.wram()[0x301] == 16 + 16 * 4, 'the cursor on Order')

# Items: a screen of its own
press('up', 4)
press('a', 1, 40)
ok(not any(shown(CMD, 0xA8) for _ in range(8) if e.run() is None), 'Items: no waiting hand')
press('b', 2, 40)
print('-> ok' if not bad else '-> %d BAD' % bad)
