"""Rydia's three magic windows in battle: each list's own names, all drawn in
the GBA's font (until 2026-12-22 every list was taken for the summons: her
"Chocobo" headed the white and the black magic, the rest in the 8x8 font).
Every spell of the list open has its name in the list's cache (its id), and
the cells of the window hold the tiles of that name.
Goes on from antlion_play.py's state 'den2' (kaipo_play.py makes it).
  python3 -I test/v3/magic_lists.py [rom]"""
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'test/v3')
from play_lib import Player, OUT  # noqa: E402
import walk_steps_lib as ws  # noqa: E402

p = Player('mlists', sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc')
p.checks = False
e = p.e
if not p.load('den2'):
    sys.exit('run test/v3/kaipo_play.py first')
p.w.battles = True


def tap(k, wait=22):
    e.press(k, 4)
    e.run(wait)


def u16(W, a):
    return W[a] | W[a + 1] << 8


for k in range(3000):
    if p.fighting(e.wram()):
        break
    e.press(('down', 'up')[k // 12 % 2], 8)
e.run(640)
for n in range(4000):                                        # the others attack until it is Rydia's turn
    e.run()
    W = e.wram()
    s = W[0x1822]
    c = W[0x2000 + 128 * s] & 0x1F if s < 5 else 0
    if c == 3:
        break
    if n % 160 == 0 and c:
        tap('a', 40)
        tap('a', 40)
for _ in range(6):                                           # (her turn came between two of those presses: the
    if e.wram()[0x1823] == 1:                                # second had chosen Attack for her, 2026-12-29)
        break
    tap('b', 30)
e.run(60)
bad = seen = 0


def undrawn(W, t):
    """[(slot, id)] whose cells do not hold the tiles of their name, the ids"""
    B = SPELLS[W[0x1822]] + 96 * t
    ids = [W[B + 4 * k + 1] for k in range(24)]
    miss = []
    for k, i in enumerate(ids):
        if not i:
            continue
        q = 0x10000 + 0xC400 + 20 * (48 + k)                 # bv_cache: key, tiles, ids
        cell = 0xC52A + k // 3 * 0x80 + k % 3 * 14 + 0x40 + 2
        n = u16(W, q + 2)
        if u16(W, q) != i + 1 or not 0 < n <= 5 or \
                [u16(W, cell + 2 * j) & 0x3FF for j in range(n)] != [u16(W, q + 4 + 2 * j) for j in range(n)]:
            miss.append((k, i))
    return miss, ids


def window():
    a = ws.picture(e)[154:216, 28:168]                       # the names (the hand is left of them)
    return bytes(a)


SPELLS = (0x2C7A, 0x2D9A, 0x2EBA, 0x2FDA, 0x30FA)            # btl_vwf.asm MagicListPtrs
for t, name in enumerate(('white', 'black', 'summon')):
    for k in ('b', 'down', 'a') if t else ('down', 'a'):
        tap(k)
    e.run(90)
    e.frame_png(OUT + 'mlists_%s.png' % name)
    first, moved, runs = window(), 0, []
    for _ in range(90):                                      # (the battle copies the list again and again: a
        e.run()                                              # frame may end in the middle of it, in ram; the
        moved += window() != first                           # picture must not show it)
        runs.append(undrawn(e.wram(), t))
    miss, ids = min(runs, key=lambda q: len(q[0]))
    half = sum(bool(q[0]) for q in runs)
    seen += sum(map(bool, ids))
    if moved or half > 45:
        print('BAD  %s: the window changes in %d of 90 frames, undrawn in ram in %d' % (name, moved, half))
        bad += 1
    bad += bool(miss) or not any(ids)
    print('%s %s: %d spells%s' % ('BAD ' if miss or not any(ids) else 'ok  ', name, sum(map(bool, ids)),
                                  ', not drawn (slot, id) %s' % miss if miss else ''))
print('->', '%d BAD' % bad if bad or seen < 5 else 'ok')
sys.exit(bool(bad))
