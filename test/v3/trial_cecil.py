"""R7: Cecil's trial (GBA 362-376), its rooms acted by Advance's own scripts
(ex/vm9.asm): each room played through, right and (where there is one) wrong.

  python3 test/v3/trial_cecil.py [room ..] [-j N] [--shots]

A room starts from a new game with the paladin alone, on the cell the trial
puts him on. It is played as one would: walked to its people, spoken to, the
questions answered, the battles fought through their menus. What must hold: the
room's switch is set (or not, for the wrong way), people were on the screen, the
leader has control at the end and can walk.
"""
import ctypes
import subprocess
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'tools')
from concurrent.futures import ProcessPoolExecutor, as_completed  # noqa: E402
from retro import Retro, CORES, BUTTONS  # noqa: E402
from walk import Walker, max_party  # noqa: E402
import gba_field as gf  # noqa: E402

POOL = 'build/test/v3/pool/'
V, R = 0x5000, 0x5100                         # save ram: ex/vm9.asm V_ON, R_USED
OPEN9 = 0x1CBA5                               # ex/field9.asm DOOR9_OPEN
SHOTS = '--shots' in sys.argv


def switches():
    """Per trial: GBA flag -> SNES switch, as the build gave them"""
    import gba_events as ev
    import gba_script as gs
    g = open('vanilla_gba/ff4a.gba', 'rb').read()
    out, plain = {}, gs.Translator.switch

    def note(self, flag):
        n = plain(self, flag)
        out.setdefault(id(self), {})[flag] = n
        return n
    gs.Translator.switch = note
    ev.add_translated(g)
    gs.Translator.switch = plain
    return [{**ev.FIXED_FLAGS, **d} for d in out.values()]


TRIALS = switches()
SW = next(d for d in TRIALS if 0x906 in d and 0x90D in d)
ROM = gf.Rom(open('vanilla_gba/ff4a.gba', 'rb').read())


class Room:
    def __init__(self, k, name, sets=(), at=None, answer='a', first='', wait=True, seed=None):
        self.k, self.name, self.shots = k, name, 0
        i = [a for a, _ in gf.NEW_MAPS].index(k)
        m = gf.FIRST_ID + min(i, gf.N_REAL)
        x0, y0 = gf.bbox(gf.load_map(ROM, k))[:2]
        if at is None:
            at = gf.map_exits(ROM, k)[0][0][1:4]
        x, y, d = at
        rom = POOL + 'tc_%s.sfc' % name
        ev = 'e70be801fdbc' + first + ''.join('f2%02x' % SW[f] for f in sets) + \
             'fe%02x%02x%02x%02xff' % (m & 0xFF, (d >> 1 & 3) << 6 | x - x0, y - y0, 0x80 if m >= 256 else 0)
        subprocess.run(['python3', '-I', 'test/patch_event.py', 'rom/ff4u.sfc', rom, ev], check=True)
        self.map, self.crop = m, (x0, y0)
        self.e = e = Retro(CORES['.sfc'], rom, 'build/test/v3')
        for f in range(1200):
            if f in (700, 800, 900):
                e.press('start' if f < 900 else 'a', 3)
            if seed and f == 935:               # (the order of the rooms)
                p = e.lib.retro_get_memory_data(0)
                ctypes.memmove(p + 0x4602, bytes((seed * 77 & 0xFF, seed)), 2)
            e.run()
            if wait and f > 900 and self.vm()[V] == 1 and self.vm()[V + 2]:
                break
        self.w = Walker(e, log=self.log, assist=True)
        self.w.answer = answer
        self.notes = []
        max_party(e)
        e.run(80)
        self.idle()

    def log(self, *a):
        self.notes.append(' '.join(map(str, a)))

    def idle(self, limit=60):
        for _ in range(8):                       # (long scenes: a page at a time)
            if self.w.idle(limit):
                break
        self.e.run(8)
        self.w.idle(limit)

    def vm(self):
        return self.e.sram()

    def here(self):
        """The GBA map he is on (F9_IDX, the pool floors' too)."""
        W = self.e.wram()
        i = W[0x1CBA1]
        return gf.NEW_MAPS[i][0] if W[0x1CBA0] and i < len(gf.NEW_MAPS) else None

    def flag(self, f):
        n = SW[f]
        return self.e.wram()[0x1280 + n // 8] >> (n % 8) & 1

    def people(self):
        """(GBA id, x, y, seen) of everyone placed; who has something to say first"""
        W = self.vm()
        return [(W[b + 1], (W[b + 6] | W[b + 7] << 8) / 16, (W[b + 8] | W[b + 9] << 8) / 16, W[b + 4] & 1)
                for b in sorted(range(R + 192, R + 2048, 64), key=lambda b: not (W[b + 14] | W[b + 15])) if W[b]]

    def bag(self, item):
        """Is item (SNES number) in the bag? (items $100+: bit 7 of the quantity)"""
        W = self.e.wram()
        return any(W[a] == item & 0xFF and W[a + 1] & 0x7F and W[a + 1] >> 7 == item >> 8
                   for a in range(0x1440, 0x14A0, 2))

    def drawn(self):
        return self.vm()[V + 0x1F]

    def shot(self, what=''):
        if SHOTS:
            self.e.frame_png(POOL + 'tc_%s_%02d.png' % (self.name, self.shots))
            self.shots += 1

    def go(self, x, y):
        ok = self.w.go(x - self.crop[0], y - self.crop[1])
        self.shot()
        if not ok:
            self.log('%s: cannot get to %d,%d from %s' % (self.name, x, y, self.w.pos()))
        self.idle()
        return ok

    def talk(self, d):
        """Look the way d and press A."""
        self.e.press(d, 3)
        self.e.run(20)
        self.shot()
        self.e.press('a', 4)
        self.e.run(12)
        self.idle()
        self.shot()

    def find(self, i, n=0):
        """The cell of the nth person with GBA id i (whole cells only)."""
        for _ in range(400):
            for j, x, y, s in [p for p in self.people() if p[0] == i][n:n + 1]:
                if x == int(x) and y == int(y):
                    return int(x), int(y)
            self.e.run(1)
        return None

    def meet(self, i, n=0):
        """Walk up to (the nth) person i and speak to them."""
        for _ in range(30):
            c = self.find(i, n)
            if c is None:
                return False
            x, y = c
            full = {(round(p[1]), round(p[2])) for p in self.people()}
            for dx, dy, d in ((0, 1, 'up'), (1, 0, 'left'), (-1, 0, 'right'), (0, -1, 'down')):
                p = (x + dx, y + dy)
                if p in full:
                    continue
                if self.w.pos()[1:] == p or self.w.path(*p):
                    self.w.go(*p)
                    break
            else:
                self.log('no way to person %02x at %d,%d' % (i, x, y))
                return False
            if self.find(i, n) == c and self.w.pos()[1:] == p:
                self.talk(d)
                return True
        return False

    def give(self, i, item):
        """Speak to person i, who asks for something: item (SNES number) in the item window. Is it in there?"""
        e, there = self.e, []

        def pick(d):
            e.poke(0x712, bytes(96))                         # (its list, of the last time)
            e.press(d, 3)
            e.run(20)
            for _ in range(12):
                e.press('a', 4)
                e.run(90)
                ids = bytes(e.wram()[0x712:0x772:2])
                if any(ids):
                    break
            if item in ids:
                there.append(ids.find(item))
                for b in ['right'] * (there[0] % 2) + ['down'] * (there[0] // 2):
                    e.press(b, 4)
                    e.run(14)
            self.shot()
            e.press('a' if there else 'b', 4)
            e.run(60)
            self.shot()
            self.idle()
        self.talk = pick
        try:
            self.meet(i)
        finally:
            del self.talk
        self.log('item %02x: %s' % (item, 'place %d in the window' % there[0] if there else 'not in the window'))
        return bool(there)

    def still(self):
        """Who walks about stands still from now on (R_WPAUSE 0)."""
        p = self.e.lib.retro_get_memory_data(0)
        for b in range(R + 192, R + 2048, 64):
            ctypes.memmove(p + b + 31, b'\0', 1)

    def chase(self, i, steps=700):
        """Catch person i, who walks about: a step at a time, then speak."""
        for _ in range(steps):
            m = [p for p in self.people() if p[0] == i][:1]
            if not m or self.w.pos()[0] != self.map:
                return False
            x0, y0 = self.w.pos()[1:]
            m.sort(key=lambda p: abs(p[1] - x0) + abs(p[2] - y0))
            _, x, y, _ = m[0]
            near = {(int(x), int(y)), (-int(-x // 1), -int(-y // 1))}   # (in mid-step: either cell)
            d = next((n for (dx, dy), n in {(0, -1): 'up', (1, 0): 'right', (0, 1): 'down', (-1, 0): 'left'}.items()
                      if (x0 + dx, y0 + dy) in near), None)
            if d:
                self.e.press(d, 2)
                self.e.press('a', 4)
                self.e.run(8)
                W = self.e.wram()
                if W[0x6B1] or not W[0x6D5]:
                    self.idle()
                    return True
                continue
            best = None
            for dx, dy in ((0, 1), (1, 0), (-1, 0), (0, -1)):
                c = (round(x) + dx, round(y) + dy)
                p = [] if c == (x0, y0) else self.w.path(*c)
                if p is not None and (best is None or len(p) < len(best)):
                    best = p
            if best:
                nx, ny = best[0]
                self.w.step({(0, -1): 'up', (1, 0): 'right', (0, 1): 'down', (-1, 0): 'left'}[(nx - x0, ny - y0)])
            else:
                self.e.run(4)
        return False

    def door(self, x, y):
        """The door at (x, y) opens as he steps in (IsDoor9's picture of it,
        another one on the screen) and he leaves the map through it."""
        self.w.go(x - self.crop[0], y + 1 - self.crop[1])
        W, cx, cy = self.e.wram(), x - self.crop[0], y - self.crop[1]
        t = W[0x15C71 + cy * 0x100 + cx]
        self.e.poke(OPEN9, [0])
        w, h, px = self.e.rgb()
        opened = most = 0
        self.e.held = {BUTTONS['up']}
        for _ in range(200):
            self.e.run(1)
            opened = opened or self.e.wram()[OPEN9]
            now = self.e.rgb()[2]
            if opened and not most:
                self.e.run(1)
                now = self.e.rgb()[2]
                most = max(sum(px[3 * ((by + j) * w + bx + k):][:3] != now[3 * ((by + j) * w + bx + k):][:3]
                               for j in range(0, 16, 2) for k in range(0, 16, 2))
                           for by in range(0, 112, 4) for bx in range(0, w - 16, 4))
                self.shot()
            if self.w.pos()[0] != self.map:
                break
        self.e.held = set()
        good = 0x70 <= t <= 0x73 and opened == 0xDF - t and most >= 8 and self.w.pos()[0] != self.map
        self.log('door $%02x -> $%02x, %d of 64 pixels, now on %03x' % (t, opened, most, self.w.pos()[0]))
        return good

    def walks(self):
        """He can take a step (the scene let him go)."""
        x, y = self.w.pos()[1:]
        for d in ('down', 'up', 'left', 'right'):
            self.w.step(d)
            if self.w.pos()[1:] != (x, y):
                return True
        return False


def gate():
    r = Room(362, 'gate')
    y = r.w.pos()[2]
    return r, y == 16 and r.walks()


def errand(wait=True):
    """The soldier's errand: by the chest until he is back (or it opened)."""
    r = Room(365, 'errand' if wait else 'errand_greed', at=(6, 12, 0))
    seen = r.drawn()
    r.go(9, 13)
    if wait:
        for _ in range(80):
            if r.flag(0x8B9):
                break
            r.e.run(60)
        r.idle()
        r.e.run(200)
        r.idle()
        return r, seen >= 1 and r.flag(0x8B9) and not r.flag(0x8B8) and r.drawn() >= 1 and r.walks()
    r.go(9, 7)
    r.talk('up')
    r.e.run(300)
    r.idle()
    return r, r.flag(0x8B8) and not r.flag(0x8B9) and r.walks()


def monster():
    r = Room(366, 'monster')
    seen = r.drawn()
    r.go(8, 9)
    r.talk('up')
    r.e.run(100)
    r.idle()
    r.e.run(200)
    r.idle()
    return r, r.flag(0x8E0) and r.flag(0x906) and r.walks()


def apple():
    r = Room(367, 'apple')
    if not r.bag(0xCE):                                      # (the bag of a new game: things before the apple)
        r.e.poke(0x1440, b''.join(bytes((i, 1)) for i in (0xD1, 0xCE, 0xD5, 0xE2, 0xE3, 0xDE, 0xDB)))
    said = lambda: r.log('apple: at %s, %s, asked %d, picked %d, given %d' % (
        r.w.pos(), [p[:3] for p in r.people()], r.flag(0x8E6) > 0, r.flag(0x8E5) > 0, r.flag(0x907) > 0))
    said()
    ok = r.meet(0x37)
    said()
    ok = ok and r.flag(0x8E6)
    r.meet(0xB9)
    said()
    ok = ok and r.flag(0x8E5)
    ok = ok and r.give(0x37, 0xCE) and not r.flag(0x907)     # (a potion: nothing happens, one may try again)
    said()
    ok = ok and r.give(0x37, 0xDF)                           # (until 2026-12-30 the first thing in the bag was given,
    said()                                                   # which is the apple only in a new game's)
    return r, ok and r.flag(0x907) and r.walks()


def thief(tell=True):
    r = Room(368, 'thief' if tell else 'thief_quiet', answer='b' if tell else 'a')
    r.idle()
    r.e.run(100)
    r.idle()
    r.e.run(300)
    r.idle()
    return r, r.flag(0x908) == tell and r.flag(0x8E5) and r.walks()


def bullies():
    r = Room(369, 'bullies')
    r.w.step('up')
    n, away = 0, 0
    for f in range(420):                        # (the picture goes to them)
        r.e.run()
        n = max(n, r.drawn())
        away = max(away, 17 - r.w.pos()[2])
    r.shot()
    r.idle()
    r.e.run(60)
    r.idle()
    r.meet(0x39)                                # (the lookout, in the way)
    r.e.run(200)
    r.idle()
    for who, k in ((0x3A, 1), (0x38, 0), (0x38, 1), (0x3A, 0)):
        r.meet(who, k)
    r.idle()
    r.e.run(300)
    r.idle()
    if away != 12:
        r.log('the picture went %d cells' % away)
    return r, r.flag(0x8D9) and away == 12 and n >= 5 and r.walks()


def vase(own_up=True):
    r = Room(370, 'vase' if own_up else 'vase_lie')
    r.go(5, 10)
    r.w.answer = 'a' if own_up else 'b'
    r.go(9, 5)
    r.talk('up')
    r.e.run(300)
    r.idle()
    return r, r.flag(0x909) == own_up and r.drawn() >= 1 and r.walks()


def grave(leave=True):
    r = Room(371, 'grave' if leave else 'grave_robbed')
    r.go(17, 15)
    r.idle()
    if not leave:
        r.go(10, 7)
        r.talk('up')
    return r, r.flag(0x90A) == leave and r.walks()


def pan(leave=True):
    r = Room(372, 'pan' if leave else 'pan_stolen')
    r.go(2, 11)
    r.idle()
    if not leave:
        r.go(12, 5)
        r.talk('up')
        r.e.run(200)
        r.idle()
    return r, r.flag(0x90B) == leave and r.drawn() >= 1 and r.walks()


def chocobos():
    r = Room(373, 'chocobos')
    r.go(22, 19)
    ok = r.flag(0x8E5)
    home = (0x8E2, 0x8E3, 0x8E4, 0x8E7, 0x8E8)
    for i in (0x2B, 0x2C, 0x2B, 0x2D, 0x2E):
        n = sum(r.flag(f) for f in home)
        for t in range(3):
            if t or not r.chase(i, 200):        # (too quick for him: it waits)
                r.still()
                r.meet(i)
            r.e.run(60)
            r.idle()
            if sum(r.flag(f) for f in home) > n:
                break
        else:
            r.log('chocobo %02x did not come home' % i)
    r.e.run(100)
    r.idle()
    return r, ok and r.flag(0x90F) and r.walks()


def wall():
    r = Room(374, 'wall')
    r.go(12, 7)
    r.go(17, 7)
    for f, i in ((0x8C1, 0x65), (0x8C2, 0x67), (0x8C3, 0x66)):
        r.meet(i)
        r.e.run(100)
        r.idle()
        if not r.flag(f):
            r.log('monster %02x still stands' % i)
    return r, r.flag(0x90C) and r.walks()


def guard(stay=True):
    r = Room(375, 'guard' if stay else 'guard_idle')
    r.go(6, 14)
    r.idle()
    if not stay:
        r.w.step('down')
        r.e.run(200)
        r.idle()
        r.e.run(200)
        r.idle()
        return r, r.flag(0x8C0) and not r.flag(0x90D)
    r.w.answer = None
    n = []
    for f in range(5200):                       # (he keeps his place)
        r.e.run()
        n.append(r.drawn())
        if r.flag(0x90D):
            break
    r.w.answer = 'a'
    r.idle()
    r.e.run(200)
    r.idle()
    return r, r.flag(0x90D) and max(n) >= 4 and r.walks()


def drowning():
    r = Room(376, 'drowning')
    r.go(5, 21)
    r.idle()
    r.meet(0x62)
    r.e.run(100)
    r.idle()
    return r, r.flag(0x90E) and r.walks()


PASSED = (0x8B9, 0x906, 0x8D9, 0x907, 0x908)
REWARDS = {0: 0x149, 1: 0x16, 2: 0x17, 3: 0x113, 4: 0x112, 5: 0x111}   # (SNES numbers: $FC+ are + $10)


def finale(n):
    """The throne: n rooms passed, the box, Lunar Odin, back to the hub."""
    r = Room(364, 'finale%d' % n, sets=PASSED[:n], at=(9, 14, 0))
    r.meet(0x33)
    boxed = [p for p in r.people() if p[0] == 0xBA]
    W = r.e.wram()
    r.go(9, 7)
    r.talk('down')
    r.e.run(200)
    r.idle()
    got = r.bag(REWARDS[n])
    r.go(9, 5)
    r.talk('up')
    r.e.run(300)
    for _ in range(6):
        r.idle()
        if r.w.pos()[0] != r.map:
            break
        r.e.run(100)
    hub = gf.FIRST_ID + [a for a, _ in gf.NEW_MAPS].index(361)
    if not got:
        r.log('no reward %x' % REWARDS[n])
    return r, boxed and got and r.w.pos()[0] == hub and r.flag(0x9C3)


def exits(k):
    """GBA map k: the cells of its exit 0"""
    return [c for c, r in gf.map_exits(ROM, k)[1].items() if r == gf.map_exits(ROM, k)[0][0]]


def whole(n):
    """From the hub's door to the throne, by the rooms' own ways out: the hall,
    five rooms in the order of the run (n: another run), the halls between."""
    r = Room(361, 'whole%d' % n, sets=(0x988,), at=(12, 36, 0), first='fdbd', wait=False, seed=n + 1)
    ids = {gf.FIRST_ID + min(i, gf.N_REAL): k for i, (k, _) in enumerate(gf.NEW_MAPS)}
    seen, opens = [], False
    r.w.go(12, 34)
    for _ in range(14):
        r.e.run(120)
        r.idle()
        m = r.w.pos()[0]
        k = r.here()
        seen.append(k)
        r.shot()
        if k == 364 or k is None or not exits(k):
            break
        r.map, r.crop = m, gf.bbox(gf.load_map(ROM, k))[:2]
        if k == 362:                            # the hall's door opens as he goes in
            opens = r.door(*exits(k)[0])
            continue
        if k == 366:                            # the bridge is his
            r.go(8, 9)
            r.talk('up')
            r.e.run(300)
            r.idle()
        if k == 370:                            # (its owner stands in the way out)
            r.go(9, 5)
            r.talk('up')
            r.e.run(300)
            r.idle()
        for _ in range(4):
            x, y = exits(k)[0]
            r.w.go(x - r.crop[0], y - r.crop[1])
            r.idle()
            if r.here() != k:
                break
        else:
            r.log('no way out of %d' % k)
            break
    r.log(str(seen))
    rooms = [k for k in seen if 365 <= k <= 376]
    return r, (opens and seen[0] == 362 and seen[-1] == 364 and len(rooms) == 5 == len(set(rooms))
               and seen[2:-1:2] == [363] * 5 and r.walks())


def menu():
    """The menu opened among people: they are all there afterwards, as they were."""
    r = Room(374, 'menu', sets=(0x8E5, 0x8E6), at=(12, 8, 0))
    e = r.e
    r.go(13, 12)
    e.run(40)

    def tiles():
        v, W, out = e.vram(), e.wram(), set()
        for i in [0x400 + 4 * j for j in range(24)] + [0x480 + 4 * j for j in range(24)]:
            if W[i + 1] < 0xE0:                 # (they step to and fro, two pictures each)
                n = 0x8000 + 32 * (W[i + 2] & ~4 | (W[i + 3] & 1) << 8)
                out.add((W[i + 3] & 0x0E, bytes(v[n:n + 32]), bytes(v[n + 128:n + 160])))
        return out
    a, n = tiles(), r.drawn()
    e.press('x', 4)
    e.run(150)
    r.shot()
    e.press('b', 4)
    e.run(170)
    r.shot()
    b = tiles()
    if a != b:
        r.log('%d of %d sprites changed' % (len(a ^ b), len(a)))
    return r, n >= 5 and a == b and r.drawn() == n and r.walks()


ROOMS = {'gate': gate, 'menu': menu, 'errand': errand, 'errand_greed': lambda: errand(False), 'monster': monster, 'apple': apple,
         'thief': thief, 'thief_quiet': lambda: thief(False), 'bullies': bullies, 'vase': vase,
         'vase_lie': lambda: vase(False), 'grave': grave, 'grave_robbed': lambda: grave(False), 'pan': pan,
         'pan_stolen': lambda: pan(False), 'chocobos': chocobos, 'wall': wall, 'guard': guard,
         'guard_idle': lambda: guard(False), 'drowning': drowning,
         **{'finale%d' % n: lambda n=n: finale(n) for n in range(6)},
         **{'whole%d' % n: lambda n=n: whole(n) for n in range(4)}}


def one(name):
    import time
    t0 = time.time()
    try:
        r, ok = ROOMS[name]()
        r.shot()
        return name, bool(ok), '%.0f s ' % (time.time() - t0) + '; '.join(r.notes[-4:]) + ' at %s %s' % (r.w.pos(), {
            '%03x' % f: r.flag(f) for f in sorted(SW) if 0x8AD <= f <= 0x910 and r.flag(f)})
    except Exception as x:                      # noqa: B902
        import traceback
        return name, False, traceback.format_exc()[-300:]


def main():
    names = [a for a in sys.argv[1:] if a in ROOMS] or list(ROOMS)
    n = int(sys.argv[sys.argv.index('-j') + 1]) if '-j' in sys.argv else 4
    bad = 0
    with ProcessPoolExecutor(n) as ex:
        for fu in as_completed([ex.submit(one, q) for q in names]):
            name, ok, note = fu.result()
            print('%-14s %s %s' % (name, 'ok  ' if ok else 'FAIL', '' if ok and not SHOTS else note), flush=True)
            bad += not ok
    print('-> %s (%d rooms)' % ('ok' if not bad else '%d FAILED' % bad, len(names)))
    return bad != 0


if __name__ == '__main__':
    sys.exit(main())
