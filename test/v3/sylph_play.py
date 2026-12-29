"""The cave of the Sylphs: every door and chest of it, Yang in his bed, by the
Falcon to Fabul for his wife's frying pan, back to wake him, the Sylphs'
summon, and what his wife gives for it; every frame checked
(test/v3/play_lib.py). That is a quest for before the Giant of Babil (on from
sealed_play.py's last state): Yang gets up by himself for the Giant, and who
comes only then (`late`, on from feymarch_play.py's last state) is given the
summon at once.
Run from the repo root: python3 -I test/v3/sylph_play.py [rom [stage [last]]]
"""
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'test/v3')
from play_lib import Player  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
FROM = sys.argv[2] if len(sys.argv) > 2 else 'surface'
LAST = sys.argv[3] if len(sys.argv) > 3 else None
p = Player('sylph' if FROM == 'surface' else 'sylph_' + FROM, ROM)
if not p.load('fey6' if FROM == 'late' else FROM):
    sys.exit('run test/v3/%s_play.py first' % ('feymarch' if FROM == 'late' else 'sealed'))
e = p.e
PAN, KNIFE = 0xF8, 0x3E
CAVE = (0x145, 0x146, 0x147)               # ($148, the treasure room, and the way there lead out of the cave only)

YANG = ((0x145, 16, 19), (0x146, 14, 25), (0x145, 7, 29), (0x146, 4, 8), (0x147, 21, 19))


def there():
    if e.wram()[0x1704] != 5:                                # (the state has them in the air)
        p.aboard(5)
    p.hole(True)
    p.enter(13, 14, 0x145)


def cave():
    for c in p.explore(CAVE, 0x149, off=((0x146, 28, 29),)):
        p.note('chest', c, 'no way to the chest %03x %d,%d' % c)


def yang(item=None):
    """at the foot of his bed"""
    p.go(0x149, [(1, 7)])
    if item:
        p.hand('up', item)
    else:
        p.talk('up', 1500)


def house():
    p.chests()
    yang()
    p.meet(0x149, (4,))                                      # the Sylph by his bed
    p.need('the Sylphs have told of Yang', p.switch(0x1A))
    p.way((0x149, 9, 4), (0x149, 27, 4))


def wife(back=False):
    p.enter(214, 58, 0x26)
    p.way((0x26, 15, 14), (0x47, 11, 3), (0x48, 4, 16), (0x26, 13, 7))
    if not back:
        p.chests()
    p.way((0x50, 9, 4), (0x51, 9, 4))
    if back:                                                 # (she would have her pan again)
        p.go(0x52, [(6, 5)])
        p.hand('up', PAN)
    p.meet(0x52, (0,))
    for m in (0x52, 0x51, 0x50):
        p.leave(m)
        p.idle(3000)
    p.way((0x26, 15, 10), (0x48, 4, 9), (0x47, 11, 15), (0x26, 15, 31))
    p.aboard(5)


def pan():
    p.aboard(5)
    p.hole(False)
    wife()
    p.need('Yang\'s wife gave her frying pan', p.bag().get(PAN))
    p.hole(True)
    p.enter(13, 14, 0x145)


def room():
    p.way((0x145, 16, 19), (0x146, 11, 15), (0x147, 19, 1), (0x146, 28, 29), (0x147, 19, 8))
    p.chests()
    p.way((0x148, 16, 6))
    p.world(13, 14)


def wake():
    p.way(*YANG)
    a = p.summons()
    yang(PAN)
    p.need('Yang is awake', p.switch(0x4E))
    for k in (4, 1, 2, 3):
        p.meet(0x149, (k,))
    p.need('the Sylphs come when called', p.summons() != a)
    p.way((0x149, 9, 4), (0x149, 27, 4))


def knife():
    p.aboard(5)
    p.hole(False)
    wife(True)
    p.need('and his wife the knife', p.bag().get(KNIFE))


def late():
    p.enter(13, 14, 0x145)
    p.way(*YANG)
    a = p.summons()
    p.meet(0x149, (4,))
    p.need('the Sylphs come when called', p.summons() != a)
    for k in (4, 1, 2, 3):
        p.meet(0x149, (k,))
    p.way((0x149, 9, 4), (0x149, 27, 4))


STAGES = [('late', late, (1, None))] if FROM == 'late' else [
    ('surface', there, (3, 0x145)),
    ('sylph1', cave, (3, 0x149)),
    ('sylph2', house, (1, None)),
    ('sylph3', pan, (3, 0x145)),
    ('sylph4', room, (3, 0x145)),
    ('sylph5', wake, (1, None)),
    ('sylph6', knife, (0, None)),
]
p.idle()
sys.exit(p.stages(STAGES, 'sylph_late' if FROM == 'late' else 'sylph7', FROM, LAST))
