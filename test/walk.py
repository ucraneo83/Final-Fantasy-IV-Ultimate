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
from heapq import heappop, heappush

LAYOUT, PROP, EXT = 0x15C71, 0x19C80, 0x1CBB0
DIRS = {(0, -1): 'up', (1, 0): 'right', (0, 1): 'down', (-1, 0): 'left'}


# endgame gear by SNES character id: head, body, arms, hand A, hand B
GEAR = {
    11: (0x76, 0x9A, 0xA6, 0x3F, 0x6C),     # Cecil: Crystal helm / gloves /
                                            # shield, Adamant Armor, Ragnarok
    18: (0x7C, 0x9B, 0xAE, 0x30, 0x2F),     # Edge: Ribbon, Black Garb, Protect
                                            # Ring, Masamune, Murasame
    20: (0x75, 0x8B, 0xA5, 0x28, 0x6B),     # Kain: Dragon set, Holy Lance
    7: (0x7C, 0x94, 0xAE, 0x06, 0x05),      # Yang: Ribbon, Power Sash, Protect
                                            # Ring, Cat / Hell Claw
    14: (0x76, 0x8C, 0xA6, 0x4A, 0x00),     # Cid: Crystal helm / mail /
                                            # gloves, Gaia Hammer
    16: (0x7C, 0x93, 0xAE, 0x53, 0x5F),     # Rosa: Ribbon, White Robe, Protect
                                            # Ring, Artemis's Bow / Arrow
    17: (0x7C, 0x92, 0xAE, 0x0D, 0x00),     # Rydia: Ribbon, Light Robe, Protect
                                            # Ring, Stardust Rod
    8: (0x7C, 0x91, 0xAE, 0x0D, 0x00),      # Palom: Ribbon, Black Robe, Protect
                                            # Ring, Stardust Rod
    9: (0x7C, 0x90, 0xAE, 0x14, 0x00),      # Porom: Ribbon, Sage's Surplice,
                                            # Protect Ring, Sage's Staff
}


# spell sets by class (battle/battle_data.asm SpellListTbl: white, black,
# summon), the spells a set holds at its fullest
SPELL_SETS = {2: (2, 3, 4), 3: (5, 6, None), 5: (7, None, None), 7: (None, 8, None),
              8: (9, None, None), 9: (0, None, None), 11: (None, 3, 4), 12: (None, 12, None),
              13: (10, 11, None), 14: (10, 11, None)}
SPELLS = (list(range(1, 25)), list(range(25, 49)), list(range(49, 64)))
PALADIN_SETS = {0}
PALADIN = [14, 23, 13, 15, 22, 18]               # Cure, Sight, Scan, Cura, Teleport, Esuna
CLASS = {16: 5, 20: 1, 17: 11, 18: 12, 7: 6, 11: 9, 5: 4,   # by SNES character id
         14: 10, 8: 7, 9: 8}                     # (join records without one)
NINJA_SET = 12                                  # (class 12's black set: Ninjutsu)


def max_party(e, gear=True, status=True):
    """Every character in the party at level 99, HP 9999, MP 999 and every
    stat 99 (records $1000 + $40 * slot: +2 level, +7/+9 HP, +11/+13 MP,
    +15-19 base stats, +20-24 the stats in use), and endgame gear (GEAR:
    +$30 head, +$31 body, +$32 arms, +$33/$35 hands with quantities)."""
    W = e.wram()
    for k in range(5):
        b = 0x1000 + 0x40 * k
        if not W[b] & 0x1F:
            continue
        e.poke(b + 2, bytes((99,)))
        if status:
            e.poke(b + 3, bytes(4))              # no status (some join KO'd)
        e.poke(b + 7, (9999).to_bytes(2, 'little') * 2 + (999).to_bytes(2, 'little') * 2)
        e.poke(b + 15, bytes((99,)) * 10)
        cls = W[b + 1] & 0x0F
        if not cls and (W[b] & 0x1F) in CLASS:   # (a join record without one)
            cls = CLASS[W[b] & 0x1F]
            e.poke(b + 1, bytes(((W[b + 1] & 0xF0) | cls,)))
        for k3, st in enumerate(SPELL_SETS.get(cls, ())):    # all its
            if st is not None:                   # class's spells ($1560 + set
                ids = (PALADIN if st in PALADIN_SETS else          # * 24)
                       list(range(66, 72)) if st == NINJA_SET else SPELLS[k3])
                e.poke(0x1560 + st * 24, bytes(ids).ljust(24, b'\x00'))
        g = GEAR.get(W[b] & 0x1F)
        if gear and g:
            qa = 99 if 0x54 <= g[3] < 0x60 else 1          # (arrows: a stack)
            qb = 99 if 0x54 <= g[4] < 0x60 else (1 if g[4] else 0)
            e.poke(b + 0x30, bytes((g[0], g[1], g[2], g[3], qa, g[4], qb)))


class Walker:
    shops = False                                # (True: a scene that does not end is left with B)

    def __init__(self, e, log=print, battles=False, assist=False):
        """battles: False sets the map's encounter rate (F9_EXT + 26) to 0
        before each step (a route test, not a battle test). assist: in a
        battle, the party's HP kept, the monsters' at 1, the party's hits
        sure (attack multiplier 16, hit 99; the monsters' defense 0)."""
        self.e, self.log, self.battles, self.assist = e, log, battles, assist
        from battle import Battler
        self.battler = Battler(e)                # (a plan: self.battler.plan)
        self.never = ()
        self.answer = 'a'                        # events' pages, a yes / no

    def help_battle(self, W):
        if not (W[0x1800] or W[0x1801]):
            return
        for m in range(13):
            b = 0x2000 + m * 0x80
            hp = W[b + 7] | W[b + 8] << 8
            if m < 5 and W[b + 9] | W[b + 10]:
                self.e.poke(b + 7, (9999).to_bytes(2, 'little') * 2)
                self.e.poke(b + 0x1B, bytes([16, 99]))
            elif m >= 5 and (hp or W[b + 0x71]):
                self.e.poke(b + 0x28, b'\x00\x00')
                if hp > 1 or W[b + 0x71]:        # (+$71: bits 16-23, ex/items.asm HP_HI)
                    self.e.poke(b + 7, b'\x01\x00')
                    self.e.poke(b + 0x71, b'\x00')

    def pos(self):
        W = self.e.wram()
        return W[0x1701] << 8 | W[0x1702], W[0x1706], W[0x1707]

    def props(self, W, x, y):
        m = W[LAYOUT + y * 0x100 + x]
        return W[PROP + 2 * m], W[PROP + 2 * m + 1]

    def idle(self, limit=60):
        """Until the player has control (no event) for a while; battles are
        fought through their menus by self.battler (test/battle.py) and do
        not count toward the limit (up to 40000 frames each)."""
        calm, fought = 0, 0                      # fought: battle steps (a fight
        i = 0                                    # runs from its first menu to
        while i < limit * 4:                     # the field's control)
            i += 1
            W = self.e.wram()
            if self.assist:
                self.help_battle(W)
            if self.battler and fought < 10000 and (fought or self.battler.active(W)):
                if W[0x6D5] and not W[0x6B1]:
                    fought = 0                   # (back on the field)
                else:
                    if not self.battler.tick():
                        if fought % 6 == 5:      # (messages, the victory)
                            self.e.press('a', 4)
                        self.e.run(4)
                    fought += 1
                    i -= 1
                    calm = 0
                    continue
            if W[0x6D5] and not W[0x6B1] and not self.scene():
                calm += 1
                if calm >= 6:
                    return True
            else:
                calm = 0
                if i % 6 == 5:                   # (answer: 'b' says no to a yes / no, turning pages too)
                    # (a shop: out of it again)
                    self.e.press('b' if self.shops and i >= 60 and i // 30 % 2 else self.answer, 4)
            self.e.run(4)
        return False

    def scene(self):
        """A new map's own script (ex/vm9.asm) is not ready, or has the leader."""
        s = self.e.sram()
        return s[0x5000] == 1 and (not s[0x5002] or s[0x5001])

    def path(self, gx, gy, blocked=()):
        """Avoiding trigger cells; if there is no other way, over as few as can be
        (not back through the door he came in by, when an event's cell will do)."""
        return self.bfs(gx, gy, blocked, True) or self.bfs(gx, gy, blocked, False)

    def bfs(self, gx, gy, blocked, avoid):
        """Levels as field/move.asm CheckTilePass: off a bridge (props bit
        2) the level is the cell's bits 0-1 and the next cell must share
        one (or be a bridge); on a bridge, the level it was entered on."""
        W = self.e.wram()
        w, h = W[EXT], W[EXT + 1]
        _, x0, y0 = self.pos()
        p = self.props(W, x0, y0)[0]
        lev = lambda p: (2 if p & 0x10 else 1 if p & 0x20 else p & 3) if W[0x1CBA0] == 1 else p & 3   # (StairLevel9)
        z0 = W[0x6D2] & 3 if p & 4 else lev(p)   # field dp $0600: $d2 = $06d2
        start = (x0, y0, z0)
        prev = {}
        q, done = [(0, 0, 0, start, None)], set()            # (triggers, steps, order)
        k = 0
        while q:
            t, n_, _, c, came = heappop(q)
            if c in done:
                continue
            done.add(c)
            prev[c] = came
            if c[:2] == (gx, gy):
                out = []
                while prev[c]:
                    out.append(c[:2])
                    c = prev[c]
                return out[::-1]
            for dx, dy in DIRS:
                n = (c[0] + dx, c[1] + dy)
                if not (0 <= n[0] < w and 0 <= n[1] < h) or n in blocked:
                    continue
                if n in self.never and n != (gx, gy):       # (cells that take him elsewhere)
                    continue
                p0, p1 = self.props(W, *n)
                if not p0 & 7 or not (p0 & 4 or p0 & c[2]):
                    continue
                if avoid and p1 & 0x90 and n != (gx, gy):   # no trigger on the way, no stair back
                    continue
                s = (n[0], n[1], c[2] if p0 & 4 else lev(p0))
                if s in done:
                    continue
                k += 1
                heappush(q, (t + bool(p1 & 0x90 and n != (gx, gy)), n_ + 1, k, s, c))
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
        m0, w0 = self.pos()[0], self.e.wram()[0x1700]
        blocked, failed = set(), set()
        for _ in range(tries):
            self.idle()
            m, x, y = self.pos()
            if m != m0 or self.e.wram()[0x1700] != w0:       # (out on a world: the map's number stays)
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
