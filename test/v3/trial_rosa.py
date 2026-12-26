"""R7: Rosa's trial (GBA 414, 415), acted by Advance's own scripts (ex/vm9.asm):
the lights come down on the town, she heals whom she can before they close in,
Lunar Asura, the thanks and the gift.

  python3 test/v3/trial_rosa.py [part ..] [-j N] [--shots]

Every part starts at the town's gate (Cecil and Rosa, from a new game) and goes
through the opening scene. all: everybody healed, in time, on foot; some: three;
none: time runs out; fight: one of the five who are no townspeople, the time and
the healed as before after it; nomp: she cannot; menu: the menu among them.
"""
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'test/v3')
sys.path.insert(0, 'tools')
from concurrent.futures import ProcessPoolExecutor, as_completed  # noqa: E402
import trial_cecil as tc  # noqa: E402
from trial_cecil import Room, gf, V, R  # noqa: E402
from retro import BUTTONS  # noqa: E402
from walk import EXT  # noqa: E402

SHOTS = "--shots" in sys.argv
VAR = V + 0x80
TIMER, HEALED = 0x2E, 0x2F
GIFTS = {13: 0x119, 3: 0xD0}                  # White Ring, X-Potion (SNES numbers)
ROSA = 16


def number(k):
    return gf.FIRST_ID + [a for a, _ in gf.NEW_MAPS].index(k)


class Town(Room):
    def __init__(self, name):
        super().__init__(414, name, at=(20, 41, 0), first='e710')
        self.start = self.here()
        self.go(20, 39)
        self.till(lambda: self.here() == 415 and not self.vm()[V + 1])
        self.map, self.crop = number(415), gf.bbox(gf.load_map(tc.ROM, 415))[:2]
        self.shot()
        self.visit(7)                            # the soldier by the gate: the lights come
        self.till(lambda: self.lights() == 3)
        self.e.run(60)
        self.shot()

    def till(self, done):
        for _ in range(30):
            self.idle()
            if done():
                break
            self.e.run(60)

    def var(self, i):
        W = self.vm()
        return W[VAR + 2 * i] | W[VAR + 2 * i + 1] << 8

    def rec(self, n):
        """The nth placed: (id, x, y) or None"""
        W = self.vm()
        for b in range(R + 192, R + 2048, 64):
            if W[b] and W[b + 2] == n:
                return W[b + 1], (W[b + 6] | W[b + 7] << 8) // 16, (W[b + 8] | W[b + 9] << 8) // 16
        return None

    def lights(self):
        W = self.vm()
        return sum(1 for b in range(R + 192, R + 2048, 64) if W[b] and W[b + 3] == 7)

    def mp(self, put=None):
        W = self.e.wram()
        for a in range(0x1000, 0x1140, 0x40):
            if W[a] & 0x1F == ROSA:
                if put is not None:
                    self.e.poke(a + 0x0B, [put & 255, put >> 8])
                return W[a + 0x0B] | W[a + 0x0C] << 8
        return None

    def way(self, x, y):
        """The way there, around the people."""
        full = {(round(p[1]), round(p[2])) for p in self.people() if p[3] and p[0] not in (0xCE, 0xCF, 0xD0)}
        return None if (x, y) in full else self.w.path(x, y, full)

    def stride(self, path):
        """The way walked with the button held (random battles off)."""
        e = self.e
        x, y = self.w.pos()[1:]
        for nx, ny in path:
            d = {(0, -1): 'up', (1, 0): 'right', (0, 1): 'down', (-1, 0): 'left'}[(nx - x, ny - y)]
            e.poke(EXT + 26, [0])
            e.held = {BUTTONS[d]}
            for _ in range(60):
                e.run(1)
                if self.w.pos()[1:] != (x, y):
                    break
            else:
                break
            x, y = nx, ny
        e.held = set()
        e.run(17)

    def visit(self, n, quick=False, at=None):
        """Up to the nth placed, and speak to them. -> False: no way"""
        _, x, y = self.rec(n)
        best = None
        for dx, dy, d in ((0, 1, 'up'), (1, 0, 'left'), (-1, 0, 'right'), (0, -1, 'down')):
            q = (x + dx, y + dy)
            if at and q != at:
                continue
            p = [] if self.w.pos()[1:] == q else self.way(*q)
            if p is not None and (best is None or len(p) < len(best[0])) and (p or self.w.pos()[1:] == q):
                best = p, q, d
        if best is None:
            return False
        if best[0] and quick:
            self.stride(best[0])
        elif best[0]:
            self.w.go(*best[1])
        if self.w.pos()[1:] != best[1]:
            return False
        if not quick:
            self.talk(best[2])
            return True
        e = self.e                               # (as one in a hurry)
        e.press(best[2], 2)
        e.press('a', 3)
        for f in range(900):
            e.run(1)
            W, Q = e.wram(), self.vm()
            busy = Q[V + 1] or Q[R + 128 + 20] or W[0x6B1] or not W[0x6D5]
            if f > 12 and not busy:
                break
            if f % 8 == 7 and W[0x6B1]:
                e.press('a', 3)
        return True

    def route(self, todo):
        """The shortest round to all of them -> [(which one, the cell to speak
        from)]: over every order, cell and level (she may stand above or below)."""
        import numpy as np
        full = {(round(p[1]), round(p[2])) for p in self.people() if p[3] and p[0] not in (0xCE, 0xCF, 0xD0)}
        W = self.e.wram()
        side = ((0, 1), (1, 0), (-1, 0), (0, -1))

        def prop(c):
            return self.w.props(W, *c)[0]

        def spread(start):
            d, line = {start: 0}, [start]
            for c, z in line:
                for dx, dy in side:
                    q = c[0] + dx, c[1] + dy
                    v = prop(q)
                    t = q, z if v & 4 else 2 if v & 0x10 else 1 if v & 0x20 else v & 3
                    if v & 7 and (v & 4 or v & z) and t not in d and q not in full:
                        d[t] = d[c, z] + 1
                        line.append(t)
            return d
        first = spread((self.w.pos()[1:], W[0x6D2]))
        at = [(i, t) for i, n in enumerate(todo) for t in first
              if abs(t[0][0] - self.rec(n)[1]) + abs(t[0][1] - self.rec(n)[2]) == 1]
        far = np.array([[d.get(t, 9999) for _, t in at] for d in (spread(t) for _, t in at)])
        bit = np.array([1 << i for i, _ in at])
        cost = np.full((1 << len(todo), len(at)), 1 << 20)
        came = np.zeros(cost.shape, int)
        for j, (i, t) in enumerate(at):
            cost[1 << i, j] = first[t]
        for some in range(1, 1 << len(todo)):
            if cost[some].min() < 1 << 20:
                way = cost[some][:, None] + far
                k, v = way.argmin(0), way.min(0)
                for j in np.nonzero(some & bit == 0)[0]:
                    to = some | bit[j]
                    if v[j] < cost[to, j]:
                        cost[to, j], came[to, j] = v[j], k[j]
        some = (1 << len(todo)) - 1
        j, tour = int(cost[some].argmin()), []
        self.cells = int(cost[some, j])
        while some:
            tour.append((todo[at[j][0]], at[j][1][0]))
            some, j = some & ~int(bit[j]), int(came[some, j])
        return tour[::-1]

    def heal(self, todo):
        """All of them, by a short way."""
        done = []
        todo = self.route(todo)
        while todo:
            (n, cell), *todo = todo
            t0 = self.var(TIMER)
            a, before = self.var(HEALED), self.mp()
            if not self.visit(n, True, cell) or self.w.pos()[0] != self.map:
                self.log('no %d (%s) at %s' % (n, self.rec(n), self.w.pos()))
                return done
            self.shot()
            cost = before - self.mp()
            if self.var(HEALED) != a + 1 or cost not in (3, 20):
                self.log('%d: healed %d -> %d, %d MP' % (n, a, self.var(HEALED), cost))
                return done
            done.append(n)
            if SHOTS:
                self.log("%d: %d" % (n, t0 - self.var(TIMER)))
        return done

    def end(self, healed):
        """The lights close in: Lunar Asura, the thanks, the way back."""
        e = self.e
        for _ in range(900):                     # (the rest of the time)
            if self.vm()[V + 1]:
                break
            e.run(10)
        for _ in range(60):
            self.idle()
            if self.w.pos()[0] != self.map:
                break
            e.run(60)
            self.shot()
        gift = GIFTS.get(healed)
        ok = self.here() == 413
        if not ok:
            self.log('not back at the door: %s' % (self.w.pos(),))
        if gift is not None and not self.bag(gift):
            ok = False
            self.log('no gift %x' % gift)
        return ok


def everybody():
    r = Town('ros_all')
    seen = r.lights()
    done = r.heal(list(range(1, 14)))
    left = r.var(TIMER) - 10000
    r.log('%d healed, %d of 5000 left' % (len(done), left))
    return r, seen == 3 and len(done) == 13 and left > 0 and r.end(13)


def some():
    r = Town('ros_some')
    done = r.heal([4, 10, 12])
    return r, len(done) == 3 and r.end(3)


def none():
    r = Town('ros_none')
    return r, r.lights() == 3 and r.end(0)


def fight():
    r = Town('ros_fight')
    a = r.heal([13])
    t = r.var(TIMER)
    n = len(r.people())
    ok = r.visit(14)
    r.e.run(200)
    r.idle()
    r.e.run(120)
    r.shot()
    r.log('%d -> %d people, time %d -> %d, healed %d' % (n, len(r.people()), t, r.var(TIMER), r.var(HEALED)))
    return r, (a == [13] and ok and len(r.people()) == n - 1 and t - 2000 < r.var(TIMER) < t and r.var(HEALED) == 1
               and r.lights() == 3 and r.walks())


def nomp():
    r = Town('ros_nomp')
    r.mp(2)
    ok = r.visit(13)
    return r, ok and r.var(HEALED) == 0 and r.mp() == 2 and r.walks()


def menu():
    """The menu and back: the same people, in the same colours, the town red."""
    r = Town('ros_menu')
    e = r.e
    r.w.go(12, 30)

    def look():
        W, v = e.wram(), e.vram()
        out = set()
        for i in [0x400 + 4 * j for j in range(24)] + [0x480 + 4 * j for j in range(24)]:
            if W[i + 1] < 0xE0:
                q = 0x8000 + 32 * (W[i + 2] & ~4 | (W[i + 3] & 1) << 8)
                p = W[i + 3] >> 1 & 7
                out.add((bytes(v[q:q + 32]), bytes(v[q + 128:q + 160]), bytes(W[0xDDB + 32 * p:0xDFB + 32 * p])))
        return out, bytes(W[0xCFB:0xDDB])
    a = look()
    e.press('x', 4)
    e.run(150)
    r.shot()
    e.press('b', 4)
    e.run(170)
    r.shot()
    b = look()
    r.log('%d sprites, %d unlike; the town %s' % (len(a[0]), len(a[0] ^ b[0]), 'same' if a[1] == b[1] else 'changed'))
    return r, len(a[0]) >= 4 and a == b and r.walks()


PARTS = {'all': everybody, 'some': some, 'none': none, 'fight': fight, 'nomp': nomp, 'menu': menu}


tc.SW = next(d for d in tc.TRIALS if 0xA2A in d and 0x8F9 in d)


def one(name):
    import time
    t0 = time.time()
    try:
        r, ok = PARTS[name]()
        r.shot()
        return name, bool(ok), '%.0f s ' % (time.time() - t0) + '; '.join(r.notes[-16:]) + ' at %s' % (r.w.pos(),)
    except Exception:                           # noqa: B902
        import traceback
        return name, False, traceback.format_exc()[-500:]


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
