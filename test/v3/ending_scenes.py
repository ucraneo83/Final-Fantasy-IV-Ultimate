"""The ending's scenes made of their own code (specials $37, $38, $39), without
the .msu: the legend's verse is Advance's, letter by letter, and does not make
the player wait before a black screen; the moon departs; the staff roll's
letters are whole; and after "THE END" one press of a button goes on to the
moon, lit, with the party seen and the coronation's guards gone.

Until 2026-12-24 the verse was kana without their font, the letters had their
shadow's half, and the game after the credits stayed black until another button,
with the guards in every map and nobody to be seen.
Run from the repo root: python3 -I test/v3/ending_scenes.py [rom]
"""
import os
import subprocess
import sys

import numpy as np

sys.path.insert(0, 'test')
sys.path.insert(0, 'tools')
import gba_font  # noqa: E402
import gba_text  # noqa: E402
from retro import CORES, Retro  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
OUT = 'build/test/v3/'
G = open('vanilla_gba/ff4a.gba', 'rb').read()
VERSE = [*range(1833, 1846)]
bad = []


def check(ok, what):
    print('ok  ' if ok else 'BAD ', what, flush=True)
    if not ok:
        bad.append(what)


def boot(special, name):
    """a new game whose first event is the special (and the coronation's
    leftovers: the party hidden, switch $56)"""
    rom = OUT + 'ending_%s_%d.sfc' % (name, os.getpid())
    subprocess.run([sys.executable, '-I', 'test/patch_event.py', ROM, rom,
                    'fec08c0b00' + 'f256' + 'da' + 'fd%02x' % special + 'ff'], check=True)
    e = Retro(CORES['.sfc'], rom, OUT)
    return e, rom


def frame(e):
    w, h, d = e.rgb()
    return np.frombuffer(bytes(d), np.uint8).reshape(h, w, 3)


def ink(codes, font, pitch=None):
    """the letters' white pixels: (y, x) from the text's left"""
    x, px = 0, []
    for c in codes:
        w, rows = font[c]
        px += [(y, x + i) for y, r in enumerate(rows) for i, v in enumerate(r) if v == 1]
        x += pitch or w
    return np.array(px), x


def start(e, limit=9000):
    """title, new game, up to the special's first black screen"""
    for f in range(limit):
        if f % 40 == 0:
            e.press('a', 3)
        e.run()
        if e.wram()[0x128A] & 0x40 and frame(e).max() < 9:
            return True
    return False


def verse():
    e, rom = boot(0x37, 'verse')
    _, font = gba_font.read_font(G, gba_font.FONTS['font_dlg'])
    ptrs = gba_text.strings(G)
    want = {}
    for t in VERSE:
        c = list(gba_text.codes(G, ptrs[t]))
        while not any(map(any, font[c[-1]][1])):
            c.pop()
        want[t] = ink(c, font)
    check(start(e), 'the verse begins')
    black = 0
    while frame(e).max() < 9 and black < 900:
        e.run()
        black += 1
    check(black < 200, 'its black screen: %d frames' % black)
    found, n = {}, 0
    while n < 5200:
        e.run(40)
        n += 40
        a = frame(e)
        white = (a > 225).all(-1)
        for t in VERSE:
            if t in found:
                continue
            px, w = want[t]
            for y in range(0, 224 - 12):
                if white[px[:, 0] + y, px[:, 1] + 128 - w // 2].all():
                    found[t] = n
                    break
        if len(found) == len(VERSE):
            break
    e.frame_png(OUT + 'ending_verse.png')
    check(len(found) == len(VERSE), "Advance's lines read: %d of %d" % (len(found), len(VERSE)))
    check(list(found) == VERSE, 'in their order')
    for f in range(3000):
        e.run()
        if frame(e).max() < 9:
            break
    check(f < 2700, 'the scene ends %d frames after the last line came' % f)
    os.remove(rom)


def departs():
    e, rom = boot(0x38, 'moon')
    check(start(e), "the moon's departure begins")
    big = 0
    for _ in range(100):
        e.run(35)
        a = frame(e).astype(int)
        moon = (a[..., 0] > 90) & (a[..., 1] > 80) & (a[..., 2] < a[..., 0] - 20)
        big = max(big, int(moon[:, :100].sum()))
    check(big > 600, 'the moon comes near (%d pixels)' % big)
    os.remove(rom)


def staff():
    e, rom = boot(0x39, 'staff')
    _, font = gba_font.read_font(G, gba_font.FONTS['font_thin'])
    enc = {v: k for k, v in gba_text.load_table(G).items()}
    want = {s: ink([enc[ord(c)] for c in s], font, 8) for s in ('PROGRAM', 'SOUND', 'BATTLE', 'PRODUCER', 'TANAKA', 'THANKS')}
    check(start(e), 'the staff roll begins')
    found = set()
    for n in range(0, 7000, 5):
        e.run(5)
        if n % 20:
            continue
        white = (frame(e) > 225).all(-1)
        for s, (px, w) in want.items():
            if s in found:
                continue
            ys, xs = np.nonzero(white[:150, 40:216])
            for y, x in {(int(b) - px[0][0], int(c) + 40 - px[0][1]) for b, c in zip(ys, xs)}:
                if 0 <= y < 140 and 0 <= x < 256 - w and white[px[:, 0] + y, px[:, 1] + x].all():
                    more = int(white[y:y + 8, x:x + w].sum()) - len(px)
                    if more <= 2:                            # (a star behind it)
                        found.add(s)
                        break
        if len(found) == len(want):
            break
    check(len(found) == len(want), 'whole letters: %s' % sorted(found))
    for n in range(14000):                                   # "THE END" stands still
        e.run()
        if n % 50 == 0 and e.wram()[0x7D25]:                 # (its colours move)
            break
    e.run(300)
    e.frame_png(OUT + 'ending_the_end.png')
    check(frame(e).max() > 90, 'THE END')
    e.press('a', 4)
    for n in range(2000):
        e.run()
        if frame(e).max() > 100 and e.wram()[0x1700] == 2:
            break
    check(n < 1000, 'one press: the moon, lit, after %d frames' % n)
    e.run(200)
    W = e.wram()
    check(W[0x1704] == 6 and frame(e).max() > 100, 'in the Lunar Whale')
    check(not W[0x128A] & 0x40 and not W[0x06D3], 'no guards, the party seen')
    e.press('a', 4)
    e.run(500)
    W = e.wram()
    oam = [W[0x300 + 4 * i:0x304 + 4 * i] for i in range(128)]
    here = [o for o in oam if 104 <= o[0] <= 128 and 88 <= o[1] <= 112]
    check(W[0x1700] == 3 and W[0x1702] == 0x2F and len(here) >= 4, 'and in its cabin (%d sprites)' % len(here))
    e.frame_png(OUT + 'ending_cabin.png')
    os.remove(rom)


for act in {'verse': [verse], 'moon': [departs], 'staff': [staff]}.get(sys.argv[2] if len(sys.argv) > 2 else '', [verse, departs, staff]):
    act()
print('-> ok' if not bad else '-> %d BAD' % len(bad))
