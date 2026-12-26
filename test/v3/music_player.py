"""Advance's Music Player (ex/music9.asm, W3 E3), driven by the buttons: in
Extra only once a cleared game was saved; its picture; up / down a title (held:
after 36 frames, then every 6), L / R 17, no way round; A plays the title's song
from its start, all 46; its title goes by (49 frames, then a pixel in 3: so the
screen keeps 60 pictures a second); meters and pattern move with the sound; B:
the title with its song, the memory used clear again, the saves untouched, and
a new game like any other. Shots music9_*.png.
  music_player.py [songs | screen]
Run from the repo root: python3 -I test/v3/music_player.py
"""
import ctypes as C
import os
import re
import sys
sys.path.insert(0, 'test')
from retro import Retro, CORES  # noqa: E402

PART = sys.argv[1] if len(sys.argv) > 1 else ''
bad = 0
T = open('build/u/music9.asm').read()


def block(name):
    m = re.search(name + r':\n((?:\s+\.(?:byte|word)\s+[^\n]*\n)+)', T)[1]
    return [int(x, 16) for x in re.findall(r'\$([0-9a-f]+)', m)]


SONGS, LIST, MAP = block('Mus9Song'), block('Mus9List'), block('Mus9Map')
METER = int(re.search(r'MUS9_METER = (\d+)', T)[1])
PAL = block('Mus9Pal')
e = Retro(CORES['.sfc'], 'rom/ff4u.sfc', 'build/test/v3')


def ok(c, t):
    global bad
    print('ok  ' if c else 'BAD ', t)
    bad += not c


def press(k, n=1, wait=30):
    for _ in range(n):
        e.press(k, 3)
        e.run(wait)


def png(t):
    e.frame_png('build/test/v3/music9_%s.png' % t)


def boot(S=None):
    e.lib.retro_reset()
    e.run(1)
    S = bytes(S or bytes(0x8000))
    C.memmove(e.lib.retro_get_memory_data(0), S, len(S))
    e.run(1100)


def texts():
    """the title's menu: its texts (tiles) from the top"""
    o = e.wram()[0x300:0x380]
    s = [o[k:k + 4] for k in range(0, 128, 4)]
    return [(q[2] - 0x40) // 8 for q in sorted(s, key=lambda q: q[1]) if q[1] < 0xE0 and q[3] == 0x33 and q[2] % 8 == 0]


def words(a, n):
    v = e.vram()
    return [v[2 * k] | v[2 * k + 1] << 8 for k in range(a, a + n)]


def state():
    """(first title shown, the cursor's) from what is on the screen"""
    m = words(0x5C00 + 9 * 32, 18 * 32)
    top = [k for k in range(29) if m == LIST[32 * k:32 * (k + 18)]]
    if len(top) != 1:
        return None
    y = e.wram()[0x16001] + 1
    return top[0], top[0] + (y - 72) // 8


def bars():
    w = e.wram()[0x16440:0x16840]
    return [sum(w[64 * r + 8 + 2 * c] - METER for c in range(8)) for r in range(16)]


def song():
    return e.wram()[0x1E05]


def enter(wait=60):
    press('start')
    press('down')
    press('a')
    press('down')
    e.press('a', 3)
    e.run(wait)


# a game saved, and the same with a cleared one saved once
boot()
press('start')
e.press('a', 3)
e.run(500)
W = e.wram()
S = bytearray(0x8000)
S[:0x800] = W[0x1000:0x1800]
S[0x7FB] = 1
S[0x7FE:0x800] = bytes([0xE4, 0x1B])
a = c = 0                                                       # (CalcChecksum, menu/save.asm)
for k in range(0x7FA):
    a += (S[k] | S[k + 1] << 8) + c
    c, a = a >> 16, a & 0xFFFF
S[0x7FC:0x7FE] = a.to_bytes(2, 'little')
S[0x23FE + 0x400:0x2400 + 0x400] = bytes([0xE4, 0x1B])
S[0x4800:0x4802] = bytes([1, 0xFE])


def fresh(w):
    g = bytearray(w[0x1000:0x1800])
    g[0x6A3:0x6A7] = bytes(4)
    g[0x7EE:0x7F0] = bytes(2)
    return bytes(g)


NEW = fresh(W)
if PART != 'songs':
    boot(S)
    press('start')
    press('down')
    press('a')
    ok(texts() == [3], 'no cleared game: only the Bestiary')
S[0x4802:0x4804] = bytes([0xA5, 0x5A])
boot(S)
S0 = bytes(e.sram())
before = bytes(e.wram()[0x16000:0x16AD0])
press('start')
menu = e.rgb()
press('down')
press('a')
png('extra')
ok(texts() == [3, 4], 'a cleared game: Bestiary, Music Player')
press('down')
e.press('a', 3)
e.run(90)
png('open')
ok(state() == (0, 0), 'the list from its first title: %s' % (state(),))
m, want = words(0x5000, 32 * 28), MAP
ok(m == want, 'the picture')
ok(not any(bars()), 'no meter while nothing plays')

if PART != 'songs':
    for k, w in (('up', (0, 0)), ('down', (0, 1)), ('r', (1, 18)), ('r', (18, 35)), ('r', (28, 45)), ('r', (28, 45)),
                 ('down', (28, 45)), ('up', (28, 44)), ('l', (27, 27)), ('l', (10, 10)), ('l', (0, 0)), ('l', (0, 0))):
        press(k, 1, 8)
        if state() != w:
            ok(False, '%s: %s, not %s' % (k, state(), w))
    png('list')
    # held: the frames between moves
    seen, last = [], state()
    for f in range(90):
        e.press('down', 1)
        s = state()
        if s != last:
            seen.append(f)
            last = s
    d = [b - a for a, b in zip(seen, seen[1:])]
    ok(d[0] == 36 and set(d[1:]) == {6}, 'held: again after 36 frames, then every 6: %s' % d)
    while state()[1]:
        press('l', 1, 8)
    # A: the title goes by
    press('down', 1, 8)
    e.press('a', 3)
    for f in range(200):
        e.run()
        if song() == SONGS[1]:
            break
    e.run(5)
    ok(song() == SONGS[1], 'A: the song of the cursor')
    v = e.vram()
    ok(any(v[0x8000 + 32:0x8000 + 32 * 10]), 'its title in the box')
    # (the 21 cells round: how far it went in 10 seconds)
    im, seen, up = None, set(), [0] * 16
    pat = set()
    marks = []
    for f in range(900):
        e.run()
        w, h, d = e.rgb()
        q = bytes(b for y in range(16, 24) for b in d[3 * (w * y + 16):3 * (w * y + 96)])
        if q != im:
            marks.append(f)
            im = q
        if f % 10 == 0:
            up = [max(a, b) for a, b in zip(up, bars())]
            pat.add(bytes(e.wram()[0x16240:0x16420]))
        if f == 100:
            png('play')
    d = [b - a for a, b in zip(marks[1:], marks[2:])]
    ok(d.count(3) > 0.9 * len(d), 'the title a pixel in 3 frames: %d of %d' % (d.count(3), len(d)))
    ok(sum(v > 0 for v in up) >= 6, 'the meters: %s' % up)
    ok(len(pat) > 60, 'the pattern: %d pictures of 90' % len(pat))
    # buttons while a song is loaded: none is lost
    press('up', 1, 8)
    e.press('a', 2)
    for k in ('down', 'down', 'r', 'l', 'down', 'a'):
        e.run(2)
        e.press(k, 2)
    e.run(200)
    ok(state()[1] == 3 and song() == SONGS[3], 'pressed while a song is loaded: title %d, song %02x' % (state()[1], song()))
    # leave
    e.press('b', 3)
    e.run(140)
    png('back')
    ok(song() == 0x15 and e.audio_peak > 0, "B: the title's song")
    W = e.wram()
    ok(bytes(W[0x16000:0x16AD0]) == before, 'the memory it used as before')
    S1 = bytes(e.sram())
    ok(S1[:0x800] == S0[:0x800] and S1[0x2000:0x2800] == S0[0x2000:0x2800] and S1[0x4800:0x4804] == S0[0x4800:0x4804],
       'the save untouched')
    press('start')
    a, diff = menu[2], 1
    for f in range(300):                    # (the crystal sparkles: at the same moment)
        b = e.rgb()[2]
        diff = sum(1 for k in range(0, len(a), 3) if a[k:k + 3] != b[k:k + 3]) if bytes(a) != bytes(b) else 0
        if not diff:
            break
        e.run()
    ok(diff == 0, 'the title and its menu as before (%d pixels)' % diff)
    press('up')
    e.press('a', 3)
    e.run(500)
    ok(fresh(e.wram()) == NEW, 'New Game after it: the same clear game')
else:
    for k, n in enumerate(SONGS):
        if k:
            press('down', 1, 4)
        e.press('a', 3)
        for f in range(200):
            e.run()
            if song() == n:
                break
        top = [0] * 16
        for f in range(420):
            e.run()
            if f % 6 == 0:
                top = [max(a, b) for a, b in zip(top, bars())]
                if sum(v > 0 for v in top) >= 2 and f > 60:
                    break
        if song() != n or state()[1] != k or sum(v > 0 for v in top) < 2:
            ok(False, 'title %d: song %02x, not %02x; meters %s' % (k, song(), n, top))
    ok(state()[1] == 45, 'all %d titles play' % len(SONGS))
print('-> ok' if not bad else '-> %d BAD' % bad)
