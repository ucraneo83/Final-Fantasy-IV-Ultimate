"""Advance's Save and Load screens (menu/save9.asm, W3 L6), driven by the
buttons in Baron Castle: one save per page (up / down, wrapping), empty and
damaged ones "Empty"; A saves to an empty one at once and asks over a used
one (NO by default, B: no); only A leaves "Data saved."; what is written is
the game to the byte with its extension and nothing else; the game itself is
as before afterwards; Load: opens at the last save written (or the first
used), empty ones refuse, B is the title, A loads; the place names of old maps,
new areas and pool floors; one black frame a page at most. Shots save9_*.png.
Run from the repo root: python3 -I test/v3/save_screen.py
"""
import ctypes as C
import sys
sys.path.insert(0, 'test')
from retro import Retro, CORES  # noqa: E402
sys.path.insert(0, 'tools')
from gba_field import N_REAL  # noqa: E402

OUT = 'build/test/v3/pool'
OPENING = bytes.fromhex("fa2ce91cfd00fec08c0b00")
r = bytearray(open('rom/ff4u.sfc', 'rb').read())
i0 = r.find(OPENING)
assert i0 > 0
scr = bytes([0xFE, 0x2A, 8, 10, 0, 0xFF])
r[i0:i0 + len(scr)] = scr
open(OUT + '/save9_t.sfc', 'wb').write(r)
e = Retro(CORES['.sfc'], OUT + '/save9_t.sfc', 'build/test/v3')
bad = 0
SLOT = 0x1A3C


def ok(c, t):
    global bad
    print('ok  ' if c else 'BAD ', t)
    bad += not c


def press(k, n=1, wait=60):
    for _ in range(n):
        e.press(k, 2)
        e.run(wait)


def sram():
    """but the windows' gradient's tables (ex/grad9.asm: made again for each menu)"""
    return bytes(e.sram())[:0x6800]


def poke_sram(a, b):
    C.memmove(e.lib.retro_get_memory_data(0) + a, b, len(b))


def cell(buf, x, y):
    return e.wram()[buf + 2 * x + 64 * y]


def number():
    """n of "Data n/4" on the page, or None"""
    for y in (7, 2):
        c = [cell(0xB600, x, y) for x in (26, 27, 28)]
        if c[1] == 0xC7 and c[2] == 0x84:
            return c[0] - 0x80
    return None


def party():
    """portrait sprites on the screen"""
    W = e.wram()
    return sum(W[0x341 + 4 * k] < 0xE0 for k in range(80))


def place():
    """text cells in the location window (BG3)"""
    return sum(cell(0xD600, x, y) not in (0xFF, 0) or e.wram()[0xD601 + 2 * x + 64 * y] & 3 > 0
               for y in (19, 20) for x in range(22, 30))


def black(k, n=70):
    """press k: black frames until the new page is up"""
    e.press(k, 1)
    c = 0
    for _ in range(n):
        e.run()
        c += max(e.rgb()[2]) < 9
    return c


def png(t):
    e.frame_png('build/test/v3/save9_%s.png' % t)


def game():
    """the game's data without its clock"""
    d = bytearray(e.wram()[0x1000:0x1800])
    d[0x6A3:0x6A7] = bytes(4)
    d[0x7FB:0x800] = bytes(5)
    return bytes(d)


for f in range(1760):
    if f in (900, 1100, 1300):
        e.press('start' if f < 1300 else 'a')
    e.run()
CECIL = bytes(e.wram()[0x1000:0x1040])
for slot, (cid, cls) in enumerate([(1, 0), (2, 1), (6, 5), (4, 3), (7, 6)]):
    m = bytearray(CECIL)
    m[0:2] = bytes([0x40 | cid, cls])
    e.poke(0x1000 + 64 * slot, bytes(m))
poke_sram(0x4400, b'ULTIMATE')                               # in the live extension
e.press('x')
e.run(90)
e.poke(0x1A02, bytes([1]))                                   # as on a save point
press('up', 1, 20)
press('a', 1, 90)                                            # in and out: "Save" not grey
press('b', 1, 90)
menu, g0 = e.rgb()[2], game()
keep = bytes(e.wram()[0xFE6:0xFE7]) + bytes(e.wram()[0x1AD8A:0x1AD8C])

# the pages
ok(black('a') <= 1, 'Save: no black screen')
png('empty')
ok(number() == 1 and party() == 0 and place() == 0, 'page 1/4: empty')
seen = []
for k in 'down down down down up up'.split():
    press(k)
    seen.append((e.wram()[SLOT], number()))
ok(seen == [(n, n) for n in (2, 3, 4, 1, 4, 3)], 'up / down %s' % [n for n, _ in seen])
S0 = sram()
press('b')
ok(e.rgb()[2] == menu and game() == g0 and sram() == S0, 'B: the menu as before, nothing written')


def check_write(n, old, t):
    S = sram()
    lo, hi = 0x800 * (n - 1), 0x800 * n
    d = bytearray(S[lo:hi])
    sig = int.from_bytes(d[0x7FE:0x800], 'little')
    c = bytearray(d)
    c[0x6A3:0x6A7] = bytes(4)
    c[0x7FB:0x800] = bytes(5)
    ext = S[0x2000 + lo:0x2000 + hi]
    rest = all(S[k] == old[k] for k in range(0x4000) if not (lo <= k < hi or 0x2000 + lo <= k < 0x2000 + hi))
    ok(bytes(c) == game() and d[0x7FB] == 1 and sig == 0x1BE4, '%s: save %d is the game' % (t, n))
    ok(ext[0x400:0x408] == b'ULTIMATE' and ext[0x7FE:] == bytes([0xE4, 0x1B]), '%s: its extension' % t)
    ok(rest and S[0x4800] == n and S[0x4801] == n ^ 0xFF, '%s: nothing else but the last save\'s number' % t)


# an empty one: at once
press('a')
press('down', 1)
press('up', 1)
ok(e.wram()[SLOT] == 3, 'Save opens where it was')
old = sram()
ok(black('a', 90) <= 1, 'saving: no black screen')
png('saved')
ok(party() > 0 and place() > 0 and number() is None, '"Data saved." with the party and the place')
press('b')
press('start')
press('down')
ok(number() is None and party() > 0, 'only A leaves it')
ok(black('a', 90) <= 1 and e.rgb()[2] == menu, 'A: the menu as before')
check_write(3, old, 'empty')

# over a used one
e.poke(0x16A0, (54321).to_bytes(3, 'little'))
press('a', 1, 90)
png('page')
ok(number() == 3 and party() > 0 and place() > 0, 'page 3/4: the save')
old = sram()
press('a')
png('ask')
ok(number() == 3 and party() > 0 and place() == 0 and e.wram()[0x301] == 0x77, 'the question, on NO')
press('a')
ok(sram() == old and number() == 3 and place() > 0, 'NO: the page, nothing written')
press('a')
press('up')
press('b')
ok(sram() == old and place() > 0, 'B: the same')
press('a')
press('down')
ok(e.wram()[0x301] == 0x67, 'up or down: YES')
press('a', 1, 90)
ok(number() == 3 and cell(0xB600, 26, 7) != 0x83, 'YES: "Data 3/4", "Data saved."')
press('a', 1, 90)
ok(int.from_bytes(e.wram()[0x16A0:0x16A3], 'little') == 54321, 'the game goes on')
check_write(3, old, 'over')
ok(bytes(e.wram()[0xFE6:0xFE7]) + bytes(e.wram()[0x1AD8A:0x1AD8C]) == keep, "the place's title kept")

# save 1: another party, on a pool floor of the ruins
e.poke(0x1000 + 64, bytes([0]))                              # one less
e.poke(0x1080, bytes([0]))
e.poke(0x1700, bytes([3, 1, 0x7F + N_REAL]))
poke_sram(0x4600, bytes([4]))
press('a', 1, 90)
press('up', 2)
press('a', 1, 90)
two = party()
png('floor')
ok(place() > 0, 'a pool floor has its name')
press('a', 1, 90)
ok(sram()[0x2600] == 4, "with the save's own floor")
# and damaged ones
S = bytearray(sram())
S[0x1000 + 0x30] ^= 1                                        # save 3: a byte wrong
C.memmove(e.lib.retro_get_memory_data(0), bytes(S), len(S))
press('a', 1, 90)
ok(number() == 1 and party() == two, 'page 1')
press('up', 2, 90)
ok(e.wram()[SLOT] == 3 and party() == 0, 'a damaged save: empty')
S[0x1000 + 0x30] ^= 1
C.memmove(e.lib.retro_get_memory_data(0), bytes(S), len(S))
press('down', 1, 90)
press('up', 1, 90)
ok(party() > two, 'repaired: its party again')
press('b', 1, 90)


def boot(S):
    """a fresh start with save ram S, up to the Load screen"""
    e.lib.retro_reset()
    C.memmove(e.lib.retro_get_memory_data(0), bytes(S), len(S))
    e.poke(0x1A5F, bytes(2))
    e.poke(SLOT, bytes(1))
    e.run(1100)
    e.press('a', 2)                                          # the title
    e.run(30)
    e.press('a', 2)                                          # Load Game
    e.run(150)


S = bytearray(sram())
S[0x4400:0x4408] = bytes(8)                                  # the live extension: another game's
boot(S)
png('load')
ok(e.wram()[SLOT] == 1 and number() == 1 and party() == two and place() > 0, 'Load: at the last save written')
seen = []
for k in 'up up down down down down down'.split():
    press(k, 1, 90)
    seen.append(e.wram()[SLOT])
ok(seen == [4, 3, 4, 1, 2, 3, 4], 'Load: up / down %s' % seen)
press('a')
ok(number() == 4 and party() == 0, 'A on an empty one: refused')
press('b', 1, 120)
ok(e.wram()[0x301] == 0xCC and e.wram()[0x302] == 0x3C, 'B: the title')
press('a', 2, 120)
ok(e.wram()[SLOT] == 4, 'Load Game again: where it was')
press('up', 1, 90)
ok(e.wram()[SLOT] == 3 and party() > two, 'save 3')
e.press('a', 2)
e.run(300)
W = e.wram()
ok(sram()[0x4400:0x4408] == b'ULTIMATE' and W[0x1700:0x1702] != bytes([3, 1]) and int.from_bytes(W[0x16A0:0x16A3], 'little') == 54321,
   'A: save 3 loaded with its extension')
S[0x4800] = 7
boot(S)
ok(e.wram()[SLOT] == 1, 'no last save known: the first used one')
S[0x7FE] = 0
boot(S)
ok(e.wram()[SLOT] == 3, 'only save 3 used')
press('b', 1, 120)
press('a')
press('up')
e.press('a', 2)
e.run(400)
ok(e.wram()[0x17FB] == 0 and sram()[0x4400:0x4408] == bytes(8), 'New Game: a clear extension')
print('-> ok' if not bad else '-> %d BAD' % bad)
