"""Fabul: the way to the castle, the king, the siege floor by floor, Kain and
Golbez, Rosa taken; every frame checked (test/v3/play_lib.py). Goes on from
hobs_play.py's last state (same ROM), or from a later stage's.
Run from the repo root: python3 -I test/v3/fabul_play.py [rom [stage]]
"""
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'test/v3')
from play_lib import Player  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
FROM = sys.argv[2] if len(sys.argv) > 2 else 'over'
p = Player('fabul' if FROM == 'over' else 'fabul_' + FROM, ROM)
if not p.load(FROM):
    sys.exit('run test/v3/hobs_play.py first')
e = p.e


def party():
    W = e.wram()
    return [W[0x1000 + 64 * k] & 0x3F for k in range(5)]


def siege():
    p.go(0x49, [(8, 12)])
    p.idle(9000)


# stage: what to do from there, then (world, map or None) it must end in
STAGES = [
    ('over', lambda: p.world(214, 57), (3, 0x26)),
    ('fabul', lambda: p.go(0x26, [(15, 14)]), (3, 0x47)),
    ('fabul2', lambda: p.go(0x47, [(11, 3)]), (3, 0x48)),
    ('fabul3', lambda: p.go(0x48, [(4, 0)]), (3, 0x49)),
    ('king', siege, (3, None)),
]
names = [s[0] for s in STAGES] + ['lost']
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
