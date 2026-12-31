"""The Lunar Ruins as one comes to them, from the finished game (zemus_play.py's last state,
the cleared save loaded): out of the Crystal Palace, back through the moon's two caves, the
Lunar Whale, the entrance and its voice; 41 floors on foot in the order this run has, every
chest, the floors with something on them solved by floor_story.py's player, past the nine
hubs; the bottom, Zeromus EG, and the map after him. (Until 2026-12-29 the tests began on
the floors: the voice kept quiet after THE END, a chest of 451 was not there, and one came
to the bottom below its platform, the last boss out of reach.)
Run from the repo root: python3 -I test/v3/ruins_play.py [rom [stage [last]]]
"""
import sys
from collections import Counter
sys.path.insert(0, 'test')
sys.path.insert(0, 'test/v3')
sys.path.insert(0, 'tools')
import floor_story as fs  # noqa: E402
import gba_actors as ga  # noqa: E402
import gba_events as ev  # noqa: E402
import gba_field as gf  # noqa: E402
import trial_story as ts  # noqa: E402
import walk  # noqa: E402
from play_lib import Player  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
FROM = sys.argv[2] if len(sys.argv) > 2 else 'cleared'
LAST = sys.argv[3] if len(sys.argv) > 3 else None
NAME = 'ruins' if __name__ == '__main__' else 'doors'
p = Player(NAME if FROM == 'cleared' else NAME + '_' + FROM, ROM)
if not p.load(FROM):
    sys.exit('run test/v3/zemus_play.py first')
e = p.e
rom = gf.Rom(open('vanilla_gba/ff4a.gba', 'rb').read())
ID = {k: gf.FIRST_ID + min(i, gf.N_REAL) for i, (k, _) in enumerate(gf.NEW_MAPS)}
ACTED = {k for ks in ga.FLOORS for k in ks} - {422, 420, 421}


class Live(ts.Story):
    """floor_story's player, on the played game"""
    def __init__(self, k):
        who = 'live%d' % k
        self.c = ts.WHO[who] = dict(sw={**ev.FIXED_FLAGS, **ga.MAPS[k].t.flags}, floor=next(ks for ks in ga.FLOORS if k in ks),
                                    beat=0x988, hub=-1, door=(0, 0), at=(0, 0, 0), no=fs.NO.get(k, ()), story=())
        self.k, self.name, self.shots, self.notes, self.SW = -1, who, 0, [], self.c['sw']
        self.goto_map(k)
        self.e, self.seen, self.film = e, set(), None
        self.w = ts.Player(e, log=self.log, assist=True)
        self.w.here, self.w.no = self.here, self.c['no']
        self.away = self.wait = self.tries = 0
        self.steps = Counter()

    def log(self, *a):
        self.notes.append(' '.join(map(str, a)))

    def puzzle(self, k):
        """(473's tiles go by chance: more patience; and not over another one on the way)"""
        self.tries += 1
        if self.tries > 500:
            return False
        if sum(self.steps.values()) > 50:
            self.steps = Counter()
        self.w.never = set(self.cells())
        return ts.Story.puzzle(self, k)


def here():
    """Advance's number of the floor"""
    W = e.wram()
    i = W[0x1CBA1]
    if not W[0x1CBA0]:
        return None
    return gf.NEW_MAPS[gf.N_REAL + e.sram()[0x4600] if i >= gf.N_REAL else i][0]


def exit0():
    x = e.wram()[0x1CBB0:0x1CBD0]
    T = e.wram()[0x1D400:0x1D800]
    return [(T[5 * (x[30] + j)], T[5 * (x[30] + j) + 1]) for j in range(x[31])]


def cave(x, y, m, to):
    """in at x, y of the moon, out by the way nearest to `to`"""
    p.world(x, y)
    p.idle(3000)
    W = e.wram()
    if W[0x1700] != 3:
        p.note('route', 'cave%x' % m, 'not in $%03x' % m)
        return
    ways = []
    for j in range(33):
        for i in range(W[0x1CBA2] or 32):
            t = W[walk.LAYOUT + j * 256 + i]
            if t and W[walk.PROP + 2 * t + 1] & 0x90 and p.w.path(i, j):
                ways.append((abs(i - to[0]) + abs(j - to[1]), i, j))
    p.go(m, [min(ways)[1:]])
    p.idle(3000)


def moon():
    if e.wram()[0x1700] == 3:                                # (the palace: zemus_play.py ends there)
        p.leave(0x160)
    p.idle(3000)
    cave(40, 28, 0x164, (21, 6))
    cave(18, 14, 0x163, (12, 30))
    W = e.wram()
    p.world(W[0x1725], W[0x1726])
    e.press('a', 4)
    e.run(300)
    p.idle(9000)
    p.go(0x12F, [(7, 7)])
    p.talk('up', 9000)
    p.fly(46, 59)
    p.leave(0x12F)
    p.idle(3000)


def entrance():
    x, y = p.w.pos()[1:]
    e.press(walk.DIRS[(46 - x, 59 - y)], 24)
    said, was = 0, False
    for f in range(3000):
        now = e.wram()[0x6DF] == 8
        said += now and not was
        was = now
        if f % 40 == 0 and f > 200:
            e.press('a', 2)
        e.run()
    p.idle(20000)
    p.need('the voice at the entrance (%d boxes)' % said, said >= 4)


def chests(k):
    m, seen = gf.load_map(rom, k), set()
    x0, y0 = gf.bbox(m)[:2]
    for P in m['planes']:
        for y, row in enumerate(P):
            for x, v in enumerate(row):
                if not 0x20 <= v < 0x40 or v - 0x20 >= len(m['chests']) or v in seen:
                    continue
                seen.add(v)
                t = m['chests'][v - 0x20]
                if not t['item'] and not t['gil']:
                    continue
                cx, cy, way = x - x0, y - y0, []
                for d, (dx, dy) in (('up', (0, 1)), ('down', (0, -1)), ('left', (1, 0)), ('right', (-1, 0))):
                    c = (cx + dx, cy + dy)
                    q = [] if c == p.w.pos()[1:] else p.w.path(*c)
                    if q is not None:
                        way.append((len(q), d, c))
                got = False
                for _ in range(4 if way else 0):
                    p.room()
                    a = bytes(e.wram()[0x1440:0x14A0]), bytes(e.wram()[0x16A0:0x16A3])
                    for _ in range(6):
                        if p.w.pos()[1:] == min(way)[2]:
                            break
                        p.w.go(*min(way)[2])
                        p.idle(9000)
                    for _ in range(40):                      # (the last chest's window shuts first: he does not turn before)
                        e.press(min(way)[1], 2)
                        e.run(12)
                        if e.wram()[0x1705] == ('up', 'right', 'down', 'left').index(min(way)[1]):
                            break
                    p.talk(min(way)[1], 9000)
                    b = bytes(e.wram()[0x1440:0x14A0]), bytes(e.wram()[0x16A0:0x16A3])
                    if a[0] != b[0] or t['gil'] and a != b:
                        got = True
                        break
                if not got:
                    p.note('chest', (k, cx, cy), 'map %d: the chest %d,%d gives nothing' % (k, cx, cy))


def floors(visit=None, all_chests=True):
    """visit: what else to do on a floor (doors_play.py)"""
    p.w.log = lambda *a: None
    for n in range(1, 41):
        k = here()
        if k == 420:
            return
        if visit and visit(k):
            return
        if k in ACTED:
            if k == 462:                                     # (its doors ask for things: its own come first)
                e.poke(0x1440, bytes(96))
            r = Live(k)
            try:
                if k in fs.SOLVE:
                    fs.SOLVE[k](r)
            except AssertionError:
                p.idle(60000)
            r.play(120)
            e.run(60)
            p.idle(9000)
        else:
            if all_chests:
                chests(k)
            for _ in range(4):
                ways = sorted((len(w), c) for c in exit0() for w in [p.w.path(*c)] if w)
                if not ways or here() != k:
                    break
                p.go(p.w.pos()[0], [ways[0][1]])
                p.idle(9000)
        print('floor %d: map %s -> %s, frame %d' % (n, k, here(), p.n), flush=True)
        if here() == k or here() is None:
            p.note('route', k, 'floor %d (map %s): no way on' % (n, k))
            return


def bottom():
    p.need('on the platform', p.w.pos()[1:] == (7, 30))
    n = p.fights
    top = min((y, len(w), x) for y in range(12) for x in range(15) for w in [p.w.path(x, y)] if w)
    p.go(ID[420], [(top[2], top[0])])
    p.idle(60000)
    p.need('Zeromus EG fought', p.fights > n)
    p.need('the map after him', here() == 421)


STAGES = [
    ('cleared', moon, (2, None)),
    ('ruins1', entrance, (3, ID[422])),
    ('ruins2', floors, (3, ID[420])),
    ('ruins3', bottom, (3, ID[421])),
]
if __name__ == '__main__':
    p.idle()
    sys.exit(p.stages(STAGES, 'ruins4', FROM, LAST))
