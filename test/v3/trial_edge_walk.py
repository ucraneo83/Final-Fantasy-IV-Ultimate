"""R5: Edge's trial walked from the start to the boss (GBA 385-389), with
the walker (test/walk.py) and the guide's route.

  python3 test/v3/trial_edge_walk.py          # from the start
  python3 test/v3/trial_edge_walk.py 7        # from leg 7's saved state

The party: Cecil (11), Edge (18), Kain (20), Rosa (16), Yang (7), level 99
with every stat maxed (test/walk.py max_party); warped to 385 (16,21), where the
intro ends. Each leg ends with a check; a state is saved after each
(build/test/v3/pool/ew_N.st); a failed leg prints the live map.
"""
import subprocess
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'tools')
sys.path.insert(0, 'build')
from retro import Retro, CORES  # noqa: E402
from walk import Walker, max_party  # noqa: E402
import gba_field as gf  # noqa: E402

SNES = {k: gf.FIRST_ID + i for i, (k, _) in enumerate(gf.NEW_MAPS)}
GBA = {v: k for k, v in SNES.items()}
POOL = 'build/test/v3/pool/'


def trigger_kinds():
    """(GBA map, x, y) -> R a fall, C a counter (cracks, then falls), B a
    battle, S anything else (switches, doors, text)."""
    import gba_events as ge
    ge.add_translated(open('vanilla_gba/ff4a.gba', 'rb').read())
    out = {}
    for k in range(385, 390):
        for x, y, name in ge.MAP_TILES.get(k, []):
            evs = [ev for _, ev in ge.TRIGGERS[name] if ev]
            cmds = [c[0] for ev in evs for c in ge.EVENTS[ev]]
            fall = 'randwarp' in cmds and len(evs) == 1 or 'gbawarp_any' in cmds
            out[(k, x, y)] = ('R' if fall else
                              'C' if 'randwarp' in cmds else 'B' if 'battle' in cmds else 'S')
    return out


class TrapWalker(Walker):
    """The walker with the trials' traps: falls and battles never on the way,
    a counter floor once (a second step breaks it), other triggers dear."""
    def __init__(self, e, kinds):
        super().__init__(e)
        self.kinds, self.used = kinds, set()

    def path(self, gx, gy, blocked=()):
        import heapq
        W = self.e.wram()
        w, h = W[0x1CBB0], W[0x1CBB1]
        m, x0, y0 = self.pos()
        k = GBA.get(m)
        dist, prev, q = {(x0, y0): 0}, {(x0, y0): None}, [(0, x0, y0)]
        while q:
            d, x, y = heapq.heappop(q)
            if (x, y) == (gx, gy):
                out, c = [], (x, y)
                while prev[c]:
                    out.append(c)
                    c = prev[c]
                return out[::-1]
            if d > dist[(x, y)]:
                continue
            for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
                n = (x + dx, y + dy)
                if not (0 <= n[0] < w and 0 <= n[1] < h) or n in blocked:
                    continue
                p0, p1 = self.props(W, *n)
                if not p0 & 3:
                    continue
                cost = 1
                if p1 & 0x80 and n != (gx, gy):
                    t = self.kinds.get((k, n[0], n[1]), 'S')
                    if t in 'RB' or (t == 'C' and (k,) + n in self.used):
                        continue
                    cost = 40 if t == 'C' else 30
                nd = d + cost
                if nd < dist.get(n, 1 << 30):
                    dist[n], prev[n] = nd, (x, y)
                    heapq.heappush(q, (nd, n[0], n[1]))
        return None

    def step(self, d):
        ok = super().step(d)
        if self.landed and GBA.get(self.landed[0]) == 385:
            self.used.clear()                    # (385's entry mends them all)
        if self.landed:
            m, x, y = self.landed
            if self.kinds.get((GBA.get(m), x, y)) == 'C':
                self.used.add((GBA.get(m), x, y))
        return ok

# (what, args, expected GBA map after, expected cell or None, note)
LEGS = [
    ('go', (10, 10), 386, (21, 36), "the left door (hidden way past the pillar)"),
    ('go', (24, 34), 386, (24, 34), 'the switch right of the door: its door opens'),
    ('go', (18, 28), 386, (18, 28), 'the far left of three switches'),
    ('keyfights', (19, 28, 2), 386, (19, 28), 'Palace Guards (the battle switch): 2 Keys'),
    ('go', (25, 23), 387, (25, 31), 'through its door, the stairs on the right'),
    ('go', (25, 27), 388, (13, 10), 'up the stairs again'),
    ('go', (8, 5), 386, None, 'the lord of this castle: dropped'),
    ('go', (24, 34), 386, (24, 34), 'the right switch again (the doors reset)'),
    ('go', (18, 28), 386, (18, 28), 'the far left switch again'),
    ('go', (25, 23), 386, (2, 24), 'upstairs: 387, the cracked wall, dropped'),
    ('via', ((4, 24), (5, 24), (6, 24), (6, 23)), 386, (6, 23),
     'the red switch (over one slightly cracked floor)'),
    ('via', ((6, 24), (6, 25), (5, 25), (4, 25), (4, 23), (4, 21), (5, 21)), 386, (5, 21),
     'back over the other one, the red door opens'),
    ('go', (5, 19), 386, (5, 19), 'through it'),
    ('go', (29, 25), 386, (29, 25), "the guide's purple switch (over a crack)"),
    ('go', (34, 38), 385, None, 'not back over it: south, out to 385'),
    ('go', (29, 37), 386, (34, 35), 'back inside (385 mended the floors)'),
    ('go', (37, 20), 386, (37, 20), 'over the other crack, its door (37,21)'),
    ('go', (38, 17), 386, (38, 17), "the guide's green switch (over a crack)"),
    ('fall', (150, 37, 18), 389, (23, 22), 'no way back: the hole (seeded: 389)'),
    ('go', (5, 22), 389, (14, 6), "389's teleporter"),
    ('go', (14, 2), 385, (13, 13), 'the next: 385, near the door it opened'),
    ('go', (23, 8), 386, (23, 15), "the guide's purple door (385 23,8): 386"),
    ('go', (34, 6), 387, (46, 14), "its doors, the guide's green door, upstairs"),
    ('go', (25, 1), 385, (22, 20), "387's top exit, two locks: 385"),
    ('go', (22, 19), 385, (22, 19), 'its switch: the door opens'),
    ('go', (22, 16), 388, (8, 14), 'up to the lord'),
    ('go', (8, 5), 388, None, 'the lord again: the boss (battle 734)'),
    ('go', (7, 4), 388, None, 'the throne: Hanzo Gloves'),
    ('go', (8, 18), 384, None, 'out: the trial done, back at the hub'),
]
SW_DONE_EDGE = 107                               # GBA flag 0x9BD
HANZO = 0x117                                    # GBA item 0x107


def keys(e):
    W = e.wram()
    return sum(W[0x1441 + j] & 0x7F for j in range(0, 0x60, 2)
               if W[0x1440 + j] == 0x51 and W[0x1441 + j] & 0x80)


def main():
    start = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    rom = POOL + 'edge_walk.sfc'
    script = 'e70be801e712e714e710e707fdbc' + 'fe%02x%02x1580ff' % (SNES[385] & 0xFF, 0x80 | 16)
    subprocess.run(['python3', '-I', 'test/patch_event.py', 'rom/ff4u.sfc', rom, script],
                   check=True)
    e = Retro(CORES['.sfc'], rom, 'build/test/v3')
    if start:
        e.load_state(POOL + 'ew_%d.st' % start)
        e.run(150)
    else:
        seq = {900: 'start', 1100: 'start', 1300: 'a'}
        for f in range(2000):
            if f in seq:
                e.press(seq[f])
            e.run()
    w = TrapWalker(e, trigger_kinds())
    max_party(e)                                 # (level 99, every stat maxed)
    from battle import WHITE, HOLY
    w.battler.plan['healer'] = (WHITE, HOLY)     # (the guide: Holy unless
                                                 # someone needs healing)
    w.idle()
    e.run(150)
    w.idle()
    for i in range(start, len(LEGS)):
        what, args, want, cell, note = LEGS[i]
        if what == 'go':
            w.go(*args)
        elif what == 'keyfights':                # fights until n Keys ($151)
            x, y, n = args
            for t in range(10):
                if keys(e) >= n:
                    break
                w.go(x, y + 1)
                w.go(x, y)
                w.idle()
                e.run(150)
                w.idle()
            print('   keys', keys(e), flush=True)
        elif what == 'fall':                     # a fall, the random pick
            e.poke(0x0678, bytes((args[0],)))    # seeded (field RNG index)
            w.go(args[1], args[2])
        elif what == 'via':                      # waypoints (a path the
            for c in args:                       # walker would not choose)
                w.go(*c)
        w.idle()
        e.run(150)                               # (a new map: fully in)
        w.idle()
        m, x, y = w.pos()
        ok = m == SNES[want] and (cell is None or (x, y) == cell)
        W = e.wram()
        if 'the boss' in note:                   # beaten: the done switch
            ok = ok and bool(W[0x1280 + SW_DONE_EDGE // 8] >> (SW_DONE_EDGE & 7) & 1)
        if 'Hanzo' in note:
            ok = ok and any(W[0x1440 + j] == HANZO & 0xFF and W[0x1441 + j] & 0x80
                            for j in range(0, 0x60, 2))
        if 'two locks' in note:                  # both used a Key
            W = e.wram()
            ok = ok and not any(W[0x1440 + j] == 0x51 and W[0x1441 + j] & 0x80
                                for j in range(0, 0x60, 2))
        print('%2d %-48s map $%03x pos %d,%d -> %s' % (i, note[:48], m, x, y,
                                                        'ok' if ok else 'FAIL'), flush=True)
        e.save_state(POOL + 'ew_%d.st' % (i + 1))
        if not ok:
            from r5_mapdump import dump
            dump(e)
            e.frame_png(POOL + 'ew_fail.png')
            print('-> FAIL at leg %d' % i)
            return
    print('-> ok (%d legs)' % len(LEGS))


main()
