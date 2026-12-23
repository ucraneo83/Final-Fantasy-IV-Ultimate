"""From Kaipo, Rosa well again, over Mt. Hobs to Fabul's door: the ice and
Rydia's Fire, Yang and the Mombomb, the way down; every frame checked
(test/v3/play_lib.py). Goes on from antlion_play.py's last state (same ROM),
or from a later stage's.
Run from the repo root: python3 -I test/v3/hobs_play.py [rom [stage]]
"""
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'test/v3')
from play_lib import Player  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
FROM = sys.argv[2] if len(sys.argv) > 2 else 'cured'
p = Player('hobs' if FROM == 'cured' else 'hobs_' + FROM, ROM)
if not p.load(FROM):
    sys.exit('run test/v3/antlion_play.py first')
e = p.e


def party():
    W = e.wram()
    return [W[0x1000 + 64 * k] & 0x3F for k in range(5)]


def mombomb(W, old=p.w.help_battle, seen=[]):
    """it swells below 10000 HP, explodes, and leaves six bombs: all of it"""
    n = [W[0x2007 + 0x80 * m] | W[0x2008 + 0x80 * m] << 8 for m in range(5, 13)]
    if n[0] == 11000:
        e.poke(0x2007 + 0x80 * 5, (10030).to_bytes(2, 'little'))
        seen.append(p.n)
    if not seen:
        return old(W)
    for m in range(5):
        b = 0x2000 + 0x80 * m
        if W[b + 9] | W[b + 10]:
            e.poke(b + 7, (9999).to_bytes(2, 'little') * 2)
    if not n[0] and sum(n[1:]):
        if len(seen) == 1:
            seen.append(p.n)
            print('the Mombomb exploded', sum(k > 0 for k in n[1:]), 'bombs, frame', p.n, flush=True)
        if p.n > seen[1] + 200:
            for m in range(6, 13):
                if n[m - 5]:
                    e.poke(0x2007 + 0x80 * m, b'\1\0')


def summit():
    """Yang alone among the bombs, then the Mombomb; he joins"""
    p.w.help_battle = mombomb
    p.go(0x7F, [(20, 20)])
    p.idle(3000)
    if len([c for c in party() if c]) != 5:
        p.note('route', 'yang', 'Yang has not joined')


# stage: what to do from there, then (world, map or None) it must end in
STAGES = [
    ('cured', lambda: p.go(0x12, [(4, 18)]), (3, 0x02)),
    ('kaipo3', lambda: p.go(0x02, [(15, 31)]), (0, None)),
    ('shoals2', lambda: p.board() and p.hover(152, 50) and p.world(152, 49), (3, 0x7E)),
    ('ice', lambda: p.go(0x7E, [(15, 26)]), (3, 0x7E)),          # Rydia and the fire
    ('melted', lambda: p.go(0x7E, [(22, 7)]), (3, 0x7F)),
    ('summit', summit, (3, 0x7F)),
    ('yang', lambda: p.go(0x7F, [(19, 9)]), (3, 0x80)),
    ('down', lambda: p.go(0x80, [(21, 31)]), (0, None)),
]
names = [s[0] for s in STAGES] + ['over']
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
