"""The Tower of Babil from below: the dwarves' way out, the tanks at the
tower's foot, its eight floors, Dr. Lugae, the cannon room and Yang, the
bridge, the Enterprise and Cid; every frame checked (test/v3/play_lib.py).
Goes on from underworld_play.py's last state (same ROM), or from a later
stage's.
Run from the repo root: python3 -I test/v3/babil_play.py [rom [stage [last]]]
"""
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'test/v3')
from play_lib import Player  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
FROM = sys.argv[2] if len(sys.argv) > 2 else 'rydia'
LAST = sys.argv[3] if len(sys.argv) > 3 else None
LUGAE_KEY = 0xFA
p = Player('babil' if FROM == 'rydia' else 'babil_' + FROM, ROM)
if not p.load(FROM):
    sys.exit('run test/v3/underworld_play.py first')
e = p.e


def party():
    W = e.wram()
    return [W[0x1000 + 64 * k] & 0x3F for k in range(5)]


def rooms(*way):
    for m, x, y in way:
        p.go(m, [(x, y)])


def base():
    """the dwarf who lets the king's guests down, the passage, their base"""
    rooms((0x109, 10, 15), (0x108, 1, 6), (0x111, 16, 3), (0x10A, 14, 4))
    p.talk('left', 9000)
    e.press('up', 20)
    e.run(60)
    rooms((0x10A, 11, 0), (0x10B, 2, 27), (0x10F, 3, 14))


def foot():
    """the tanks and the tower fire at each other on the way"""
    for x, y in ((55, 20), (54, 17), (51, 16), (48, 15)):
        p.world(x, y)
    p.idle(20000)


def lugae():
    p.go(0x128, [(16, 21), (16, 20)])
    p.idle(40000)
    if not p.shifts:
        p.note('route', 'lugae', 'Dr. Lugae has not changed')


def key():
    """the locked door: A, the item window, the doctor's key"""
    rooms((0x125, 16, 9))
    e.press('up', 2)
    e.run(12)
    e.press('a', 4)
    e.run(70)
    e.press('a', 4)
    e.run(70)
    W = e.wram()
    i = [W[0x712 + 2 * k] for k in range(48)].index(LUGAE_KEY)
    for b in ['right'] * (i % 2) + ['down'] * (i // 2):
        e.press(b, 4)
        e.run(14)
    e.press('a', 4)
    e.run(60)
    p.idle(9000)
    e.press('up', 20)
    e.run(100)
    p.idle()


def cannon():
    p.go(0x12D, [(5, 10)])
    p.idle(40000)
    if 13 in party():
        p.note('route', 'cannon', 'Yang is still with them')


def bridge():
    p.go(0x121, [(15, 21), (15, 20)])
    p.idle(60000)


# stage: what to do from there, then (world, map or None) it must end in
STAGES = [
    ('rydia', base, (1, None)),
    ('babil_out', foot, (3, 0x121)),
    ('babil', lambda: rooms((0x121, 15, 4), (0x122, 16, 13), (0x123, 12, 19)), (3, 0x124)),
    ('babil4', lambda: rooms((0x124, 3, 8), (0x125, 25, 5)), (3, 0x126)),
    ('babil6', lambda: rooms((0x126, 14, 4), (0x127, 29, 16)), (3, 0x128)),
    ('babil8', lugae, (3, 0x128)),
    ('lugae', lambda: [p.leave(m) for m in (0x128, 0x127, 0x126)], (3, 0x125)),
    ('babil5', key, (3, 0x12D)),
    ('key', cannon, (3, 0x125)),
    ('cannon', lambda: rooms((0x125, 3, 8), (0x124, 12, 19), (0x123, 16, 13), (0x122, 15, 4)), (3, 0x121)),
    ('babil1', bridge, (0, None)),                          # to Agart, by the Enterprise
]
names = [s[0] for s in STAGES] + ['agart2']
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
