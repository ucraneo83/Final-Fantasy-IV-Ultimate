"""Mysidia's legend and the Lunar Whale, the flight, the moon's caves to the
Crystal Palace, FuSoYa, home to the Giant of Babil: its floors, the four Lords
and the CPU (their own moves for a while before the test helps), the escape,
Kain, back to the moon; every frame checked (test/v3/play_lib.py), and that
each boss is the one its event names. Until 2026-12-24 the Lords were Lunar
Asura (a menu's text over the "battle 512 + n" flag: menu_boss.py) and the CPU
left red squiggles. Goes on from sealed_play.py's last state (same ROM), or
from a later stage's.
Run from the repo root: python3 -I test/v3/giant_play.py [rom [stage [last]]]
"""
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'test/v3')
import walk  # noqa: E402
from play_lib import Player  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
FROM = sys.argv[2] if len(sys.argv) > 2 else 'surface'
LAST = sys.argv[3] if len(sys.argv) > 3 else None
p = Player('giant' if FROM == 'surface' else 'giant_' + FROM, ROM)
if not p.load(FROM):
    sys.exit('run test/v3/sealed_play.py first')
e = p.e


def party():
    W = e.wram()
    return [W[0x1000 + 64 * k] & 0x3F for k in range(5)]


def people():
    W = e.wram()
    w = W[0x1CBA2] or 32
    return [(i % w, i // w) for i in range(64 * w) if 0x80 <= W[0x14C00 + i] < 0xFF]


def down(*way):
    """through these cells; a door that is a monster first"""
    for m, x, y in way:
        if p.w.pos()[0] != m:
            p.note('route', 'down%x' % m, 'not on $%03x' % m)
            return
        if (x, y) in people():
            p.go(m, [(x, y + 1)])
            p.talk('up', 30000)
        p.go(m, [(x, y)])
        p.idle(9000)


def back(*way):
    """out the way one came: the cell that leads to the map before (flag $10)
    nearest to x, y; then on that map"""
    for m, x, y, to in way:
        W = e.wram()
        out = [(abs(a - x) + abs(b - y), a, b) for b in range(33) for a in range(W[0x1CBA2] or 32)
               if W[walk.LAYOUT + b * 256 + a] and
               W[walk.PROP + 2 * W[walk.LAYOUT + b * 256 + a] + 1] & 0x10 and p.w.path(a, b)]
        if p.w.pos()[0] != m or not out:
            p.note('route', 'back%x' % m, 'no way back from $%03x' % m)
            return
        p.go(m, [min(out)[1:]])
        p.idle(60000)
        if p.w.pos()[0] != to and to is not None:
            p.note('route', 'back%x' % m, '$%03x leads back to $%03x, not $%03x' % (m, p.w.pos()[0], to))
            return


def legend():
    p.fly(154, 200)
    p.world(154, 199)
    p.idle(9000)
    p.go(3, [(16, 8)])                                       # the elder, the verse, the whale
    p.idle(60000)


def whale(to=None):
    """on foot to the whale and in; to: at its big crystal, to the other world"""
    W = e.wram()
    if W[0x1700] != 3:
        p.world(W[0x1725], W[0x1726])
        e.press('a', 4)
        e.run(300)
        p.idle(9000)
    if to is not None:
        p.go(0x12F, [(7, 11)])
        p.talk('up', 30000)
        e.run(600)
        p.idle(60000)
        if e.wram()[0x1700] not in (to, 3):
            p.note('route', 'flight', 'not on world %d' % to)


def caves():
    p.fly(18, 20)
    p.idle(3000)
    back((0x12F, 3, 14, None))
    p.world(18, 20)
    p.idle(3000)
    down((0x163, 19, 4))
    p.world(41, 24)
    p.idle(3000)
    down((0x164, 9, 26))


def fusoya():
    p.world(28, 25)
    p.idle(3000)
    p.go(0x160, [(16, 21)])
    p.idle(60000)
    if 19 not in party():
        p.note('route', 'fusoya', 'FuSoYa has not joined')
    back((0x160, 16, 29, None))
    p.world(40, 28)
    p.idle(3000)


def home():
    down((0x164, 21, 5))
    p.world(18, 14)
    p.idle(3000)
    down((0x163, 12, 31))
    whale()


def boss(m, x, y, want, frames):
    """the event at x, y: its fight's number, and some of its own moves"""
    seen, p.w.assist, n0, check = [], False, p.n, p.check

    def late():
        check()
        W = e.wram()
        f = W[0x1800] | W[0x1801] << 8
        if p.fighting(W) and f not in seen:
            seen.append(f)
        p.w.assist = p.w.assist or p.n > n0 + frames
    p.check = late
    p.go(m, [(x, y)])
    p.idle(60000)
    p.check, p.w.assist = check, True
    if want not in seen:
        p.note('route', 'boss%x' % want, 'the fight was %s, not $%03x' % (['$%03x' % f for f in seen], want))


def lords():
    p.go(0xBC, [(15, 17)])
    boss(0xBC, 15, 15, 0x0DC, 5200)


def cpu():
    down((0xBC, 15, 4))
    boss(0xBD, 9, 13, 0x0DD, 4200)
    if 20 not in party():
        p.note('route', 'kain', 'Kain is not back')


# stage: what to do from there, then (world, map or None) it must end in
STAGES = [
    ('surface', legend, (0, None)),
    ('giant1', lambda: whale(2), (2, None)),
    ('giant2', caves, (2, None)),
    ('giant3', fusoya, (3, 0x164)),
    ('giant4', home, (3, 0x12F)),
    ('giant5', lambda: whale(0), (3, 0xB5)),
    ('giant6', lambda: down((0xB5, 9, 7), (0xB6, 7, 7), (0xB7, 18, 9), (0xB9, 3, 4), (0xBA, 21, 4)), (3, 0xBC)),
    ('giant7', lords, (3, 0xBC)),
    ('giant8', cpu, (2, None)),
]
names = [s[0] for s in STAGES] + ['zemus']
p.idle()
try:
    for k in range(names.index(FROM), len(STAGES)):
        tag, act, (world, m) = STAGES[k]
        act()
        W = e.wram()
        print('%s done: %s, party %s, frame %d' % (tag, p.where(), party(), p.n), flush=True)
        if W[0x1700] != world or (m is not None and p.w.pos()[0] != m):
            p.note('route', tag, 'stage %s ended elsewhere' % tag)
            break
        p.save(names[k + 1])
        if tag == LAST:
            break
finally:
    p.flush()
p.done()
