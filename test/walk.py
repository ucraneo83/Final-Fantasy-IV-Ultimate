"""Walk the party on a new map (FF4 Ultimate, test/retro.py): a path by
breadth-first search over the live layout ($7f5c71 + y * $100 + x) and tile
properties ($7f9c80 + metatile * 2: byte 0 bits 0-1 passable, byte 1 bit 7
a trigger), then a step at a time, waiting out events (dialogue: A).

    from walk import Walker
    w = Walker(e)
    w.go(19, 10)            # onto (19,10); triggers on the way are avoided
    w.idle()                # until the player has control again
"""
from collections import deque

LAYOUT, PROP, EXT = 0x15C71, 0x19C80, 0x1CBB0
DIRS = {(0, -1): 'up', (1, 0): 'right', (0, 1): 'down', (-1, 0): 'left'}


class Walker:
    def __init__(self, e, log=print, battles=False, assist=False):
        """battles: False sets the map's encounter rate (F9_EXT + 26) to 0
        before each step (a route test, not a battle test). assist: in a
        battle, the party's HP kept, the monsters' at 1, the party's hits
        sure (attack multiplier 16, hit 99; the monsters' defense 0)."""
        self.e, self.log, self.battles, self.assist = e, log, battles, assist

    def help_battle(self, W):
        if not (W[0x1800] or W[0x1801]):
            return
        for m in range(13):
            b = 0x2000 + m * 0x80
            hp = W[b + 7] | W[b + 8] << 8
            if m < 5 and W[b + 9] | W[b + 10]:
                self.e.poke(b + 7, (9999).to_bytes(2, 'little') * 2)
                self.e.poke(b + 0x1B, bytes([16, 99]))
            elif m >= 5 and hp:
                self.e.poke(b + 0x28, b'\x00\x00')
                if hp > 1:
                    self.e.poke(b + 7, b'\x01\x00')

    def pos(self):
        W = self.e.wram()
        return W[0x1701] << 8 | W[0x1702], W[0x1706], W[0x1707]

    def props(self, W, x, y):
        m = W[LAYOUT + y * 0x100 + x]
        return W[PROP + 2 * m], W[PROP + 2 * m + 1]

    def idle(self, limit=60):
        """Until the player has control (no event) for a while."""
        calm = 0
        for i in range(limit * 4):
            W = self.e.wram()
            if self.assist:
                self.help_battle(W)
            if W[0x6D5] and not W[0x6B1]:
                calm += 1
                if calm >= 6:
                    return True
            else:
                calm = 0
                if i % 6 == 5:
                    self.e.press('a', 4)
            self.e.run(4)
        return False

    def path(self, gx, gy, blocked=()):
        """Avoiding trigger cells; through them if there is no other way."""
        return self.bfs(gx, gy, blocked, True) or self.bfs(gx, gy, blocked, False)

    def bfs(self, gx, gy, blocked, avoid):
        W = self.e.wram()
        w, h = W[EXT], W[EXT + 1]
        _, x0, y0 = self.pos()
        prev = {(x0, y0): None}
        q = deque([(x0, y0)])
        while q:
            c = q.popleft()
            if c == (gx, gy):
                out = []
                while prev[c]:
                    out.append(c)
                    c = prev[c]
                return out[::-1]
            for dx, dy in DIRS:
                n = (c[0] + dx, c[1] + dy)
                if n in prev or not (0 <= n[0] < w and 0 <= n[1] < h) or n in blocked:
                    continue
                p0, p1 = self.props(W, *n)
                if not p0 & 3:
                    continue
                if avoid and p1 & 0x80 and n != (gx, gy):   # no trigger on the way
                    continue
                prev[n] = c
                q.append(n)
        return None

    def step(self, d):
        """One step: the direction held a frame at a time until the position
        changes, then the move left to finish."""
        m, x, y = self.pos()
        if not self.battles:
            self.e.poke(EXT + 26, b'\x00')
        self.landed = None
        for f in range(48):
            self.e.press(d, 1)
            if self.pos() != (m, x, y):
                self.landed = self.pos()                # (before an event moves on)
                break
        self.e.run(20)
        return self.landed is not None

    def go(self, gx, gy, tries=6):
        """Walk onto (gx, gy) of this map. -> True when there (or when a
        trigger took the party elsewhere: check pos())."""
        m0 = self.pos()[0]
        blocked, failed = set(), set()
        for _ in range(tries):
            self.idle()
            m, x, y = self.pos()
            if m != m0:
                return True
            if (x, y) == (gx, gy):
                return True
            p = self.path(gx, gy, blocked)
            if p is None:
                self.log('  walk: no path to %d,%d from %d,%d' % (gx, gy, x, y))
                return False
            for nx, ny in p:
                _, x, y = self.pos()
                d = DIRS.get((nx - x, ny - y))
                if d is None:
                    break                                   # moved by an event
                if not self.step(d):
                    if (nx, ny) in failed:              # twice: really blocked
                        blocked.add((nx, ny))
                    failed.add((nx, ny))
                    break
                if self.pos()[0] != m0:
                    return True
                if self.landed[1:] == (gx, gy):         # there: its trigger may
                    self.idle()                         # move the party on
                    return True
        m, x, y = self.pos()
        return m != m0 or (x, y) == (gx, gy)
