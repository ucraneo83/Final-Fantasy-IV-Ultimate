"""From the castle to Kaipo: Mist's cave, its dragon, the village, Titan, the
desert, Kaipo's inn; every frame checked (test/v3/play_lib.py). Goes on from
opening_play.py's last state (same ROM), or from a later stage's.
Run from the repo root: python3 -I test/v3/mist_play.py [rom [stage]]
(stage: morning, cave, cave_end, mist, titan, kaipo)
"""
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'test/v3')
from play_lib import Player  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
FROM = sys.argv[2] if len(sys.argv) > 2 else 'morning'
p = Player('mist' if FROM == 'morning' else 'mist_' + FROM, ROM)
if not p.load(FROM):
    sys.exit('run test/v3/opening_play.py first')
e = p.e


def party():
    W = e.wram()
    return [W[0x1000 + 64 * k] & 0x3F for k in range(5)]


def kaipo_inn():
    p.go(0x02, [(14, 17)])                                   # the night, the soldiers
    for _ in range(3):
        p.idle(3000)
        e.run(300)


def castle():
    p.go(0x24, [(15, 31)])
    p.world(76, 132)


# stage: what to do from there, then (world, map or None) it must end in
STAGES = [
    ('morning', castle, (3, 0x6C)),                          # Mist's cave
    ('cave', lambda: p.go(0x6C, [(13, 11), (24, 4), (27, 11), (27, 5), (27, 2)]), (0, None)),
    ('cave_end', lambda: p.world(96, 119), (3, 0x01)),
    ('mist', lambda: p.go(0x01, [(8, 16)]), (0, None)),      # the ring, Rydia, Titan
    ('titan', lambda: p.world(125, 104), (3, 0x02)),
    ('kaipo', kaipo_inn, (3, None)),
]
names = [s[0] for s in STAGES] + ['kaipo_inn']
p.idle()
try:
    for k in range(names.index(FROM), len(STAGES)):
        tag, act, (world, m) = STAGES[k]
        act()
        W = e.wram()
        print('%s done: %s, party %s' % (tag, p.where(), party()), flush=True)
        if W[0x1700] != world or (m is not None and p.w.pos()[0] != m):
            p.note('route', tag, 'stage %s ended elsewhere' % tag)
            break
        p.save(names[k + 1])
finally:
    p.flush()
p.done()
