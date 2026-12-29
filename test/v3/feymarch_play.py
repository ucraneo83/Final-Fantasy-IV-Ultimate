"""The land of the summons: home from the moon by the whale, down the hole by
the Falcon, the cave, every chest of it, the houses, Asura and Leviathan and
that Rydia has both after, and the way out; every frame checked
(test/v3/play_lib.py). Goes on from giant_play.py's last state.
Run from the repo root: python3 -I test/v3/feymarch_play.py [rom [stage [last]]]
"""
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'test/v3')
from play_lib import Player  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
FROM = sys.argv[2] if len(sys.argv) > 2 else 'zemus'
LAST = sys.argv[3] if len(sys.argv) > 3 else None
p = Player('fey' if FROM == 'zemus' else 'fey_' + FROM, ROM)
if not p.load(FROM):
    sys.exit('run test/v3/giant_play.py first')
e = p.e


TAIL = (0x13A, 20, 8)            # behind the house over the way into the town: from its door, coming back


def home():
    p.whale(0)
    p.fly(155, 200)
    p.leave(0x12F)
    p.aboard(5)


def there():
    p.hole(True)
    p.enter(27, 86, 0x136)


def cave():
    for c in p.explore((0x136, 0x137, 0x138, 0x13A), 0x13C):
        if c != TAIL:
            p.note('chest', c, 'no way to the chest %03x %d,%d' % c)


def houses():
    for x, y, m in ((8, 20, 0x141), (19, 24, 0x142), (22, 5, 0x143), (11, 5, 0x13D)):
        p.way((0x13C, x, y))
        if p.w.pos()[0] != m:
            p.note('route', 'house%x' % m, 'the door %d,%d leads to %s' % (x, y, p.where()))
            return
        if m == 0x13D:
            p.chests()
        p.leave(m)
        p.idle(3000)


def throne():
    p.way((0x13C, 12, 12), (0x13E, 1, 8), (0x13F, 2, 5))
    for x, who in ((7, 'Asura'), (6, 'Leviathan')):
        a = p.summons()
        p.go(0x140, [(x, 6)])
        p.need('a fight with ' + who, p.duel(lambda: p.talk('up', 60000)))
        p.need('Rydia calls ' + who, p.summons() != a)


def out():
    for m in (0x140, 0x13F, 0x13E, 0x13C):
        p.leave(m)
        p.idle(3000)
    p.chests(skip=[c[:2] for c in p.chest_list(0x13A) if c[:2] != TAIL[1:]])
    p.go(0x13A, [(14, 4)])                                   # (it is the only way from there)
    p.leave(0x13C)
    p.way((0x13A, 19, 15))
    p.w.never = {(16, 21)}                                   # (the way back; below it the one up to the lava)
    p.chests()
    p.way((0x13B, 16, 24))
    p.w.never = ()
    p.need('the Rat Tail', p.bag().get(0xF6))
    p.aboard(5)


STAGES = [
    ('zemus', home, (0, None)),
    ('fey0', there, (3, 0x136)),
    ('fey1', cave, (3, 0x13C)),
    ('fey3', houses, (3, 0x13C)),
    ('fey4', throne, (3, 0x140)),
    ('fey5', out, (1, None)),
]
p.idle()
sys.exit(p.stages(STAGES, 'fey6', FROM, LAST))
