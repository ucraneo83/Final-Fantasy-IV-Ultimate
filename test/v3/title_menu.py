"""Advance's title menu (ex/title9.asm, W3 E2), driven by the buttons: any
button on the title opens it in place of the copyright line: New Game, Load
Game and Extra; while nothing is saved the last two are grey and the hand
stays at New Game (as FF6 Ultimate), else it begins at Load Game, up / down
wrapping; Extra: Bestiary, B back; Bestiary: the Load screen,
A that save's bestiary (its kills), B the title; Load Game: B the title, A the
save with its own extension; no menu writes to the saves; New Game: a clear
game; a game over: the title. Shots title9_*.png.
Run from the repo root: python3 -I test/v3/title_menu.py
"""
import ctypes as C
import subprocess
import sys
sys.path.insert(0, 'test')
from retro import Retro, CORES  # noqa: E402

e = Retro(CORES['.sfc'], 'rom/ff4u.sfc', 'build/test/v3')
bad = 0
SLOT, BACK = 0x1A3C, 0x1AEB9
TEXTS = ('New Game', 'Load Game', 'Extra', 'Bestiary')


# each text's x (its first of 8 tiles from $140): centred under the crystal
CENTRED = [int(v) for v in __import__('re').search(r'Title9X:\n\s+\.byte\s+([\d,]+)', open('build/u/item_desc9.asm').read())[1].split(',')]
assert CENTRED[0] > CENTRED[1] < CENTRED[2] and all(100 < v < 124 for v in CENTRED)

def ok(c, t):
    global bad
    print('ok  ' if c else 'BAD ', t)
    bad += not c


def press(k, n=1, wait=30):
    for _ in range(n):
        e.press(k, 3)
        e.run(wait)


def png(t):
    e.frame_png('build/test/v3/title9_%s.png' % t)


def sram():
    return bytes(e.sram())


def title():
    """(entries shown, the hand's) from the sprites sent; None: the copyright
    line; (): not the title's"""
    o = e.wram()[0x300:0x380]
    spr = [o[k:k + 4] for k in range(0, 128, 4) if o[k + 1] < 0xE0]
    if len(spr) == 9 and spr[0] == bytes([0x58, 0xCC, 0x3C, 0x21]):
        return None
    if any(s[3] not in (0x33, 0x35, 0x37) for s in spr) or not spr:
        return ()
    rows = {s[1]: TEXTS[(s[2] - 0x40) // 8] + (' (grey)' if s[3] == 0x37 else '')
            for s in spr if s[3] in (0x33, 0x37) and s[2] % 8 == 0 and s[0] == CENTRED[(s[2] - 0x40) // 8]}
    hand = [s[1] + 2 for s in spr if s[2] == 0x68]
    return [rows[y] for y in sorted(rows)], rows.get(hand[0]) if hand else None


def boot(S=None):
    e.lib.retro_reset()
    e.run(1)
    C.memmove(e.lib.retro_get_memory_data(0), bytes(S or bytes(0x8000)), len(S or bytes(0x8000)))
    e.run(1100)


def names():
    """the bestiary's rows 1-3 known (kills shown), as kill counts"""
    W = e.wram()
    out = []
    for r in range(3):
        c = [W[0xB600 + 64 * (11 + r) + 2 * x] for x in (25, 26, 27)]
        out.append(int(''.join(str(v - 0x80) for v in c if 0x80 <= v < 0x8A) or -1))
    return out


def checksum(d):
    """CalcChecksum (menu/save.asm): words at every byte, the carry kept"""
    a = c = 0
    for k in range(0x7FA):
        a += (d[k] | d[k + 1] << 8) + c
        c, a = a >> 16, a & 0xFFFF
    return a


# nothing saved
boot()
ok(title() is None, 'the title: the copyright line')
press('down')
png('new')
NONE = (['New Game', 'Load Game (grey)', 'Extra (grey)'], 'New Game')
ok(title() == NONE, 'no save, any button: Load Game and Extra grey')
press('down')
press('up')
press('up')
press('b')
ok(title() == NONE, 'up, down, B: nothing')
e.press('a', 3)
e.run(500)
W = e.wram()
ok(W[0x17FB] == 0 and W[0x1000] & 0x3F and sram()[0x4400:0x4600] == bytes(0x200), 'New Game: a clear game')

NEW = bytearray(W[0x1000:0x1800])
NEW[0x6A3:0x6A7] = bytes(4)
NEW[0x7EE:0x7F0] = bytes(2)                                     # (the encounters' seeds)
NEW = bytes(NEW)

# two saves made of it, with kills of their own
S = bytearray(0x8000)
for n, k in ((1, 5), (3, 7)):
    b = 0x800 * (n - 1)
    S[b:b + 0x800] = W[0x1000:0x1800]
    S[b + 0x700:b + 0x708] = bytes.fromhex('000000000002669e')      # by Baron
    S[b + 0x7FB] = 1
    S[b + 0x7FC:b + 0x7FE] = checksum(S[b:b + 0x7FB]).to_bytes(2, 'little')
    S[b + 0x7FE:b + 0x800] = bytes([0xE4, 0x1B])
    for i in range(60):
        S[0x2400 + b + 2 * i] = k
    S[0x27FE + b:0x2800 + b] = bytes([0xE4, 0x1B])
S[0x4800:0x4802] = bytes([3, 0xFC])
boot(S)
S0 = sram()
press('start')
png('menu')
ALL = ['New Game', 'Load Game', 'Extra']
ok(title() == (ALL, 'Load Game'), 'saves: New Game, Load Game, Extra; at Load Game')
seen = []
for k in 'up up up down down down b'.split():
    press(k)
    seen.append(title()[1])
ok(seen == [ALL[n] for n in (0, 2, 1, 2, 0, 1, 1)], 'up / down wrap, B: nothing')

# Load Game and back
seen = bytes(e.rgb()[2])
press('a', 1, 120)
png('load')
ok(title() == () and e.wram()[SLOT] == 3, 'Load Game: the Load screen at the last save')
e.poke(0x1700, bytes([3, 0, 36]))                                # (as after a save made indoors)
press('b', 1, 120)
ok(title() is None, 'B: the title')
press('b')
for f in range(300):                                            # (the crystal sparkles: at the same moment)
    if bytes(e.rgb()[2]) == seen:
        break
    e.run()
ok(bytes(e.rgb()[2]) == seen, 'the same picture')
ok(title() == (ALL, 'Load Game'), 'any button: the menu again')

# Extra
press('down')
press('a')
png('extra')
ok(title() == (['Bestiary'], 'Bestiary'), 'Extra: Bestiary')
press('down')
press('up')
ok(title() == (['Bestiary'], 'Bestiary'), 'up, down: nothing')
press('b')
ok(title() == (ALL, 'Extra'), 'B: the menu, at Extra')
for n, k, go in ((3, 7, ()), (1, 5, ('down', 'down'))):
    if title() is None:
        press('start')
        press('down')
    press('a')
    press('a', 1, 120)
    ok(title() == () and e.wram()[SLOT] == 3, 'Bestiary: the Load screen')
    if go:
        press('down', 1, 60)
        press('a', 1, 60)
        ok(e.wram()[SLOT] == 4, 'an empty save: refused')
        press('down', 1, 60)
    press('a', 1, 150)
    png('best%d' % n)
    ok(names() == [k] * 3, "save %d: its kills %s" % (n, names()))
    press('a', 1, 90)
    png('entry%d' % n)
    press('b', 1, 90)
    ok(names() == [k] * 3, 'an entry and back')
    press('b', 1, 120)
    ok(title() is None, 'B: the title')
    e.poke(SLOT, bytes([3]))
S1 = sram()
used = [k for n in (0, 2) for b in (0, 0x2000) for k in range(b + 0x800 * n, b + 0x800 * n + 0x800)]
ok(all(S1[k] == S0[k] for k in used) and S1[0x4800:0x4802] == S0[0x4800:0x4802], 'the saves untouched')
ok(all(S1[0x7FE + 0x800 * n:0x800 + 0x800 * n] != bytes([0xE4, 0x1B]) for n in (1, 3)), 'the empty ones empty')

# the other save, after its neighbour's bestiary was read
press('start')
press('a', 1, 120)
press('a', 1, 400)
W = e.wram()
ok(W[0x17FB] == 1 and W[0x1700] == 0 and sram()[0x4400:0x4478] == bytes([7, 0]) * 60, 'Load Game, A: save 3 with its kills')

# New Game with saves read before
boot(S)
press('start')
press('a', 1, 120)
press('b', 1, 120)
press('start')
press('up')
e.press('a', 3)
e.run(500)
W = e.wram()
g = bytearray(W[0x1000:0x1800])
g[0x6A3:0x6A7] = bytes(4)
g[0x7EE:0x7F0] = bytes(2)
ok(bytes(g) == NEW, 'New Game after a save was looked at: the same clear game')

# a game over: a fight with one hit point, nobody acts
rom = 'build/test/v3/pool/title_over.sfc'
subprocess.run(['python3', '-I', 'test/patch_event.py', 'rom/ff4u.sfc', rom, 'fe00101c00ec09ff'], check=True)
del e                                                        # (one at a time)
e = Retro(CORES['.sfc'], rom, 'build/test/v3')
C.memmove(e.lib.retro_get_memory_data(0), bytes(S), len(S))
fight = back = False
for f in range(9000):
    if f in (900, 1100):
        e.press('start')
    elif f in (1200, 1300):                                  # (up from Load Game: New Game)
        e.press('up' if f == 1200 else 'a')
    if 1330 < f < 1420:
        e.poke(0x1007, bytes([1, 0]))
    e.run()
    if f > 1500 and e.wram()[0x2007] == 1 and max(e.rgb()[2]) > 200:
        fight = True
    if fight and f % 10 == 0 and title() is None:
        back = True
        break
png('over')
ok(fight and back, 'a game over: the title')
e.run(140)                                                   # (it fades in)
press('start')
ok((title() or [0])[0] == ALL, 'and its menu')
print('-> ok' if not bad else '-> %d BAD' % bad)
