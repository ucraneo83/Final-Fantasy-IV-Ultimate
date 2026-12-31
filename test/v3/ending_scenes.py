"""The ending's scenes made of their own code (specials $37, $38, $39), without
the .msu: the legend's verse is Advance's, letter by letter, and does not make
the player wait before a black screen; the moon departs; the staff roll is
Advance's, line by line, and ends with its song; and after "THE END" one press of a button goes on to the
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
from PIL import Image

sys.path.insert(0, 'test')
sys.path.insert(0, 'tools')
import gba_font  # noqa: E402
import gba_sky  # noqa: E402
import gba_staff  # noqa: E402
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


def early(e):
    """a line of text that shows in the last row before it is its time (until
    2026-12-31 the first line's top row stood there for 8 seconds)"""
    row = frame(e)[223].astype(int)
    return int(((row.min(-1) > 100) & (row.max(-1) - row.min(-1) < 12)).sum()) > 12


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
    found, n, soon = {}, 0, 0
    while n < 5200:
        e.run(40)
        n += 40
        soon += int.from_bytes(bytes(e.wram()[0x66:0x68]), 'little', signed=True) <= 0 and early(e)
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
    check(not soon, 'nothing of them before (%d looks)' % soon)
    for f in range(3000):
        e.run()
        if frame(e).max() < 9:
            break
    check(f < 2700, 'the scene ends %d frames after the last line came' % f)
    os.remove(rom)


def colour(a, x, y):
    """what is drawn round a body's middle: the most of its 5 x 5 dots"""
    q = a[max(0, y - 2):y + 3, max(0, x - 2):x + 3].reshape(-1, 3).astype(int)
    r, g, b = q.mean(0)
    if max(r, g, b) < 24:
        return 'nothing'
    return 'blue' if b > r + 20 else 'green' if g > r + 20 else 'pale' if r > 90 and b > r * 0.4 else 'fire'


def bodies(a, t, leaving):
    """the sun, Earth and the moons at frame t against Advance's (tools/gba_sky.py):
    those that stand free: a list of (right, name, seen)"""
    want = {'earth': ('blue',), 'green': ('green',), 'sun': ('fire', 'pale'), 'planet': ('pale',), 'moon1': ('pale',), 'moon2': ('pale',)}
    all_ = [(s * (16 if n == 'earth' else 20 if n == 'sun' else 8), n, round(x) + 8, round(y) + 32)
            for s, _, n, x, y in gba_sky.sky(t, leaving)]
    out = []
    for k, (r, n, x, y) in enumerate(all_):
        if r < 3.5 or not 4 < x < 252 or any((x - u) ** 2 + (y - v) ** 2 < (q + 4) ** 2 for q, _, u, v in all_[:k]):
            continue
        c = colour(a, x, y)
        out.append((c in want[n], n, c, (x, y)))
    return out


def departs():
    """The moon's departure: every body where Advance has it, the moon as it
    comes near and passes, 2016 frames (Advance's flight and its fades)."""
    e, rom = boot(0x38, 'moon')
    check(start(e), "the moon's departure begins")
    n, wrong, right, big, was, dark = 0, [], 0, [], 0, 0
    while n < 2300:
        e.run()
        n += 1
        if n < 1000 and frame(e).max() > 8 and not was:
            was = n
        if n > 1900 and frame(e).max() < 9:
            dark = n
            break
        if n % 45 or not 90 < n < 1940:
            continue
        a = frame(e)
        if n < 1520:
            for ok, name, c, at in bodies(a, n - was + 4, False):
                right += ok
                if not ok:
                    wrong.append((n, name, c, at))
                    Image.fromarray(a).resize((1024, 896), 0).save(OUT + 'sky_wrong.png')
        else:
            pale = (a[..., 0] > 90) & (a[..., 1] > 80) & (a[..., 2] < a[..., 0])
            big.append(int(pale.sum()))
    print('    seen', right, 'wrong', wrong, 'the moon', big)
    check(right > 60 and not wrong, 'Earth, the sun and the moons are where Advance has them (%d looks)' % right)
    check(max(big) > 15000 and big[0] < 1500, 'the moon comes near (up to %d dots) and passes' % max(big))
    check(1950 < dark - was < 2030, 'the scene lasts %d frames' % (dark - was))
    os.remove(rom)


def star_field(e, frames=560):
    """Advance's 37 stars, each on its dot with its drawing, from the ring they
    start as; its colours"""
    field, look = gba_staff.stars(G), G[gba_staff.LOOKS:gba_staff.LOOKS + 64]
    n, row, count, wrong, soon, looks = [0] * 37, [0] * 37, 0, 0, 0, 0
    for first in range(400):                                     # to the first dots
        if e.wram()[0x7D2A] == 1 and e.wram()[0x301] and e.wram()[0x303] == 0x0E:
            break
        e.run()
    for f in range(frames):
        W = e.wram()
        got = [tuple(W[0x300 + 4 * k:0x304 + 4 * k]) for k in range(37)]
        want = [((x + n[k] * sx >> 16) & 255, (y + n[k] * sy >> 16) & 255, look[8 * row[k] + min(7, (n[k] + 2) * up >> 8)], 0x0E)
                for k, (x, y, sx, sy, up, _) in enumerate(field)]
        wrong += got != want
        looks += 1
        soon += int.from_bytes(bytes(W[0x66:0x68]), 'little', signed=True) <= 0 and early(e)
        for k in range(37):
            count += 1
            n[k] += 1
            if n[k] == field[k][5]:
                n[k], row[k] = 0, count & 7
                count += 1
        e.run()
    check(not wrong, "Advance's stars: %d of %d frames are other" % (wrong, looks))
    check(not soon, 'no name before its time (%d looks)' % soon)
    W = e.wram()
    pal = [W[0x22E3 + 2 * i] | W[0x22E4 + 2 * i] << 8 for i in range(1, 8)]
    want = [G[gba_staff.STAR_PAL + 2 * i] | G[gba_staff.STAR_PAL + 2 * i + 1] << 8 for i in range(7, 0, -1)]
    check(pal == want, "Advance's colours: %s" % ' '.join('%04x' % c for c in pal))
    return first + frames


def staff():
    """Advance's roll: each of its lines where it belongs, a pixel in 3 frames"""
    e, rom = boot(0x39, 'staff')
    _, font = gba_font.read_font(G, gba_font.FONTS['font_thin'])
    ptrs = gba_text.strings(G)
    roll = gba_staff.lines(G)
    check(start(e), 'the staff roll begins')
    n = star_field(e)
    seen, order, pace = set(), [], []
    want = {}
    for k, t in enumerate(roll):
        if t:
            px = gba_staff.drawn(G, font, ptrs, t)
            want[k] = np.array([(y, x) for y, r in enumerate(px) for x, v in enumerate(r) if v == 1])
    while n < 14500 and not e.wram()[0x7D25]:
        e.run()
        n += 1
        if n % 60 or n < 1100:                               # (it fades in until then)
            continue
        W = e.wram()
        if not W[0x7D2A]:
            continue
        s = int.from_bytes(bytes(W[0x66:0x68]), 'little', signed=True)
        pace.append(s)
        a = frame(e)
        white = (a > 225).all(-1)
        for k, px in want.items():
            y = 224 + 16 * k - s
            if 0 <= y < 214 and k not in seen:
                hit = [white[px[:, 0] + y + d, px[:, 1]].mean() for d in (0, 1)]
                if max(hit) > 0.97:                          # (a star before it)
                    seen.add(k)
                    order.append(k)
    e.frame_png(OUT + 'ending_staff.png')
    check(len(seen) == len(want), 'its lines: %d of %d' % (len(seen), len(want)))
    check(order == sorted(order), 'in their order')
    steps = {b - a for a, b in zip(pace, pace[1:]) if b < 16 * len(roll) + 224}
    check(steps == {20}, 'a pixel in 3 frames: %s in 60' % sorted(steps))
    check(13000 < n < 13350, '"THE END" as the song ends: after %d frames' % n)
    e.run(300)
    e.frame_png(OUT + 'ending_the_end.png')
    a = frame(e).astype(int)[96:128, 80:176]
    blue = (a[..., 2] > a[..., 0] + 40) & (a[..., 2] > 90)
    check(500 < blue.sum() < 1400, 'THE END (%d pixels)' % blue.sum())
    e.press('a', 4)
    for n in range(2000):
        e.run()
        if frame(e).max() > 100 and e.wram()[0x1700] == 2:
            break
    check(n < 1000, 'one press: the moon, lit, after %d frames' % n)
    W = e.wram()                                             # (then: clear_save.py)
    check(not W[0x128A] & 0x40 and not W[0x06D3], 'no guards, the party not hidden')
    os.remove(rom)


for act in {'verse': [verse], 'moon': [departs], 'staff': [staff]}.get(sys.argv[2] if len(sys.argv) > 2 else '', [verse, departs, staff]):
    act()
print('-> ok' if not bad else '-> %d BAD' % len(bad))
