"""Advance's Fat Chocobo and Namingway (menu/fat9.asm, W3 L6), driven by the
buttons from their events, the chocobo also from the whistle in Items.
Fat Chocobo: whole piles in and out, together with their kind up to 99, 9-bit
ids kept, what shops refuse refused, a full store and a full bag said and
nothing moved, no wrapping (48 and 126 places); no record changes. Namingway:
every key, six letters (the last one changes when full), no empty name, the
default name, only the name chosen changes; the field after both. Shots
fat9_*.png, name9_*.png.
Run from the repo root: python3 -I test/v3/fat_name.py
"""
import ctypes as C  # noqa: F401
import sys
sys.path.insert(0, 'test')
from retro import Retro, CORES  # noqa: E402

OUT = 'build/test/v3/pool'
OPENING = bytes.fromhex("fa2ce91cfd00fec08c0b00")
ROM = open('rom/ff4u.sfc', 'rb').read()
i0 = ROM.find(OPENING)
assert i0 > 0
bad = 0
BAR, POS, TOP, FAT, LIST, MSG = 0x1B56, 0x1B57, 0x1B58, 0x1B77, 0x1B7C, 0x1B7D


def ok(c, t):
    global bad
    print('ok  ' if c else 'BAD ', t)
    bad += not c


def pair(x, q):
    return bytes([x & 255, q | (x >> 8) << 7])


def boot(event):
    global e, BASE
    r = bytearray(ROM)
    scr = bytes([0xFE, 0x2A, 8, 10, 0] + event + [0xFF])
    r[i0:i0 + len(scr)] = scr
    p = OUT + '/fat9_t%d.sfc' % len(event)
    open(p, 'wb').write(r)
    e = Retro(CORES['.sfc'], p, 'build/test/v3')
    for f in range(1700):
        if f in (900, 1100, 1300):
            e.press('start' if f < 1300 else 'a')
        e.run()
        if f > 1340 and e.wram()[0x1001] == 0 and e.wram()[0x1002] == 10:
            break
    BASE = bytes(e.wram()[0x1000:0x1040])
    e.run(3)
    e.save_state(OUT + '/fat9.state')


def member(cid, cls, hand):
    m = bytearray(BASE)
    m[0], m[1] = hand | cid, cls
    return bytes(m)


def wram(a, n=1):
    W = e.wram()
    return W[a] if n == 1 else bytes(W[a:a + n])


def pairs(a, n):
    W = e.wram()
    return [(W[a + 2 * k] | (W[a + 1 + 2 * k] & 0x80) << 1, W[a + 1 + 2 * k] & 127) for k in range(n)]


def bag():
    return pairs(0x1440, 48)


def store():
    return pairs(0x1340, 126)


def press(k, n=1, w=36):
    for _ in range(n):
        e.press(k, 2)
        e.run(w)


def visit(bag_, store_, party):
    """the event's screen, with this bag and store"""
    e.load_state(OUT + '/fat9.state')
    b = b''.join(pair(*x) for x in bag_)
    s = b''.join(pair(*x) for x in store_)
    for f in range(900):
        if not wram(FAT) or f < 60:
            for k, m in enumerate(party):
                e.poke(0x1000 + 64 * k, m)
            e.poke(0x1440, b + bytes(96 - len(b)))
            e.poke(0x1340, s + bytes(252 - len(s)))
        elif wram(0x188) == 0x0F:
            break
        e.run()
    e.run(4)


boot([0xD4])
PARTY = [member(1, 0, 0x80), member(2, 1, 0x40), member(4, 3, 0x80), member(7, 6, 0xC0), member(6, 5, 0x80)]
IT = [(0xCE, 5), (0x24, 12), (0x61, 1), (0xEE, 1), (0x126, 1), (0xD0, 90), (0x19, 1), (0xED, 1), (0xD0, 15)]
visit(IT, [], PARTY)
recs = wram(0x1000, 0x140)
ok(wram(MSG) == 0, 'hello')
e.frame_png('build/test/v3/fat9_open.png')
press('down')
a = wram(BAR)
press('down')
ok((a, wram(BAR)) == (1, 0), 'Deposit / Withdraw')
press('a')
press('left')
press('up')
ok(wram(POS) == 0 and wram(LIST) == 1, 'the bag: no wrapping')
press('a')
ok(bag()[0] == (0, 0) and store()[0] == (0xCE, 5), 'a pile given: all 5')
press('a')
ok(store()[1] == (0, 0), 'an empty place: nothing')
press('down', 2)
press('a')
ok(bag()[4] == (0, 0) and store()[1] == (0x126, 1), 'item $126 keeps its bit 8')
press('up')
press('right')
press('a')
ok(bag()[3] == (0xEE, 1), 'the Bomb Ring: refused')
press('down')
press('a')
press('down', 1)
press('right')
press('left')
press('right', 1)
press('left', 1)
press('down')
press('left')
press('a')
ok(sorted(x for x in store() if x[0] == 0xD0) == [(0xD0, 15), (0xD0, 90)], 'over 99: a second pile %s' % [x for x in store() if x[1]])
press('down', 30, 24)
ok(wram(POS) >= 46 and wram(TOP) == 20, 'the last row of 24')
press('b')
press('down')
press('a')
e.frame_png('build/test/v3/fat9_take.png')
got = store()
press('a')
ok(bag()[0] == got[0] and store()[0] == (0, 0), 'taken back to the first free place: %s' % (got[0],))
press('down', 70, 20)
ok(wram(POS) >= 124 and wram(TOP) == 59, 'his 126 places')
press('b')
press('b', 1, 220)
ok(wram(FAT) == 0 and wram(0x1700, 3) == bytes([3, 0, 0x2A]) and wram(0x1000, 0x140) == recs, 'B, B: the map, the records as before')

# no room
visit([(0xCE, 5), (0x24, 3)], [(0x24, 97)] + [(1 + k, 99) for k in range(0x20)] + [(0x62 + k, 1) for k in range(0x3F)] + [(0x10C + k, 9) for k in range(30)], PARTY)
before = store()
press('a')
press('a')
ok(wram(MSG) == 5 and store() == before and bag()[0] == (0xCE, 5), "a full store: he can't eat any more")
visit([(8, 1)] * 48, [(0xCE, 5)], PARTY)
press('down')
press('a')
press('a')
ok(wram(MSG) == 4 and store()[0] == (0xCE, 5) and bag() == [(8, 1)] * 48, 'a full bag: "Sort your inventory."')
press('down')
ok(wram(MSG) == 4, '... until B')
press('b')
ok(wram(MSG) == 0, 'B: hello again')

# the whistle, where he does not come
press('b', 1, 260)
e.poke(0x1440, pair(0xED, 1) + bytes(94))
press('x', 1, 90)
press('a', 1, 60)
press('a', 1, 40)
press('a', 1, 700)
ok(wram(FAT) == 1 and wram(MSG) == 1, 'the whistle: "Don\'t use that here!"')
e.frame_png('build/test/v3/fat9_whistle.png')
press('b', 1, 300)
ok(wram(FAT) == 0, 'B: he is gone')
press('b', 3, 120)
ok(wram(0x1700, 3) == bytes([3, 0, 0x2A]) and wram(0x188) is not None, 'the map')

# ------------------------------------------------------------------ Namingway
boot([0xF8, 0, 0xD9, 0xFF, 0xF1, 1])
MODE, WHO, LEN, NAME = 0x1B7C, 0x1B7D, 0x1B02, 0x1B0A


def text(s):
    return bytes(0x42 + ord(c) - 65 if 'A' <= c <= 'Z' else 0x5C + ord(c) - 97 if 'a' <= c <= 'z' else 0x80 + int(c) if c.isdigit() else 0xFF for c in s.ljust(6))


def typed():
    return wram(NAME, 6)


e.load_state(OUT + '/fat9.state')
party = [PARTY[0], PARTY[1], bytes(64), PARTY[3], PARTY[4]]
for f in range(420):
    for k, m in enumerate(party):
        e.poke(0x1000 + 64 * k, m)
    e.run()
for k, m in enumerate(party):
    e.poke(0x1000 + 64 * k, m)
press('a', 1, 160)                                           # his question: Yes
names = wram(0x1500, 84)
ok(wram(FAT) == 2 and wram(MODE) == 0 and wram(WHO) == 0 and typed() == text('Cecil'), 'whose name: Cecil')
seen = []
for k in 'right right right right left left'.split():
    press(k)
    seen.append(wram(WHO))
ok(seen == [1, 3, 4, 0, 4, 3], 'left / right, round, the empty place skipped %s' % seen)
press('left')
press('b')
ok(wram(WHO) == 1 and wram(MODE) == 0 and typed() == text('Kain'), 'Kain; B does nothing')
press('a')
e.frame_png('build/test/v3/name9_keys.png')
press('a')
press('r')
press('right', 3)
press('down')
press('a')
ok(typed() == text('KainAi'), 'A, then R: lower case')
press('up', 3)
press('left', 12, 12)
press('l')
press('down', 9, 12)
press('a')
ok(typed() == text('KainAZ'), 'full: the last letter changes; Z on the sixth row')
press('right')
press('a')
ok(typed() == text('KainAZ'), 'no letter there: nothing')
press('b', 9, 12)
ok(typed() == text('') and wram(LEN) == 0, 'B: down to nothing')
press('start')
ok(wram(MODE) == 1, 'an empty name is not taken')
press('select')
ok(typed() == text('Kain'), 'SELECT: the default name')
press('up', 9, 12)
press('right', 12, 12)
press('a')
press('start')
ok(wram(MODE) == 0 and wram(0x1506, 6) == text('Kain4'), 'START: Kain4')
ok(wram(0x1500, 6) == names[:6] and wram(0x150C, 72) == names[12:], 'the other names as before')
press('right')
press('left')
ok(typed() == text('Kain4'), 'the new name shown')
press('start')
ok(wram(MODE) == 2, "START: Don't be a stranger!")
press('b')
ok(wram(FAT) == 2, 'only A leaves')
press('a', 1, 260)
ok(wram(FAT) == 0 and wram(0x1700, 3) == bytes([3, 0, 0x2A]), 'A: the map')
print('-> ok' if not bad else '-> %d BAD' % bad)
