"""Advance's shop (menu/shop9.asm, W3 L6), driven by the buttons in a shop the
opening event opens, with a known party: Buy / Sell / Exit without wrapping;
the stock, its cursor and prices; the number's limits (1-99, the gil); what is
paid and where it goes in the bag (piles up to 99, then an empty place); the
messages (no gil, full bag; only A leaves them); Sell: every item a shop
refuses, half the price, the ethers 1, 9999999 gil at most; the marks (=, up,
down) of some items the GBA gives for the same gear, the first place of the
party included; the bag scrolled up and down is drawn like a new page; no
record changes. Shots shop9_*.png.
Run from the repo root: python3 -I test/v3/shop_screen.py
"""
import random
import sys
sys.path.insert(0, 'test')
from retro import Retro, CORES  # noqa: E402

OUT = 'build/test/v3/pool'
OPENING = bytes.fromhex("fa2ce91cfd00fec08c0b00")
r = bytearray(open('rom/ff4u.sfc', 'rb').read())
i0 = r.find(OPENING)
assert i0 > 0
scr = bytes([0xFE, 0x2A, 8, 10, 0, 0xED, 3, 0xFF])
r[i0:i0 + len(scr)] = scr
open(OUT + '/shop9_t.sfc', 'wb').write(r)
random.seed(5)
bad = 0
BAR, POS, TOP, N, QTY, MAX, ID, MARK, NEXT = 0x1B56, 0x1B57, 0x1B58, 0x1B59, 0x1B5A, 0x1B5B, 0x1B5C, 0x1B66, 0x1B75
IDS = 0x1AE78                                                 # $7fae78
GIL = 0x16A0


def ok(c, t):
    global bad
    print('ok  ' if c else 'BAD ', t)
    bad += not c


def pair(x, q):
    return bytes([x & 255, q | (x >> 8) << 7])


def member(cid, cls, hand, worn):
    m = bytearray(BASE)
    m[0], m[1] = hand | cid, cls
    m[0x3A] = sum((worn[2 + k] >> 8) << k for k in range(3))
    m[0x30:0x33] = bytes(x & 255 for x in worn[2:])
    m[0x33:0x37] = pair(worn[0], bool(worn[0])) + pair(worn[1], bool(worn[1]))
    return bytes(m)


e = Retro(CORES['.sfc'], OUT + '/shop9_t.sfc', 'build/test/v3')
for f in range(1700):
    if f in (900, 1100, 1300):
        e.press('start' if f < 1300 else 'a')
    e.run()
    if f > 1340 and e.wram()[0x1001] == 0 and e.wram()[0x1002] == 10:
        break
BASE = bytes(e.wram()[0x1000:0x1040])
e.run(3)
e.save_state(OUT + '/shop9.state')
# Kain (left hand), Cecil (dark), Rosa, Tellah, Yang; SNES ids
PARTY = [member(2, 1, 0x40, [0, 0x24, 0x6E, 0x80, 0x9D]), member(1, 0, 0x80, [0, 0x61, 0x70, 0x7F, 0x9C]),
         member(6, 5, 0x80, [0x54, 0x4D, 0x76, 0x8C, 0x9E]), member(4, 3, 0x80, [7, 0, 0x76, 0x8C, 0]),
         member(7, 6, 0xC0, [1, 0, 0x76, 0x8C, 0])]


def wram(a, n=1):
    W = e.wram()
    return W[a] if n == 1 else bytes(W[a:a + n])


def gil():
    return int.from_bytes(wram(GIL, 3), 'little')


def shop(g, bag):
    """a fresh visit with gil g and the bag [(id, quantity)]"""
    e.load_state(OUT + '/shop9.state')
    b = b''.join(pair(*x) for x in bag)
    for f in range(700):
        if wram(NEXT) != 5 or not wram(N) or f < 60:
            for k, m in enumerate(PARTY):
                e.poke(0x1000 + 64 * k, m)
            e.poke(0x1440, b + bytes(96 - len(b)))
            e.poke(GIL, g.to_bytes(3, 'little'))
        elif wram(0x188) == 0x0F:
            break
        e.run()
    e.run(4)


def press(k, n=1, w=30):
    for _ in range(n):
        e.press(k, 2)
        e.run(w)


def bag():
    W = e.wram()
    return [(W[0x1440 + 2 * k] | (W[0x1441 + 2 * k] & 0x80) << 1, W[0x1441 + 2 * k] & 127) for k in range(48)]


def cells(x, y, n):
    """a number in BG1's buffer"""
    s = ''
    for k in range(n):
        c = wram(0xB600 + 2 * (x + k) + 64 * y)
        s += str(c - 0x80) if 0x80 <= c <= 0x89 else ''
    return int(s) if s else None


def png(t):
    e.frame_png('build/test/v3/shop9_%s.png' % t)


# the bar
shop(50000, [(0xCE, 5), (0xCF, 3)])
recs = wram(0x1000, 0x140)
seen = []
for k in 'left up right right down down left down up right up'.split():
    press(k, 1, 8)
    seen.append(wram(BAR))
ok(seen == [0, 0, 1, 1, 2, 2, 0, 2, 1, 1, 1], 'the bar %s' % seen)
press('left')

# the stock
press('a')
png('buy')
n = wram(N)
ids = [int.from_bytes(wram(IDS + 2 * k, 2), 'little') & 511 for k in range(n)]
ok(n == 5 and ids[0] == 0x0A, 'the stock: %s' % [hex(x) for x in ids])
press('up')
ok(wram(POS) == 0, 'no wrapping up')
press('down', 4, 45)
ok((wram(POS), wram(TOP)) == (4, 1), 'the fifth row scrolls')
press('down')
ok((wram(POS), wram(TOP)) == (4, 1), 'nor down')
press('up', 4, 45)
ok((wram(POS), wram(TOP)) == (0, 0) and cells(13, 8, 7) == 700, 'back up; the first costs 700')

# how many
press('a')
ok(wram(QTY) == 1 and wram(MAX) == 71 and cells(8, 10, 7) == 700, 'one; 50000 gil buy 71')
seen = []
for k in 'left down right up up up up up up up up down left'.split():
    press(k, 1, 6)
    seen.append(wram(QTY))
ok(seen == [1, 1, 2, 12, 22, 32, 42, 52, 62, 71, 71, 61, 60], 'the number %s' % seen)
ok(cells(17, 8, 3) == 60 and cells(8, 10, 7) == 42000, '60 cost 42000')
png('panel')
press('b')
ok(gil() == 50000 and bag()[2][0] == 0, 'B: nothing bought')
press('a')
press('up')
press('a')
ok(gil() == 50000 - 7700 and bag()[2] == (0x0A, 11), '11 bought: 7700 gil')
ok(cells(23, 4, 7) == 42300 and cells(27, 10, 3) == 11, 'the gil and the number shown')
press('a')
press('a')
ok(bag()[2] == (0x0A, 12), 'one more: on the same pile')

# piles of 99
shop(9000000, [(0x10C, 5), (0x0A, 95), (0x0A, 50)])
press('a')
press('a')
press('up')
press('a')
ok(bag()[:4] == [(0x10C, 5), (0x0A, 99), (0x0A, 57), (0, 0)], 'a pile holds 99, the next takes the rest')
press('a')
press('up', 10, 6)
ok(wram(QTY) == 99, '99 at most')
press('a')
ok(bag()[1:4] == [(0x0A, 99), (0x0A, 99), (0x0A, 57)], 'then an empty place')

# no gil, no room
shop(699, [])
press('a')
press('a')
press('up')
ok(wram(QTY) == 1, 'too poor: the number stays 1')
press('a')
png('poor')
press('b')
press('start')
ok(wram(0x1B55) == 2 and gil() == 699 and bag()[0] == (0, 0), 'the message stays until A')
press('a', 1, 60)
ok(wram(0x1B55) == 1, 'then the list')
shop(50000, [(8, 1)] * 48)
press('a')
press('a')
png('full')
press('a', 1, 60)
ok(wram(0x1B55) == 1 and gil() == 50000 and bag() == [(8, 1)] * 48, 'a full bag: nothing for sale')

# Sell: what no shop takes
KEEP = [(0x19, 0x1A), (0xC8, 0xC9), (0xEE, 0xFC), (0x116, 0x126), (0x14A, 0x151), (0x153, 0x155)]
IT = [0x18, 0x19, 0x1A, 0xC7, 0xC8, 0xC9, 0xED, 0xEE, 0xF7, 0xFB, 0x10C, 0x115, 0x116, 0x125, 0x126, 0x149, 0x14A, 0x150, 0x151, 0x152, 0x153, 0x154]
shop(0, [(x, 2) for x in IT])
press('right')
press('a')
wrong = []
for k, x in enumerate(IT):
    press('a', 1, 36)
    sold = wram(0x1B55) == 4
    if sold == any(a <= x < b for a, b in KEEP):
        wrong.append(hex(x))
    if sold:
        press('b', 1, 36)
    press('right', 1, 24)
ok(not wrong, 'refused: the GBA\'s list %s' % wrong)

shop(9999000, [(0xCE, 5), (0xD1, 3), (0x23, 99)])
press('right')
press('a')
press('a')
ok(wram(MAX) == 5 and cells(8, 16, 7) == 15, 'a Potion: 15')
png('sell')
press('up')
press('a')
ok(gil() == 9999075 and bag()[0] == (0, 0), 'all 5 sold: their place is empty')
press('a')
ok(wram(0x1B55) == 3, 'an empty place: nothing')
press('right')
press('a')
press('a')
ok(gil() == 9999076 and bag()[1] == (0xD1, 2), 'an Ether: 1')
press('right')
press('a')
press('up', 10, 6)
press('a')
ok(gil() == 9999999 and bag()[2] == (0, 0), 'no more than 9999999')
ok(wram(0x1000, 0x140) == recs, 'the records as before')

# the marks (0 cannot wear it, 1 =, 2 up, 3 down; from the left: Cecil, Tellah,
# Kain, Yang, Rosa), the rule compared with the GBA on 1120 legal cases
shop(0, [])
CASES = {0x24: [0, 0, 1, 0, 0], 0x23: [0, 0, 3, 0, 0], 0x28: [0, 0, 2, 0, 0], 0x70: [1, 0, None, 0, 0],
         0x4D: [0, None, None, 0, 1], 0x4E: [0, None, None, 0, 2], 0x54: [0, None, None, 0, 1], 0xCE: [0, 0, 0, 0, 0]}
e.poke(IDS, b''.join(x.to_bytes(2, 'little') for x in CASES))
e.poke(N, bytes([8]))
press('a', 1, 90)
for x, want in CASES.items():
    got = list(wram(MARK, 5))
    ok(all(w is None or w == g for g, w in zip(got, want)), 'marks of %02x: %s' % (x, got))
    press('down', 1, 90)
ok(wram(0x1000, 0x140) == recs, 'the records as before')

# the bag scrolled against pages drawn anew
POOL = [x for x in range(1, 0xEC) if x not in (0x46, 0x60)] + list(range(0x10C, 0x14A))
shop(0, [(x, random.randint(1, 99)) for x in random.sample(POOL, 48)])


def page():
    W, g = e.wram(), []
    for y in range(8, 22):
        for x in range(2, 30):
            a = 0xB600 + 2 * x + 64 * y
            t = W[a] | (W[a + 1] & 3) << 8
            g.append(bytes(W[0x1C000 + 16 * (t - 256):0x1C010 + 16 * (t - 256)]) if t >= 256 else t)
    return g


press('right')
press('a', 1, 40)
pages, moves = {}, 0
for k in ['down'] * 23 + ['up'] * 23 + [random.choice(('down', 'up', 'left', 'right')) for _ in range(60)]:
    press(k, 1, 30)
    t = wram(TOP)
    p = page()
    moves += 1
    if pages.setdefault(t, p) != p:
        ok(False, 'page %d drawn differently' % t)
ok(len(pages) == 18, '%d moves: %d pages, each always the same' % (moves, len(pages)))
press('b')
press('b', 1, 200)
ok(wram(0x1700, 3) == bytes([3, 0, 0x2A]), 'B, B: on the map')
print('-> ok' if not bad else '-> %d BAD' % bad)
