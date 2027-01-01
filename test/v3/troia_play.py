"""The Enterprise to Troia: the epopts, Edward and his harp, the black
chocobo, the Lodestone Cavern, the Dark Elf; every frame checked
(test/v3/play_lib.py). Goes on from baron_play.py's last state (same ROM), or
from a later stage's.
Run from the repo root: python3 -I test/v3/troia_play.py [rom [stage]]
"""
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'test/v3')
from play_lib import Player  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
FROM = sys.argv[2] if len(sys.argv) > 2 else 'enterprise'
p = Player('troia' if FROM == 'enterprise' else 'troia_' + FROM, ROM)
if not p.load(FROM):
    sys.exit('run test/v3/baron_play.py first')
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


def grove():
    """up to the black chocobo, who wanders: a word into the air is no try (until w78 three were all he had, and one
    run in four ended in the wood); on a yellow one by mistake: off and in again"""
    for _ in range(4):
        p.meet(0x21, (10, 11), tries=120, talks=40)
        W = e.wram()
        if W[0x1700] == 0 and W[0x1704] == 2:
            return
        if W[0x1700] == 0:
            if W[0x1704]:
                e.press('a', 3)
                e.run(300)
            if e.wram()[0x1706:0x1708] == bytes((41, 53)):   # (he stands at the wood: off its cell first)
                for d in ('down', 'left', 'right', 'up'):
                    e.press(d, 18)
                    e.run(20)
                    if e.wram()[0x1700] or e.wram()[0x1706:0x1708] != bytes((41, 53)):
                        break
            if e.wram()[0x1700] == 0:
                p.world(41, 53)


# stage: what to do from there, then (world, map or None) it must end in
STAGES = [
    ('enterprise', lambda: p.fly(35, 82) and p.world(35, 82), (3, 0x27)),
    ('troia', lambda: p.go(0x27, [(16, 10)]), (3, 0x55)),
    ('hall5', lambda: p.go(0x55, [(9, 0)]), (3, 0x56)),
    ('epopts', lambda: speak(0x56, 4, 8, 'up'), (3, 0x56)),
    ('epopts2', lambda: p.go(0x56, [(5, 19)]), (3, 0x55)),
    ('hall6', lambda: p.go(0x55, [(2, 10)]), (3, 0x27)),         # (the side door)
    ('garden', lambda: p.go(0x27, [(9, 11)]), (3, 0x58)),
    ('edward', lambda: at(0x58, 8, 4), (3, 0x58)),               # the Twin Harp
    ('harp', lambda: p.leave(0x58), (3, 0x27)),
    ('side', lambda: p.go(0x27, [(7, 4)]), (3, 0x55)),
    ('hall7', lambda: p.go(0x55, [(9, 18)]), (3, 0x27)),
    ('garden2', lambda: p.go(0x27, [(15, 30)]), (0, None)),
    ('outside', lambda: p.world(41, 53), (3, 0x21)),
    ('grove', grove, (0, None)),                            # the black chocobo
    ('chocobo', lambda: p.fly(74, 53) and p.world(74, 53), (3, 0x8C)),
    ('cavern', lambda: p.go(0x8C, [(6, 19)]), (3, 0x8D)),
    ('cavern2', lambda: p.go(0x8D, [(5, 10)]), (3, 0x8F)),
    ('cavern3', lambda: p.go(0x8F, [(8, 5)]), (3, 0x91)),
    ('cavern4', lambda: p.go(0x91, [(5, 14)]), (3, 0x93)),
    ('cavern5', lambda: p.go(0x93, [(13, 7)]), (3, 0x94)),
    ('elf', lambda: speak(0x94, 11, 12, 'up', 20000), (3, 0x94)),        # the Dark Elf, the harp
    ('elf2', lambda: speak(0x94, 11, 12, 'up', 20000), (3, 0x94)),       # and the sword
    ('crystal', lambda: speak(0x94, 11, 9, 'up', 9000), (3, 0x94)),
    ('earth', lambda: p.leave(0x94), (3, 0x93)),
    ('back5', lambda: p.leave(0x93), (3, 0x91)),
    ('back6', lambda: p.leave(0x91), (3, 0x8F)),
    ('back7', lambda: p.leave(0x8F), (3, 0x8D)),
    ('back8', lambda: p.leave(0x8D), (3, 0x8C)),
    ('back9', lambda: p.leave(0x8C), (0, None)),
    ('island', lambda: p.aboard(2) and e.run(420), (3, 0x21)),         # (it flies home by itself)
    ('grove2', lambda: p.leave(0x21), (0, None)),
    ('walk', lambda: p.world(35, 82), (3, 0x27)),
    ('troia3', lambda: p.go(0x27, [(16, 10)]), (3, 0x55)),
    ('hall8', lambda: p.go(0x55, [(9, 0)]), (3, 0x56)),
    ('council2', lambda: at(0x56, 5, 16), (None, None)),         # the Crystal lent
]
names = [s[0] for s in STAGES] + ['lent']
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
