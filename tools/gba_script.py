"""FF4 Ultimate P4 R5: GBA field scripts translated to event lists for
tools/gba_events.py (docs/notes/lunar_ruins.md section 1 for the opcodes).

A GBA map script is a small state machine: a setup part tests flags and
registers tile triggers (op 67, or 69: when the party leaves an area),
then waits (op 1F); a trigger's handler runs messages, battles, flag
changes and warps and goes back to the setup (op 1F to it). The SNES has
the same shape: a tile trigger runs an extended trigger script whose
blocks test switches and start an event. So the setup and each handler
are walked symbolically: every flag test (op 31) and party test (ops
97/98) is followed both ways, the conditions of the path become the
trigger block's, and the effects along a handler path become the event.
NPC choreography (objects, movement, waits, sounds) is dropped: the new
maps have no NPCs yet.

GBA flags become SNES event switches: the Lunar Ruins' per-run flags (the
entrance clears them) in PER_RUN, the others in PERMANENT; flags with a
fixed meaning (cleared, beaten with, trial done) keep tools/gba_events.py's.
"""
import struct

SCRIPTS, SCRIPT_BASE, SCRIPT_COUNT = 0x392A60, 0x393DC4, 0x392A5C
OP_SIZE = 0xF3AB0
MSG_OPS = {0x0B: 4, 0x0C: 2, 0x0D: 4, 0x0E: 2, 0x0F: 4, 0x10: 2, 0x12: 4}   # message id:
                                        # u16 first
# the Lunar Ruins' per-run flags (cleared by the entrance's script 1208)
RUN_FLAGS = set()
for _a, _b in ((0x871, 0x87F), (0x881, 0x881), (0x885, 0x890), (0x898, 0x89C), (0x89D, 0x8A6), (0x8AD, 0x8E8),
               (0x8F1, 0x8F1), (0x8F9, 0x8FA), (0x906, 0x910), (0x912, 0x92C), (0x92E, 0x92F),
               (0x932, 0x933), (0x93D, 0x944), (0x947, 0x94A), (0x94C, 0x95D), (0x961, 0x96B),
               (0x96D, 0x96D), (0x974, 0x977), (0x9C5, 0x9DF), (0x9E1, 0xA08), (0xA0B, 0xA0B),
               (0xA0D, 0xA0D), (0xA29, 0xA3C)):
    RUN_FLAGS.update(range(_a, _b + 1))
PER_RUN = list(range(0xA0, 0xE0))       # SNES switches cleared by special $BD
REGS = {0x67, 0x69, 0x6A, 0x31, 0x65, 0x66, 0x61, 0x63}   # registrations, objects
KEPT = set(MSG_OPS) | {0x7F, 0x2F, 0x30, 0x03, 0x04, 0x72, 0x74, 0x1C, 0x6E,
                       0x95, 0x8D, 0x8B, 0x20, 0x27, 0x96, 0x19, 0x3E, 0x6F, 0x1A, 0x15, 0x42}   # ops with
                                                            # effects
VAR = 0x10000                           # GBA variable v (ops 20/25/27/96): the
                                        # per-run switch of flag VAR + v, set
                                        # when the variable is not 0
RAND_WARP = 0xA9                        # special: FD $A9 n L, n warps of L bytes
F7_HI = 0xAC                            # special: the next $F7 asks for $100 + n
GONE = 0x100000                         # op 3E ffff (this object gone): the
                                        # switch of flag GONE + sid << 16 + handler
SW_IF = 0xAA                            # special $AA / $AB s L: the next L bytes
                                        # run if switch s is set / clear
FIRE = {0x94, 0x95}                     # Edge's wall of fire (387) sprites
WALL_SRC = 0x10                         # GBA patch source byte 01: a wall
AFTER_WARP = {0x2F, 0x30, 0x4E, 0x78, 0x37, 0x01, 0x5C, 0x59}   # flags, and
                                        # fades / sounds / waits between them
RERUN = 0xBB                            # special: run the map's entry script
                                        # again once the event ends
PERMANENT = list(range(0x73, 0xA0))
# the permanent flags' switches: one committed table for every trial
# (tools/gba_switches.json; a flag missing there stops the build)
import gba_switches as _sw                      # noqa: E402
PERM_TABLE = _sw.load()[0]
_sw.check(PERM_TABLE, PERMANENT)
DISCOVER = None                                 # a set: note unknown flags
# GBA character ids (ops 72/74/97/98) -> SNES job class
CHAR_CLASS = {0: 9, 1: 1, 2: 5, 3: 11, 4: 10, 6: 4, 7: 6, 8: 7, 9: 8, 10: 12, 13: 11}
FACING = {0: 0, 2: 1, 4: 2, 6: 3}
# GBA character ids -> SNES character ids ($1000 & $1F; the Hall's roster)
CHAR_ID = {0: 11, 1: 20, 2: 16, 3: 17, 4: 14, 6: 5, 7: 7, 8: 8, 9: 9, 10: 18, 13: 17}
TRIAL_OUT = 0xC0                        # special $C0 + id: leaves (stored, marked)
TRIAL_BACK = 0xBA                       # special $BA, $E7 id: back if it left
PARTY_OPS = {0x72, 0x74}
TWIN_DEST = 0xB7                        # special $B7 / $B8: GBA native 0xFB:
TWIN_FLAG = 0x9D8                       # flag set: Porom's start, else Palom's


class Script:
    def __init__(self, g, sid):
        """sid: the script id (an object's reference), entry sid - 1."""
        u32 = lambda a: struct.unpack_from("<I", g, a)[0]  # noqa: E731
        i = sid - 1
        a = SCRIPT_BASE + u32(SCRIPTS + 4 * i)
        b = SCRIPT_BASE + u32(SCRIPTS + 4 * i + 4) if i + 1 < u32(SCRIPT_COUNT) else a + 0x600
        d, sz = g[a:b], g[OP_SIZE:OP_SIZE + 0xE8]
        self.ops, p = {}, 0
        while p < len(d):
            op = d[p]
            n = sz[op] if op < len(sz) else 0
            if n == 0:
                break
            self.ops[p] = (op, bytes(d[p + 1:p + n]), p + n)
            p += n


def u16(b, i):
    return b[i] | b[i + 1] << 8


class Translator:
    def __init__(self, g, fixed):
        """fixed: GBA flag -> SNES switch for flags with a fixed meaning."""
        self.g, self.flags, self.warn = g, dict(fixed), []
        self.run = list(PER_RUN)
        self.budget = 0
        self.multi = set()                      # counters (op 25 tests > 1)
        self.gone, self.sid = {}, 0             # handler -> its op 3E switch
        self.kinds, self.calls = {}, 0          # handler -> object kind; depth

    def switch(self, flag):
        if flag not in self.flags:
            if flag in RUN_FLAGS or flag >= VAR:    # per-run: this trial's own
                if not self.run:                    # (the door clears them)
                    raise ValueError("no switch left for GBA flag 0x%X" % flag)
                self.flags[flag] = self.run.pop(0)
            elif flag in PERM_TABLE:                # permanent: one table for
                self.flags[flag] = PERM_TABLE[flag]     # all trials (stable)
            elif DISCOVER is not None:              # (tools/gba_switches.py)
                DISCOVER.add(flag)
                self.flags[flag] = 0xFF
            else:
                raise ValueError("GBA flag 0x%X has no permanent switch: run "
                                 "python3 tools/gba_switches.py --add" % flag)
        return self.flags[flag]

    def walk(self, s, p, conds, setup, out, depth=0, seen=()):
        """Follow script s from p. setup: registrations go to out as
        (kind, x, y, w, h, handler, conds); else effects: out is a list of
        (conds, commands) paths (commands appended in place)."""
        guards = []                     # local guards: (start, end, condition)
        while p in s.ops and depth < 400 and len(out) < 4000:
            if p in seen:
                break
            guards = [gd for gd in guards if p < gd[1]]
            seen = seen + (p,)
            op, a, nxt = s.ops[p]
            depth += 1
            if not setup and op in (0x31, 0x97, 0x98):
                q = self.party_diamond(s, nxt, u16(a, 3) if op == 0x31 else u16(a, 1))
                if q is not None:                           # who leaves / comes back:
                    p = q                                   # the specials test that
                    continue
            if not setup and op == 0x27 and u16(a, 0) not in self.multi and self.step(s, a, nxt):   # a counter's
                v, (_, b, after) = u16(a, 0), s.ops[nxt]    # step, then "if it is
                sw = self.switch(VAR + v)                   # 1 now": by the switch
                saved = self.cur                            # before the step
                self.cur = saved + [("set", sw)]
                self.walk(s, u16(b, 6), conds + [sw], False, out, depth, seen)
                self.cur = saved                            # (it was 1: now 2)
                conds = conds + [("set", sw)]
                p = after
                continue
            if not setup and op == 0x41 and self.is_code(s, u16(a, 2)):
                subs = []                                   # an object script that
                saved = self.cur                            # is event code (Kain's
                self.cur = []                               # 352: the leader's runs
                self.calls += 1                             # a scene, sets a flag):
                self.in_call += 1                           # (its 3E ffff: a move's,
                self.walk(s, u16(a, 2), list(conds), False, subs, depth, seen)
                self.in_call -= 1                           # not "this object gone")
                self.calls -= 1                             # a call; then on after
                mv = tuple(self.moves(s, u16(a, 2))) if self.player(u16(a, 0)) else ()
                for c2, cmds in subs:                       # op 41, per path (the
                    self.cur = list(saved) + list(cmds)     # leader's steps after:
                    if mv:                                  # a gate's push back)
                        self.cur.append(("pmove", mv))
                    self.walk(s, nxt, list(c2), False, out, depth, seen + (p,))
                self.cur = saved
                return
            if not setup and op == 0x19:                    # an item asked for (op
                it = u16(a, 0)                              # 18 opens the window):
                it = it + 0x10 if it >= 0xFC else it        # $F7 takes one, the
                ok = self.sub_path(s, u16(a, 6), conds, depth, seen)   # path at
                no = self.sub_path(s, u16(a, 2), conds, depth, seen)   # 6, else 2
                if ok is not None and no is not None:
                    self.cur.append(("useitem", it, tuple(ok), tuple(no)))
                    break
                self.cur.append(("useitem", it, None, None))   # (its own fail
                p = u16(a, 6)                               # message, the end)
                continue
            if not setup and op == 0x15:                    # yes / no: the message
                q = self.cur.pop()[1] if self.cur and self.cur[-1][0] == "text" else None
                yes = self.sub_path(s, u16(a, 0), conds, depth, seen)   # before it
                no = self.sub_path(s, nxt, conds, depth, seen)   # asks; "yes"
                if q is not None and yes is not None and no is not None:   # jumps
                    self.cur.append(("yesno", q, tuple(yes), tuple(no)))
                    break
                if q is not None:
                    self.cur.append(("text", q))
                self.warn.append("op 15 %s: no single path" % a.hex())
                p = nxt
                continue
            if not setup and op == 0x43:                    # a jump (0x080D84: the
                p = u16(a, 0)                               # script reference
                continue                                    # replaced)
            if not setup and op == 0x3E and u16(a, 0) == 0xFFFF and not self.in_call:
                sw = self.switch(GONE + (self.sid << 16) + self.start)   # gone:
                self.gone[self.start] = sw                  # its talk trigger off
                self.cur.append(("set", sw))                # until the map loads
                p = nxt                                     # again
                continue
            if not setup and op == 0x96:                    # a random number: the
                alts = self.randwarps(s, nxt, u16(a, 2), u16(a, 0))   # warp it picks
                if alts:
                    self.cur.append(("randwarp", tuple(alts)))
                    break
                self.warn.append("op 96 %s not translated" % a.hex())
            test = None
            if op == 0x31:                                  # flag test
                mode, flag, tgt = a[0], u16(a, 1), u16(a, 3)
                sw = self.switch(flag)
                set_c, clr_c = ("set", sw), sw
                test = (set_c, clr_c) if mode == 1 else (clr_c, set_c)
            elif op == 0x25 and a[0] == 0 and u16(a, 2) not in self.multi:   # a variable is
                sw, tgt = self.switch(VAR + u16(a, 2)), u16(a, 6)    # (not) 0 / 1:
                eq = ("set", sw) if u16(a, 4) else sw                # its switch
                ne = sw if u16(a, 4) else ("set", sw)                # (a[1] 0: jump
                test = (eq, ne) if a[1] == 0 else (ne, eq)           # if equal)
                if not setup and self.patches_only(s, nxt, tgt):     # patches that
                    sub_ = [("patch", b[0], b[1], b[2], b[3], b[4], u16(b, 5))   # the
                            for q, (o, b, n) in sorted(s.ops.items()) if nxt <= q < tgt]
                    self.cur.append(("ifsw", test[1], tuple(sub_)))  # event tests
                    p = tgt
                    continue
            elif op == 0x25:
                self.warn.append("op 25 %s not translated" % a.hex())
            if test:
                jump_c, fall_c = test
                if setup and self.local(s, nxt, tgt):       # skips registrations only
                    guards.append((nxt, tgt, fall_c))
                    p = nxt
                    continue
                ie = self.ifelse(s, nxt, tgt) if setup else None
                if ie:                                      # if/else of registrations:
                    guards.append((nxt, tgt, fall_c))       # both parts walked, the
                    guards.append((tgt, ie[1], jump_c))     # goto between them not taken
                    self.fallgoto.add(ie[0])
                    p = nxt
                    continue
                if setup and self.unregistered(s, nxt, tgt):   # registers nothing
                    p = nxt
                    continue
                if not setup and self.inert(s, nxt, tgt):   # skips nothing we keep
                    p = nxt
                    continue
                ie = self.ifelse(s, nxt, tgt) if self.auto else None
                if ie:                                      # the setup's if/else of
                    p = ie[1]                               # objects: registered
                    continue
                self.budget -= 1
                if self.budget < 0:                         # too many paths: one side
                    if self.budget == -1:
                        self.warn.append("path budget spent (script %d at %04x)" % (self.sid, self.start))
                elif setup:
                    self.walk(s, tgt, conds + [jump_c], True, out, depth, seen)
                else:
                    self._branch(s, tgt, conds + [jump_c], out, depth, seen, cmds_so_far=None)
                conds = conds + [fall_c]
                p = nxt
                continue
            if op == 0x9A:                                  # status test: u8
                st, tgt = u16(a, 1), u16(a, 3)              # character, u16
                has = [("status", st)]                      # status, target
                if setup:                                   # (jump if it has it)
                    self.walk(s, tgt, conds + has, True, out, depth, seen)
                else:
                    self._branch(s, tgt, conds + has, out, depth, seen)
                conds = conds + [("nostatus", st)]
                p = nxt
                continue
            if op in (0x97, 0x98):                          # party test
                cls = CHAR_CLASS.get(a[0])
                tgt = u16(a, 1)
                inparty, notparty = (tgt, nxt) if op == 0x97 else (nxt, tgt)
                if cls is None:
                    self.warn.append("party test of GBA character %d" % a[0])
                    p = notparty
                    continue
                if setup:
                    self.walk(s, inparty, conds + [("party", cls)], True, out, depth, seen)
                else:
                    self._branch(s, inparty, conds + [("party", cls)], out, depth, seen)
                p = notparty
                continue
            if op in (0x1E, 0x1F):                          # goto
                tgt = u16(a, 0)
                if setup and op == 0x1E and p in self.fallgoto:
                    p = nxt
                    continue
                if setup and op == 0x1F and tgt == p:
                    break
                if not setup and op == 0x1F:                # back to the setup
                    if tgt and (s.ops.get(tgt, (None,))[0] == 0x00   # (or into
                                or tgt > self.setup_end):   # another handler: they
                        p = tgt                             # start with op 00 and
                        continue                            # follow the setup)
                    q = tgt                                 # (the flags the setup
                    while q in s.ops and s.ops[q][0] in AFTER_WARP | {0x67, 0x69, 0x6A}:
                        o2, a2, q2 = s.ops[q]               # sets there, before its
                        if o2 in (0x2F, 0x30):              # next test, count)
                            self.effect(o2, a2)
                        q = q2
                    break
                p = tgt
                continue
            if op == 0xA5:
                if (not setup and not self.auto and ("special", RERUN) not in self.cur
                        and any(c[0] in ("set", "clear") and c[1] in {
                            self.flags[f] for f in self.load_all if f in self.flags}
                            for c in self.cur)):
                    self.cur.append(("special", RERUN))     # (the script starts
                break                                       # over: its tests see it)
            if setup and op in (0x67, 0x69):                # tile / leave trigger
                x, y, w, h, tgt = a[0], a[1], a[2], a[3], u16(a, 4)
                out.append(("tile" if op == 0x67 else "leave", x, y, w, h, tgt,
                            list(conds) + [gd[2] for gd in guards if gd[0] <= p]))
            elif setup and op in (0x65, 0x66):              # an object: its handler
                tgt = u16(a, 8)                             # (talk): its tile and
                self.objrec[a[1]] = a                       # (where it stands: op 42)
                if tgt:
                    self.kinds[tgt] = a[0]
                if tgt and tgt in s.ops:                    # the one in front of it
                    out.append(("object",) + self.rect(a) + (tgt,
                                list(conds) + [gd[2] for gd in guards if gd[0] <= p]))
            elif op == 0x42 and a[0] in self.objrec and u16(a, 2) in s.ops:
                rec, tgt = self.objrec[a[0]], u16(a, 2)     # an object's new talk
                self.kinds[tgt] = rec[0]                    # handler (op 42 id, 0,
                if setup:                                   # handler): where it was
                    out.append(("object",) + self.rect(rec) + (tgt,   # last placed
                                list(conds) + [gd[2] for gd in guards if gd[0] <= p]))
                else:
                    self.cur.append(("place",) + self.rect(rec) + (tgt,))
            elif not setup and op == 0x41 and self.player(u16(a, 0)):
                mv = tuple(self.moves(s, u16(a, 2)))
                if mv:                                      # (none: no command)
                    self.cur.append(("pmove", mv))       # the
                                                            # player's own steps
            elif not setup and op == 0x1C and a[0] == 0xFB:  # the twins' swap
                sw = self.switch(TWIN_FLAG)                 # point: known if this
                known = [c[0] for c in self.cur if c[0] in ("set", "clear")  # path
                         and c[1] == sw]                    # set or cleared it
                if known:
                    self.cur.append(("special", TWIN_DEST + (known[-1] == "set")))
                else:
                    saved = list(self.cur)
                    self.cur.append(("special", TWIN_DEST + 1))
                    self.walk(s, nxt, conds + [("set", sw)], False, out, depth, seen)
                    self.cur = saved + [("special", TWIN_DEST)]
                    conds = conds + [sw]
            elif not setup:
                if op in (0x03, 0x04):                      # a warp: the flags
                    q = nxt                                 # set after it count
                    while q in s.ops and s.ops[q][0] in AFTER_WARP:   # too: the
                        o2, a2, q2 = s.ops[q]               # map loads when the
                        if o2 in (0x2F, 0x30):              # script ends (before
                            self.effect(o2, a2)             # the SNES warp)
                        q = q2
                self.effect(op, a)
                if op == 0x7F and s.ops.get(nxt, (0,))[0] == 0xA5:
                    self.cur.append(("special", RERUN))
                elif op == 0x7F and self.sets_load_flag(s, nxt):
                    self.cur.append(("special", RERUN))     # (a battle reloads
                                                # the map: its load tests again)
                if op in (0x03, 0x04):                      # a warp: the map (and
                    break                                   # its script) changes
            p = nxt
        if not setup:
            if (getattr(self, "block", False) and self.cur and not self.calls
                    and all(c[0] == "text" for c in self.cur)):   # a blocking object
                self.cur.append(("back",))                  # refuses: a step back
            out.append((conds, self.cur))

    @staticmethod
    def party_only(s, p, end):
        """True if ops p..end are party changes (and the flags that
        remember them) only."""
        if end <= p:
            return False
        ops = set()
        while p < end:
            if p not in s.ops or s.ops[p][0] not in PARTY_OPS | {0x2F, 0x30, 0x8B}:
                return False
            ops.add(s.ops[p][0])
            p = s.ops[p][2]
        return p == end and bool(ops & PARTY_OPS)

    @classmethod
    def party_diamond(cls, s, nxt, tgt):
        """A test that only decides a party change ("if in the party:
        leave", "if it left: come back"): -> where the change starts (run
        it always: special $C0+n and $BA test the same), or None."""
        if tgt > nxt and cls.party_only(s, nxt, tgt):
            return nxt
        g = s.ops.get(nxt)
        if g and g[0] == 0x1E and g[2] == tgt:
            end = u16(g[1], 0)
            if end > tgt and cls.party_only(s, tgt, end):
                return tgt
        return None

    @staticmethod
    def local(s, p, end):
        """True if ops p..end only register or drop triggers (a guard)."""
        if end <= p:
            return False
        while p < end:
            if p not in s.ops:
                return False
            op, a, nxt = s.ops[p]
            if op in (0x31, 0x25) and not p < u16(a, 3 if op == 0x31 else 6) <= end:
                return False
            if op not in REGS:
                return False
            p = nxt
        return p == end

    @classmethod
    def ifelse(cls, s, p, tgt):
        """-> (goto position, end) if p..tgt is registrations ending in a
        forward goto past tgt, and tgt..end registrations too; else None."""
        q, last = p, None
        while q < tgt:
            if q not in s.ops:
                return None
            last = q
            q = s.ops[q][2]
        if last is None or q != tgt or s.ops[last][0] != 0x1E:
            return None
        end = u16(s.ops[last][1], 0)
        if end <= tgt or (last > p and not cls.local(s, p, last)):
            return None
        return (last, end) if cls.local(s, tgt, end) else None

    @staticmethod
    def unregistered(s, p, end):
        """True if ops p..end (a forward skip) register no trigger or
        object handler: for the setup walk, the test is no branch."""
        if end <= p:
            return False
        while p < end:
            if p not in s.ops:
                return False
            op, a, nxt = s.ops[p]
            if op in (0x67, 0x69, 0x1E, 0x1F, 0xA5, 0x97, 0x98, 0x9A):
                return False
            if op in (0x65, 0x66) and u16(a, 8):
                return False
            if op in (0x31, 0x25) and not p < u16(a, 3 if op == 0x31 else 6) <= end:
                return False
            p = nxt
        return p == end

    def inert(self, s, p, end):
        """True if ops p..end (a forward skip) have no effect the events
        keep (counters, objects' moves, waits): the test is no branch."""
        if end <= p:
            return False
        while p < end:
            if p not in s.ops:
                return False
            op, a, nxt = s.ops[p]
            if (op in KEPT or op in (0x1E, 0x1F, 0xA5, 0x97, 0x98, 0x9A)) and not (
                    op in (0x20, 0x27) and u16(a, 0) in self.multi):
                return False
            if op in (0x65, 0x66) and u16(a, 8) and not self.auto:
                return False                    # (the setup's objects: registered)
            if op == 0x41 and self.player(u16(a, 0)):
                return False                    # the player's steps
            if op in (0x31, 0x25) and not p < u16(a, 3 if op == 0x31 else 6) <= end:
                return False
            p = nxt
        return p == end

    @staticmethod
    def is_code(s, p):
        """An object script (op 41) that does more than move: flags, tests,
        messages, battles, warps up to its end (op A5)."""
        while p in s.ops and s.ops[p][0] != 0xA5:
            op = s.ops[p][0]
            if op in (0x2F, 0x30, 0x31, 0x7F, 0x03, 0x04) or op in MSG_OPS:
                return True
            p = s.ops[p][2]
        return False

    def sets_load_flag(self, s, p):
        """After a battle: the event sets (or clears) a flag that a test run
        only on a map load reads (Yang's trial: the next foes come on)."""
        while p in s.ops:
            op, a, nxt = s.ops[p]
            if op in (0x1E, 0x1F, 0xA5, 0x03, 0x04, 0x7F):
                return False
            if op in (0x2F, 0x30) and u16(a, 0) in getattr(self, "load_flags", ()):
                return True
            p = nxt
        return False

    def sub_path(self, s, p, conds, depth, seen):
        """The commands of the one path from p (None if it branches)."""
        saved, out = self.cur, []
        self.cur = []
        self.calls += 1
        self.walk(s, p, list(conds), False, out, depth, seen)
        self.calls -= 1
        self.cur = saved
        return out[0][1] if len(out) == 1 else None

    @staticmethod
    def step(s, a, nxt):
        """Op 27 v (v += 1) then op 25 "jump if v == 1": a counter's step."""
        t = s.ops.get(nxt)
        return (t is not None and t[0] == 0x25 and t[1][:2] == b"\0\0"
                and u16(t[1], 2) == u16(a, 0) and u16(t[1], 4) == 1)

    @staticmethod
    def patches_only(s, p, end):
        """True if ops p..end are op 6E map patches only."""
        if end <= p:
            return False
        while p < end:
            if p not in s.ops or s.ops[p][0] != 0x6E:
                return False
            p = s.ops[p][2]
        return p == end

    @staticmethod
    def randwarps(s, p, v, n):
        """Op 96 n, v then tests "v != k: skip a warp", k = 0..n-1 (and a
        reroll): -> the n warps, or None."""
        alts = []
        while p in s.ops and s.ops[p][0] == 0x25 and u16(s.ops[p][1], 2) == v:
            b = s.ops[p][1]
            if b[1] == 0:                       # "v == n: again" (the reroll)
                break
            k, tgt, q, w = u16(b, 4), u16(b, 6), s.ops[p][2], None
            if k != len(alts):
                return None
            while q < tgt and q in s.ops:
                o, c, q2 = s.ops[q]
                if o in (0x03, 0x04):
                    w = ("gbawarp_any", u16(c, 0), c[2], c[3], FACING.get(c[4], 2))
                q = q2
            if w is None:
                return None
            alts.append(w)
            p = tgt
        return alts if len(alts) == n else None

    def rect(self, a):
        """An object's trigger cells: its own and the one it faces; Edge's
        doors and locks (kind 4) their own only (the object blocks it)."""
        if a[0] == 4 and 385 <= getattr(self, "k", 0) <= 389:
            return (a[2], a[3], 1, 1)
        return obj_rect(a)

    def player(self, obj):
        """True if object obj (op 41) is the party leader whose steps count:
        in the twins' own rooms (GBA 400-412: their gates), 0x8000 or the
        twin there. Elsewhere the leader's steps are cutscenes: dropped."""
        k = getattr(self, "k", 0)
        return (obj in (8, 9, 0x8000) and 400 <= k <= 412
                or obj in (0x0A, 0x8000) and 385 <= k <= 389)   # (Edge: GBA 10)

    @staticmethod
    def moves(s, p):
        """A move script (op 3B: u8 speed, direction 0/2/4/6, count) ->
        SNES directions (0 up, 1 right, 2 down, 3 left), a step each."""
        out = []
        while p in s.ops and s.ops[p][0] != 0xA5:
            op, a, nxt = s.ops[p]
            if op == 0x3B:
                out += [a[1] // 2 & 3] * a[2]
            p = nxt
        return out

    def _branch(self, s, p, conds, out, depth, seen, cmds_so_far=None):
        saved = self.cur
        self.cur = list(saved)
        self.walk(s, p, conds, False, out, depth, seen)
        self.cur = saved

    def effect(self, op, a):
        if op in MSG_OPS:
            self.cur.append(("text", u16(a, 0)))
        elif op == 0x7F:
            self.cur.append(("battle", u16(a, 0)))
        elif op == 0x2F:
            self.cur.append(("set", self.switch(u16(a, 0))))
        elif op == 0x30:
            self.cur.append(("clear", self.switch(u16(a, 0))))
        elif op in (0x03, 0x04):
            m, x, y, f = u16(a, 0), a[2], a[3], a[4]
            self.cur.append(("gbawarp_any", m, x, y, FACING.get(f, 2)))
        elif op in (0x65, 0x66) and u16(a, 8):
            self.objrec[a[1]] = a
            self.cur.append(("place",) + self.rect(a) + (u16(a, 8),))
        elif (op in (0x65, 0x66) and a[0] == 2 and a[1] in FIRE
              and 385 <= getattr(self, "k", 0) <= 389):     # a wall of fire: the
            wall = ("A", a[2], a[3], 1, 1, 1, WALL_SRC)     # cell a wall (the GBA
            if self.cur and self.cur[-1][:2] == ("patch", "combo"):   # object
                c = self.cur.pop()                          # blocks it)
                self.cur.append(("patch", "combo", c[2] + (wall,)))
            else:
                self.cur.append(("patch", "combo", (wall,)))
        elif op in (0x20, 0x27) and u16(a, 0) in self.multi:   # (a counter: not
            pass                                            # translated)
        elif op == 0x1A:                                    # an item given (the
            it = u16(a, 0)                                  # trials' rewards; GBA
            self.cur.append(("give", it + 0x10 if it >= 0xFC else it))   # $FC+: +$10)
        elif op == 0x20:                                    # a variable = value
            sw = self.switch(VAR + u16(a, 0))
            self.cur.append(("set", sw) if a[2] else ("clear", sw))
        elif op == 0x27:                                    # v += 1 (not 0 now)
            self.cur.append(("set", self.switch(VAR + u16(a, 0))))
        elif op == 0x8B and a[0] in CHAR_ID:                # fully restored:
            self.cur += [("special", 0xA8), ("add", CHAR_ID[a[0]])]   # $A8, $E7 n
        elif op in (0x95, 0x8D):                            # status on / off:
            self.cur.append(("status_on" if op == 0x95 else "status_off", u16(a, 1)))
        elif op == 0x6F:                                    # attributes (collision):
            subs = []                                       # merged with the tile
            while self.cur and self.cur[-1][0] == "patch":  # patches just before
                c = self.cur.pop()                          # it: one patch, applied
                subs[:0] = list(c[2]) if c[1] == "combo" else [("T",) + c[1:]]   # in order
            subs.append(("A", a[0], a[1], a[2], a[3], a[4], u16(a, 5)))
            self.cur.append(("patch", "combo", tuple(subs)))
        elif op == 0x6E and self.cur and self.cur[-1][:2] == ("patch", "combo"):
            c = self.cur.pop()                              # (after an op 6F: the
            self.cur.append(("patch", "combo", c[2] + (     # same patch)
                ("T", a[0], a[1], a[2], a[3], a[4], u16(a, 5)),)))
        elif op == 0x6E:                                    # map tiles: x, y,
            self.cur.append(("patch", a[0], a[1], a[2], a[3], a[4], u16(a, 5)))  # layer,
                                                            # w, h, source
        elif op in PARTY_OPS and a[0] in CHAR_ID:
            n = CHAR_ID[a[0]]
            if op == 0x74:
                self.cur.append(("special", TRIAL_OUT + n))
            else:
                self.cur += [("special", TRIAL_BACK), ("add", n)]
        elif op in (0x72, 0x74, 0x15, 0x25, 0x96):
            self.warn.append("op %02X %s not translated" % (op, a.hex()))

    def handler(self, s, p, conds):
        """-> [(conds, commands)] for a handler at p."""
        out = []
        self.cur = []
        self.start = p
        self.block = (self.kinds.get(p) == 4 and 385 <= getattr(self, "k", 0) <= 389
                      and not self.auto)            # (Edge's doors: the GBA object
                                                    # blocks its cell)
        self.walk(s, p, list(conds), False, out)
        return out

    def map_script(self, sid):
        """-> list of (kind, x, y, w, h, blocks) with blocks [(conds, cmds)]
        (kind: tile, leave, object: an object's handler, as a trigger on
        its tile and the one below, or auto: the setup's own effects, on
        entry),
        the conditions reduced (paths that differ only in a flag that does
        not matter are merged)."""
        s = Script(self.g, sid)
        self.sid, self.start, self.auto = sid, 0, False
        self.multi = {u16(a, 2) for op, a, n in s.ops.values()   # variables with
                      if op == 0x25 and (a[0] or u16(a, 4) > 1)}  # values past 1
        self.multi -= {u16(a, 2) for op, a, n in s.ops.values() if op == 0x96}   # (but
                                                # not a random warp's variable)
        self.fallgoto = set()
        self.setup_end = min([q for q, (op, a, n) in s.ops.items() if op == 0x00],
                             default=1 << 20)    # (the first handler's op 00)
        backs = {u16(a, 0) for op, a, n in s.ops.values()          # the setup's
                 if op == 0x1F and s.ops.get(u16(a, 0), (0,))[0] != 0x00   # label:
                 and u16(a, 0) <= self.setup_end}
        label = min(backs) if backs else 0          # the tests before it run only
        self.load_flags = {u16(a, 1) for q, (op, a, n) in s.ops.items()   # on a map
                           if op == 0x31 and q < label}                  # load
        # no label to come back to: a handler's end (op A5) starts the
        # script over, every test in it sees the flags the handler set
        self.load_all = set() if backs else {     # (GBA flags: switches only
            u16(a, 1) for op, a, n in s.ops.values() if op == 0x31}   # as used)
        self.gone, self.kinds = {}, {}
        self.objrec = {}                            # object id -> its last record
        self.in_call = 0                            # inside an object script (op 41)
        self.budget = 3000
        regs = []
        self.walk(s, 0, [], True, regs)
        trig = {}
        gone_keys = {}                              # trigger -> its handler
        done = set()
        first = True
        while regs:
            late = []
            for kind, x, y, w, h, tgt, conds in regs:
                key = (kind, x, y, w, h)
                # a setup registration per condition set (the same trigger is
                # often registered by several parts); a handler's object once
                mark = (key, tgt, tuple(sorted(map(str, conds))) if first else ())
                if mark in done:
                    continue
                done.add(mark)
                self.budget = 3000                  # per handler
                gone_keys.setdefault(key, set()).add(tgt)
                for c, cmds in self.handler(s, tgt, conds):
                    cmds, placed = strip_place(cmds)
                    trig.setdefault(key, {}).setdefault(tuple(cmds), []).append(frozenset(c))
                    for x2, y2, w2, h2, t2 in placed:   # its conditions without the
                        touched = {v[1] for v in cmds if v[0] in ("set", "clear")}
                        c2 = [v for v in c if (v[1] if isinstance(v, tuple) else v) not in touched]
                        late.append(("object", x2, y2, w2, h2, t2, c2))
            regs, first = late, False
        # the setup's own effects (cutscenes, boss battles, the way back):
        # run on entry, as the GBA runs the script whenever the map loads
        self.budget = 3000
        self.auto = True
        auto = self.handler(s, 0, [])
        self.auto = False
        for c, cmds in auto:
            cmds, _ = strip_place(cmds)             # (the setup's objects: above)
            if cmds:
                trig.setdefault(("auto", 0, 0, 0, 0), {}).setdefault(
                    tuple(cmds), []).append(frozenset(c))
        clears = tuple(("clear", sw) for sw in sorted(set(self.gone.values())))
        for key, starts in gone_keys.items():       # a gone object: its trigger
            sws = [self.gone[t] for t in starts if t in self.gone]   # needs its
            if sws and key in trig:                 # switch clear; the entry
                trig[key] = {cmds: [frozenset(c | set(sws)) for c in sets]   # clears
                             for cmds, sets in trig[key].items()}        # them all
        if clears:
            auto = trig.setdefault(("auto", 0, 0, 0, 0), {(): [frozenset()]})
            auto = {clears + cmds: sets for cmds, sets in auto.items()}
            if not any(frozenset() in sets for sets in auto.values()):
                auto.setdefault(clears, []).append(frozenset())   # (every entry)
            trig[("auto", 0, 0, 0, 0)] = auto
        out = []
        for key, by_cmds in trig.items():
            blocks = []
            for cmds, sets in by_cmds.items():
                for c in reduce_conds(sets):
                    blocks.append((sorted(c, key=str), list(cmds)))
            blocks.sort(key=lambda b: -len(b[0]))           # specific ones first
            out.append(key + (blocks,))
        return out


def obj_rect(a):
    """An object record (ops 65/66: u8 kind, sprite, x, y, facing | flags,
    ..., u16 handler at 8) -> (x, y, w, h): its cell and the one it faces."""
    x, y, f = a[2], a[3], a[4] & 7
    return {0: (x, y - 1, 1, 2), 2: (x, y, 2, 1), 6: (x - 1, y, 2, 1)}.get(f, (x, y, 1, 2))


def strip_place(cmds):
    """-> (cmds without the object placements, [(x, y, w, h, handler)])."""
    return ([c for c in cmds if c[0] != "place"],
            [c[1:] for c in cmds if c[0] == "place"])


def neg(lit):
    if isinstance(lit, int):
        return ("set", lit)
    other = {"set": None, "status": "nostatus", "nostatus": "status"}
    if lit[0] == "set":
        return lit[1]
    return (other[lit[0]], lit[1]) if other.get(lit[0]) else None


def reduce_conds(sets):
    """Merge condition sets differing in one literal's polarity, until none."""
    cur = set(sets)
    changed = True

    def key(c):                                 # a fixed order (set order
        return sorted(map(str, c))              # follows the hash seed: the
    while changed:                              # merges, so the blocks, did)
        changed = False
        for a in sorted(cur, key=key):
            for lit in sorted(a, key=str):
                n = neg(lit)
                if n is None:
                    continue
                b = (a - {lit}) | {n}
                if b in cur:
                    cur -= {a, b}
                    cur.add(a - {lit})
                    changed = True
                    break
            if changed:
                break
    # drop sets that contain another (the smaller one already holds)
    return [c for c in sorted(cur, key=key) if not any(o < c for o in cur)]


OBJECTS = 0x0DBA00
MAPT = 0x0E10B4


def map_objects(g, k):
    """GBA map k's objects: (script id, x, y); the map's own script: at 0, 0."""
    u16 = lambda a: struct.unpack_from("<H", g, a)[0]  # noqa: E731
    u32 = lambda a: struct.unpack_from("<I", g, a)[0]  # noqa: E731
    e, out = u16(MAPT + 28 * k + 16), []
    if e:
        p, n = u32(OBJECTS + 8 * e) - 0x08000000, u16(OBJECTS + 8 * e + 4)
        for i in range(n):
            r = g[p + 12 * i:p + 12 * i + 12]
            if r[0] == 0xFF:
                break
            ref = u32(p + 12 * i + 8)
            s = ref >> 16 or (ref & 0xFFFF if r[0] == 0 else 0)
            if s:
                out.append((s, r[2], r[3]) if r[0] else (s, 0, 0))
    return out


def map_script_id(g, k):
    """GBA map k -> its script id (the type-0 object of its object set)."""
    u16 = lambda a: struct.unpack_from("<H", g, a)[0]  # noqa: E731
    u32 = lambda a: struct.unpack_from("<I", g, a)[0]  # noqa: E731
    e = u16(MAPT + 28 * k + 16)
    if not e:
        return None
    p, n = u32(OBJECTS + 8 * e) - 0x08000000, u16(OBJECTS + 8 * e + 4)
    for i in range(n):
        r = g[p + 12 * i:p + 12 * i + 12]
        if r[0] == 0xFF:
            break
        if r[0] == 0:
            ref = u32(p + 12 * i + 8)
            return ref >> 16 or ref & 0xFFFF       # (S << 16 | offset, or S)
    return None
