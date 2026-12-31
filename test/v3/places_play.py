"""Every town, castle and side cave of both worlds, by the Falcon: all their
rooms, the chests the story left shut, a word with everybody, a look into every
shop; the Sealed Cave by its ropes, the rooms behind its other doors, which are
monsters; every frame checked (test/v3/play_lib.py). Goes on from
grotto_play.py's last state (aboard the Falcon).
Run from the repo root: python3 -I test/v3/places_play.py [rom [place [last]]]
or a part of it, from grotto_play.py's state too:  ... rom part N   (of PARTS)
"""
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'test/v3')
from play_lib import Player  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
FROM = sys.argv[2] if len(sys.argv) > 2 else 'grotto5'
LAST = sys.argv[3] if len(sys.argv) > 3 else None
PARTS = {'1': ('grotto5', 'at_silvera'), '2': ('at_troia', 'at_clerics'), '3': ('at_eblan', 'at_falls'),
         '4': ('at_below', 'at_village'), '5': ('at_hole', 'at_babil')}
LOAD = FROM
if FROM == 'part':
    LOAD, (FROM, LAST) = 'grotto5', PARTS[LAST]
p = Player('places' if FROM == 'grotto5' else 'places_' + FROM, ROM)
if not p.load(LOAD):
    sys.exit('run test/v3/grotto_play.py first')
e = p.e
# name: the way in on its world, the map
UPPER = {'baron': (100, 158, 0x000), 'castle': (101, 157, 0x024), 'mist': (96, 119, 0x001), 'kaipo': (125, 104, 0x002),
         'mysidia': (154, 199, 0x003), 'silvera': (210, 130, 0x004), 'troia': (36, 84, 0x005), 'agart': (105, 216, 0x006),
         'damcyan': (118, 58, 0x025), 'fabul': (215, 58, 0x026), 'clerics': (34, 81, 0x027), 'eblan': (45, 236, 0x028),
         'mistcave': (84, 119, 0x06C), 'waterway': (138, 83, 0x06F), 'falls': (138, 77, 0x073), 'below': (134, 72, 0x074),
         'antlion': (125, 66, 0x076), 'hobs': (136, 56, 0x077), 'ordeals': (218, 199, 0x084), 'lodestone': (74, 53, 0x08C),
         'cave': (24, 231, 0x0C7), 'wood1': (228, 47, 0x0CF), 'wood2': (213, 209, 0x0D1), 'wood3': (89, 163, 0x0D2),
         'wood4': (34, 101, 0x0D3), 'wood5': (86, 79, 0x0D4), 'village': (41, 53, 0x021)}
UNDER = {'dwarves': (99, 82, 0x107), 'tomra': (62, 121, 0x101), 'smith': (104, 123, 0x100), 'sealed': (46, 109, 0x144),
         'babil': (91, 83, 0x10F)}


def fabul():
    """the cell in the corner opens the wall of the castle's store"""
    p.go(0x049, [(15, 7)])
    p.folk()


def hall():
    """the switch on the wall opens the way to three chests"""
    p.go(0x02A, [(13, 8)])
    p.talk('up', 9000)
    p.folk()


def inn():
    """the crossed swords in Baron's inn open the wall to three chests (until 2026-12-31 only when he
    happened to run into somebody there)"""
    p.go(0x00B, [(16, 8)])
    p.talk('up', 9000)
    p.folk()


def shoals():
    """to the cave of Eblan, over the shoals: the Enterprise lifts the hovercraft over to them"""
    W = e.wram()
    p.fly(W[0x171D], W[0x171E])
    p.aboard(4)
    W = e.wram()
    if (W[0x1719], W[0x171A]) != (34, 229):
        p.over(W[0x1719], W[0x171A])
        e.press('a', 4)
        e.run(300)
        p.need('the hovercraft on the hook', e.wram()[0x6D0])
        p.over(34, 229)
        e.press('a', 4)
        e.run(300)
        p.need('the hovercraft set down', not e.wram()[0x6D0])
    p.fly(36, 229)
    p.aboard(3)
    p.hover(24, 232)
    p.world(24, 231)
    p.idle(9000)
    p.need('in the cave of Eblan', p.w.pos()[0] == 0x0C7)


def tour(x, y, m):
    def act():
        world = e.wram()[0x1700]
        if m == 0x08C:                                       # (woods all round it: only the black chocobo
            p.enter(41, 53, 0x021)                           # lands there, out of the village's grove)
            p.meet(0x021, (10, 11))
        shoals() if m == 0x0C7 else p.enter(x, y, m)
        if m == 0x024:                                       # the gate's switch, then the inner door's
            for c in ((14, 29), (14, 18)):
                p.go(m, [c])
                p.talk('up', 9000)
        maps = p.place(m)
        print('maps', ' '.join('%03x' % k for k in maps), flush=True)
        left = p.explore(maps, 'world', visit={k: {0x049: fabul, 0x02A: hall, 0x00B: inn}.get(k, p.folk) for k in maps})
        for c in left:
            if c == (0x102, 25, 5):                          # (its passage is not on Advance: treasures.py)
                continue
            p.note('chest', c, 'no way to the chest %03x %d,%d' % c)
        if e.wram()[0x1700] != world:
            p.note('route', 'out%x' % m, 'not out of the place: ' + p.where())
            return
        if m == 0x08C:                                       # (it flies home by itself)
            p.aboard(2)
            e.run(420)
            p.idle(3000)
            p.leave(0x021)
        if m == 0x0C7:
            p.board()
            p.hover(36, 229)
        p.aboard(5)
    return act


names = list(UPPER) + ['hole'] + list(UNDER)
acts = [(tour(*a), (0, None)) for a in UPPER.values()] + [(lambda: p.hole(True), (1, None))] + [
    (tour(*a), (1, None)) for a in UNDER.values()]
tags = ['grotto5'] + ['at_' + n for n in names[1:]]
STAGES = [(t, a, w) for t, (a, w) in zip(tags, acts)]
p.idle()
sys.exit(p.stages(STAGES, 'places', FROM, LAST))
