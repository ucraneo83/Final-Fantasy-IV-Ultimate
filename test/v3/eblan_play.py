"""To Eblan: Baron for the Enterprise's hook (both gates' switches, the round
by the right tower, the engineers), the hovercraft hoisted and set down, over
the shoals to the cave, its people and shops, Rubicante and Edge; every frame
checked (test/v3/play_lib.py). Goes on from babil_play.py's last state (same
ROM), or from a later stage's.
Run from the repo root: python3 -I test/v3/eblan_play.py [rom [stage [last]]]
"""
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'test/v3')
from play_lib import Player  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
FROM = sys.argv[2] if len(sys.argv) > 2 else 'agart2'
LAST = sys.argv[3] if len(sys.argv) > 3 else None
p = Player('eblan' if FROM == 'agart2' else 'eblan_' + FROM, ROM)
if not p.load(FROM):
    sys.exit('run test/v3/babil_play.py first')
e = p.e


def party():
    W = e.wram()
    return [W[0x1000 + 64 * k] & 0x3F for k in range(5)]


def rooms(*way):
    for m, x, y in way:
        p.go(m, [(x, y)])


def baron():
    p.fly(102, 160)
    p.world(102, 156)
    rooms((0x24, 14, 29))
    p.talk('up', 9000)                                       # the gate's switch, then the inner door's
    rooms((0x24, 14, 18))
    p.talk('up', 9000)
    rooms((0x24, 15, 15), (0x2A, 16, 10), (0x24, 28, 14), (0x2E, 18, 12))


def engineers():
    rooms((0x24, 23, 20))
    p.talk('up', 40000)
    if not e.wram()[0x1280 + 0x36 // 8] >> 0x36 % 8 & 1:
        p.note('route', 'hook', 'no hook')


def carry():
    p.over(153, 50)
    e.press('a', 4)
    e.run(300)
    if not e.wram()[0x6D0]:
        p.note('route', 'hoist', 'the hovercraft is not on the hook')
    p.over(34, 229)
    e.press('a', 4)
    e.run(300)
    W = e.wram()
    if W[0x6D0] or (W[0x1719], W[0x171A]) != (34, 229):
        p.note('route', 'drop', 'the hovercraft is not set down')
    p.fly(36, 229)


def cave():
    p.aboard(3)
    p.hover(24, 232)
    p.world(24, 231)


def town():
    """its people, the inn, the shop, the sick"""
    rooms((0xC7, 3, 30), (0xC8, 22, 9))
    p.leave(0xCB)
    rooms((0xC8, 17, 7))
    p.leave(0xCC)
    rooms((0xC8, 4, 12))
    p.leave(0xCE)
    rooms((0xC8, 9, 3))


def edge():
    """as the game has it: with the player's help Edge would win"""
    p.w.assist = False
    rooms((0xCA, 24, 8))
    p.idle(60000)
    p.w.assist = True
    if 18 not in party():
        p.note('route', 'edge', 'Edge has not joined')


# stage: what to do from there, then (world, map or None) it must end in
STAGES = [
    ('agart2', baron, (3, 0x24)),
    ('yard2', engineers, (0, None)),
    ('hook', carry, (0, None)),
    ('eblan0', cave, (3, 0xC7)),
    ('eblan1', town, (3, 0xC9)),
    ('eblan3', lambda: rooms((0xC9, 6, 8), (0xCA, 11, 27), (0xC9, 25, 3)), (3, 0xCA)),
    ('eblan5', edge, (3, 0xCA)),
]
names = [s[0] for s in STAGES] + ['edge']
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
