"""Bahamut's cave on the moon: every chest, the Behemoths on the way, the fight
and that Rydia calls him; the Hummingways next door; every frame checked
(test/v3/play_lib.py). Goes on from grotto_play.py's last state (aboard the
Falcon).
Run from the repo root: python3 -I test/v3/bahamut_play.py [rom [stage [last]]]
"""
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'test/v3')
from play_lib import Player  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
FROM = sys.argv[2] if len(sys.argv) > 2 else 'grotto5'
LAST = sys.argv[3] if len(sys.argv) > 3 else None
p = Player('baha' if FROM == 'grotto5' else 'baha_' + FROM, ROM)
if not p.load(FROM):
    sys.exit('run test/v3/grotto_play.py first')
e = p.e


def moon():
    W = e.wram()
    p.fly(W[0x1725], W[0x1726])
    p.whale(2)


def cave():
    p.fly(61, 23)
    p.leave(0x12F)
    p.world(61, 23)
    p.idle(3000)
    for c in p.explore((0x15A, 0x15B), 0x15C):
        p.note('chest', c, 'no way to the chest %03x %d,%d' % c)


def bahamut():
    p.way((0x15C, 8, 14))
    a = p.summons()
    p.need('a fight with Bahamut', p.duel(lambda: p.talk('up', 60000)))
    p.need('Rydia calls Bahamut', p.summons() != a)
    p.need('the Behemoths were met', p.switch(0x50) and p.switch(0x51) and p.switch(0x52))
    for m in (0x15C, 0x15B, 0x15A):
        p.leave(m)
        p.idle(3000)


def humming():
    W = e.wram()
    p.world(W[0x1725], W[0x1726])                            # into the whale, and up at the helm
    e.press('a', 4)
    e.run(300)
    p.idle(9000)
    p.go(0x12F, [(7, 7)])
    p.talk('up', 9000)
    p.fly(33, 39)
    p.leave(0x12F)
    p.world(33, 39)
    p.idle(3000)
    p.need('the Hummingways at home', p.w.pos()[0] == 0x165)
    for k in range(4):
        p.w.answer = 'b' if k == 3 else 'a'                  # (Namingway: no new name)
        p.meet(0x165, (k,))
    p.w.answer = 'a'
    p.leave(0x165)


STAGES = [
    ('grotto5', moon, (2, None)),
    ('baha1', cave, (3, 0x15C)),
    ('baha2', bahamut, (2, None)),
    ('baha3', humming, (2, None)),
]
p.idle()
sys.exit(p.stages(STAGES, 'baha4', FROM, LAST))
