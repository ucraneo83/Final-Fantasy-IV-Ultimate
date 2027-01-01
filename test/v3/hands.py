"""The pointing hand on the menu screens, as on Advance (measured there 2026-12-31): 16 dots left of what it points at
and level with the letters' top; where a person is chosen, 8 below the top of the face. A hand that waits blinks 2
frames on, 2 off; 3 and 3 in Config, at the Fat Chocobo and Namingway's letters; in a shop none blinks. Until w76 the
hands stood a dot too low or too high, up to 4 too far left, and the shop's blinked (seen by the user).
Run from the repo root: python3 -I test/v3/hands.py [a | b]   (half of the screens)
"""
import sys
sys.path[:0] = ['test', 'test/v3', 'tools']
import numpy as np  # noqa: E402
import menu_all as M  # noqa: E402

BAD, N, HAND = [], [0], []
P = M.press


def pic():
    return np.array(M.picture().convert('RGB')).astype(int)


def learn():
    """the hand's picture: from the main menu, where sprite $0300 is the one: the dots that change as it goes down"""
    W, a = M.e.wram(), pic()
    x, y = W[0x300], W[0x301]
    P('down', 1, 16)
    b = pic()
    P('up', 1, 16)
    t = a[y:y + 13, x:x + 16]
    HAND[:] = [t, abs(t - b[y:y + 13, x:x + 16]).max(-1) > 24]


def there(a, x, y):
    t, m = HAND
    return bool((abs(a[y:y + 13, x:x + 16] - t).max(-1) < 26)[m].all())


def find(a):
    t, m = HAND
    h, w = a.shape[:2]
    ok, dots = np.ones((h - 15, w - 15), bool), list(zip(*np.nonzero(m)))
    for y, x in dots[::9]:
        ok &= (abs(a[y:y + h - 15, x:x + w - 15] - t[y, x]).max(-1) < 26)
    return sorted((int(x), int(y)) for y, x in zip(*np.nonzero(ok)) if there(a, x, y))


def points(a, x, y):
    """from the hand to the letters right of it: dots to the left edge, to the top"""
    for lim in (190, 110):
        b = (a.min(-1) > lim) & (a.max(-1) - a.min(-1) < 50)
        b[:, :x + 15] = False
        c = np.nonzero(b[max(0, y - 2):y + 9, :x + 56].any(0))[0]
        if len(c):
            col = b[max(0, y - 3):y + 12, c[0]:c[0] + 6].any(1)
            return int(c[0]) - x, int(np.nonzero(col)[0][0]) + max(0, y - 3) - y
    return None


def see(tag, want, at=(15, 18)):
    """these hands and no other; each points at letters or an icon (their own edge: 0-2 dots in)"""
    got = set()
    for _ in range(6):
        M.e.run()
        a = pic()
        got |= set(find(a))
    p = [points(a, *h) for h in want] if at else []
    N[0] += 1
    if got != set(want) or any(q is None or not at[0] <= q[0] <= at[1] or abs(q[1]) > 1 for q in p):
        BAD.append(tag)
        print('BAD %s: hands %s, wanted %s, at %s' % (tag, sorted(got), want, p), flush=True)


def blink(tag, hand, on):
    """frames on and off: on = 0: always there"""
    s = ''
    for _ in range(26):
        M.e.run()
        s += '#' if there(pic(), *hand) else '.'
    runs = [len(r) for r in s.replace('#.', '# .').replace('.#', '. #').split()][1:-1]
    N[0] += 1
    if (on == 0 and '.' in s) or (on and (not runs or set(runs) != {on})):
        BAD.append(tag)
        print('BAD %s: %s' % (tag, s), flush=True)


def half_a():
    M.field()
    M.bag([0xCE, 0xCF, 1, 0x61, 0x6D, 0xD0])
    M.e.save_state(M.OUT + 'ma.state')
    P('x', 1, 90)
    learn()
    for r in range(9):
        see('main %d' % r, [(168, 7 + 16 * r)])
        P('down', 1, 16)
    go(0)
    see('items', [(16, 7), (8, 39)])
    blink('items, the bar', (16, 7), 2)
    P('right')
    see('items, right', [(16, 7), (120, 39)])
    P('a')
    P('a', 1, 60)
    M.menu()
    P('x', 1, 90)
    P('down')
    P('a', 1, 70)
    see('whom', [(2, 24), (168, 23)], None)
    blink('whom, the command', (168, 23), 2)
    P('a', 1, 90)
    see('magic', [(8, 15)])
    go(2, 0)
    see('equipment', [(16, 7)])
    P('a')
    see('equipment, hand', [(16, 7), (72, 31)])
    go(4)
    P('a')
    P('down')
    see('order', [(2, 64), (4, 28), (168, 71)], None)
    go(6)
    for r in range(7):
        see('config %d' % r, [(8, 55 + 16 * r)])
        P('down')
    P('a', 1, 40)
    see('config, a value', [(8, 55), (104, 55)])
    blink('config, the row', (8, 55), 3)


def go(row, who=None):
    M.menu()
    M.into(row, who)


def half_b():
    M.field()
    P('x', 1, 90)
    learn()
    M.boot('fe2a080a00ed00ff', 1340)
    for f in range(900):
        M.party()
        M.bag(range(1, 45))
        M.e.run()
        W = M.e.wram()
        if W[0x1B75] == 5 and W[0x1B59] and W[0x188] == 0x0F and f > 60:
            break
    M.e.run(6)
    see('shop', [(16, 31)])
    P('a', 1, 80)
    see('shop, buy', [(16, 31), (16, 63)])
    blink('shop: Buy waits', (16, 31), 0)
    P('b')
    P('right')
    P('a', 1, 80)
    see('shop, sell', [(88, 31), (8, 63)])
    P('a', 1, 50)
    see('shop, how many', [(88, 31), (8, 63), (16, 111)], None)
    for q in ((88, 31), (8, 63)):
        blink('shop, how many: %s' % (q,), q, 0)
    M.boot('fe2a080a00d4ff', 1340)
    for f in range(500):
        M.party()
        M.bag(range(0x10C, 0x13C))
        M.e.run()
    see('fat chocobo', [(8, 63)])
    P('a', 1, 50)
    see('fat chocobo, list', [(8, 63), (8, 111)], None)
    blink('fat chocobo, the bar', (8, 63), 3)


if __name__ == '__main__':
    for q in sys.argv[1:] or 'ab':
        {'a': half_a, 'b': half_b}[q]()
    print('%d looks at the hands, %d wrong -> %s' % (N[0], len(BAD), 'ok' if not BAD and N[0] else 'FAIL'))
    sys.exit(bool(BAD))
