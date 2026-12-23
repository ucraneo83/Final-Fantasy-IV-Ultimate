"""From Damcyan's ruin to Kaipo again: the hall and its dead, Anna and Edward,
the hovercraft, the Antlion's den, the Sand Ruby, Rosa well again; every frame
checked (test/v3/play_lib.py). Goes on from damcyan_play.py's last state (same
ROM), or from a later stage's.
Run from the repo root: python3 -I test/v3/antlion_play.py [rom [stage]]
"""
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'test/v3')
from play_lib import Player  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
FROM = sys.argv[2] if len(sys.argv) > 2 else 'damcyan_in'
p = Player('antlion' if FROM == 'damcyan_in' else 'antlion_' + FROM, ROM)
if not p.load(FROM):
    sys.exit('run test/v3/damcyan_play.py first')
e = p.e


def party():
    W = e.wram()
    return [W[0x1000 + 64 * k] & 0x3F for k in range(5)]


SAND_RUBY = 0xF0


def cure():
    """at Rosa's pillow (7, 3): the item window, the Sand Ruby in it; the night"""
    p.go(0x12, [(6, 3)], wait=5)
    e.press('right', 2)
    e.run(12)
    for w in (60, 70):
        e.press('a', 4)
        e.run(w)
    W = e.wram()                                             # (two columns: its place in the window's
    i = [W[0x712 + 2 * k] for k in range(48)].index(SAND_RUBY)       # list, which leaves equipment out)
    for b in ['right'] * (i % 2) + ['down'] * (i // 2):
        e.press(b, 4)
        e.run(14)
    e.press('a', 4)
    e.run(60)
    p.idle(3000)
    if 6 not in party():
        p.note('route', 'cure', 'Rosa has not joined')


# stage: what to do from there, then (world, map or None) it must end in
STAGES = [
    ('damcyan_in', lambda: p.go(0x25, [(16, 11)]), (3, 0x3F)),
    ('hall', lambda: p.go(0x3F, [(8, 7)]), (3, 0x40)),
    ('hall2', lambda: p.go(0x40, [(8, 13)]), (3, 0x41)),
    ('hall3', lambda: p.go(0x41, [(13, 11)]), (None, None)),     # Anna, Edward, Tellah's rage
    ('anna', lambda: p.hover(136, 56) and p.world(136, 56), (3, 0x77)),        # the hovercraft, over the shoals
    ('den', lambda: p.go(0x77, [(27, 23)]), (3, 0x78)),
    ('den2', lambda: p.go(0x78, [(14, 29)]), (3, 0x79)),
    ('den3', lambda: p.go(0x79, [(14, 19)]), (3, 0x79)),         # the Antlion, the Sand Ruby
    ('ruby', lambda: p.go(0x79, [(14, 3)]), (3, 0x78)),
    ('den4', lambda: p.go(0x78, [(27, 2)]), (3, 0x77)),
    ('den5', lambda: p.go(0x77, [(15, 3)]), (0, None)),
    ('shoals', lambda: p.board() and p.hover(125, 104) and p.world(125, 104), (3, 0x02)),
    ('kaipo2', lambda: p.go(0x02, [(28, 13)]), (3, 0x12)),
    ('sickbed', cure, (3, 0x12)),                                # Rosa joins; Edward by the lake
]
names = [s[0] for s in STAGES] + ['cured']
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
