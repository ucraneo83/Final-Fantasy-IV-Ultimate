"""R7: a trial played from the hub's door to its end, on Advance's own scripts
(ex/vm9.asm). No route is given: the player speaks to everyone, steps on every
trigger and goes through every door until the trial's switches move on, and
fights through the menus.

  python3 test/v3/trial_story.py WHO [--film N] [--no]

What must hold: every switch the story turns on is on at the end, everyone it
shows was drawn, no scene keeps the leader for ever, and the hub is reached
with the trial done. --film N keeps a picture every N frames (sheets of 42).
"""
import ctypes
import subprocess
import sys
from collections import Counter
sys.path.insert(0, 'test')
sys.path.insert(0, 'test/v3')
sys.path.insert(0, 'tools')
import trial_cecil as tc  # noqa: E402
import gba_field as gf  # noqa: E402
import gba_script as gs  # noqa: E402
from retro import Retro, CORES  # noqa: E402
from walk import Walker, max_party  # noqa: E402

CAST = {'0b': 'paladin'}
# who: a switch of his own only, the hub, the door's cell, who is in the party (first event), the switches of the
# story in its order (the last one: done)
WHO = {
    'kain': dict(own=0xA05, beat=0x989, hub=351, at=(12, 37, 0), door=(12, 35), party='e70be801fdbde714e710e906', no=(360,),
                 story=(0x912, 0x916, 0x917, 0x918, 0x91A, 0x91B, 0x91C, 0x91D, 0x91E, 0x91F, 0x920, 0x921, 0x922, 0x923, 0x924,
                        0x9F8, 0x9F9, 0x9FA, 0xA00, 0xA01, 0xA02, 0xA03, 0xA04, 0xA05, 0xA06, 0xA07, 0xA09, 0xA0A, 0x9C2)),
    'edge': dict(own=0x89F, beat=0x991, hub=384, at=(12, 37, 0), door=(12, 35), party='e70be801fdbde714e712e906',
                 story=(0x89D, 0x8A0, 0x8A1, 0x8A2, 0x8A3, 0x8A4, 0x8A5, 0x8A7, 0x8A6)),
    'edward': dict(own=0x871, beat=0x98C, hub=390, at=(12, 37, 0), door=(12, 35), party='e70be801fdbde714e705e906',
                   story=(0x871, 0x872, 0x873, 0x874, 0x875, 0x876, 0x877, 0x878, 0x879, 0x87A, 0x87B, 0x87C, 0x87D,
                          0x87F, 0x880, 0x87E)),
    'rydia': dict(own=0x925, beat=0x98B, hub=416, at=(12, 37, 0), door=(12, 35), party='e70be801fdbde711e714e710e906',
                  story=(0x925, 0x926, 0x927, 0x928, 0x929, 0x92A, 0x92B, 0x930, 0x9C4)),
    'yang': dict(own=0x885, beat=0x98D, hub=418, at=(12, 37, 0), door=(12, 35), party='e70be801fdbde707e714e710e906',
                 story=(0x885, 0x886, 0x887, 0x888, 0x889, 0x88A, 0x88D, 0x88E, 0x88F, 0x890)),
}


class Film:
    def __init__(self, name, every):
        self.name, self.every, self.n, self.f, self.pics = name, every, 0, 0, []
        self.last = None

    def __call__(self, e):
        from PIL import Image, ImageDraw
        self.f += 1
        if self.f % self.every:
            return
        w, h, d = e.rgb()
        d = bytes(d)
        if self.last and sum(a != b for a, b in zip(d[::97], self.last[::97])) < 40:
            return
        self.last = d
        c = Image.new('RGB', (w + 2, h + 12))
        c.paste(Image.frombytes('RGB', (w, h), d), (0, 12))
        ImageDraw.Draw(c).text((1, 0), str(self.f), fill=(255, 255, 0))
        self.pics.append(c)
        if len(self.pics) == 42:
            self.flush()

    def flush(self):
        from PIL import Image
        if not self.pics:
            return
        w, h = self.pics[0].size
        o = Image.new('RGB', (6 * w, (len(self.pics) + 5) // 6 * h))
        for i, q in enumerate(self.pics):
            o.paste(q, (i % 6 * w, i // 6 * h))
        o.save(tc.POOL + 'ts_%s_%02d.png' % (self.name, self.n))
        self.pics, self.n = [], self.n + 1


class Player(Walker):
    """Says no (B) on the maps in self.no, yes elsewhere."""
    no, here = (), None

    @property
    def answer(self):
        return 'b' if self.here and self.here() in self.no else 'a'

    @answer.setter
    def answer(self, v):
        pass


def ways(k):
    """{cell: exit record} of GBA map k, those of its upper floor too."""
    m, (ex, out) = gf.load_map(tc.ROM, k), gf.map_exits(tc.ROM, k)
    out = dict(out)
    if m["flags"] & 8:
        for y, row in enumerate(m["planes"][1]):
            for x, v in enumerate(row):
                if 0 <= v - 0x40 < len(ex):
                    out.setdefault((x, y), ex[v - 0x40])
    return out


class Story(tc.Room):
    ROM = open('rom/ff4u.sfc', 'rb').read()
    dice = None

    def __init__(self, who, every=0, sets=(), at=None, party=None):
        c = WHO[who]
        self.c, self.k, self.name, self.shots, self.notes = c, c['hub'], who, 0, []
        self.SW = c['sw'] if 'sw' in c else next(d for d in tc.TRIALS if c['own'] in d)
        k, x, y, d = (c['hub'],) + c['at'] if at is None else at
        self.goto_map(k)
        rom = tc.POOL + 'ts_%s.sfc' % who
        x0, y0 = self.crop
        ev = (party or c['party']) + ''.join('f2%02x' % self.SW[f] for f in (c['beat'],) + tuple(sets)) + \
            'fe%02x%02x%02x%02xff' % (self.map & 0xFF, d << 6 | x - x0, y - y0, 0x80 if self.map >= 256 else 0)
        subprocess.run(['python3', '-I', 'test/patch_event.py', 'rom/ff4u.sfc', rom, ev], check=True)
        self.e = e = Retro(CORES['.sfc'], rom, 'build/test/v3')
        for f in range(1300):
            if f in (700, 800, 900):
                e.press('start' if f < 900 else 'a', 3)
            if f > 880 and self.dice is not None:    # (what the floor's CRandom takes)
                e.poke(0x678, bytes((self.dice,)))
            if f > 860 and self.pool >= 0:       # (which floor the one id for them is)
                ctypes.memmove(e.lib.retro_get_memory_data(0) + 0x4600, bytes((self.pool,)), 1)
                run9 = bytearray(e.sram()[0x4610:0x4639])         # (the run's list: no floor is in it twice)
                me, was = 0x80 | self.pool, run9[4]
                run9 = bytearray(was if v == me else v for v in run9)
                run9[4] = me
                ctypes.memmove(e.lib.retro_get_memory_data(0) + 0x4610, bytes(run9), len(run9))
            e.run()
            if f > 880:
                fix(e)
            if f > 900 and self.vm()[tc.V] == 1 and self.vm()[tc.V + 2]:
                break
        self.seen, self.film, run, f = set(), Film(who, every) if every else None, e.run, [0]

        def watched(n=1):
            for _ in range(n):
                run()
                f[0] += 1
                if every:
                    self.film(e)
                if f[0] % 20 == 0:              # (the hub clears them)
                    self.seen |= {q for q in c['story'] if self.flag(q)}
        e.run = watched
        self.w = Player(e, log=self.log, assist=True)
        self.w.here, self.w.no = self.here, () if '--yes' in sys.argv else c.get('no', ())
        self.away = self.wait = 0
        self.steps = Counter()
        fix(e)
        max_party(e)
        e.run(60)
        self.idle()

    def log(self, *a):
        self.notes.append(' '.join(map(str, a)))
        print(*a, flush=True)

    def goto_map(self, k):
        i = [a for a, _ in gf.NEW_MAPS].index(k)
        self.pool = i - gf.N_REAL
        self.map, self.crop = gf.FIRST_ID + min(i, gf.N_REAL), gf.bbox(gf.load_map(tc.ROM, k))[:2]

    def flag(self, f):
        n = self.SW[f]
        return self.e.wram()[0x1280 + n // 8] >> (n % 8) & 1

    def state(self):
        return tuple(sorted(f for f in self.SW if self.flag(f)))

    def talkers(self):
        """(id, which of them, where his words are) of all who can be spoken to"""
        W, out, n = self.vm(), [], {}
        for b in range(tc.R + 192, tc.R + 2048, 64):
            if W[b]:
                i = W[b + 1]
                n[i] = n.get(i, -1) + 1
                if W[b + 14] | W[b + 15]:
                    out.append((i, n[i], W[b + 14] | W[b + 15] << 8))
        return out

    def cells(self):
        """The cells the map's script waits for now (its loop, read from the ROM)."""
        import gba_actors as ga
        W, out, seen = self.vm(), [], set()
        b = tc.R + 64
        if not W[b] or not W[b + 20]:
            return []
        bank, pc = W[tc.V + 6], W[b + 21] | W[b + 22] << 8
        size = {'a': 2, 'w': 2, 'b': 1, 's': 2}
        name = {i: n for i, n in enumerate(ga.OPS)}
        while pc not in seen and len(seen) < 200:
            seen.add(pc)
            o = (bank & 0x7F) * 0x8000 + pc - 0x8000 + (0 if bank & 0x80 else 0x400000)
            op = name.get(self.ROM[o])
            if op is None or op == 'END':
                break
            if op in ('TILE', 'LEAVE'):
                x, y, w, h = self.ROM[o + 1:o + 5]
                out += [(x + i, y + j) for i in range(w or 1) for j in range(h or 1)]
            if op in ('GOTO', 'YGOTO'):
                pc = self.ROM[o + 1] | self.ROM[o + 2] << 8
            else:
                pc += 1 + sum(size[t] for t in ga.ARGS.get(op, ''))
        return out

    def find(self, i, n=0):
        W = self.vm()
        for _ in range(400):
            q = [b for b in range(tc.R + 192, tc.R + 2048, 64) if W[b] and W[b + 1] == i][n:n + 1]
            for b in q:
                x, y = W[b + 6] | W[b + 7] << 8, W[b + 8] | W[b + 9] << 8
                if not (x | y) & 15:
                    return x // 16, y // 16
            self.e.run(1)
            W = self.vm()
        return None

    def meet(self, i, n=0, again=3):
        """As Room's; else across a counter."""
        c = self.find(i, n)
        if c is None:
            return False
        x, y = c
        spots = [(x + k * dx, y + k * dy, d) for k, dirs in ((1, 4), (2, 1))
                 for dx, dy, d in ((0, 1, 'up'), (1, 0, 'left'), (-1, 0, 'right'), (0, -1, 'down'))[:dirs]]
        for px, py, d in spots:
            if self.w.pos()[1:] == (px, py) or self.w.path(px, py):
                self.w.go(px, py)
                if self.w.pos()[1:] == (px, py):
                    self.heard = False
                    self.talk(d)
                    if not self.heard and again and self.find(i, n) not in (None, c):
                        return self.meet(i, n, again - 1)            # (she had walked on: nobody said anything)
                    return True
                if self.find(i, n) != c:
                    return self.meet(i, n, again - 1) if again else False
        return False

    def talk(self, d):
        """As Room's; heard: a script had the leader."""
        run = self.e.run

        def listen(m=1):
            run(m)
            self.heard = self.heard or bool(self.vm()[tc.V + 1])
        self.e.run = listen
        try:
            super().talk(d)
        finally:
            self.e.run = run

    heard = False

    def out(self, x, y):
        """Through the exit at (x, y): walk there, or press on over it."""
        m = self.w.pos()[0]
        if self.w.pos()[1:] == (x - self.crop[0], y - self.crop[1]):     # (on it: off it, and back)
            for d in ('down', 'up', 'left', 'right'):
                if self.w.step(d):
                    self.idle()
                    break
        if self.w.go(x - self.crop[0], y - self.crop[1]) and self.w.pos()[0] == m:
            for d in ('down', 'up', 'left', 'right'):
                if self.w.pos()[0] == m and self.w.pos()[1:] == (x - self.crop[0], y - self.crop[1]):
                    self.w.step(d)
        self.idle()
        return self.w.pos()[0] != m

    def back(self):
        """Somebody strolled into a way one cell wide (Kain's trial, map 355,
        2026-12-31: a man between him and the door): out of it, and let him by."""
        W, (_, x, y) = self.e.wram(), self.w.pos()
        near = [(abs(len(p) - 5), q) for q in ((x + i, y + j) for i in range(-5, 6) for j in range(-5, 6))
                if q != (x, y) and q not in self.cells() and not self.w.props(W, *q)[1] & 0x90
                for p in (self.w.path(*q),) if p and len(p) < 9]
        if near:
            self.w.go(*min(near)[1])
            self.e.run(300)

    def puzzle(self, k):
        """One more step on a floor that takes more than each thing once: the
        reachable cell stepped on the least (doors, tiles that send him off)."""
        here = self.w.pos()[1:]
        ok = sorted((self.steps[k, q], q) for q in self.cells() if q != here and self.w.path(*q) is not None)
        if not ok or sum(self.steps.values()) > 60:
            return False
        self.steps[k, ok[0][1]] += 1
        self.w.go(*ok[0][1])
        self.e.run(30)
        self.log('    again %d %s -> %s' % (k, ok[0][1], self.w.pos()))
        return True

    def play(self, limit=400):
        c, tried, ever, state, ends, away = self.c, set(), set(), None, (self.c['story'] or (0,))[-1], False
        for turn in range(limit):
            self.idle()
            k = self.here()
            if k is None:
                self.log('left the ruins', self.w.pos())
                return False
            if k == c['hub'] and away and ends in self.seen or 'floor' in c and k not in c['floor']:
                return True
            self.goto_map(k)
            self.w.shops = True
            self.w.never = set(self.cells()) if k == 476 else ()      # (down the waterfalls)
            away = away or k != c['hub']
            s = self.state()
            if s != state:
                self.log('%3d map %d %s + %s - %s' % (turn, k, self.w.pos()[1:], ' '.join('%x' % f for f in s if not state or f not in state),
                                                     ' '.join('%x' % f for f in state or () if f not in s)))
                state, tried, self.used, self.wait = s, set(), Counter(), 0
                self.e.save_state(tc.POOL + 'ts_%s_%02d.state' % (self.name, turn))
            if k == c['hub']:
                todo = [('step', k) + (c['door'][0] - self.crop[0], c['door'][1] - self.crop[1])]
            else:
                new = [('talk', k) + t for t in self.talkers()]
                todo = [t for t in new if t not in ever] + [('step', k) + q for q in self.cells()]
                if ('again', k) in tried:
                    todo = new + todo
            todo = [t for t in todo if t not in tried]
            if todo:
                t = todo[0]
                tried.add(t)
                ever.add(t)
                if t[0] == 'talk':
                    ok = self.meet(t[2], t[3])
                else:
                    x, y = t[2:]
                    ok = self.w.path(x, y) is not None and self.w.go(x, y)
                if ok:
                    self.e.run(30)
                    self.log('    %s %d %s -> %s' % (t[0], k, '%02x.%d' % t[2:4] if t[0] == 'talk' else t[2:], self.w.pos()))
                continue
            who = {t[0] for t in self.talkers()}      # (a floor's things, a lift, let him by)
            full = {(p[1] + self.crop[0], p[2] + self.crop[1]) for p in self.people() if p[0] in who or 'floor' not in c}
            ex = [(self.used[k, (x, y) if 'floor' in c else v[:3]], x, y, v[:3]) for (x, y), v in ways(k).items()]
            if k == c['hub']:                   # (its own door, not on to the ruins)
                ex = [q for q in ex if q[2] == 34]
            free = sorted(q for q in ex if q[1:3] not in full and self.w.path(q[1] - self.crop[0], q[2] - self.crop[1]) is not None)
            if not free or sum(self.used.values()) > 90:
                if self.wait < 12 and any(q[1:3] in full for q in ex):
                    self.wait += 1              # (someone strolls in the doorway)
                    self.e.run(90)
                    continue
                if 'floor' in c and self.puzzle(k):
                    continue
                if ('again', k) in tried:
                    self.log('stuck on %d' % k, self.w.pos(), self.people())
                    return False
                tried.add(('again', k))
                continue
            if free[0][0] > 0 and ('again', k) not in tried:
                tried.add(('again', k))         # (all of it, once more)
                continue
            _, x, y, to = free[0]
            self.used[k, (x, y) if 'floor' in c else to] += 1
            ok = self.out(x, y)
            self.log('    out %d (%d,%d) -> %s %s' % (k, x, y, self.here(), ok))
            if not ok and self.here() == k:
                self.back()
        return False


def fix(e):
    """The test's guests get their own class (an event's $E7 gives none)."""
    cls = {16: 5, 20: 1, 17: 11, 18: 12, 7: 6, 11: 9, 5: 4, 14: 10, 8: 7, 9: 8}
    W = e.wram()
    for b in range(0x1000, 0x1140, 0x40):
        if W[b] and not W[b + 1] & 15 and W[b] & 31 in cls:
            e.poke(b + 1, [W[b + 1] & 0xF0 | cls[W[b] & 31]])


if __name__ == '__main__':
    who = sys.argv[1]
    every = int(sys.argv[sys.argv.index('--film') + 1]) if '--film' in sys.argv else 0
    r = Story(who, every)
    if '--from' in sys.argv:                    # (a state kept on the way)
        r.e.load_state(tc.POOL + 'ts_%s_%s.state' % (who, sys.argv[sys.argv.index('--from') + 1]))
    ok = r.play()
    miss = [hex(f) for f in r.c['story'] if f not in r.seen]
    print(who, 'played', len(r.notes), 'lines')
    if every:
        r.film.flush()
    print(who, 'missing:', miss, '-> ok' if ok and not miss else '-> FAIL')
