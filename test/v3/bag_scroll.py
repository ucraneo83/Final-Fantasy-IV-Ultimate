"""A full bag of shuffled things scrolled down and up again, row by row, in the Items screen and in a shop's Sell list:
every page looks like the same page freshly opened (the letters' tiles are made as rows come and must not run out or
be taken from a row still shown; FF5 Ultimate's list did that with a full bag, found there 2026-12-31).
Run from the repo root: python3 -I test/v3/bag_scroll.py [items | sell] [seeds]
"""
import random
import sys
sys.path[:0] = ['test', 'test/v3', 'tools']
import numpy as np  # noqa: E402
import menu_all as M  # noqa: E402

ALL = [i for i in range(1, 0x155) if i not in (0x60, 0xFE, 0xFF, 0x100) and not 0xFC <= i < 0x10C]
MAXROW = 24
BAD, PAGES = [], [0]


def fill(ids, num, first=0):
    b = b''.join(bytes((x & 255, n | (x >> 8) << 7)) for x, n in zip(ids[first:], num[first:]))
    M.e.poke(0x1440, b[:96].ljust(96, b'\0'))


def page(box):
    """the rows, without the hand (it may wait or blink) and the arrows"""
    a = np.array(M.picture().convert('RGB')).astype(int)
    return a[box[1]:box[3], box[0]:box[2]]


def items(ids, num, first=0):
    M.menu()
    fill(ids, num, first)
    M.into(0)


def sell(ids, num, first=0):
    M.e.load_state(M.OUT + 'bag_sell.state')
    M.e.run(2)
    fill(ids, num, first)
    M.press('right')
    M.press('a', 1, 60)


#        opens, its first row shown, rows, the rows on the screen
KINDS = {'items': (items, 0x1B1A, 9, (26, 36, 244, 175)), 'sell': (sell, 0x1B58, 7, (26, 60, 244, 174))}


def check(kind, seed):
    opens, at, rows, box = KINDS[kind]
    rnd = random.Random(seed)
    ids = rnd.sample(ALL, 48)
    num = [rnd.choice((1, 9, 42, 99)) for _ in ids]
    top = lambda: M.e.wram()[at]  # noqa: E731
    opens(ids, num)
    seen, last = {}, None
    for way in ('down', 'up'):
        for _ in range(MAXROW + rows):
            M.press(way, 1, 10)
            if top() != last:
                last = top()
                M.e.run(16)
                seen[way, last] = page(box)
        M.e.run(10)
    tops = sorted({t for _, t in seen})
    n = 0
    fresh = {}
    for t in tops:
        opens(ids, num, 2 * t)
        M.e.run(30)
        fresh[t] = page(box)
    for (way, t), p in seen.items():
        PAGES[0] += 1
        d = (abs(p - fresh[t]).max(-1) > 40)
        for x in (26, 138):                                  # (the hand stands before one of the two columns)
            d[:, max(0, x - 26 - 8):x - 26 + 10] = False
        if d.sum() > 0:
            n += 1
            ys, xs = np.nonzero(d)
            BAD.append((kind, seed, way, t))
            if n < 4:
                print('BAD %s, seed %d, %s to row %d: %d dots, x %d-%d y %d-%d' % (kind, seed, way, t, d.sum(), xs.min() + box[0], xs.max() + box[0], ys.min() + box[1], ys.max() + box[1]), flush=True)
                if '-sheet' in sys.argv:
                    from PIL import Image
                    Image.fromarray(np.hstack([p, fresh[t]]).astype(np.uint8)).save(M.OUT + 'bag_%s_%d_%s%d.png' % (kind, seed, way, t))
    print('%s, seed %d: rows %s, %d pages, %d different' % (kind, seed, [tops[0], tops[-1]], len(seen), n), flush=True)
    return tops


which = [a for a in sys.argv[1:] if a in KINDS] or list(KINDS)
seeds = [int(a) for a in sys.argv[1:] if a.isdigit()] or [1, 2, 3]
M.field()
if 'sell' in which:
    M.boot('fe2a080a00ed00ff', 1340)
    for f in range(900):
        M.party()
        M.bag(range(1, 45))
        M.e.run()
        W = M.e.wram()
        if W[0x1B75] == 5 and W[0x1B59] and W[0x188] == 0x0F and f > 60:
            break
    M.e.run(6)
    M.e.save_state(M.OUT + 'bag_sell.state')
for k in which:
    if k == 'items':
        M.field()
    elif 'items' in which:
        M.e = M.Retro(M.CORES['.sfc'], M.OUT + 'ma.sfc', 'build/test/v3')
    for s in seeds:
        t = check(k, s)
        if t[0] != 0 or t[-1] != MAXROW - KINDS[k][2]:
            BAD.append((k, s, 'rows'))
            print('BAD %s: rows %s' % (k, t))
print('%d pages, %d wrong -> %s' % (PAGES[0], len(BAD), 'ok' if not BAD else 'FAIL'))
sys.exit(bool(BAD))
