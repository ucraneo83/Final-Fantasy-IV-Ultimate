"""Advance's Magic screen (menu/mag9.asm, W3 L7), driven by the buttons in Baron
Castle: L / R through the party (who has no magic too), the kinds, the list of
24 (rows without wrapping, columns with), description and MP, grey where a
spell cannot be used; pick, change places, cancel; healing one and everyone
again and again, MP paid each time; nothing paid for a spell that changes
nothing or cannot be paid; ailments and Life; Sight, Teleport and Warp only
where they can be used, Teleport really leaves; the cursor of each character
kept; the records otherwise as before. Shots mag9_*.png.
Run from the repo root: python3 -I test/v3/magic_screen.py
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
open(OUT + '/mag9_t.sfc', 'wb').write(r)
bad = 0
LIST, TOP, NONE, COST = 0x1B55, 0x1B56, 0x1B57, 0x1B5C
KIND, ROW, COL, TARGET, ALL, WHO = 0x1B81, 0x1B83, 0x1B84, 0x1B8A, 0x1BBB, 0xE8


def ok(c, t):
    global bad
    print('ok  ' if c else 'BAD ', t)
    bad += not c


e = Retro(CORES['.sfc'], OUT + '/mag9_t.sfc', 'build/test/v3')
for f in range(1760):
    if f in (900, 1100, 1300):
        e.press('start' if f < 1300 else 'a')
    e.run()
BASE = bytes(e.wram()[0x1000:0x1040])


def wram(a, n=1):
    W = e.wram()
    return W[a] if n == 1 else bytes(W[a:a + n])


def member(cid, cls, hand, hp, mhp, mp, mmp):
    m = bytearray(BASE)
    m[0], m[1] = hand | cid, cls
    m[7:15] = b''.join(v.to_bytes(2, 'little') for v in (hp, mhp, mp, mmp))
    return bytes(m)


def rec(slot, o, n=2):
    a = 0x1000 + 64 * slot + o
    return int.from_bytes(bytes(e.wram()[a:a + n]), 'little')


def press(k, n=1, w=30):
    for _ in range(n):
        e.press(k, 2)
        e.run(w)


def png(t):
    e.frame_png('build/test/v3/mag9_%s.png' % t)


def lst(n, ids):
    e.poke(0x1560 + 24 * n, bytes(ids) + bytes(24 - len(ids)))


def names():
    """the attribute (palette) of the first cell of each of the 18 names shown"""
    W = e.wram()
    return [(W[0xB600 + 2 * (5 + 9 * (k % 3)) + 64 * (10 + 2 * (k // 3))] | (W[0xB601 + 2 * (5 + 9 * (k % 3)) + 64 * (10 + 2 * (k // 3))] & 3) << 8,
             W[0xB601 + 2 * (5 + 9 * (k % 3)) + 64 * (10 + 2 * (k // 3))] >> 2 & 7) for k in range(18)]


def told():
    """something is written in the description window (BG2)"""
    W = e.wram()
    return W[0xA600 + 2 * 3 + 64 * 24 + 1] & 3 > 0


# slots: Cecil, Kain, Tellah, Yang, Rosa; on the screen: Kain, Yang, Cecil,
# Rosa, Tellah
for slot, m in enumerate([(1, 0, 0x80, 50, 300, 0, 0), (2, 1, 0x40, 300, 300, 0, 0), (4, 3, 0x80, 100, 200, 90, 90),
                          (7, 6, 0xC0, 0, 400, 0, 0), (6, 5, 0x80, 150, 150, 40, 80)]):
    e.poke(0x1000 + 64 * slot, member(*m))
e.poke(0x1003 + 64 * 3, bytes([0x80]))                       # Yang: KO
WHITE = [0x0F, 3, 4, 0x12, 0x13, 0x16, 0x15, 0x19, 0x1A, 0x18, 0x17, 0x1B] + [0] * 11 + [0x0B]
lst(5, WHITE)                                                # Tellah's white,
lst(6, [0x1D, 0x20, 0x23])                                   # black; Rosa's white
lst(7, [0x0E, 0x01])
e.press('x')
e.run(90)
press('down')
press('a')
press('a', 1, 60)
png('none')
ok(wram(0x1E8) == 1 and wram(NONE) == 1, 'Kain: "Cannot use magic."')
press('a')
press('down')
ok(wram(LIST) == 0, '... nothing to choose')
seen = []
for k in 'rrrrl':
    press(k, 1, 50)
    seen.append((wram(0x1E8), wram(NONE)))
ok(seen == [(3, 1), (0, 1), (4, 0), (2, 0), (4, 0)], 'R x4, L: %s' % seen)
press('r', 1, 50)
png('kinds')
n = names()
ok(wram(0x1B7E, 3) == bytes([5, 6, 0xFF]) and not told(), 'Tellah: white and black magic, no description yet')
ok([p for t, p in n[:12]] == [0, 1, 1, 0, 0, 1, 0, 0, 0, 0, 1, 1], 'grey: battle spells; Teleport, Sight and Warp in the castle')
press('down')
a = wram(KIND)
press('down')
ok((a, wram(KIND)) == (1, 0), 'the kinds, round')
press('a')
png('list')
ok(wram(LIST) == 1 and told() and wram(COST) == 9, 'the list: Cura, 9 MP')
press('left')
a = wram(COL)
press('right')
press('up')
ok((a, wram(COL), wram(ROW)) == (2, 0, 0), 'columns go round, rows do not')
press('down', 9, 14)
ok((wram(ROW), wram(TOP)) == (7, 2) and not told(), 'the eighth row; an empty place says nothing')
press('right', 2)
ok(wram(0x1B89) == 0x0B and told(), 'its last spell')
press('up', 9, 14)
press('right')
ok((wram(ROW), wram(COL), wram(TOP)) == (0, 0, 0), 'back at the first')

# change places
press('a')
press('right')
press('a')
ok(wram(0x1560 + 24 * 5, 2) == bytes([3, 0x0F]), 'Cura and Confuse change places')
press('a')
press('left')
press('b')
ok(wram(0x1B88) == 0 and wram(LIST) == 1, 'B: only the pick')
press('a')
press('right')
press('a')
ok(wram(0x1560 + 24 * 5, 2) == bytes([0x0F, 3]), 'and back')
press('a')
press('a')
ok(wram(LIST) == 1 and rec(2, 11) == 90, 'Confuse twice: refused')
press('left')

# heal
press('a')
press('a', 1, 60)
png('target')
ok(wram(TARGET) == 0, 'on whom: Kain')
press('a', 1, 50)
ok(rec(2, 11) == 90 and rec(1, 7) == 300, 'Kain is well: refused, nothing paid')
press('down', 2)
ok(wram(TARGET) == 2, 'two down: Cecil')
press('a', 1, 50)
h1 = rec(0, 7)
press('a', 1, 50)
ok(50 < h1 < 300 and rec(0, 7) == min(300, 2 * h1 - 50) and rec(2, 11) == 72, 'Cecil healed twice (%d), 18 MP' % (h1 - 50))
for k in range(5):
    e.poke(0x1007 + 64 * k, (0 if k == 3 else 20).to_bytes(2, 'little'))
press('left')
ok(wram(ALL) == 0xFF, 'left: everyone')
press('a', 1, 50)
hp = [rec(k, 7) for k in range(5)]
ok(hp[3] == 0 and len({hp[k] for k in (0, 1, 2, 4)}) == 1 and hp[0] > 20 and rec(2, 11) == 63, 'all but the fallen: %s' % hp)
# how much: Advance's sum (0x805736c), with his own Spirit ($13; $18 has the equipment's too),
# shared by those it can heal (the SNES: a quarter each)
KEEP, POWER = wram(0x1000, 320), open('rom/ff4u.sfc', 'rb').read()[0x4797A0 + 1 + 6 * 0x0F]
whole = (40 // 2 + 4 * POWER) * (40 // 8 + 2)
e.poke(0x1013 + 64 * 2, bytes([40]))
e.poke(0x1018 + 64 * 2, bytes([99]))
for down in ((3,), (0, 3), (0, 1, 3)):
    for k in range(5):
        e.poke(0x1003 + 64 * k, bytes([0x80 if k in down else 0]))
        e.poke(0x1007 + 64 * k, (0 if k in down else 20).to_bytes(2, 'little') + (9000).to_bytes(2, 'little'))
    e.poke(0x100B + 64 * 2, bytes([90, 0]))
    press('a', 1, 60)
    hp = [rec(k, 7) for k in range(5)]
    ok(hp == [0 if k in down else 20 + whole // (5 - len(down)) for k in range(5)], 'Cura (%d) among %d: %s' % (whole, 5 - len(down), hp))
e.poke(0x1000, KEEP)
press('right')
ok(wram(ALL) == 0, 'right: one')
press('up', 1)
press('a', 1, 50)
ok(wram(TARGET) == 1 and rec(3, 7) == 0 and rec(2, 11) == 63, 'Yang has fallen: Cura does nothing')
e.poke(0x100B + 64 * 2, bytes([8, 0]))
press('down', 1)
press('a', 1, 50)
ok(rec(2, 11) == 8, '8 MP: not enough')
press('b', 1, 60)
ok(wram(LIST) == 1 and wram(0x1B88) == 0 and wram(TARGET) == 2, 'B: the list, nothing picked, the target kept')

# Life, Esuna, Toad
e.poke(0x100B + 64 * 2, bytes([90, 0]))
press('down')
press('right')
press('a')
press('a', 1, 60)
press('a', 1, 50)
ok(rec(2, 11) == 90, 'Life on the living: refused')
press('up')
press('a', 1, 60)
ok(wram(TARGET) == 1 and rec(3, 3, 1) == 0 and rec(3, 7) > 0 and rec(2, 11) == 82, 'Life: Yang is up again, 8 MP')
png('life')
press('b', 1, 60)
press('down')
press('a')
press('a', 1, 60)
before = [wram(0x1003 + 64 * k) for k in range(5)]
press('a', 1, 60)
png('toad')
ok(wram(0x1003 + 64 * 3) ^ before[3] == 0x20, 'Toad on Yang')
press('b', 1, 60)
press('up')
press('left')
press('a')
press('a', 1, 60)
press('a', 1, 60)
ok(wram(0x1003 + 64 * 3) == 0, 'Esuna: himself again')
press('b', 1, 60)

# Teleport: refused in the castle
press('left')
mp = rec(2, 11)
press('a')
press('a', 1, 60)
ok(wram(0x1B89) == 0x16 and wram(LIST) == 1 and rec(2, 11) == mp, 'Teleport in the castle: refused')
press('up')
press('right')
press('b')
press('l', 1, 50)
ok(wram(0x1E8) == 4 and wram(ROW) == 0, 'L: Rosa')
press('r', 1, 50)
ok((wram(ROW), wram(COL)) == (0, 0), "Tellah's cursor is kept")
press('down')
press('b', 1, 90)
png('menu')
ok(wram(0x188) == 0x0F, 'B: the main menu')
# where it can be used
press('a')
e.poke(0x1A04, bytes([wram(0x1A04) | 0x20]))
press('a', 1, 60)
if wram(0x1E8) != 2:
    press('r', 1, 50) if wram(0x1E8) == 4 else [press('l', 1, 50) for _ in range(5) if wram(0x1E8) != 2]
if wram(KIND):
    press('down')
ok(names()[5][1] == 0, 'Teleport allowed: not grey')
press('a')
press('down')
press('left')
press('a')
e.press('a', 2)
e.run(500)
ok(wram(0x1700) != 3 and rec(2, 11) < mp, 'Teleport: out of the castle (map kind %d), its MP paid' % wram(0x1700))
print('-> ok' if not bad else '-> %d BAD' % bad)
