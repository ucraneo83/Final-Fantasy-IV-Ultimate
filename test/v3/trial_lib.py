"""A walker for the trials' own maps (ex/vm9.asm): levers, statues and locked
doors are pressed with A from beside them; falls and battles are not walked into."""
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'tools')
from walk import Walker  # noqa: E402
import gba_field as gf  # noqa: E402

GBA = {gf.FIRST_ID + i: k for i, (k, _) in enumerate(gf.NEW_MAPS)}


class TrapWalker(Walker):
    """The walker with the trials' traps: falls and battles never on the way,
    a counter floor once (a second step breaks it), other triggers dear."""
    def __init__(self, e, kinds=None, **kw):
        super().__init__(e, **kw)
        self.kinds, self.used, self.open, self.lock = kinds or {}, set(), set(), False

    def path(self, gx, gy, blocked=()):
        import heapq
        W = self.e.wram()
        w, h = W[0x1CBB0], W[0x1CBB1]
        m, x0, y0 = self.pos()
        k, held = GBA.get(m), self.shut() - self.open - {(gx, gy)}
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
                if n in held or not p0 & 3 and n not in self.open:
                    continue
                cost = 1
                if (p1 & 0x80 or (k,) + n in self.kinds) and n != (gx, gy):
                    t = self.kinds.get((k, n[0], n[1]), 'S')
                    if t in 'RB' or (t == 'C' and (k,) + n in self.used):
                        continue
                    cost = 40 if t == 'C' else 30
                nd = d + cost
                if nd < dist.get(n, 1 << 30):
                    dist[n], prev[n] = nd, (x, y)
                    heapq.heappush(q, (nd, n[0], n[1]))
        return None

    def shut(self):
        W = self.e.sram()
        return {((W[b + 6] | W[b + 7] << 8) // 16, (W[b + 8] | W[b + 9] << 8) // 16)
                for b in range(0x51C0, 0x5900, 64) if W[0x5000] == 1 and W[b] and W[b + 14] | W[b + 15]}

    def there(self, x, y):
        """Is there something (or someone) to speak to on (x, y)? (ex/vm9.asm)"""
        W = self.e.sram()
        return W[0x5000] == 1 and any(
            W[b] and W[b + 14] | W[b + 15] and (W[b + 6] | W[b + 7] << 8, W[b + 8] | W[b + 9] << 8) == (16 * x, 16 * y)
            for b in range(0x51C0, 0x5900, 64))

    def go(self, x, y, tries=6):
        """Onto (x, y); a lever, a locked door: before it, then A."""
        self.idle()
        if not self.there(x, y):
            if self.path(x, y) is None:          # a locked door on the way: A, a Key
                self.open = self.shut()
                way = self.path(x, y) or []
                doors, self.open = [c for c in way if c in self.open], set()
                for c in doors:
                    self.lock = True
                    print('   door', c, self.go(*c), flush=True)
                    self.lock = False
                    self.e.run(60)
                    self.idle()
            return super().go(x, y, tries)
        for dx, dy, d in ((0, 1, 'up'), (1, 0, 'left'), (-1, 0, 'right'), (0, -1, 'down')):
            if self.pos()[1:] == (x + dx, y + dy) or self.path(x + dx, y + dy):
                super().go(x + dx, y + dy, tries)
                self.e.press(d, 3)
                self.e.run(20)
                self.e.poke(0x712, bytes(96))            # (the item window's list, of the last time)
                self.e.press('a', 4)
                self.e.run(12)
                if self.lock:
                    self.key()
                self.idle()
                return True
        return False

    def key(self, item=0x51):
        """A lock: its pages with A until it asks for an item, and the Key."""
        e = self.e
        for _ in range(8):
            e.run(90)
            ids = bytes(e.wram()[0x712:0x772:2])
            if any(ids):
                i = max(ids.find(item), 0)
                for b in ['right'] * (i % 2) + ['down'] * (i // 2):
                    e.press(b, 4)
                    e.run(14)
                e.press('a', 4)
                e.run(60)
                return
            e.press('a', 4)

    def step(self, d):
        ok = super().step(d)
        if self.landed and GBA.get(self.landed[0]) == 385:
            self.used.clear()                    # (385's entry mends them all)
        if self.landed:
            m, x, y = self.landed
            if self.kinds.get((GBA.get(m), x, y)) == 'C':
                self.used.add((GBA.get(m), x, y))
        return ok
