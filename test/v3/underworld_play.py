"""Down to the underworld: Baron castle's yard, Agart, the Magma Rock in the
well, the eruption, the way down, the tanks and the Red Wings, the Dwarf
Castle, King Giott, the dolls, Golbez and Rydia; every frame checked
(test/v3/play_lib.py). Goes on from zot_play.py's last state (same ROM), or
from a later stage's.
Run from the repo root: python3 -I test/v3/underworld_play.py [rom [stage]]
"""
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'test/v3')
from play_lib import Player  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
FROM = sys.argv[2] if len(sys.argv) > 2 else 'teleport'
MAGMA_ROCK = 0xF2
p = Player('under' if FROM == 'teleport' else 'under_' + FROM, ROM)
if not p.load(FROM):
    sys.exit('run test/v3/zot_play.py first')
e = p.e
CRASH = [0, 0]                                               # frames of the tanks' fight, those with a picture


def party():
    W = e.wram()
    return [W[0x1000 + 64 * k] & 0x3F for k in range(5)]


def rooms(*way):
    for m, x, y in way:
        p.go(m, [(x, y)])


def rock():
    """the Magma Rock into the well: the window's list, two columns"""
    p.go(0x8B, [(9, 10)])
    e.press('up', 2)
    e.run(12)
    e.press('a', 4)
    e.run(70)
    W = e.wram()
    i = [W[0x712 + 2 * k] for k in range(48)].index(MAGMA_ROCK)
    for b in ['right'] * (i % 2) + ['down'] * (i // 2):
        e.press(b, 4)
        e.run(14)
    e.press('a', 4)
    e.run(60)
    p.idle(30000)
    if not e.wram()[0x1280 + 0x30 // 8] >> 0x30 % 8 & 1:
        p.note('route', 'rock', 'the way down is not open')


def down():
    """the ship over the hole, A; the crash is on the way"""
    for _ in range(90):
        W = e.wram()
        x, y = W[0x1706], W[0x1707]
        if (x, y) == (106, 212):
            break
        p.w.step('right' if x < 106 else 'left' if x > 106 else 'down' if y < 212 else 'up')
    check = p.check

    def watch():
        check()
        W = e.wram()
        if W[0x1700] == 1 and p.n % 10 == 0:                 # the underworld's map: the tanks and the Red Wings
            CRASH[0] += 1
            CRASH[1] += max(e.rgb()[2][::97]) > 40
    p.check = watch
    e.press('a', 4)
    e.run(300)
    p.idle(40000)
    p.check = check
    print('the tanks against the Red Wings: %d of %d pictures lit' % (CRASH[1], CRASH[0]))
    if CRASH[1] < .5 * CRASH[0] or not CRASH[0]:
        p.note('dark', 'crash', 'the tanks and the Red Wings are not to be seen')


def king():
    p.go(0x109, [(10, 6)])
    p.talk('up', 60000)
    if 17 not in party():
        p.note('route', 'king', 'Rydia has not joined')
    # the way back is as before the scene: until 2026-12-26 Teleport led from here to the
    # Crystal that Golbez had just taken, back in its place (ex/dash9.asm EvtEnd9)
    W = e.wram()
    way = [W[0x172E + k] for k in range(0, W[0x172C], 3)]
    if way != [0xFC, 0x07, 0x08]:
        p.note('route', 'way back', 'after Golbez it is %s' % ' '.join('%02x' % m for m in way))


# stage: what to do from there, then (world, map or None) it must end in
STAGES = [
    ('teleport', lambda: rooms((0x34, 9, 4), (0x33, 5, 4), (0x32, 5, 9), (0x24, 8, 17), (0x2D, 2, 2),
                               (0x24, 12, 13), (0x2A, 8, 15)), (3, 0x24)),
    ('yard', lambda: (p.go(0x24, [(15, 26)]), p.idle(20000), p.go(0x24, [(15, 31)])), (0, None)),
    ('uw_out', lambda: (p.aboard(4), p.fly(104, 216), p.world(104, 215)), (3, 0x06)),
    ('agart', lambda: p.go(0x06, [(15, 21)]), (3, 0x8B)),
    ('well', rock, (3, 0x8B)),
    ('hole', lambda: (p.leave(0x8B), p.go(0x06, [(16, 31)]), p.idle(9000), p.aboard(4), down()), (1, None)),
    ('underworld', lambda: (p.world(100, 82), p.idle(9000)), (3, 0x107)),
    ('dwarves', lambda: rooms((0x107, 15, 19), (0x108, 11, 1)), (3, 0x109)),
    ('giott', king, (3, 0x109)),                             # the dolls, Golbez, Rydia
]
names = [s[0] for s in STAGES] + ['rydia']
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
