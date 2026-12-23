"""The paladin's way back to Baron: down Mt. Ordeals, the Elder, the Devil's
Road, Yang in the inn, the Baron Key, the old waterway, Baigan, the king
(Cagnazzo), the twins, the Enterprise; every frame checked
(test/v3/play_lib.py). Goes on from ordeals_play.py's last state (same ROM),
or from a later stage's.
Run from the repo root: python3 -I test/v3/baron_play.py [rom [stage]]
"""
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'test/v3')
from play_lib import Player  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
FROM = sys.argv[2] if len(sys.argv) > 2 else 'paladin'
p = Player('baron' if FROM == 'paladin' else 'baron_' + FROM, ROM)
if not p.load(FROM):
    sys.exit('run test/v3/ordeals_play.py first')
e = p.e


def party():
    W = e.wram()
    return [W[0x1000 + 64 * k] & 0x3F for k in range(5)]


BARON_KEY = 0xEF


def at(m, x, y, limit=6000):
    """a step on a cell with an event, and the event"""
    p.go(m, [(x, y)])
    p.idle(limit)


def speak(m, x, y, d, limit=6000):
    p.go(m, [(x, y)])
    p.talk(d, limit)


def door():
    """the locked house: the item window, the Baron Key in it"""
    p.go(0x00, [(3, 20)], wait=5)
    e.press('up', 2)
    e.run(12)
    for w in (60, 70):
        e.press('a', 4)
        e.run(w)
    W = e.wram()                                             # (two columns: its place in the window,
    i = [W[0x712 + 2 * k] for k in range(48)].index(BARON_KEY)       # which leaves weapons out)
    for b in ['right'] * (i % 2) + ['down'] * (i // 2):
        e.press(b, 4)
        e.run(14)
    e.frame_png('build/test/v3/pool/baron_key.png')
    e.press('a', 4)
    e.run(60)
    p.idle(900)


# stage: what to do from there, then (world, map or None) it must end in
STAGES = [
    ('paladin', lambda: p.go(0x87, [(15, 21)]), (3, 0x86)),
    ('back1', lambda: p.go(0x86, [(23, 22)]), (3, 0x85)),
    ('back2', lambda: p.go(0x85, [(10, 23)]), (3, 0x84)),
    ('back3', lambda: p.go(0x84, [(20, 31)]), (0, None)),
    ('back4', lambda: p.world(154, 199), (3, 0x03)),
    ('home', lambda: p.go(0x03, [(16, 8)]), (3, 0x16)),
    ('light', lambda: speak(0x16, 14, 6, 'up'), (3, None)),      # the Elder: the sword's words, the seal
    ('sealed', lambda: p.go(0x16, [(14, 12)]), (3, 0x03)),
    ('sealed2', lambda: p.go(0x03, [(25, 17)]), (3, 0x89)),
    ('devil', lambda: at(0x89, 4, 5), (3, 0x97)),                # the Devil's Road
    ('baron', lambda: p.go(0x97, [(5, 7), (5, 14)]), (3, 0x00)),  # (a step on the wall's foot opens it)
    ('town', lambda: p.go(0x00, [(19, 26)]), (3, 0x0B)),
    ('inn', lambda: speak(0x0B, 13, 4, 'right'), (3, 0x0B)),     # Yang
    ('key', lambda: p.go(0x0B, [(14, 21)]), (3, 0x00)),
    ('lock', door, (3, 0x00)),
    ('open', lambda: p.go(0x00, [(3, 19)]), (3, 0x44)),
    ('shop', lambda: p.go(0x44, [(2, 4)]), (3, 0x3A)),
    ('sewer', lambda: p.go(0x3A, [(27, 7)]), (3, 0x3B)),
    ('sewer2', lambda: p.go(0x3B, [(30, 3)]), (3, 0x3E)),
    ('sewer3', lambda: p.go(0x3E, [(8, 5)]), (3, 0x3C)),
    ('sewer4', lambda: p.go(0x3C, [(14, 2)]), (3, 0x24)),
    ('castle', lambda: p.go(0x24, [(8, 17)]), (3, 0x2D)),
    ('west', lambda: p.go(0x2D, [(2, 2)]), (3, 0x24)),
    ('west2', lambda: p.go(0x24, [(12, 13)]), (3, 0x2A)),
    ('baigan', lambda: at(0x2A, 6, 10), (3, 0x2A)),
    ('baigan2', lambda: p.go(0x2A, [(8, 0)]), (3, 0x2B)),
    ('throne', lambda: p.go(0x2B, [(14, 2)]), (3, 0x8A)),
    ('throne2', lambda: p.go(0x8A, [(7, 2)]), (3, 0x2C)),
    ('cagnazzo', lambda: speak(0x2C, 8, 4, 'up', 20000), (None, None)),
]
names = [s[0] for s in STAGES] + ['enterprise']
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
