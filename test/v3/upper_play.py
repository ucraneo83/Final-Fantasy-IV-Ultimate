"""The upper Tower of Babil: Edge's way in, the four floors, his parents,
Rubicante (his own moves for a while before the test helps), the crystal
room's trap, the wall with a dead event, the hangar and the Falcon; every
frame checked (test/v3/play_lib.py). Until 2026-12-23 the hangar's catwalk was
a wall and nobody could get to the Falcon. Goes on from eblan_play.py's last
state (same ROM), or from a later stage's.
Run from the repo root: python3 -I test/v3/upper_play.py [rom [stage [last]]]
"""
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'test/v3')
from play_lib import Player  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
FROM = sys.argv[2] if len(sys.argv) > 2 else 'edge'
LAST = sys.argv[3] if len(sys.argv) > 3 else None
p = Player('upper' if FROM == 'edge' else 'upper_' + FROM, ROM)
if not p.load(FROM):
    sys.exit('run test/v3/eblan_play.py first')
e = p.e


def party():
    W = e.wram()
    return [W[0x1000 + 64 * k] & 0x3F for k in range(5)]


def rooms(*way):
    for m, x, y in way:
        p.go(m, [(x, y)])


def way_in():
    rooms((0xCA, 22, 2), (0xA7, 28, 6), (0xA7, 21, 19), (0xA8, 7, 19))


def floors():
    rooms((0xA9, 13, 25), (0xAA, 3, 7), (0xA9, 24, 7), (0xAA, 20, 7))


def parents():
    """a scripted fight: it ends by itself. (The help stays on for the way there:
    on 2026-12-25 two Coeurls and two Lamias met on it left one alive.)"""
    check = p.check

    def there():
        check()
        p.w.assist = p.w.assist and p.w.pos() != (0xAC, 14, 20)
    p.check = there
    rooms((0xAC, 14, 20))
    p.idle(60000)
    p.check, p.w.assist = check, True


def rubicante():
    """without help he wins against the test's plain attacks: 7000 frames of
    his moves, then the help"""
    rooms((0xAC, 14, 17))
    p.w.assist, n0, check = False, p.n, p.check

    def late():
        check()
        p.w.assist = p.w.assist or p.n > n0 + 7000
    p.check = late
    p.talk('up', 60000)
    p.check, p.w.assist = check, True


def trap():
    rooms((0xAC, 14, 15), (0xAB, 16, 20))
    p.idle(30000)


def wall():
    """an event nobody reaches on the SNES (to Mysidia): the wall holds"""
    rooms((0x11D, 3, 8))
    e.press('up', 60)
    p.idle(9000)
    if p.w.pos() != (0x11D, 3, 8):
        p.note('route', 'wall', 'through the wall to %s' % p.where())


def falcon():
    rooms((0x11D, 2, 20), (0x11E, 10, 4), (0x11F, 9, 21))
    p.idle(40000)
    if e.wram()[0x1704] != 5:
        p.note('route', 'falcon', 'not aboard the Falcon')


# stage: what to do from there, then (world, map or None) it must end in
STAGES = [
    ('edge', way_in, (3, 0xA9)),
    ('upper1', floors, (3, 0xAC)),
    ('upper2', parents, (3, 0xAC)),
    ('upper3', rubicante, (3, 0xAC)),
    ('upper4', trap, (3, 0x11D)),
    ('upper5', wall, (3, 0x11D)),
    ('upper6', falcon, (1, None)),
]
names = [s[0] for s in STAGES] + ['falcon']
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
