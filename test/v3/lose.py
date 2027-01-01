"""Losing: a party with one hit point each falls in an ordinary fight, alone, before a boss, in the Lunar Ruins and
against the last enemy; nothing is written during the fight. The title comes back, the saves are untouched, Load Game
leads to the saved place with its people and its bag, and there one can walk and open the menu.
Run from the repo root: python3 -I test/v3/lose.py [battle ..]      (hexadecimal)
"""
import ctypes
import os
import subprocess
import sys
sys.path[:0] = ['test', 'test/v3', 'tools']
import menu_all as M  # noqa: E402
from retro import Retro, CORES  # noqa: E402

FIGHTS = [int(a, 16) for a in sys.argv[1:]] or [0x001, 0x005, 0x0FB, 0x1B7, 0x2D8, 0x2C4]
ALONE = {0x005}
bad = []


def ok(c, t):
    print('ok  ' if c else 'BAD ', t, flush=True)
    if not c:
        bad.append(t)


keep = bytes(M.save())                                       # (a game saved by hand, the long names and a full bag)
keep = keep[:0x800] * 4 + keep[0x2000:]                      # (four good saves: what is no save the title clears)
for n in FIGHTS:
    rom = 'build/test/v3/pool/lose_%d.sfc' % os.getpid()
    who = 'e70be801fdbd' + ('' if n in ALONE else 'e714e710e711')
    ev = who + ('fec08c0b00' if n < 256 or n > 511 else 'fe290e1080') + ('fdf0' if n > 511 else '') + 'ec%02xff' % (n & 255)
    subprocess.run([sys.executable, '-I', 'test/patch_event.py', 'rom/ff4u.sfc', rom, ev], check=True, stdout=subprocess.DEVNULL)
    e = Retro(CORES['.sfc'], rom, 'build/test/v3')
    os.remove(rom)
    e.run(1)
    ctypes.memmove(e.lib.retro_get_memory_data(0), keep, len(keep))
    e.run(1100)
    e.press('start', 3)
    e.run(40)
    e.press('up', 3)                                         # (with a save the hand is at Load Game)
    e.run(20)
    e.press('a', 3)
    up = 0
    for f in range(2600):                                    # (one hit point each, before the fight)
        W = e.wram()
        if (W[0x1800] | W[0x1801] << 8) == n and W[0x2007] | W[0x2008]:
            up = 1
            break
        for k in range(5):
            if W[0x1000 + 64 * k] & 0x1F:
                e.poke(0x1007 + 64 * k, b'\1\0')
        e.run()
    if not up:
        W = e.wram()
        print('    not begun: battle %04x, map %02x %02x, control %d, event %d, hp %s' % (W[0x1800] | W[0x1801] << 8, W[0x1700], W[0x1702], W[0x6D5], W[0x6B1], bytes(W[0x1007:0x100B]).hex()))
    was, down, title = bytes(e.sram()[:0x2000]), 0, 0
    for f in range(40000):
        e.run()
        if f % 20:
            continue
        W = e.wram()
        hp = [W[0x2007 + 128 * s] | W[0x2008 + 128 * s] << 8 for s in range(5) if W[0x1000 + 64 * s] & 0x1F]
        if not down and hp and not any(hp):
            down = f
        if down and f > down + 200 and f % 60 == 0:          # (its words, page by page)
            e.press('a', 2)
        if down and f > down + 3000:
            title = 1
            break
    if not down:
        W = e.wram()
        print('    nobody fell: hp %s, monsters %s, mode %02x' % ([W[0x2007 + 128 * s] | W[0x2008 + 128 * s] << 8 for s in range(5)], [W[0x2287 + 128 * s] | W[0x2288 + 128 * s] << 8 for s in range(4)], W[0x1823]))
        e.frame_png('build/test/v3/pool/lose_%x.png' % n)
    ok(up and down and title, 'battle $%03x: all down after %d frames' % (n, down))
    now = bytes(e.sram()[:0x2000])
    d = [i for i in range(0x2000) if now[i] != was[i]]
    ok(not d, '  the saves are as they were %s' % (['%04x: %02x -> %02x' % (i, was[i], now[i]) for i in d[:8]] if d else ''))
    M.e = e
    e.press('b', 3)
    e.run(900)
    for _ in range(3):                                       # (the title, its menu: Load Game)
        e.press('start', 3)
        e.run(60)
        if e.wram()[0x1700] == 0xFF:
            break
    w, h, d = e.rgb()
    lit = sum(max(d[i:i + 3]) > 60 for i in range(0, len(d), 999))
    ok(lit > 8, '  there is a picture (%d)' % lit)
    got = False
    for _ in range(12):
        e.press('a', 3)
        e.run(90)
        W = e.wram()
        if W[0x6D5] == 1 and W[0x6B1] == 0 and bytes(W[0x1440:0x14A0]) == keep[0x440:0x4A0] and W[0x1700] == keep[0x700]:
            got = True
            break
    W = e.wram()
    same = all(W[0x1000 + 64 * k] & 0x3F == keep[64 * k] & 0x3F for k in range(5))
    ok(got and same and (W[0x1702], W[0x1706], W[0x1707]) == (keep[0x702], keep[0x706], keep[0x707]),
       '  the saved game: map %02x, %d,%d, its people and its bag' % (W[0x1702], W[0x1706], W[0x1707]))
    at = (W[0x1706], W[0x1707])
    moved = False
    for k in ('left', 'right', 'up', 'down'):
        e.press(k, 18)
        e.run(12)
        moved = moved or (e.wram()[0x1706], e.wram()[0x1707]) != at
    ok(moved, '  one can walk')
print('-> %s' % ('%d BAD' % len(bad) if bad else 'ok'))
sys.exit(bool(bad))
