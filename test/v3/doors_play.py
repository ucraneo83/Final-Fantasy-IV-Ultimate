"""The trials of the Lunar Ruins entered by their own doors, as one comes to them: from the
entrance (ruins_play.py's state), floor after floor on foot in the order this run has; at
the hub of each of the five who beat Zeromus the door is open, the trial is played through
with the party of the played game, and one is back at the hub: the trial done, all five
back, the door shut for good, the run's floors as they were, and on to the next floor. All
in one go on one save (until 2026-12-29 every trial began on a new game of its own).
Run from the repo root: python3 -I test/v3/doors_play.py [rom [state]]
(state: ruins2, or doorsNNN, kept before each hub's door)

With FF4_DOORS=cid,yang,palom (friends_play.py) the doors of others who beat Zeromus,
and an end after the last of them.
"""
import os
import subprocess
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'test/v3')
sys.path.insert(0, 'tools')
if len(sys.argv) < 3:
    sys.argv[1:] = [sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc', 'ruins2']
import gba_events as ev  # noqa: E402
import gba_field as gf  # noqa: E402
import trial_cecil as tc  # noqa: E402
CECIL_SW = tc.SW
import trial_rosa as tr  # noqa: E402
ROSA_SW = tc.SW
import trial_story as ts  # noqa: E402
import trial_edge_walk as te  # noqa: E402
import trial_twins_walk as tw  # noqa: E402
import trial_cid as cid9  # noqa: E402
from trial_lib import TrapWalker  # noqa: E402
from walk import Walker  # noqa: E402
from collections import Counter  # noqa: E402
import ruins_play as rp  # noqa: E402

p, e, here = rp.p, rp.e, rp.here
DOORS = {416: 'rydia', 361: 'cecil', 413: 'rosa', 384: 'edge', 351: 'kain', 377: 'cid', 390: 'edward', 397: 'palom', 418: 'yang'}
FRIENDS = os.environ.get('FF4_DOORS', '')
WHO = {k: w for k, w in DOORS.items() if w in (FRIENDS or 'rydia,cecil,rosa,edge,kain').split(',')}


def live(self, k, name, sets=(), at=None, answer='a', first='', wait=True, seed=None):
    """trial_cecil.Room on the played game: no ROM of its own, one is on map k already"""
    self.k, self.name, self.shots, self.notes = k, name, 0, []
    for _ in range(600):
        if here() == k and e.sram()[tc.V] == 1 and e.sram()[tc.V + 2]:
            break
        e.run()
    p.need('on map %d for %s (%s)' % (k, name, here()), here() == k)
    self.map, self.crop = p.w.pos()[0], gf.bbox(gf.load_map(tc.ROM, k))[:2]
    self.e, self.w = e, Walker(e, log=self.log, assist=True)
    self.w.answer = answer
    e.run(80)
    self.idle()


tc.Room.__init__ = live
ROOMS = {365: tc.errand, 366: tc.monster, 367: tc.apple, 368: tc.thief, 369: tc.bullies, 370: tc.vase, 371: tc.grave,
         372: tc.pan, 373: tc.chocobos, 374: tc.wall, 375: tc.guard, 376: tc.drowning}


def door(k, shut=False):
    """through the hub's door; after the trial it is shut: nothing opens, its portrait is in the way"""
    x0, y0 = gf.bbox(gf.load_map(tc.ROM, k))[:2]
    p.w.go(12 - x0, 35 - y0)
    e.poke(0x1CBA5, b'\0')                                   # (ex/field9.asm DOOR9_OPEN)
    e.press('up', 24)
    seen = e.wram()[0x1CBA5]
    p.need("the door of %d is seen %s (%02x)" % (k, 'shut' if shut else 'open', seen), seen == 0 if shut else 0x6C <= seen <= 0x6F)
    e.run(200)


def room_in_bag(n=6):
    """n free places in the bag, as anybody would see to: with a full one the trials' things need
    the treasure screen, and this player leaves them there (w74: the golden apple)"""
    W = e.wram()
    bag = [bytes(W[a:a + 2]) for a in range(0x1440, 0x14A0, 2)]
    drop = [i for i, q in enumerate(bag) if 0 < q[0] < 0x60 and q[0] not in (0x19,)][max(0, sum(q[0] == 0 for q in bag)):n]
    for i in drop:
        e.poke(0x1440 + 2 * i, bytes(2))
    print('bag: %d free, %d weapons left behind' % (sum(q[0] == 0 for q in bag), len(drop)), flush=True)


def cecil(k):
    tc.SW = CECIL_SW
    room_in_bag()
    door(k)
    done = []
    for _ in range(14):
        for _ in range(900):                                 # (the next room is there)
            if here() not in (None, k) and e.sram()[tc.V] == 1:
                break
            e.run()
        k = here()
        done.append(k)
        if k == 364:
            r, ok = tc.finale(5)
            p.need("Cecil's throne: %s" % '; '.join(r.notes[-3:]), ok)
            break
        if k in ROOMS:
            p.save('cecil%d' % k)                            # (to come back to, if it goes wrong)
            r, ok = ROOMS[k]()
            if not ok:
                print('\n'.join(r.notes))
            p.need("Cecil's room %d: %s" % (k, '; '.join(r.notes[-3:])), ok)
        elif k in (362, 363):
            r = tc.Room(k, 'hall')
        else:
            break
        for _ in range(4):
            x, y = tc.exits(k)[0]
            r.w.go(x - r.crop[0], y - r.crop[1])
            r.idle()
            if here() != k:
                break
        else:
            p.note('route', k, "Cecil's trial: no way out of %d" % k)
            return
    rooms = [k for k in done if k in ROOMS]
    print("Cecil's rooms", done, flush=True)
    p.need('five rooms, none twice', len(rooms) == 5 == len(set(rooms)))


def rosa(k):
    tc.SW = ROSA_SW
    door(k)
    r, ok = tr.everybody()
    p.need("Rosa's trial: %s" % '; '.join(r.notes[-4:]), ok)


class Trial(ts.Story):
    """trial_story's player on the played game"""
    def __init__(self, who):
        self.c = c = ts.WHO[who]
        self.k, self.name, self.shots, self.notes = c['hub'], who + '_live', 0, []
        self.SW = next(d for d in tc.TRIALS if c['own'] in d)
        self.goto_map(c['hub'])
        self.e, self.seen, self.film = e, set(), None
        self.w = ts.Player(e, log=self.log, assist=True)
        self.w.here, self.w.no = self.here, c.get('no', ())
        self.away = self.wait = 0
        self.steps = Counter()

    def log(self, *a):
        self.notes.append(' '.join(map(str, a)))

    def played(self):
        run, n = e.run, [0]

        def watched(m=1):
            for _ in range(m):
                run()
                n[0] += 1
                if n[0] % 20 == 0:
                    self.seen |= {q for q in self.c['story'] if self.flag(q)}
        e.run = watched
        try:
            return self.play()
        finally:
            e.run = run


def story(k):
    r = Trial(WHO[k])
    ok = r.played()
    miss = [hex(f) for f in r.c['story'] if f not in r.seen]
    if not ok or miss:
        print('\n'.join(r.notes[-25:]))
    p.need("%s's trial (missing %s)" % (WHO[k], miss), ok and not miss)


def edge(k):
    door(k)
    q = subprocess.run([sys.executable, '-I', '-c', "import sys; sys.path[:0] = ['test', 'test/v3', 'tools']\n"
                        'import trial_edge_walk as t; print(repr(t.trigger_kinds()))'], capture_output=True, text=True, check=True)
    w = TrapWalker(e, eval(q.stdout.splitlines()[-1]), assist=True)
    for _ in range(40):                                      # (the way in, its scene)
        w.idle()
        e.run(60)
        at = w.pos()
        if here() == 385 and not w.scene() and w.idle(60) and at == w.pos() and at[2] < 37:
            break
    p.need("Edge's trial begun (%s)" % (w.pos(),), here() == 385 and w.pos()[2] < 37)
    p.need("Edge's trial", te.legs(e, w, keep='doors_ew_'))


def twins(k):
    door(k)
    w = TrapWalker(e, tw.panels(), assist=True)
    for _ in range(40):                                      # (the way in, its scene)
        w.idle()
        e.run(60)
        at = w.pos()
        if here() == 398 and w.idle(60) and at == w.pos():
            break
    p.need("the twins' trial begun (%s)" % (w.pos(),), here() == 398)
    p.need("the twins' trial", tw.legs(e, w, keep='doors_tw_'))


class CidLive(cid9.Trial):
    """trial_cid.py's player on the played game"""
    def __init__(self, k):
        self.name, self.shots, self.notes = 'live', 0, []
        self.p, self.e, self.w = p, e, p.w
        self.stack = self.way()
        cid9.VEHICLES = bytes(e.wram()[0x170F:0x172C])       # (as they are now)
        W = e.wram()
        self.had = {W[a] | (W[a + 1] >> 7) << 8 for a in range(0x1440, 0x14A0, 2)}
        door(k)

    def here(self):
        W = e.wram()
        return here() if W[0x1700] == 3 else 'world %d' % W[0x1700]


def cid(k):
    room_in_bag(2)
    was, p.checks = p.checks, False                          # (his world is not the one the checks know)
    r = CidLive(k)
    p.need('no Fiery Hammer yet', cid9.FIERY not in r.had)
    ok = r.start() and all(r.aboard() and r.deliver(*t) for t in cid9.TOWNS) and r.storm(5)
    p.checks = was
    p.need("Cid's trial: %s" % '; '.join(r.notes[-9:]), ok)


PLAY = {'rydia': story, 'kain': story, 'cecil': cecil, 'rosa': rosa, 'edge': edge, 'edward': story, 'yang': story,
        'palom': twins, 'cid': cid}


def party():
    W = e.wram()
    return [W[0x1000 + 64 * j] & 31 for j in range(5)]


def all_done():
    return all(e.wram()[0x1280 + ev.SW_DONE[w] // 8] >> (ev.SW_DONE[w] & 7) & 1 for w in WHO.values())


def visit(k):
    """on a floor: is it a hub with a door of theirs?"""
    if k not in WHO:
        return
    who = WHO[k]
    p.idle(9000)
    p.save('doors%d' % k)
    p.room()
    sw = ev.SW_DONE[who]
    done = lambda: e.wram()[0x1280 + sw // 8] >> (sw & 7) & 1
    was, run, n = party(), bytes(e.sram()[0x4610:0x4639]), p.n
    p.need("%s's trial not done yet" % who, not done())
    PLAY[who](k)
    p.idle(20000)
    p.need("%s's trial: back at the hub (%s)" % (who, here()), here() == k)
    p.need("%s's trial is done" % who, done())
    p.need('the party as before: %s, was %s' % (party(), was), party() == was)
    p.need("the run's floors as before", bytes(e.sram()[0x4610:0x4639]) == run)
    door(k, shut=True)
    p.idle(9000)
    p.need('the door is shut now', here() == k)
    print("%s's trial played, %d frames, %d fights" % (who, p.n - n, p.fights), flush=True)
    return FRIENDS and all_done()


if __name__ == '__main__':
    p.idle()
    rp.floors(visit, False)
    p.need('all their doors', all_done())
    p.need('at the bottom', FRIENDS or here() == 420)
    p.save('doors_end')
    p.flush()
    sys.exit(p.done())
