"""R7: Cid's trial (GBA world 350, towns 378-382, the deck 383): the overworld
with five towns (ex/cid9.asm), acted by Advance's own scripts (ex/vm9.asm).

  python3 test/v3/trial_cid.py [part ..] [-j N] [--shots]

From the hub's door with Cid: aboard, the first passenger, each flight and town,
the storm, Bahamut's rage, the gift, and back in the ruins with everything as it
was before (the vehicles, the way out). all: everyone in time (Fiery Hammer);
late: nobody (their time is set to 1), nothing; wrong: another town first ("This
isn't ..."), a town that is not in the trial stays shut; save: the trial goes on
from a save made on the way.
"""
import ctypes
import subprocess
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'test/v3')
sys.path.insert(0, 'tools')
from concurrent.futures import ProcessPoolExecutor, as_completed  # noqa: E402
import trial_cecil as tc  # noqa: E402
from trial_cecil import gf, V  # noqa: E402
from play_lib import Player  # noqa: E402
from retro import BUTTONS  # noqa: E402
from walk import max_party  # noqa: E402

POOL = tc.POOL
SHOTS = '--shots' in sys.argv
SW = next(d for d in tc.TRIALS if 0x968 in d and 0x96A in d)
TIME, HEALED = V + 0x80 + 2 * 0x2E, V + 0x80 + 2 * 0x2F
CID_ON = 0x475D
# the towns in turn: GBA map, its way in on the world (SNES cells), what is set once done
TOWNS = [(382, (154, 199), 0x964), (378, (35, 83), 0x965), (379, (214, 58), 0x966), (380, (125, 104), 0x967),
         (381, (104, 215), 0x96A)]
WAYS = {382: ((154, 199), (155, 199)), 378: ((35, 83), (35, 84), (36, 84)), 379: ((214, 57), (215, 57), (214, 58), (215, 58)),
        380: ((125, 104),), 381: ((104, 215), (105, 216))}
VEHICLES = bytes([0, 0, 0, 1, 60, 60, 0, 0, 0, 1, 101, 200, 0, 1, 120, 100, 0, 1, 90, 90, 1, 1, 30, 40, 2, 0, 0, 0, 0])
FIERY, STARDUST = 0x115, 0xB6


def number(k):
    return gf.FIRST_ID + [a for a, _ in gf.NEW_MAPS].index(k)


class Trial:
    def __init__(self, name):
        self.name, self.shots, self.notes = name, 0, []
        x0, y0 = gf.bbox(gf.load_map(tc.ROM, 377))[:2]
        m = number(377)
        rom = POOL + 'cid_%s.sfc' % name
        ev = 'e70be70efdbdf260' + 'f2%02x' % BEAT + 'fe%02x%02x%02x%02xff' % (m & 0xFF, 12 - x0, 37 - y0, 0x80 if m >= 256 else 0)
        subprocess.run(['python3', '-I', 'test/patch_event.py', 'rom/ff4u.sfc', rom, ev], check=True)
        self.p = p = Player('cid_' + name, rom)
        p.checks, p.every = False, 1 << 30
        self.e = e = p.e
        for f in range(1150):
            if f in (700, 800, 900):
                e.press('start' if f < 900 else 'a', 3)
            e.run()
        max_party(e)
        self.w = p.w
        self.w.battles = False
        e.poke(0x170F, VEHICLES)
        self.stack = self.way()
        self.w.idle()
        self.w.go(12 - x0, 35 - y0)
        self.w.step('up')
        e.run(200)
        self.shot()

    def way(self):
        """The way out ($172c ..): how deep, and its places so far"""
        W = self.e.wram()
        n = W[0x172C]
        return bytes(W[0x172C:0x172E + n])

    def log(self, *a):
        self.notes.append(' '.join(map(str, a)))

    def shot(self):
        if SHOTS:
            self.e.frame_png(POOL + 'tc_cid_%s_%02d.png' % (self.name, self.shots))
            self.shots += 1

    def here(self):
        W = self.e.wram()
        if W[0x1700] != 3:
            return 'world %d' % W[0x1700]
        i = W[0x1CBA1]
        return gf.NEW_MAPS[i][0] if W[0x1CBA0] and i < len(gf.NEW_MAPS) else None

    def flag(self, f):
        return self.e.wram()[0x1280 + SW[f] // 8] >> (SW[f] % 8) & 1

    def time(self, put=None):
        if put is not None:
            q = self.e.lib.retro_get_memory_data(0)
            ctypes.memmove(q + TIME, bytes((put & 255, put >> 8)), 2)
        Q = self.e.sram()
        return Q[TIME] | Q[TIME + 1] << 8

    def healed(self):
        return self.e.sram()[HEALED]

    def scene(self, until, tries=40):
        """The scene played to its end: until() holds."""
        for _ in range(tries):
            self.w.idle(30)
            if until():
                return True
            self.e.run(30)
        self.log('stuck at %s %s' % (self.here(), self.w.pos()))
        return False

    def aboard(self):
        W = self.e.wram()
        if W[0x1704] == 4:
            return True
        if not self.foot(W[0x171D], W[0x171E]):
            return False
        self.e.press('a', 4)
        self.e.run(200)
        return self.e.wram()[0x1704] == 4

    def foot(self, gx, gy):
        """On foot to (gx, gy), past the ways into towns."""
        P, W = self.p.props(0), self.e.wram()
        shut = {c for t in TOWNS for c in WAYS[t[0]]} | {(101, 157), (102, 157)}
        prev, todo = {(W[0x1706], W[0x1707]): None}, [(W[0x1706], W[0x1707])]
        for c in todo:
            for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
                n = (c[0] + dx & 255, c[1] + dy & 255)
                if n not in prev and n not in shut and P[n[1]][n[0]] & P[c[1]][c[0]] & 0x41:
                    prev[n] = c
                    todo.append(n)
            if (gx, gy) in prev or len(todo) > 4000:
                break
        if (gx, gy) not in prev:
            self.log('no way to %d,%d' % (gx, gy))
            return False
        path = [(gx, gy)]
        while prev[path[-1]]:
            path.append(prev[path[-1]])
        for (x0, y0), (x1, y1) in zip(path[::-1], path[::-1][1:]):
            self.w.step({(0, -1): 'up', (1, 0): 'right', (0, 1): 'down', (-1, 0): 'left'}[(x1 - x0, y1 - y0)])
        return tuple(self.e.wram()[0x1706:0x1708]) == (gx, gy)

    def start(self):
        """Out of the door, aboard, the passenger."""
        W = self.e.wram()
        if self.here() != 'world 0' or not self.e.sram()[CID_ON]:
            self.log('not on the world: %s' % self.here())
            return False
        if not self.aboard():
            return False
        self.e.run(300)
        ok = self.scene(lambda: self.here() == 'world 0' and self.flag(0x968))
        self.e.run(60)
        self.shot()
        return ok and self.e.wram()[0x1704] == 4

    def enter(self, x, y):
        """On foot onto the town's cell, from one beside it."""
        P = self.p.props(0)
        W = self.e.wram()
        best = None
        for (dx, dy), d in {(0, 1): 'up', (1, 0): 'left', (-1, 0): 'right', (0, -1): 'down'}.items():
            c = (x + dx, y + dy)
            if P[c[1]][c[0]] & 0x41:
                n = abs(c[0] - W[0x1706]) + abs(c[1] - W[0x1707])
                if best is None or n < best[0]:
                    best = n, c, d
        if best[0]:
            self.foot(*best[1])
        self.w.step(best[2])
        self.e.run(200)

    def fly(self, gx, gy):
        """As one flies: the button held, to the landing nearest (gx, gy) on
        foot (test/v3/play_lib.py fly, a step at a time, is six times as slow)."""
        e, P = self.e, self.p.props(0)
        Q = self.p.maps[0, 1]
        near = lambda a, b: (a - b + 128 & 255) - 128                 # (the world is round)
        seen, todo = {(gx, gy)}, [(gx, gy)]
        for c in todo:                           # (nearest first)
            if c != (gx, gy) and P[c[1]][c[0]] & 1 and Q[c[1]][c[0]] & 0x10:
                break
            for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
                n = (c[0] + dx & 255, c[1] + dy & 255)
                if n not in seen and P[n[1]][n[0]] & P[c[1]][c[0]] & 0x41:
                    seen.add(n)
                    todo.append(n)
        else:
            return False
        for i, (a, b) in enumerate((('right', 'left'), ('down', 'up'))):
            for _ in range(2000):
                d = near(c[i], e.wram()[0x1706 + i])
                if not d:
                    break
                e.held = {BUTTONS[a if d > 0 else b]}
                e.run(1)
            e.held = set()
            e.run(12)
        e.press('a', 4)
        e.run(260)
        W = e.wram()
        if W[0x1704]:
            self.log('not down at %s %s' % (c, self.p.where()))
        return W[0x1704] == 0

    def deliver(self, k, cell, done, late=False):
        """The flight to town k and its scene."""
        self.e.run(4)
        if not hasattr(self, 'had'):                         # (Stardust is also what moon monsters leave)
            self.had = self.count(STARDUST)
        t0 = self.time()
        if self.e.wram()[0x1704] and not self.fly(*cell):
            self.log('no landing at %d' % k)
            return False
        self.shot()
        if late:
            self.time(1)
            self.e.run(4)
        self.enter(*cell)
        t1, h = self.time(), self.healed()
        if self.here() != k:
            self.log('not in %d but %s' % (k, self.here()))
            return False
        self.shot()
        ok = self.scene(lambda: self.here() == 'world 0' and self.flag(done))
        self.e.run(30)
        self.shot()
        self.log('%d: %d of %d left, %d in time' % (k, t1, t0, self.healed()))
        return ok and self.healed() == h + (not late) and (t1 == 0) == late

    def count(self, item):
        W = self.e.wram()
        return sum(W[a + 1] & 0x7F for a in range(0x1440, 0x14A0, 2) if W[a] | (W[a + 1] >> 7) << 8 == item)

    def storm(self, healed):
        """The last flight, the dragon, the fall."""
        self.e.run(700)
        self.shot()
        ok = self.scene(lambda: self.here() == 377, 80)
        self.e.run(120)
        self.shot()
        W = self.e.wram()
        bag = {W[a] | (W[a + 1] >> 7) << 8 for a in range(0x1440, 0x14A0, 2) if W[a + 1] & 0x7F}
        gift = FIERY if healed == 5 else None
        if bytes(W[0x170F:0x172C]) != VEHICLES:
            self.log('vehicles', bytes(W[0x170F:0x172C]).hex())
            ok = False
        if self.way() != self.stack:
            self.log('way out %s, was %s' % (self.way().hex(), self.stack.hex()))
            ok = False
        more = self.count(STARDUST) - getattr(self, 'had', 0)
        if (FIERY in bag, more) != (gift == FIERY, 0):
            self.log('gifts', FIERY in bag, more)
            ok = False
        if self.e.sram()[CID_ON]:
            self.log('the trial is not over')
            ok = False
        return ok


import gba_events as ev  # noqa: E402
BEAT = ev.SW_BEAT['cid']


def everyone():
    r = Trial('all')
    return r, r.start() and all(r.aboard() and r.deliver(*t) for t in TOWNS) and r.storm(5)


def late():
    r = Trial('late')
    return r, r.start() and all(r.aboard() and r.deliver(*t, late=True) for t in TOWNS) and r.storm(0)


def wrong():
    r = Trial('wrong')
    if not r.start():
        return r, False
    k, cell, _ = TOWNS[3]
    ok = r.fly(*cell)
    r.enter(*cell)
    r.shot()
    ok &= r.here() == k and r.scene(lambda: r.here() == 'world 0')
    ok &= r.flag(0x963) and not r.flag(0x964)
    ok &= r.aboard() and r.fly(101, 157)          # Baron
    r.enter(101, 157)
    r.shot()
    r.log('at Baron:', r.here(), r.p.where())
    ok &= r.here() == 'world 0'
    return r, ok and r.aboard() and r.deliver(*TOWNS[0])


def saved():
    """Saved on foot by the airship, the machine off, the game loaded."""
    r = Trial('save')
    if not r.start() or not r.fly(*TOWNS[0][1]):
        return r, False
    e, was = r.e, bytes(r.e.wram()[0x1700:0x172E])
    e.press('x', 4)
    e.run(90)
    for _ in range(8):
        e.press('down', 4)
        e.run(12)
    for n in (90, 60, 120):                     # Save, the first place, "Data saved."
        e.press('a', 4)
        e.run(n)
    r.shot()
    S = bytearray(e.sram())
    S[0x4000:0x4800] = bytes(0x800)             # (the live extension comes from the save)
    r.p = p = Player('cid_save', POOL + 'cid_save.sfc')
    p.checks, p.every = False, 1 << 30
    r.e, r.w = p.e, p.w
    r.w.battles = False
    ctypes.memmove(p.e.lib.retro_get_memory_data(0), bytes(S), len(S))
    p.e.run(1300)
    for n in (30, 150, 390):                    # the title, Load Game, the first place
        p.e.press('a', 4)
        p.e.run(n)
    r.shot()
    now = bytes(p.e.wram()[0x1700:0x172E])
    if now != was:
        r.log('loaded', now.hex(), 'was', was.hex())
    return r, now == was and r.deliver(*TOWNS[0]) and r.aboard()


PARTS = {'save': saved, 'all': everyone, 'late': late, 'wrong': wrong}


def one(name):
    import time
    t0 = time.time()
    try:
        r, ok = PARTS[name]()
        r.shot()
        return name, bool(ok), '%.0f s ' % (time.time() - t0) + '; '.join(r.notes[-9:]) + ' at %s %s' % (r.here(), r.w.pos())
    except Exception:                           # noqa: B902
        import traceback
        return name, False, traceback.format_exc()[-600:]


def main():
    names = [a for a in sys.argv[1:] if a in PARTS] or list(PARTS)
    n = int(sys.argv[sys.argv.index('-j') + 1]) if '-j' in sys.argv else 4
    bad = 0
    with ProcessPoolExecutor(n) as ex:
        for fu in as_completed([ex.submit(one, q) for q in names]):
            name, ok, note = fu.result()
            print('%-8s %s %s' % (name, 'ok  ' if ok else 'FAIL', note), flush=True)
            bad += not ok
    print('-> %s (%d parts)' % ('ok' if not bad else '%d FAILED' % bad, len(names)))
    return bad != 0


if __name__ == '__main__':
    sys.exit(main())
