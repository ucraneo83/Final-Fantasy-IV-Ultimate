"""The Tower of Zot: Kain's call, the tower floor by floor, the three Magus
Sisters, Golbez and Tellah's Meteor, Kain himself again, Rosa, Barbariccia,
the way out; every frame checked (test/v3/play_lib.py). Goes on from
troia_play.py's last state (same ROM), or from a later stage's.
Run from the repo root: python3 -I test/v3/zot_play.py [rom [stage]]
"""
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'test/v3')
from play_lib import Player  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
FROM = sys.argv[2] if len(sys.argv) > 2 else 'lent'
p = Player('zot' if FROM == 'lent' else 'zot_' + FROM, ROM)
if not p.load(FROM):
    sys.exit('run test/v3/troia_play.py first')
e = p.e


def party():
    W = e.wram()
    return [W[0x1000 + 64 * k] & 0x3F for k in range(5)]


def speak(m, x, y, d, limit=6000):
    p.go(m, [(x, y)])
    p.talk(d, limit)


def at(m, x, y, limit=9000):
    """a step on a cell with an event, and the event"""
    p.go(m, [(x, y)])
    p.idle(limit)


def duel():
    """as the game has it: with the player's help Golbez fell to the first
    spell, and Meteor was never seen"""
    p.w.assist = False
    at(0x9E, 7, 9, 30000)
    p.w.assist = True


# stage: what to do from there, then (world, map or None) it must end in
STAGES = [
    ('lent', lambda: p.go(0x56, [(5, 19)]), (3, 0x55)),
    ('hall9', lambda: p.go(0x55, [(9, 18)]), (3, 0x27)),
    ('castle9', lambda: p.go(0x27, [(15, 30)]), (0, None)),
    ('call', lambda: p.aboard(4) and (e.run(200) or p.idle(20000)), (3, 0x98)),          # Kain's call, the tower
    ('zot', lambda: p.go(0x98, [(26, 4)]), (3, 0x99)),
    ('zot2', lambda: p.go(0x99, [(2, 13)]), (3, 0x9A)),
    ('zot3', lambda: p.go(0x9A, [(2, 7)]), (3, 0x9C)),
    ('zot4', lambda: p.go(0x9C, [(24, 15)]), (3, 0x9D)),
    ('zot5', lambda: at(0x9D, 15, 17), (3, 0x9D)),               # the Magus Sisters
    ('sisters', lambda: p.go(0x9D, [(15, 15)]), (3, 0x9E)),
    ('golbez', duel, (3, 0x9E)),                                 # Golbez, Tellah, Meteor
    ('meteor', lambda: speak(0x9E, 5, 6, 'up', 30000), (3, 0x9F)),       # Kain; Rosa
    ('rescue', lambda: at(0x9F, 7, 17, 30000), (3, 0x34)),       # Barbariccia; out, Cecil's room
]
names = [s[0] for s in STAGES] + ['teleport']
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
