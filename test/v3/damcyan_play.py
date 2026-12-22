"""From Kaipo's inn to Damcyan: Rosa's sickbed, the Underground Waterway with
Tellah, the camp, Octomammoth, the Red Wings over Damcyan, the ruin; every
frame checked (test/v3/play_lib.py). Goes on from mist_play.py's last state
(same ROM), or from a later stage's.
Run from the repo root: python3 -I test/v3/damcyan_play.py [rom [stage]]
"""
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'test/v3')
from play_lib import Player  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
FROM = sys.argv[2] if len(sys.argv) > 2 else 'kaipo_inn'
p = Player('damcyan' if FROM == 'kaipo_inn' else 'damcyan_' + FROM, ROM)
if not p.load(FROM):
    sys.exit('run test/v3/mist_play.py first')
e = p.e


def party():
    W = e.wram()
    return [W[0x1000 + 64 * k] & 0x3F for k in range(5)]


def rosa():
    p.go(0x10, [(20, 17)])
    p.go(0x02, [(28, 13)])
    p.go(0x12, [(4, 6)])


def leave():
    p.go(0x12, [(4, 18)])
    p.go(0x02, [(15, 31)])
    p.world(138, 83)


def tellah():
    for d, x in (('up', (7, 16)), ('left', (8, 15)), ('right', (6, 15)), ('down', (7, 14))):
        if p.w.path(*x) or p.w.pos()[1:] == x:
            p.go(0x6F, [x])
            p.talk(d, 3000)
            break
    p.save('tellah')
    p.go(0x6F, [(2, 2)])


# stage: what to do from there, then (world, map or None) it must end in
STAGES = [
    ('kaipo_inn', rosa, (3, 0x12)),
    ('rosa', leave, (3, 0x6F)),
    ('waterway', tellah, (3, 0x70)),
    ('water2', lambda: p.go(0x70, [(2, 17)]), (3, 0x54)),
    ('camp', lambda: p.go(0x54, [(4, 10), (4, 3), (4, 2)]), (3, 0x70)),
    ('water3', lambda: p.go(0x70, [(16, 7)]), (3, 0x71)),
    ('water4', lambda: p.go(0x71, [(6, 9)]), (3, 0x72)),
    ('water5', lambda: p.go(0x72, [(7, 10)]), (3, 0x73)),
    ('lake', lambda: p.go(0x73, [(24, 10), (24, 8)]), (0, None)),
    ('damcyan', lambda: p.world(134, 72), (3, 0x74)),        # Octomammoth's cave
    ('boss', lambda: p.go(0x74, [(16, 11)]), (3, 0x75)),
    ('falls', lambda: p.go(0x75, [(10, 11)]), (3, 0x76)),
    ('exit', lambda: p.go(0x76, [(16, 12), (16, 10)]), (0, None)),
    ('bombing', lambda: p.world(119, 62), (0, None)),        # the Red Wings over Damcyan
    ('ruin', lambda: p.world(119, 58), (3, 0x25)),
]
names = [s[0] for s in STAGES] + ['damcyan_in']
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
finally:
    p.flush()
p.done()
