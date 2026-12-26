"""The Lunar Ruins' entrance and bottom floor (GBA 422, 420, 421; scripts 1208,
1216, 1217): the voice at the first visit and not at the second, Zeromus EG's
words and battle on the way up, his farewell, the map after him.

  python3 test/v3/ruin_bottom.py
"""
import os
import subprocess
import sys
sys.path[:0] = ['test', 'test/v3', 'tools']
import ctypes
import gba_field as gf
import trial_story as ts
import walk
from retro import Retro, CORES
R0 = gf.Rom(open('vanilla_gba/ff4a.gba', 'rb').read())
IDX = [a for a, _ in gf.NEW_MAPS]


def start(k, x, y, d=0, sw=''):
    i = IDX.index(k)
    m = gf.FIRST_ID + min(i, gf.N_REAL)
    x0, y0 = gf.bbox(gf.load_map(R0, k))[:2]
    rom = 'build/test/v3/pool/rb_%d.sfc' % os.getpid()
    ev = 'e70be801fdbde714e710e711' + sw + 'fe%02x%02x%02x%02xff' % (m & 255, d << 6 | x - x0, y - y0, 0x80 if m > 255 else 0)
    subprocess.run([sys.executable, '-I', 'test/patch_event.py', 'rom/ff4u.sfc', rom, ev], check=True, stdout=subprocess.DEVNULL)
    e = Retro(CORES['.sfc'], rom, 'build/test/v3')
    for f in range(1450):
        if f in (700, 800, 900):
            e.press('start' if f < 900 else 'a', 3)
        e.run()
        if f > 880 and f % 10 == 0:
            ts.fix(e)
            walk.max_party(e)
        W = e.wram()
        if f > 1000 and (W[0x1701] << 8 | W[0x1702]) == m and W[0x6D5]:
            break
    os.remove(rom)
    return e


def box(e):
    return e.wram()[0x6DF] == 8                   # the dialogue box is open


def at(e):
    W = e.wram()
    return W[0x1701] << 8 | W[0x1702]


bad = []


def check(ok, what):
    print('ok  ' if ok else 'FAIL', what, flush=True)
    if not ok:
        bad.append(what)


def boxes(e, frames, press=30, stop=None):
    """how many times the box opened"""
    n, was = 0, False
    for f in range(frames):
        if f % press == 0:
            e.press('a', 3)
        e.run()
        now = box(e)
        n += now and not was
        was = now
        if stop and stop(e):
            break
    return n


e = start(422, 8, 7, 1)
n = boxes(e, 1500)
check(n >= 4, 'the entrance speaks (%d messages)' % n)
e = start(420, 7, 10)
e.run(150)
e.press('up', 8); e.run(10); e.press('up', 8)
n = boxes(e, 1200, stop=lambda e: e.wram()[0x1800] | e.wram()[0x1801] << 8 == 728)
W = e.wram()
check(n >= 3 and W[0x1800] | W[0x1801] << 8 == 728, 'his words (%d), then battle 728' % n)
t = 0
while t < 9000:
    e.run()
    t += 1
    W = e.wram()
    if t > 600 and box(e):                      # (his farewell)
        break
    if t % 8 == 0:
        for a in range(0x2000, 0x2280, 0x80):
            if W[a + 9] | W[a + 10]:
                e.poke(a + 7, (9999).to_bytes(2, 'little') * 2)
        if t > 300 and W[0x2287] | W[0x2288] | W[0x22F1]:
            e.poke(0x2287, b'\1\0'); e.poke(0x22F1, b'\0'); e.poke(0x22A8, b'\0\0')
    if t % 24 == 0:
        e.press('a', 3)
check(t < 9000, 'the battle ends (%d frames)' % t)
m = gf.FIRST_ID + IDX.index(421)
n = 1 + boxes(e, 2500, stop=lambda e: at(e) == m)
check(n >= 2 and at(e) == m, 'the farewell (%d), then map 421' % n)
for f in range(400):                            # (its lightning, no black wait)
    e.run()
w, h, d = e.rgb()
d = bytes(d)
lit = sum(d[i] + d[i + 1] + d[i + 2] > 60 for i in range(0, len(d), 3))
check(lit > 6000, 'shown at once (%d pixels)' % lit)
y = e.wram()[0x1707]
e.press('down', 8); e.run(12)
check(e.wram()[0x1707] == y + 1, 'he can walk')
print('ruin bottom:', 'FAILED %s' % bad if bad else '-> ok')
