"""From the siege of Fabul to Mysidia: the king's council, the night, the ship,
Leviathan, Cecil alone on the shore, Mysidia's door; every frame checked
(test/v3/play_lib.py). Goes on from fabul_play.py's last state (same ROM), or
from a later stage's.
Run from the repo root: python3 -I test/v3/ship_play.py [rom [stage]]
"""
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'test/v3')
from play_lib import Player  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
FROM = sys.argv[2] if len(sys.argv) > 2 else 'lost'
p = Player('ship' if FROM == 'lost' else 'ship_' + FROM, ROM)
if not p.load(FROM):
    sys.exit('run test/v3/fabul_play.py first')
e = p.e


def party():
    W = e.wram()
    return [W[0x1000 + 64 * k] & 0x3F for k in range(5)]


def council():
    p.go(0x4C, [(17, 5)])
    p.idle(4000)


def voyage():
    """the harbour, the ship, Leviathan, the shore"""
    p.world(220, 56)
    e.press('right', 20)                                     # (once: the ship ends on another shore)
    p.idle(9000)


# stage: what to do from there, then (world, map or None) it must end in
STAGES = [
    ('lost', lambda: p.go(0x4A, [(11, 26)]), (3, 0x49)),
    ('siege2', lambda: p.go(0x49, [(8, 14)]), (3, 0x48)),
    ('siege3', lambda: p.go(0x48, [(4, 9)]), (3, 0x47)),
    ('siege4', lambda: p.go(0x47, [(5, 7)]), (3, 0x4C)),
    ('council', council, (3, 0x4F)),
    ('night', lambda: p.go(0x4F, [(1, 6)]), (3, 0x4E)),
    ('tower', lambda: p.go(0x4E, [(1, 6)]), (3, 0x4D)),
    ('tower2', lambda: p.go(0x4D, [(2, 10)]), (3, 0x26)),
    ('roof', lambda: p.go(0x26, [(15, 10)]), (3, 0x48)),
    ('stairs', lambda: p.go(0x48, [(4, 9)]), (3, 0x47)),
    ('hall4', lambda: p.go(0x47, [(11, 15)]), (3, 0x26)),
    ('gate', lambda: p.go(0x26, [(15, 31)]), (0, None)),
    ('harbour', voyage, (0, None)),
    ('shore', lambda: p.world(154, 199), (3, 0x03)),
]
names = [s[0] for s in STAGES] + ['mysidia']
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
