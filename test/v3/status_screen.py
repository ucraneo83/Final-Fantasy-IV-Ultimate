"""Advance's Status screen (menu/status9.asm, W3 L5), driven by the buttons in
Baron Castle, with every starting record of the game (field/data/char_prop.asm)
put in the party the way field/event.asm LoadCharProp does: name and class
belong together, and each number on the screen is the record's; EXP to the
next level against a sum of our own from the level tables; A: the other page,
kept over L / R; level 99: 0; the record never changes; the portraits with
ailments are the GBA's; the main menu and the field after. Shots status9_*.png.
Run from the repo root: python3 -I test/v3/status_screen.py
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
open(OUT + '/status9_t.sfc', 'wb').write(r)
e = Retro(CORES['.sfc'], OUT + '/status9_t.sfc', 'build/test/v3')
for f in range(1760):
    if f in (900, 1100, 1300):
        e.press('start' if f < 1300 else 'a')
    e.run()
CECIL = bytes(e.wram()[0x1000:0x1040])
PROP = r.find(bytes.fromhex('81000a00000000c800c800000000000d0a0b060302140ab80b0000100063'))
assert PROP > 0 and r.count(r[PROP:PROP + 32]) == 1
B0F = PROP - 0x2900                                         # $0f8000 (CharProp is $0fa900)

# record id & $3f -> name, class: Advance's party
WHO = {1: ('Cecil', 0), 2: ('Kain', 1), 3: ('Rydia', 2), 4: ('Tellah', 3), 5: ('Edward', 4), 6: ('Rosa', 5),
       7: ('Yang', 6), 8: ('Palom', 7), 9: ('Porom', 8), 11: ('Cecil', 9), 14: ('Cid', 10), 18: ('Edge', 12),
       19: ('FuSoYa', 13), 21: ('Golbez', 15)}
NAMES = [''.join(chr(ord('A') + c - 0x42) if 0x42 <= c < 0x5C else chr(ord('a') + c - 0x5C) if 0x5C <= c < 0x76 else ''
                 for c in e.wram()[0x1500 + 6 * k:0x1506 + 6 * k]) for k in range(14)]
NAMETBL = bytes([0, 1, 2, 3, 4, 5, 6, 7, 8, 3, 0, 3, 6, 9, 1, 5, 2, 10, 11, 1, 12, 13])
assert r.count(NAMETBL) >= 1


def record(n):
    p, m = r[PROP + 32 * n:PROP + 32 * n + 32], bytearray(CECIL)
    m[0:0x14] = p[0:0x14]
    m[0x14:0x19] = p[0x0F:0x14]
    m[0x2D:0x30] = p[0x14:0x17]
    m[0x37:0x40] = p[0x17:0x20]
    return m


def press(k, n=1, wait=24):
    for _ in range(n):
        e.press(k, 2)
        e.run(wait)


def num(x, y, n):
    """the digits in n cells of BG1's buffer"""
    W, s = e.wram(), ''
    for i in range(n):
        t = W[0xB600 + 64 * y + 2 * (x + i)]
        s += chr(48 + t - 0x80) if 0x80 <= t < 0x8A else ' ' if t in (0xFF, 0) else '?'
    return int(s) if s.strip().isdigit() else s


def next_level(m):
    """from the class's level table: 5 bytes a level, the top 3 bits of byte
    2 over the 16 bits after it (levels past 69 use the last)"""
    lv = m[2]
    if lv >= 99:
        return 0
    if m[0] & 0x3F == 21:                                   # Golbez, in battle only: no level table
        return num(23, 11, 7)
    k = 2 * ((m[0] & 0x3F) - 1)
    a = (r[B0F + 0x3500 + k] | r[B0F + 0x3501 + k] << 8) + 5 * (min(lv, 69) - 1) + 2
    o = B0F + a - 0x8000
    d = (r[o] >> 5) << 16 | r[o + 1] | r[o + 2] << 8
    return (int.from_bytes(m[0x3D:0x40], 'little') + d - int.from_bytes(m[0x37:0x3A], 'little')) & 0xFFFFFF


def u16(m, o):
    return m[o] | m[o + 1] << 8


def want(m):
    return {'level': m[2], 'hp': u16(m, 7), 'max hp': u16(m, 9), 'mp': u16(m, 11), 'max mp': u16(m, 13),
            'exp': int.from_bytes(m[0x37:0x3A], 'little'), 'next': next_level(m)}


def top():
    return {'level': num(5, 7, 3), 'hp': num(5, 9, 4), 'max hp': num(10, 9, 4), 'mp': num(5, 11, 4),
            'max mp': num(10, 11, 4), 'exp': num(23, 9, 7), 'next': num(23, 11, 7)}


PAGE1 = [(11, 16, 0x14), (11, 18, 0x15), (11, 20, 0x16), (11, 22, 0x17), (11, 24, 0x18), (23, 14, 0x1B), (27, 14, 0x1D),
         (26, 16, 0x1C), (23, 18, 0x28), (27, 18, 0x2A), (26, 20, 0x29), (23, 22, 0x22), (27, 22, 0x24), (26, 24, 0x23)]


def page1(m):
    return [(hex(o), num(x, y, 3), m[o]) for x, y, o in PAGE1 if num(x, y, 3) != m[o]]


res = []


def check(name, good, *why):
    res.append(good)
    print('%-44s %s %s' % (name, 'ok' if good else 'FAIL', '' if good else why))


for part in range(3):
    recs = [n for n in range(5 * part, 5 * part + 5) if n < 14]
    for s in range(5):
        m = record(recs[s]) if s < len(recs) else bytes(64)
        if s < len(recs):                                   # numbers of their own in the battle values
            for i, o in enumerate((0x1B, 0x1C, 0x1D, 0x22, 0x23, 0x24, 0x28, 0x29, 0x2A)):
                m[o] = (17 * (i + 1) + 31 * recs[s]) % (100 if o in (0x1C, 0x23, 0x29) else 256)
        e.poke(0x1000 + 64 * s, m)
    press('x', wait=90)
    press('down', 3)
    press('a', wait=40)
    press('a', wait=60)
    bad = []
    for k in range(len(recs)):
        s = e.wram()[0x1E8]
        m = bytes(e.wram()[0x1000 + 64 * s:0x1040 + 64 * s])
        who = WHO[m[0] & 0x3F]
        name = NAMES[NAMETBL[(m[0] & 0x3F) - 1]]
        if (name, m[1] & 15) != who:
            bad.append((recs[s], 'name', name, 'class', m[1] & 15, who))
        if top() != want(m):
            bad.append((recs[s], top(), want(m)))
        if page1(m):
            bad.append((recs[s], page1(m)))
        e.frame_png(OUT + '/status9_%02d.png' % recs[s])
        press('r', wait=60)
    check('records %d-%d: name, class, numbers' % (recs[0], recs[-1]), not bad, bad)
    press('b', wait=90)
    press('b', wait=200)

# the portraits with ailments: the GBA's images and colours, in its order
# (toad, mini, pig, KO, stone), in every class's record
import struct  # noqa: E402
sys.path.insert(0, 'tools')
import gba_sprites as G  # noqa: E402
GBA = open('vanilla_gba/ff4a.gba', 'rb').read()


def u32(a):
    return struct.unpack_from('<I', GBA, a)[0] - 0x08000000


def advance(cl, st):
    """class, status byte -> (tiles, colours 1-15)"""
    k = 3 if st & 0x20 else 9 if st & 0x10 else 6 if st & 0x08 else 2 if st & 0x80 else 1 if st & 0x40 else 0
    a = G.PORTRAITS + 0x60 * G.CLASS_PORTRAIT[cl] + 4 * k
    d = G.lz77(GBA, u32(a))[8:]
    t = b''.join(G.planar([[d[32 * n + y * 4 + x // 2] >> (4 * (x & 1)) & 15 for x in range(8)] for y in range(8)])
                 for n in range(16))
    return t, GBA[u32(a + 48) + 10:u32(a + 48) + 40]


bad, tries = [], [0x20, 0x10, 0x08, 0x80, 0x40, 0x38, 0x18, 0xC0, 0xA0, 0x88, 0x01, 0]
for part in range(3):
    recs = [n for n in range(5 * part, 5 * part + 5) if n < 13]
    for turn in range(len(tries)):
        for s in range(5):
            m = record(recs[s]) if s < len(recs) else bytearray(64)
            if s < len(recs):
                m[3] = tries[(turn + s) % len(tries)]
            e.poke(0x1000 + 64 * s, m)
        press('x', wait=90)
        V, W = e.vram(), e.wram()
        for s in range(len(recs)):
            t, c = advance(r[PROP + 32 * recs[s] + 1] & 15, tries[(turn + s) % len(tries)])
            if (bytes(V[0x8400 + 512 * s:0x8600 + 512 * s]), bytes(W[0xA162 + 32 * s:0xA180 + 32 * s])) != (t, c):
                bad.append((recs[s], hex(tries[(turn + s) % len(tries)])))
        press('b', wait=200)
check('portraits: 13 characters, 12 ailments', not bad, bad[:8], len(bad))

# a party of two: pages, L / R, limits
for s in range(5):
    e.poke(0x1000 + 64 * s, record({0: 0, 1: 1}[s]) if s < 2 else bytes(64))
m = record(1)
m[2] = 99
m[7:15] = bytes.fromhex('0f270f27e703e703')                 # 9999 / 9999, 999 / 999
m[0x37:0x3A] = (9999999).to_bytes(3, 'little')
e.poke(0x1040, m)
press('x', wait=90)
press('down', 3)
press('a', wait=40)
press('a', wait=60)
m = bytes(e.wram()[0x1040:0x1080])
check('level 99, 9999 HP: 0 to the next level', top() == want(m) and num(23, 11, 7) == 0, top(), want(m))
e.frame_png(OUT + '/status9_99.png')
press('a', wait=40)
check('A: the equipment', e.wram()[0x1B91] == 1 and num(11, 16, 3) != m[0x14])
e.frame_png(OUT + '/status9_equip.png')
press('r', wait=60)
check('R: the next one, same page', e.wram()[0x1E8] == 0 and e.wram()[0x1B91] == 1)
press('a', wait=40)
check('A: back to the abilities', e.wram()[0x1B91] == 0 and num(11, 16, 3) == e.wram()[0x1014])
press('l', wait=60)
check('L: back', e.wram()[0x1E8] == 1)
check('nothing changed', m == bytes(e.wram()[0x1040:0x1080]))
press('b', wait=90)
e.frame_png(OUT + '/status9_main.png')
press('b', wait=200)
check('the field', e.wram()[0x6D5] == 1)
print('->', 'ok' if all(res) else 'FAIL')
sys.exit(0 if all(res) else 1)
