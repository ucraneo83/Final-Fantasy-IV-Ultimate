"""Mysidia and Mt. Ordeals: the Elder, Palom and Porom, the fire, Tellah,
Scarmiglione twice, the mirror, the paladin; every frame checked
(test/v3/play_lib.py). Goes on from ship_play.py's last state (same ROM), or
from a later stage's.
Run from the repo root: python3 -I test/v3/ordeals_play.py [rom [stage]]
"""
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'test/v3')
from play_lib import Player  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
FROM = sys.argv[2] if len(sys.argv) > 2 else 'mysidia'
p = Player('ordeals' if FROM == 'mysidia' else 'ordeals_' + FROM, ROM)
if not p.load(FROM):
    sys.exit('run test/v3/ship_play.py first')
e = p.e


def party():
    W = e.wram()
    return [W[0x1000 + 64 * k] & 0x3F for k in range(5)]


def elder():
    p.go(0x16, [(14, 6)])
    p.talk('up', 4000)
    p.idle(3000)


def at(m, x, y, limit=5000):
    """a step on a cell with an event, and the event"""
    p.go(m, [(x, y)])
    p.idle(limit)


class Still:
    """nobody acts: the dark knight says his lines and goes"""
    plan = None

    def active(self, W):
        return p.fighting(W)

    def tick(self):
        e.run(6)
        return True


def mirror():
    def alive(W):
        for m in range(5):
            b = 0x2000 + 0x80 * m
            if W[b + 9] | W[b + 10]:
                e.poke(b + 7, (9999).to_bytes(2, 'little') * 2)
    p.w.battler, p.w.help_battle = Still(), alive
    at(0x87, 6, 10, 9000)
    if party()[0] != 11:
        p.note('route', 'mirror', 'Cecil is no paladin')


# stage: what to do from there, then (world, map or None) it must end in
STAGES = [
    ('mysidia', lambda: p.go(0x03, [(16, 8)]), (3, 0x16)),
    ('elder', elder, (3, 0x16)),
    ('twins', lambda: p.go(0x16, [(14, 12)]), (3, 0x03)),
    ('mysidia2', lambda: p.go(0x03, [(16, 31)]), (0, None)),
    ('plain', lambda: p.world(218, 199), (3, 0x84)),
    ('fire', lambda: at(0x84, 11, 28), (3, 0x84)),
    ('ordeals', lambda: p.go(0x84, [(19, 9)]), (3, 0x85)),
    ('tellah2', lambda: at(0x85, 18, 12), (3, 0x85)),
    ('ordeals2', lambda: p.go(0x85, [(21, 7)]), (3, 0x86)),
    ('ordeals3', lambda: p.go(0x86, [(11, 7)]), (3, 0x87)),
    ('top', lambda: at(0x87, 14, 10), (3, 0x87)),                # Scarmiglione
    ('bridge', lambda: at(0x87, 9, 10), (3, 0x87)),              # and again
    ('mirror', mirror, (3, 0x87)),                               # the dark knight, the paladin
]
names = [s[0] for s in STAGES] + ['paladin']
p.idle()
try:
    for k in range(names.index(FROM), len(STAGES)):
        tag, act, (world, m) = STAGES[k]
        act()
        W = e.wram()
        print('%s done: %s, party %s, frame %d' % (tag, p.where(), party(), p.n), flush=True)
        if (world is not None and W[0x1700] != world) or (m is not None and p.w.pos()[0] != m):
            p.note('route', tag, 'stage %s ended elsewhere' % tag)
            break
        p.save(names[k + 1])
finally:
    p.flush()
p.done()
