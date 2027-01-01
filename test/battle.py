"""Fight battles through the battle menus, as a player would, with the
strategies of a boss guide: a healer casts Curaja when someone is hurt,
Kain jumps, mages cast what the plan names, the others Fight.

    from battle import Battler
    b = Battler(e, plan={'mage': ('black', THUNDAGA)})
    while in_battle: b.tick()           # one input (or none) per call

Battle RAM (btlgfx/cursor.asm): $1823 cursor mode (0 none: also outside
battles; 1 command list, 6 spell list, 4/7/$0C/$0F target select), $1822 the
slot choosing, $60 the command cursor, $63 the spell cursor (3 columns).
Commands: $3302 + slot * $1C + 4 * i: +0 flags (bit 7 unusable), +1 id.
Spells: $2C7A + slot * $120 + type ($00 white, $60 black, $C0 summon) +
4 * i: +0 flags (bit 7 unusable), +1 id. Characters: $2000 + slot * $80,
+7 HP, +9 max HP (+3 status 1 bit 7: KO).
"""

FIGHT, ITEM, WHITE, BLACK, SUMMON, JUMP = 0, 1, 2, 3, 4, 6
NINJA, THROW = 0x18, 0x16
CURAJA, CURAGA, CURA, HOLY, FLOAT, REFLECT = 17, 16, 15, 11, 24, 10
FULL_LIFE = 20
BLIZZAGA, THUNDAGA, FIRAGA, FLARE, BAHAMUT = 34, 37, 31, 48, 63
ALL, TO = 'all', 'to'
ROWS = (1, 3, 0, 4, 2)                          # the party's window from its top: battle slots
TYPE = {WHITE: 0x00, BLACK: 0x60, SUMMON: 0xC0, NINJA: 0x60}
# SNES character id (record +0 & $1F) -> role
ROLE = {16: 'healer', 9: 'healer', 6: 'healer', 2: 'jumper', 15: 'jumper', 20: 'jumper',
        17: 'mage', 8: 'mage', 19: 'mage', 3: 'mage'}


class Battler:
    def __init__(self, e, plan=None, log=None):
        """plan: role -> action, overriding the defaults: ('fight',),
        ('cmd', id), (WHITE / BLACK / SUMMON / NINJA, spell[, ALL]).
        opener: role -> action, a battle's first turn of each such member
        (Float before Titan); ALL: on every character ($EF8D = $0D)."""
        self.e, self.log = e, log
        self.plan = {'healer': ('fight',), 'jumper': ('cmd', JUMP), 'mage': ('fight',),
                     'fighter': ('fight',)}
        self.plan.update(plan or {})
        self.opener = {}
        self.heal_all = False                    # True: Curaja on everyone when more than one is hurt
        self.revive = False                      # True: who can, casts Full-Life on the fallen
        self.phoenix = ()                        # ids of those who use the bag's first two, Phoenix Downs and Elixirs,
                                                 # on the fallen and the badly hurt; with two down, everybody does
        self.sent = {}                           # fallen slot -> tick somebody last set out to help him
        self.ticks = 0
        self.low = 0.5                           # hurt: less than this part of his HP
        self.also = ()                           # character ids that heal beside the healers
        self.by_battle = {}                      # battle id -> {role: action}
        self.bid, self.mon = None, 0
        self.reset()

    def reset(self):
        """A new battle: openers again."""
        self.want = None                         # (slot, action) being entered
        self.opened = set()

    @staticmethod
    def active(W):
        return 0 < W[0x1823] <= 0x10

    def hurt(self, W):
        """How many living party members are under half HP (self.low)."""
        n = 0
        for s in range(5):
            b = 0x2000 + s * 0x80
            hp, mx = W[b + 7] | W[b + 8] << 8, W[b + 9] | W[b + 10] << 8
            if mx and hp and hp < mx * self.low:
                n += 1
        return n

    def choose(self, W, slot):
        cid = W[0x1000 + 0x40 * slot] & 0x1F    # (battle slot = party slot)
        role = ROLE.get(cid, 'fighter')
        if cid == 5 and (W[0x1800] | W[0x1801] << 8) == 725 and W[0x35F3]:
            return ('cmd', 8)                   # Edward's ghost, scattered once: a song frees it
        if self.revive:
            fallen = [s for s in range(5) if W[0x2009 + 128 * s] | W[0x200A + 128 * s] and not W[0x2007 + 128 * s] | W[0x2008 + 128 * s]]
            fallen = [s for s in fallen if not W[0xF2BC + s]]
            if fallen and any(s == FULL_LIFE and not f & 0x80 for f, s in self.spells(W, slot, WHITE)) and \
                    any(c == WHITE and not f & 0x80 for f, c in self.cmds(W, slot)):
                return (WHITE, FULL_LIFE, TO, fallen[0])
            need = [s for s in fallen if self.ticks - self.sent.get(s, -999) > 400]
            medic = self.phoenix and (cid in self.phoenix or len(fallen) > 1)
            if medic and need:
                self.sent[need[0]] = self.ticks
                return (ITEM, 0, TO, need[0])
            low = [s for s in range(5) if not W[0xF2BC + s] and 0 < (W[0x2007 + 128 * s] | W[0x2008 + 128 * s] << 8) * 5 < 2 * (W[0x2009 + 128 * s] | W[0x200A + 128 * s] << 8)
                   and self.ticks - self.sent.get(s, -999) > 250]
            if medic and low:
                self.sent[low[0]] = self.ticks
                return (ITEM, 1, TO, low[0])
        if (role == 'healer' or cid in self.also) and self.hurt(W):
            return (WHITE, CURAJA, ALL) if self.heal_all and self.hurt(W) > 1 else (WHITE, CURAJA)
        if role in self.opener and slot not in self.opened:
            self.opened.add(slot)
            return self.opener[role]
        own = self.by_battle.get(W[0x1800] | W[0x1801] << 8, {})
        return own.get(role, self.plan.get(role, ('fight',)))

    def cmds(self, W, slot):
        base = 0x3302 + slot * 0x1C
        return [(W[base + 4 * i], W[base + 4 * i + 1]) for i in range(5)]

    def spells(self, W, slot, kind):
        base = 0x2C7A + slot * 0x120 + TYPE[kind]
        return [(W[base + 4 * i], W[base + 4 * i + 1]) for i in range(24)]

    def press(self, key):
        self.e.press(key, 2)
        self.e.run(6)

    def tick(self):
        """One step through the menus; False when no menu wants input."""
        W = self.e.wram()
        mode = W[0x1823]
        self.ticks += 1
        if not self.active(W):
            return False
        slot = W[0x1822]
        mon = sum(W[0x2000 + m * 0x80 + 7] | W[0x2000 + m * 0x80 + 8] << 8
                  for m in range(5, 13))
        bid = W[0x1800] | W[0x1801] << 8
        if bid != self.bid or mon > 2 * self.mon + 1000:   # a new battle
            self.reset()                         # (one event can chain them)
            self.bid = bid
        self.mon = mon
        if mode == 1:                            # the command list
            if not self.want or self.want[0] != slot:
                self.want = (slot, self.choose(W, slot))
            act = self.want[1]
            cid = {'fight': FIGHT, 'cmd': act[1] if act[0] == 'cmd' else None}.get(act[0], act[0])
            cmds = self.cmds(W, slot)
            ok = [i for i, (f, c) in enumerate(cmds) if c == cid and not f & 0x80]
            if act[0] not in ('fight', 'cmd', ITEM):  # a spell: its list must have it
                sp = [i for i, (f, s) in enumerate(self.spells(W, slot, act[0]))
                      if s == act[1] and not f & 0x80]
                if not sp:
                    ok = []
            if not ok:                           # not possible: Fight
                self.want = (slot, ('fight',))
                ok = [0]
            i = ok[0]
            if W[0x60] != i:
                self.press('down' if (i - W[0x60]) % 5 <= 2 else 'up')
            else:
                if self.log:
                    self.log('  battle: slot %d %s' % (slot, self.want[1]))
                self.press('a')
            return True
        if mode == 6 and self.want and self.want[1][0] in TYPE:   # the spell list
            kind, spell = self.want[1][:2]
            sp = [i for i, (f, s) in enumerate(self.spells(W, slot, kind))
                  if s == spell and not f & 0x80]
            if not sp:
                self.press('b')
                return True
            i, cur = sp[0], W[0x63]
            if i // 3 != cur // 3:
                self.press('down' if i // 3 > cur // 3 else 'up')
            elif i % 3 != cur % 3:
                self.press('right' if i % 3 > cur % 3 else 'left')
            else:
                self.press('a')
            return True
        if mode == 5 and self.want and self.want[1][0] == ITEM:   # the bag, two in a row: to its place, twice A
            i, at = self.want[1][1], W[0x63]
            self.press('a' if at == i else 'up' if at // 2 > i // 2 else 'down' if at // 2 < i // 2 else 'left' if at > i else 'right')
            self.e.run(12)
            return True
        if mode in (4, 7, 0x0C, 0x0F):          # targets: the default one
            if (mode == 0x0C and self.want and ALL in self.want[1]
                    and 8 <= W[0xEF8D] < 0x0D):
                self.press('right')              # (all characters)
                return True
            to = self.want[1][3] if self.want and TO in self.want[1] else None
            at = W[0xEF8D]                       # (8 + slot: one of the party)
            if to is not None and W[0xF2BC + to]:    # (in the air, hidden: nobody can reach him)
                self.press('b')
                self.want = (W[0x1822], ('fight',))
                return True
            if to is not None and at < 8:
                self.press('right')
                return True
            if to is not None and at < 0x0D and at - 8 != to:
                self.press('down' if ROWS.index(at - 8) < ROWS.index(to) else 'up')
                return True
            self.press('a')
            self.want = None
            return True
        if mode in (2, 3):                       # Change / Parry (a direction was
            self.press('right' if mode == 3 else 'left')     # held as the battle began)
            return True
        if mode == 6:                            # a spell list nobody wanted
            self.press('b')
            return True
        self.e.run(4)                            # windows opening / closing
        return True
