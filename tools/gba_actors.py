"""Advance's scene scripts, run as they are (docs/p4_plan.md R7): the maps of
VM_MAPS keep their GBA map script, with its people, walks and waits, compiled
to the byte code of ex/vm9.asm. The other new maps still use the events that
tools/gba_script.py translates.

tools/gba_field.py calls it twice: compile_map (before the maps are converted:
the messages, battles, warps and gifts become SNES events of tools/gba_events.py,
run by the engine as the script reaches them) and assemble (once their numbers
and the maps' crops are known) -> build/u/vm9.asm, GBA text and art: build
output only.

A script id's code: GBA offsets are labels (script, offset); a reference is u16
offset + u16 script ($FFFF: this one; 0: the offset is a script's number, from
its start).
"""
import re
import struct

import gba_script as gs

VM_MAPS = set(range(362, 377)) | {414, 415} | set(range(378, 384))     # Cecil's trial, Rosa's, Cid's
# the ruins' floors with something going on: those of a group share their switches
FLOORS = ((440,), (460,), (462,), (463,), (465,), (466,), (467,), (468, 469, 470, 471, 472), (473,), (474, 475), (476,),
          (477,), (478,), (479,), (480,), (481,), (482,), (483,), (489,), (490, 491, 492, 493, 494), (495,),
          (424,), (432,),                        # (the Cave of Trials: its door and its gates)
          (110,), (111,), (423,),                # (after the Giant: gba_field.py HALL)
          (420, 421), (422,))                    # (the bottom: Zeromus EG; the entrance)
HUBS = (351, 361, 377, 384, 390, 397, 413, 416, 418)    # the trials' entrances
VM_MAPS |= set(HUBS)
VM_MAPS |= {k for ks in FLOORS for k in ks}
VM_MAPS |= set(range(352, 361)) | set(range(385, 390)) | set(range(391, 397)) \
    | set(range(398, 413)) | {417, 419, 420, 421}                       # Kain's, Edge's, Edward's, the twins', Rydia's, Yang's
WORLD, SHIP = 350, 0x44                            # Cid's trial flies over GBA map 350: the overworld (ex/cid9.asm)
POSED = 6                                       # a leader's sheet for op 38: his pictures from here on
ROSA_LEADS = {414, 415}                         # once the leader looks like Rosa (op 64) the
                                                # other three leaders' palettes are theirs too
SELF = 0xFFFF
# GBA song number -> SNES song: $97 + the Music Player's order (tools/
# gba_music.py SONGS), and between them the songs its list leaves out; every one
# checked by its notes in both games (their intervals, 2026-12-25)
JINGLES = {0xB1: 0x2F, 0xBA: 0x2B, 0xC3: 0x03, 0xC8: 0x34, 0xC9: 0x26, 0xCC: 0x2A, 0xCD: 0x10, 0xCE: 0x15, 0xCF: 0x16,
           0xD0: 0x2A, 0xCA: 0x29, 0x47: 0, 0x49: 0}        # "... has joined", "Obtained ...!"; silence
CLASS = {0: 9, 1: 1, 2: 5, 3: 11, 4: 10, 6: 4, 7: 6, 8: 7, 9: 8, 10: 12, 13: 11}  # GBA character -> SNES class
SPELLS = 0x0D2DB4                               # lists of spells to learn
SPRITES = 0x0D6CB8                              # entry 28 + id: palette, tiles a frame
# where a command names a place in a script: u16 offset, u16 script / u16 offset
REFS = {0x1E: (0,), 0x1F: (0,), 0x31: (3,), 0x41: (2,), 0x42: (2,), 0x43: (0,), 0x19: (2, 6), 0x65: (8,), 0x66: (8,), 0x35: ()}
SHORT = {0x25: (6,), 0x15: (0,), 0x67: (4,), 0x69: (4,), 0x97: (1,), 0x98: (1,), 0x9A: (3,), 0x9F: (4,), 0x35: (3,), 0x99: (4,)}
ENDS = (0xA5, 0x05, 0x10, 0x1E, 0x1F, 0x19, 0x43)      # nothing after them runs (10: a line, and the end)
MSGS = {0x0B, 0x0C, 0x0D, 0x0E, 0x0F, 0x10, 0x12}

OPS = ("END YGOTO GOTO LOCK UNLOCK WAIT IFSW SETSW CLRSW EV PEND IFRES MOVE UNBLOCK START WAITOBJ FACE DEL "
       "HIDE SHOW PLACE TILE LEAVE CAM SONG SFX LOOK SETV ADDV IFV READY BLINK BATTLE SPIN REST "
       "TINT FADE WAITFADE UNBLINK POSE HOLD TALKIS TURN HIGH IFMP TAKEMP RESTORE CURE TICK "
       "BASE OWNER PATCH IFIN IFTMP SETTMP CLRTMP WAITTMP ASKNO STARS WAITSTARS WHIRL SETTALK "
       "TAKE CELL BRIGHT FLASH WAITFLASH HEAL STAT IFSTAT RANDOM WAVE KEEPHP BACKHP LEARN FORGET FORM FOG WHITE IFNEAR THUNDER").split()
OP = {n: i for i, n in enumerate(OPS)}
POSES = 0x0E5696                                # op 38: picture (from 1), mirrored
PATCHING = (0x6C, 0x6E, 0x6F)
IDLE = {0x258, 0x904, 0x961, 0x239, 0x8FC}                    # flags nothing here asks about
STAR, STARS = 8, 12                             # kind: a star of the ring that closes in on him (native 0x0A)
ORB = 7                                         # kind: circles the leader, TIMER / 375 pixels away
TIMER = 0x2E                                    # its variable, counted down
TOWN = 415                                      # there it runs as slowly as one walks (4 frames in 5 of
                                                # Advance's); other countdowns are waits: Advance's seconds
PAST = {0x44C: 1, 0x483: 1, 0x1C5: 1, 0x1C6: 1, 0x1C7: 1, 0x1C8: 1, 0x1C9: 1, 0x1F4: 1, 0x1C3: 1, 0x905: 0}
                                                # the story's flags on the maps of HALL, after the Giant
SPOKEN = 0x2D                                   # the variable that says who is spoken to (his number)
CMP = {0: 0, 1: 1, 2: 2, 3: 3, 4: 4, 5: 5}      # ==, !=, >, <, >=, <=


def u16(b, i):
    return b[i] | b[i + 1] << 8


def rgb444(c):
    """a fade's colour, 0xRGB -> 0-31 each (as Advance's code: 0xF is 31)"""
    return [2 * v + (v > 10) for v in (c >> 8 & 15, c >> 4 & 15, c & 15)]


def clock(n):
    """A pause, a step of a fade or of a slow turn, in frames: Advance counts them four frames of
    five (measured 2026-12-25: wait 50 more takes 40 frames, a fade's 12 takes 9)."""
    return max(1, n * 4 // 5)


def song(n):
    from gba_music import SONGS
    if n in JINGLES:
        return JINGLES[n]
    i = n - 0x97 - (n >= 0xB1) - (n >= 0xBA) - (n >= 0xC3)
    return SONGS[i] if 0 <= i < len(SONGS) else None


# Advance's sounds beyond the SNES's 128 -> ours: stop what sounds (141, 142: a tick nobody hears; the SNES's own
# scenes have its silent 0 there), the quick rattle of the quiz and of shut doors (128: 5B is the nearest by far), the
# long fall and the whirr (tools/gba_music.py SCENE_SOUNDS). Until w72 their numbers went to the sound program as they
# were: silence, nothing stopped, and for 128 whatever bytes lay there
SOUNDS = {0x80: 0x5B, 0x83: 0x88, 0x8D: 0, 0x8E: 0, 0x95: 0x89}


def sound(n):
    if n < 0x80:
        return n
    if n not in SOUNDS:
        raise SystemExit("gba_actors: Advance's sound %d has no sound of ours" % n)
    return SOUNDS[n]


class Map:
    """One map's script: self.code is a list of labels ("L", key) and
    commands (name, args...); args may be ("ref", key), ("event", name)."""

    def __init__(self, g, t, ev, k, warn):
        self.g, self.t, self.ev, self.k, self.warn = g, t, ev, k, warn
        self.sid = gs.map_script_id(g, k)
        self.code, self.sprites, self.nev, self.scripts = [], [], 0, {}
        self.live = {}                          # script -> its reached offsets
        self.reach(self.sid, 0)
        for r in static(g, k):                  # who is there before any script runs
            if u16(r, 8) or u16(r, 10):
                self.reach(*self.target(self.sid, u16(r, 8), u16(r, 10)))
        if k in HUBS:                           # (the per-run switches are this trial's from here on)
            self.code.append(("OWNER", HUBS.index(k) + 1))
        for n, ks in enumerate(FLOORS):
            if k in ks:
                self.code.append(("OWNER", 32 + n))
        for r in static(g, k):
            talk = self.ref(self.sid, u16(r, 8), u16(r, 10)) if u16(r, 8) or u16(r, 10) else ("ref", None)
            self.code.append(("PLACE", r[0], r[1], self.sprite(r[1]), ("x", r[2]), ("y", r[3]), r[4], 0, r[6], r[7], talk))
        for sid in sorted(self.live, key=lambda n: (n != self.sid, n)):
            self.script(sid)

    @staticmethod
    def target(sid, off, sc):
        return (sid, off) if sc == 0xFFFF else (off, 0) if sc == 0 else (sc, off)

    def ref(self, sid, off, sc):
        return ("ref", self.target(sid, off, sc))

    def reach(self, sid, p):
        """Note every offset the script can come to from (sid, p)."""
        todo = [(sid, p)]
        while todo:
            sid, p = todo.pop()
            s = self.scripts.setdefault(sid, None) or gs.Script(self.g, sid)
            self.scripts[sid] = s
            live = self.live.setdefault(sid, set())
            while p not in live:
                live.add(p)
                if p not in s.ops:              # (353's has nothing after its song)
                    break
                op, a, nxt = s.ops[p]
                if op == 0x21 and u16(a, 0) == 0x29:    # an inn (its price): the SNES's
                    break
                if op == 0x31 and u16(a, 1) in PAST:
                    if a[0] == PAST[u16(a, 1)]:
                        todo.append(self.target(sid, u16(a, 3), u16(a, 5)))
                        break
                    p = nxt
                    continue
                for o in REFS.get(op, ()):      # (u16 offset, u16 script)
                    if op not in (0x65, 0x66) or u16(a, o) or u16(a, o + 2):
                        todo.append(self.target(sid, u16(a, o), u16(a, o + 2)))
                for o in SHORT.get(op, ()):     # (u16 offset)
                    todo.append((sid, u16(a, o)))
                if op in ENDS or op == 0x5F and u16(a, 0) == SELF:
                    break
                p = nxt

    def event(self, cmds):
        n = "vm%d_%d" % (self.k, self.nev)
        self.nev += 1
        self.ev.EVENTS[n] = cmds
        self.ev.EVENT_MAP[n] = self.k
        return ("event", n)

    def sprite(self, i):
        if i not in self.sprites:
            self.sprites.append(i)
        return self.sprites.index(i)

    def script(self, sid):
        s, live = self.scripts[sid], self.live[sid]
        out = self.code
        targets = {u16(a, o) for p, (op, a, n) in s.ops.items() if p in live
                   for o in REFS.get(op, ()) + SHORT.get(op, ())}
        said = {}                               # message position -> its yes / no
        window = False                          # between ops 08 and 0A
        order = sorted(live)
        for i, p in enumerate(order):           # a message, then op 15 (over 09s)
            if p in s.ops and s.ops[p][0] in MSGS:
                q = s.ops[p][2]
                while q in s.ops and (s.ops[q][0] == 0x09 or s.ops[q][0] == 0x1C and u16(s.ops[q][1], 0) == 0x100):
                    q = s.ops[q][2]
                if q in s.ops and s.ops[q][0] == 0x15:
                    said[p] = q
        texts = []

        def flush():
            if texts:
                out.append(("EV", self.event([("text", n) for n in texts])))
                texts.clear()
        prev_end = False
        run = []                                # a row of tile patches
        less = None                             # op 9F over and over: MP == n, n - 1 .. 0
        for p in order:
            if p not in s.ops:
                flush()
                out += [("L", (sid, p)), ("END",)]
                prev_end = True
                continue
            op, a, nxt = s.ops[p]
            if less is not None and op != 0x9F:
                self.warn.append("vm %d: op 9F alone" % self.k)
            if p in targets or p == 0:
                flush()
            if op not in MSGS and op not in (0x08, 0x09, 0x0A):
                flush()
            out.append(("L", (sid, p)))
            prev_end = op in ENDS or op == 0x5F and u16(a, 0) == SELF
            if op in (0xA5, 0x05):
                out.append(("END",))
            elif op == 0x00:
                out.append(("LOCK",))
            elif op == 0x01:
                out.append(("UNLOCK",))
            elif op == 0x08:
                window = True
            elif op == 0x0A:
                window = False
            elif op == 0x09:
                pass
            elif op in MSGS and p in said:
                flush()
                if s.ops.get(s.ops[nxt][2] if s.ops[nxt][0] == 0x09 else nxt, (0,))[0] == 0x1C:
                    out.append(("ASKNO",))      # (native 0x100: the hand at NO)
                out.append(("EV", self.event([("yesno", u16(a, 0), [("special", 0xB9)], [])])))
            elif op in MSGS:
                texts.append(u16(a, 0))
                if op == 0x10:                  # (said, and that is all)
                    flush()
                    out.append(("END",))
            elif op == 0x15:
                out.append(("IFRES", 1, self.ref(sid, u16(a, 0), 0xFFFF)))
            elif op == 0x18:
                pass
            elif op == 0x19:                    # an item asked for
                it = u16(a, 0)
                it = it + 0x10 if it >= 0xFC else it
                out.append(("EV", self.event([("useitem", it, (("special", 0xB9),), ())])))
                out.append(("IFRES", 1, self.ref(sid, u16(a, 6), u16(a, 8))))
                out.append(("GOTO", self.ref(sid, u16(a, 2), u16(a, 4))))
            elif op == 0x1A:
                it = u16(a, 0)
                out.append(("EV", self.event([("give", it + 0x10 if it >= 0xFC else it)])))
            elif op in (0x1E, 0x1F):
                out.append(("GOTO" if op == 0x1E else "YGOTO", self.ref(sid, u16(a, 0), u16(a, 2))))
            elif op == 0x20:
                out.append(("SETV", u16(a, 0), a[2]))
            elif op == 0x21 and u16(a, 0) == 0x29:      # an inn: the SNES's event (Baron's), its price
                assert u16(a, 2) == 1050 and s.ops[nxt][0] == 0x1E
                out += [("EV", self.event([("raw", bytes.fromhex(INN % song(0xAC)))])), ("END",)]
                prev_end = True
            elif op == 0x71:                    # a shop (gba_data.py shops9)
                assert 35 <= a[0] <= 45
                out.append(("EV", self.event([("shop", a[0] - 2)])))
            elif op == 0x21:
                out.append(("SETV", u16(a, 0), u16(a, 2)))
            elif op in (0x27, 0x28):
                out.append(("ADDV", u16(a, 0), 1))
            elif op == 0x2A:
                out.append(("TICK", u16(a, 0)) if self.k == TOWN else ("ADDV", u16(a, 0), 0xFFFF))
            elif op == 0x25:
                out.append(("IFV", CMP[a[1]], u16(a, 2), u16(a, 4) if a[0] else u16(a, 4) & 0xFF,
                            self.ref(sid, u16(a, 6), 0xFFFF)))
            elif op in (0x2F, 0x30) and u16(a, 0) in IDLE or op == 0x30 and self.k == 422:
                pass                            # (422, a new run: special $BD clears them)
            elif op == 0x1C and u16(a, 0) == 0xF8 and self.k == 422:
                pass                            # (.. and orders the floors)
            elif op in (0x2F, 0x30):
                out.append(("SETSW" if op == 0x2F else "CLRSW", self.t.switch(u16(a, 0))))
            elif op == 0x31 and u16(a, 1) in PAST:
                if a[0] == PAST[u16(a, 1)]:
                    out.append(("GOTO", self.ref(sid, u16(a, 3), u16(a, 5))))
                    prev_end = True
            elif op == 0x9B:                    # the party's menu (then the map anew)
                out.append(("BATTLE", self.event([("special", 0xBE)])))
            elif op == 0x31 and u16(a, 1) == 0x904:     # (it was set just before)
                out.append(("GOTO", self.ref(sid, u16(a, 3), u16(a, 5))))
            elif op == 0x31:
                out.append(("IFSW", a[0], self.t.switch(u16(a, 1)), self.ref(sid, u16(a, 3), u16(a, 5))))
            elif op in (0x03, 0x04) and u16(a, 0) == WORLD:     # (GBA = SNES + (5, -13))
                ship = SHIP if self.k == 383 or 0x81 in [s.ops[q][0] for q in live] else 0
                out.append(("PEND", self.event([("warp", 0xFB, a[2] - 5 & 255, a[3] + 13 & 255, 0, 0, ship)])))
            elif op in (0x06, 0x6B, 0x81, 0x8A):
                pass                            # (the sky, its speed: gba_field.py NEW_SKY; the ship's place)
            elif op in (0x03, 0x04):
                out.append(("PEND", self.event([("gbawarp_any", u16(a, 0), a[2], a[3], gs.FACING.get(a[4], 2))])))
            elif op == 0x7F:
                out.append(("BATTLE", self.event([("battle", u16(a, 0))])))
            elif op == 0x37:
                if not window:                  # (the message waits for its key)
                    out.append(("WAIT", clock(u16(a, 0))))
            elif op == 0x3B:
                out.append(("MOVE", a[0], a[1], a[2]))
            elif op == 0x3E:
                out.append(("UNBLOCK", u16(a, 0)))
            elif op == 0x39:                    # a cell animation
                if a[0] in (0x24, 0x29):        # one who is hit turns round
                    out.append(("SPIN",))
                elif a[0] in (0x5C, 0x61, 0x66):    # round and round, faster and faster
                    out.append(("WHIRL", {0x5C: 12, 0x61: 6, 0x66: 3}[a[0]]))
                elif a[0] == 0xE2:              # someone who prays: he stands
                    pass
                elif a[0] == 0xFF:              # so does Edge as he falls
                    out.append(("WHIRL", 3))
                else:
                    self.warn.append("vm %d: op 39 %02X" % (self.k, a[0]))
            elif op == 0x3A:                    # .. no more (it was only started for a whirl or a turn)
                out.append(("WHIRL", 0))
            elif op in (0x07, 0x4C, 0x5B, 0x7A, 0x84, 0x89):
                pass
            elif op == 0x1C and u16(a, 0) in (0x16, 0xA1, 0xA2, 0xC5, 0xF9, 0x100):
                pass                            # (saving allowed: gba_events.py MAP_PROPS; 0x100: ASKNO)
            elif op == 0x1C and u16(a, 0) in (0x0A, 0xA6):
                for i in range(STARS):
                    star = 0x64 if a[0] == 0x0A else 0x9E
                    out.append(("PLACE", STAR, star, self.sprite(star), 0, 0, int(i < STARS - 1), 1, 21 * i, 0, ("ref", None)))
                out.append(("STARS",))
            elif op == 0x26:
                assert a[:6] == bytes((0, 0, 0, 0, 1, 0)), a.hex()
                out.append(("WAITSTARS",))
            elif op in (0x33, 0x34):
                out.append(("SETTMP" if op == 0x33 else "CLRTMP", u16(a, 0)))
            elif op == 0x35:
                out.append(("IFTMP", a[0], u16(a, 1), self.ref(sid, u16(a, 3), 0xFFFF)))
            elif op == 0x36:
                out.append(("WAITTMP", a[0], u16(a, 1)))
            elif op in (0x97, 0x98):
                out.append(("IFIN", int(op == 0x97), CLASS[a[0]], self.ref(sid, u16(a, 1), 0xFFFF)))
            elif op == 0x74:                    # leaves / comes back, if so (ex/sram9.asm)
                out.append(("EV", self.event([("special", 0xC0 + gs.CHAR_ID[a[0]])])))
            elif op == 0x72 and self.k == 417:  # Rydia: a child in the fog, herself again
                out.append(("FORM", int(a[0] == 13)))
            elif op == 0x72:
                out.append(("EV", self.event([("special", 0xBA), ("add", gs.CHAR_ID[a[0]])])))
            elif op == 0x42:
                out.append(("SETTALK", u16(a, 0), self.ref(sid, u16(a, 2), u16(a, 4))))
            elif op == 0x1C and u16(a, 0) == 0xF4:      # three lights around the leader
                for i in range(3):
                    out.append(("PLACE", ORB, 0xCE + i, self.sprite(0xCE + i), 0, 0, 0, 0, 85 * i, 0, ("ref", None)))
            elif op == 0x38:
                # (480's number plates ask for a person's pose, 1: past their two pictures; Advance shows
                # them raised all the same, pose 4. 466's, the same plates, ask for 5: pressed)
                i = 2 * (4 if self.k == 480 and a[0] == 1 else a[0])
                out.append(("POSE", self.g[POSES + i] - 1, self.g[POSES + i + 1]))
            elif op == 0x3D:
                out.append(("HOLD", u16(a, 0)))
            elif op == 0x43:                    # what it says from now on; its script is over
                out.append(("TALKIS", self.ref(sid, u16(a, 0), u16(a, 2))))
            elif op == 0x4D:
                out.append(("TURN", u16(a, 0), a[2] >> 1 & 3, clock(a[3])))
            elif op == 0x4E:
                out.append(("BASE",))
            elif op == 0x4F:
                out.append(("TINT",) + tuple(rgb444(u16(a, 0))))
            elif op == 0x50:                    # 16 steps of a[0] frames
                c, d = rgb444(u16(a, 1)), rgb444(u16(a, 3))
                out.append(("FADE", clock(a[0])) + tuple(c) + tuple(16 * (y - x) & 0xFFFF for x, y in zip(c, d)))
            elif op == 0x59:
                out.append(("WAITFADE",))
            elif op == 0x99:                    # does he touch that one?
                out.append(("IFNEAR", u16(a, 0), a[2], a[3], self.ref(sid, u16(a, 4), 0xFFFF)))
            elif op == 0x02 or op == 0x06:      # (06: the flicker inside the next)
                pass
            elif op == 0x1C and u16(a, 0) in (0xA9, 0xAB):      # a white chocobo: it gets dark, light again
                c, d = ((31, 31, 31), (4, 20, 4))[::1 if a[0] == 0xA9 else -1]
                out.append(("FADE", clock(6)) + c + tuple(16 * (y - x) & 0xFFFF for x, y in zip(c, d)))
            elif op == 0x1C and u16(a, 0) == 0xAC:      # 500 MP for everyone
                out.append(("HEAL", 8))
            elif op == 0x63:                    # (with flag 0x100 of op 61)
                pass
            elif op == 0x79:
                out.append(("SONG", 0))
            elif op == 0x8B:
                out.append(("RESTORE", gs.CHAR_ID[a[0]]))
            elif op == 0x90:
                out.append(("CURE",))
            elif op == 0x9E:
                out.append(("TAKEMP", gs.CHAR_ID[a[0]], u16(a, 1)))
            elif op == 0x9F:
                here = (a[0], a[3], u16(a, 4))
                if less is None:
                    less = here + (u16(a, 1) + 1, u16(a, 1) + 1)
                assert less[:3] == here and less[4] == u16(a, 1) + 1 and a[3] == 0
                less = less[:4] + (u16(a, 1),)
                if less[4] == 0:
                    out.append(("IFMP", gs.CHAR_ID[a[0]], less[3], self.ref(sid, u16(a, 4), 0xFFFF)))
                    less = None
            elif op == 0x41:
                out.append(("START", u16(a, 0), self.ref(sid, u16(a, 2), u16(a, 4))))
            elif op == 0x44:
                out.append(("WAITOBJ", u16(a, 0)))
            elif op in (0x49, 0x4B):            # now / once its script is over
                out.append(("FACE" if op == 0x49 else "REST", u16(a, 0), a[2] >> 1 & 3))
            elif op == 0x4A:
                out.append(("FACE", SELF, a[0] >> 1 & 3))
            elif op == 0x1C and u16(a, 0) == 0xD6:      # a ripple; it sets the flag the next
                assert s.ops[nxt][0] == 0x36            # command waits for (ours waits itself)
                out.append(("WAVE",))
                s.ops[nxt] = (0x5A,) + s.ops[nxt][1:]
            elif op == 0x1C and u16(a, 0) == 0xFB:      # where the other twin starts (gba_script.py)
                at = (sid, 0x10000 + p), (sid, 0x20000 + p)
                out += [("IFSW", 1, self.t.switch(gs.TWIN_FLAG), ("ref", at[0])),
                        ("EV", self.event([("special", gs.TWIN_DEST)])), ("GOTO", ("ref", at[1])), ("L", at[0]),
                        ("EV", self.event([("special", gs.TWIN_DEST + 1)])), ("L", at[1])]
            elif op == 0xA2:
                out.append(("FOG", a[0]))
            elif op == 0xA3:                    # a spell forgotten: her lists (battle_data.asm SpellListTbl)
                out.append(("FORGET", {0: 2, 1: 3, 2: 4}[a[1]], a[2]))
            elif op == 0x75:                    # spells learnt, a list of them
                at = SPELLS + u16(a, 2)
                while self.g[at] != 0xFF:
                    out.append(("LEARN", 4 if self.g[at] >= 0x31 else 3, self.g[at]))
                    at += 1
            elif op == 0x1C and u16(a, 0) in (0x102, 0x103):    # the party's HP, MP and what ails them
                out.append(("KEEPHP",) if u16(a, 0) == 0x102 else ("BACKHP",))      # kept / as they were
            elif op == 0x1C and u16(a, 0) == 0x15:      # who runs it is seen or not, 8 frames each
                out.append(("BLINK", SELF))
            elif op == 0x1C and u16(a, 0) == 0xE0:      # the map's own colours again
                out.append(("TINT", 31, 31, 31))
            elif op == 0x5A:
                pass
            elif op == 0x5D:
                out.append(("THUNDER",))
            elif op == 0x57:                    # a flicker: the second colour, three quarters of the first,
                c, d = rgb444(u16(a, 0)), rgb444(u16(a, 4))     # four frames each; then the first
                out.append(("FLASH", u16(a, 8)) + tuple(d) + tuple(3 * v // 4 for v in c) + tuple(c))
            elif op == 0x58:
                out.append(("WAITFLASH",))
            elif op in (0x51, 0x52):            # the whole picture, back / to black
                out.append(("BRIGHT", int(op != 0x52), clock(a[0])))
            elif op == 0x55:                    # all white, and slowly clear again
                out.append(("WHITE", clock(a[0])))
            elif op == 0x1B:
                it = u16(a, 0)
                out.append(("TAKE", it + 0x10 if it >= 0xFC else it))
            elif op in (0x3F, 0x40):
                out.append(("CELL", ("x", a[0]), ("y", a[1]), int(op == 0x3F)))
            elif op == 0x80:                    # a battle, then to a place
                m = self.k if u16(a, 2) == SELF else u16(a, 2)
                out.append(("EV", self.event([("battle", u16(a, 0)), ("gbawarp_any", m, a[4], a[5], gs.FACING.get(a[6], 2))])))
            elif op in (0x8D, 0x95):
                out.append(("STAT", int(op == 0x95), gs.CHAR_ID[a[0]], u16(a, 1)))
            elif op == 0x9A:
                out.append(("IFSTAT", gs.CHAR_ID[a[0]], u16(a, 1), self.ref(sid, u16(a, 3), 0xFFFF)))
            elif op == 0x96:
                out.append(("RANDOM", u16(a, 0), u16(a, 2)))
            elif op == 0x86 or op == 0x1C and u16(a, 0) in (0x0B, 0x0C):    # HP 1, MP 2, whatever ails them 4
                out.append(("HEAL", 7 if op == 0x86 else 5 if a[0] == 0x0B else 2))
            elif op in (0x7E, 0x8F):
                pass
            elif op == 0x5C:
                out.append(("READY",))
            elif op == 0x5E:
                out.append(("BLINK", u16(a, 0)))
            elif op == 0x5F:
                out.append(("DEL", u16(a, 0)))
            elif op in (0x60, 0x61):
                m = u16(a, 2)
                if m & 1:
                    out.append(("HIDE" if op == 0x60 else "SHOW", u16(a, 0)))
                if m & 8:
                    out.append(("UNBLINK" if op == 0x60 else "BLINK", u16(a, 0)))
                if m & 0x100 and u16(a, 0) != SELF:     # upstairs
                    out.append(("HIGH", u16(a, 0), int(op == 0x61)))
                if m & ~0x159:
                    self.warn.append("vm %d: op %02X %s" % (self.k, op, a.hex()))
            elif op == 0x64:
                every = [self.scripts[n].ops[q] for n in self.live for q in self.live[n] if q in self.scripts[n].ops]
                posed = any(o[0] == 0x38 for o in every) and any(           # (his poses: op 38 in a script of his)
                    o[0] == 0x41 and u16(o[1], 0) in (0x8000, a[0]) for o in every)
                out.append(("LOOK", a[0], self.sprite((a[0], POSED)) if posed else 0xFF))
            elif op in (0x65, 0x66):
                kind, i, x, y, f = a[:5]
                talk = ("ref", None)
                if u16(a, 8) or u16(a, 10):
                    talk = self.ref(sid, u16(a, 8), u16(a, 10))
                out.append(("PLACE", kind, i, self.sprite(i), ("x", x), ("y", y), f, int(op == 0x66), a[6], a[7], talk))
            elif op == 0x6A:                    # wait until he is off those cells
                here, on = (sid, 0x10000 + p), (sid, 0x20000 + p)
                out += [("L", here), ("LEAVE", ("x", a[0]), ("y", a[1]), a[2], a[3], ("ref", on)),
                        ("YGOTO", ("ref", here)), ("L", on)]
            elif op in (0x67, 0x69):
                if (sid, p) == (471, 0x70A):        # the Hall: here the script starts over after the party's
                    out.append(("IFSW", 1, self.t.switch(0x8FF), self.ref(sid, 0x71E, 0xFFFF)))     # screen, on Advance
                    # it goes on: he has come by this square already, the elder speaks as he leaves
                out.append(("TILE" if op == 0x67 else "LEAVE", ("x", a[0]), ("y", a[1]), a[2], a[3],
                            self.ref(sid, u16(a, 4), 0xFFFF)))
            elif op in PATCHING:                # map tiles (6E, 6C) and what they are (6F)
                run.append(("A" if op == 0x6F else "T", a[0], a[1], a[2], a[3], a[4], u16(a, 5)))
                if nxt in targets or s.ops.get(nxt, (0,))[0] not in PATCHING:
                    cs = [c[1:] for c in run]   # one with a 6F: all of them one patch
                    if any(c[0] == "A" for c in run):
                        cs = [("combo", tuple(run))]
                    for c in cs:
                        out.append(("PATCH", ("patch", self.k, c), self.event([("patch",) + c])))
                    run = []
            elif op == 0x70:
                out.append(("CAM", u16(a, 0)))
            elif op == 0x76:
                n = song(u16(a, 0))
                if n is None:
                    self.warn.append("vm %d: song %02X" % (self.k, a[0]))
                else:
                    out.append(("SONG", n))
            elif op == 0x78:
                out.append(("SFX", sound(a[0])))
            else:
                self.warn.append("vm %d: op %02X %s" % (self.k, op, a.hex()))
        flush()
        assert prev_end, (self.k, sid)


MAPS = {}
# the event of the original inns (EventScript_0022), price 9: field/event.asm InnGilTbl; %02x: the village's song
INN = "dc09eb0a01c3eb0201c0c1c6f007ccd8f967fa10dae90fe300defedffef900ea%02xdac6c3eb0201c2eb0a01c1caf008e904c6"


def static(g, k):
    """The people (and things) of map k's own list: 12 bytes each, as op 65."""
    u32 = lambda a: struct.unpack_from("<I", g, a)[0]  # noqa: E731
    e = u16(g, gs.MAPT + 28 * k + 16)
    if not e:
        return []
    p, n = u32(gs.OBJECTS + 8 * e) - 0x08000000, u16(g, gs.OBJECTS + 8 * e + 4)
    return [r for r in (g[p + 12 * i:p + 12 * i + 12] for i in range(n)) if r[0] not in (0, 0xFF)]


def compile_map(g, t, ev, k):
    m = MAPS[k] = Map(g, t, ev, k, ev.TRANSLATE_WARN)
    return m


# argument sizes: w a u16, b a byte, a an address (in the script's bank)
ARGS = {"YGOTO": "a", "GOTO": "a", "WAIT": "w", "IFSW": "bsa", "SETSW": "s", "CLRSW": "s", "EV": "w", "PEND": "w",
        "IFRES": "ba", "MOVE": "bbb", "UNBLOCK": "w", "START": "wa", "WAITOBJ": "w", "FACE": "wb", "REST": "wb", "DEL": "w",
        "HIDE": "w", "SHOW": "w", "PLACE": "bbbbbbbbba", "TILE": "bbbba", "LEAVE": "bbbba", "CAM": "w",
        "SONG": "b", "SFX": "b", "LOOK": "bb", "SETV": "bw", "ADDV": "bw", "IFV": "bbwa", "BLINK": "w",
        "BATTLE": "w", "TINT": "bbb", "FADE": "bbbbwww", "UNBLINK": "w", "POSE": "bb", "HOLD": "w", "TALKIS": "a",
        "TURN": "wbb", "HIGH": "wb", "IFMP": "bwa", "TAKEMP": "bw", "RESTORE": "b", "TICK": "b",
        "OWNER": "b", "PATCH": "bw", "IFIN": "bba", "IFTMP": "bwa", "SETTMP": "w", "CLRTMP": "w", "WAITTMP": "bw", "WHIRL": "b", "SETTALK": "wa",
        "TAKE": "w", "CELL": "bbb", "BRIGHT": "bb", "FLASH": "bbbbbbbbbb", "LEARN": "bb", "FORGET": "bb", "FORM": "b", "FOG": "b", "WHITE": "b", "IFNEAR": "wbba", "HEAL": "b", "STAT": "bbw", "IFSTAT": "bwa",
        "RANDOM": "bb"}


# what each bank has for them (ff4u.lnk ex_vmd0.., ex_vmg0..)
CODE_ROOM = (0x7F00, 9500, 20000, 17000, 11000, 10000, 0x7F00)
ART_ROOM = (0x8000, 0x8000, 14000, 14000, 14000, 12500, 10500, 16000, 16000, 19000)


def lab(k, key):
    return "Vm%d_%d_%x" % ((k,) + key)


BIG, BIG_AT = 478, [0, 0]                       # the map of the 32 x 32 one; its picture, the other three


def art(g, maps):
    """The people's frames in each map's object palettes -> ({map: (which are
    its (a bit each), their 8 palettes, [(label, bytes, frames, palette, tiles a
    frame)])}, {label: data}). A map with up to four GBA palettes (seven where
    Rosa leads) has them as they are."""
    import gba_field as gf
    from gba_sprites import palette15, planar
    import numpy as np
    rom = gf.Rom(g)
    ents = sorted({rom.u16(SPRITES + 4 * i) for i in range(271)})
    data, out = {}, {}

    def pal(r):
        p = rom.res(r)
        return bytes(2) + g[p + 2:p + 32]

    def rgb(b):
        return [((c & 31) << 3, (c >> 5 & 31) << 3, (c >> 10 & 31) << 3)
                for c in struct.unpack("<16H", b)]
    for k, m in maps.items():
        free = [4, 5, 6, 7] + ([0, 1, 3] if k in ROSA_LEADS else [])    # (Rosa's: 2, PlayerPalTbl)
        base = [i[1] if isinstance(i, tuple) else 0 for i in m.sprites]     # (a leader's poses)
        ids = [i[0] if isinstance(i, tuple) else i for i in m.sprites]
        res = [rom.u16(SPRITES + 4 * (28 + i)) for i in ids]
        tiles = [rom.u16(SPRITES + 4 * (28 + i) + 2) for i in ids]
        groups = []                             # [set of palettes]
        for r in res:
            if pal(r) not in [p for gr in groups for p in gr]:
                groups.append([pal(r)])

        def cost(a, b):
            ca, cb = np.array(rgb(a)[1:], float), np.array(rgb(b)[1:], float)
            d = ((ca[:, None] - cb[None]) ** 2).sum(-1)
            return d.min(0).sum() + d.min(1).sum()
        while len(groups) > len(free):                  # the two nearest share one
            i, j = min(((i, j) for i in range(len(groups)) for j in range(i)),
                       key=lambda q: max(cost(a, b) for a in groups[q[0]] for b in groups[q[1]]))
            groups[j] += groups.pop(i)
        pals, maps_ = [], {}
        for gi, gr in enumerate(groups):
            if len(gr) == 1:
                pals.append(gr[0])
                maps_[gr[0]] = (gi, list(range(16)))
                continue
            cents = palette15(np.array([c for p in gr for c in rgb(p)[1:]], float))
            cols = [0] + [(int(c[0]) >> 3) | (int(c[1]) >> 3) << 5 | (int(c[2]) >> 3) << 10 for c in cents]
            cols += [0] * (16 - len(cols))
            pals.append(struct.pack("<16H", *cols))
            for p in gr:
                maps_[p] = (gi, [0] + [int(((cents - np.array(c, float)) ** 2).sum(1).argmin()) + 1
                                       for c in rgb(p)[1:]])
        table, more = [], []
        for i0, f0, r, n in zip(ids, base, res, tiles):
            j = ents.index(r)
            nf = min((ents[j + 1] if j + 1 < len(ents) else r + 7) - r - 1 - f0, 8 if n in (4, 16) else 4)
            pair = i0 in (0x64, 0x9E)           # (stars: two pictures in one)
            if pair:
                nf, n = 2, 4
            elif nf > 1:                        # (some have room for two in vram)
                n = min(n, abs(rom.res(r + 2) - rom.res(r + 1)) // 32)
            gi, remap = maps_[pal(r)]
            if n == 16:                         # 32 x 32 (the dragon of floor 478): four pictures
                assert k == BIG and not f0 and not more
                for part in ((0, 1, 4, 5), (2, 3, 6, 7), (8, 9, 12, 13), (10, 11, 14, 15)):
                    name = "VmSpr%d_%d_%d" % (r, k, part[0])
                    b = bytearray()
                    for f in range(nf):
                        for q in part:
                            tb = g[rom.res(r + 1 + f) + 32 * q:][:32]
                            b += planar([[remap[tb[y * 4 + x // 2] >> (4 * (x & 1)) & 15] for x in range(8)]
                                         for y in range(8)])
                    data[name] = bytes(b)
                    (more if part[0] else table).append((name, len(b), nf, free[gi], 4))
                BIG_AT[:] = [len(table) - 1, len(ids)]
                continue
            name = "VmSpr%d%s_%s" % (r, "p" if f0 else "", "0" if remap == list(range(16)) else "%d_%d" % (k, gi))
            if name not in data:
                b = bytearray()
                for f in range(nf):
                    p = rom.res(r + 1) + 128 * f if pair else rom.res(r + 1 + f0 + f)
                    for q in range(n):
                        tb = g[p + 32 * q:p + 32 * q + 32]
                        b += planar([[remap[tb[y * 4 + x // 2] >> (4 * (x & 1)) & 15] for x in range(8)]
                                     for y in range(8)])
                data[name] = bytes(b)
            table.append((name, len(data[name]), nf, free[gi], n))
        table += more
        where = dict(zip(free, pals))
        out[k] = (sum(1 << i for i in free), b"".join(where.get(i, bytes(32)) for i in range(8)), table)
    return out, data


def assemble(g, new_maps, ev_index, crop, patches):
    """-> the lines of build/u/vm9.asm."""
    arts, data = art(g, MAPS)
    out = ["; generated by tools/gba_actors.py from the GBA ROM: do not edit", ""]
    out += ["VM_%s = %d" % (n, i) for i, n in enumerate(OPS)]
    out += ["BIG_IDX = %d" % [k for k, _ in new_maps].index(BIG), "BIG_SPR = %d" % BIG_AT[0], "BIG_MORE = %d" % BIG_AT[1]]
    x0, y0 = crop(422)                          # where the scene after THE END is (gba_events.py CLEAR_MAP)
    out += ["CLR_IDX = %d" % [k for k, _ in new_maps].index(422), "CLR_X = %d" % (14 - x0), "CLR_Y = %d" % (15 - y0)]
    if 383 in MAPS:                             # Cid's trial's world (ex/cid9.asm)
        out += ["SW_CID_%x = %d" % (f, MAPS[383].t.switch(f)) for f in range(0x962, 0x96B)]
        out += ["CID_FIRST = %d" % [k for k, _ in new_maps].index(378)]
        out += [".pushseg", '.segment "ex_vm"', "CidEvents:"]
        out += ["        .word   $%04x" % ev_index[n] for n in ("cid_378", "cid_379", "cid_380", "cid_381", "cid_382", "cid_383")]
        out += [".popseg"]
    out += ["", ".pushseg", '.segment "ex_vm"', "; per new map (F9_IDX): its record, 0 none", "Vm9Maps:"]
    out += ["        .faraddr %s" % ("Vm%d" % k if k in MAPS else "0") for k, _ in new_maps]
    size = {"a": 2, "w": 2, "b": 1, "s": 2}
    left, place = list(CODE_ROOM), {}           # each map's code in one bank (the largest first)
    long = {k: 5 + 256 + 8 * len(arts[k][2]) + sum(1 + sum(size[t] for t in ARGS.get(c[0], "")) for c in m.code if c[0] != "L")
            for k, m in MAPS.items()}
    for k in sorted(MAPS, key=lambda k: -long[k]):
        place[k] = next(i for i, n in enumerate(left) if n >= long[k])
        left[place[k]] -= long[k]
    import gba_fog                              # (Rydia's: ex/vm9.asm Fog9)
    out += ['.segment "ex_vmd1"', "FOG_IDX = %d" % [k for k, _ in new_maps].index(417)] + gba_fog.emit()
    import math                                 # the ripple (vm9.asm Wave): how wide, frame by frame
    wide = [int(20 * math.sin(math.pi * t / 84)) for t in range(1, 84)] + [0] + \
           [int(21 * math.sin(math.pi * t / 86)) for t in range(1, 86)]
    out += ['.segment "ex_vmd0"', "WaveWide: .byte " + ",".join(map(str, wide + [0xFF]))]
    for k, m in sorted(MAPS.items(), key=lambda q: (place[q[0]], q[0])):
        out.append('.segment "ex_vmd%d"' % place[k])
        x0, y0 = crop(k)
        out += ["Vm%d:" % k, "        .word   .loword(Vm%d_go), .loword(Vm%d_spr)" % (k, k)]
        out += ["        .byte   $%02x" % arts[k][0], byt(arts[k][1]), "Vm%d_spr:" % k]
        for name, n, nf, gi, tl in arts[k][2]:  # 8 bytes: tiles, size, frames, palette, tiles a frame
            out += ["        .faraddr %s" % name, "        .word   $%04x" % n,
                    "        .byte   %d,$%02x,%d" % (nf, gi << 1, tl)]
        out.append("Vm%d_go:" % k)
        for c in m.code:
            if c[0] == "L":
                out.append(lab(k, c[1]) + ":")
                continue
            if m.code.index(c) == 0 and not any(q[0] == "READY" for q in m.code):
                out.append("        .byte   VM_READY")  # (Advance cuts to this map, lit: op 04)
                print("vm %d: shown at once" % k)
            line = ["        .byte   VM_%s" % c[0]]
            kinds = ARGS.get(c[0], "")
            assert len(kinds) == len(c) - 1, c
            for t, a in zip(kinds, c[1:]):
                if isinstance(a, tuple) and a[0] == "x":
                    a = a[1] - x0
                elif isinstance(a, tuple) and a[0] == "y":
                    a = a[1] - y0
                if t == "a":
                    line.append("        .word   %s" % ("0" if a[1] is None else ".loword(%s)" % lab(k, a[1])))
                elif t == "w":
                    line.append("        .word   $%04x" % (ev_index[a[1]] if isinstance(a, tuple) else a))
                elif isinstance(a, tuple) and a[0] == "patch":
                    line.append("        .byte   %d" % (0x72 + patches[a[1]].index(a[2])))
                elif t == "s":                  # a switch: its byte, its bit
                    line.append("        .byte   %d,$%02x" % (a >> 3, 1 << (a & 7)))
                else:
                    line.append("        .byte   $%02x" % (a & 0xFF))
            out += line
    banks, room = [[] for _ in ART_ROOM], list(ART_ROOM)
    for name, d in sorted(data.items(), key=lambda q: (-len(q[1]), q[0])):
        i = next(i for i, n in enumerate(room) if n >= len(d))
        room[i] -= len(d)
        banks[i].append(name)
    for i, names in enumerate(banks):
        out.append('.segment "ex_vmg%d"' % i)
        for n in names:
            out += [n + ":", byt(data[n])]
    out += [".popseg", ""]
    return out, "vm maps %d, code %d bytes, %d left; sprites %d, %d left" % (
        len(MAPS), sum(long.values()), sum(left), len(data), sum(room))


FORM_PROP = 0x0FC740            # per formation, 8 bytes: its own background (0: the map's), flags, music
BATTLE_BG, BATTLE_BG_N = 0x0F6780, 28          # per tile set: a background, then (tiles from, to, background)
SNES_ALT = {17: 4, 18: 7, 19: 11, 20: 8, 21: 12, 22: 0}    # btlgfx.asm AltBattleBGPalTbl, inverted


def battle_bgs(g, new_maps):
    """Advance's battle backgrounds on the new maps (its code: 0x0A7788): by the
    map's tile set, for some sets also by the tile the party stands on -> lines:
    BtlBg9, 4 bytes a map: $1802's id (+ $20: the alternate palette), .addr a bit
    per cell (0: none), the id where it is set."""
    import gba_field as gf
    from gba_battle_bg import SNES_TO_GBA
    rom = gf.Rom(g)

    def code(i):                                # GBA background (its code counts from 1) -> $1802
        n = SNES_TO_GBA.index(i - 1)
        return n if n <= 16 else SNES_ALT[n] | 0x20
    rows, bits = [], []
    for k, _ in new_maps:
        m = gf.load_map(rom, k)
        ts = {28: 17, 29: 1, 30: 1, 31: 3}.get(m["ts"], m["ts"])
        p = struct.unpack_from("<I", g, BATTLE_BG + 4 * ts)[0] if ts < BATTLE_BG_N else 0
        if not p:
            rows.append((code(1), None, 0))
            continue
        p -= 0x08000000
        first, p, ranges = g[p], p + 1, []
        while g[p]:
            ranges.append((g[p], g[p + 1], g[p + 2]))
            p += 3
        x0, y0, w, h = gf.bbox(m)
        low, high = m["layers"][0], m["layers"][1] if len(m["layers"]) > 1 else None
        cells = [low[y][x] or (high[y][x] if high else 0) for y in range(y0, y0 + h) for x in range(x0, x0 + w)]
        other = {b for t in cells for a, z, b in ranges if a <= t <= z}
        assert len(other) < 2, k
        if not other:
            rows.append((code(first), None, 0))
            continue
        b = bytearray((len(cells) + 7) // 8)
        for i, t in enumerate(cells):
            if any(a <= t <= z for a, z, _ in ranges):
                b[i >> 3] |= 1 << (i & 7)
        rows.append((code(first), "BtlBg9_%d" % k, code(other.pop())))
        bits += ["BtlBg9_%d:" % k, byt(bytes(b))]
    out = [".pushseg", '.segment "ex_vm"', "BtlBg9:"]
    for a, name, b in rows:
        out += ["        .byte   $%02x" % a, "        .word   %s" % (".loword(%s)" % name if name else "0"),
                "        .byte   $%02x" % b]
    # .. and the background a battle has wherever it is (0x0FC740, its first byte)
    from gba_data import FORM_PICK
    own = [g[FORM_PROP + 8 * FORM_PICK.get(n, (n,))[0]] if n < 751 or n in FORM_PICK else 0 for n in range(768)]
    # the SNES's maps with random battles where Advance goes by the ground (the water caves,
    # the way to the moon's core)
    from gba_battle_bg import SNES_TO_GBA as TO
    prop = {int(m[1], 16): int(m[2], 16) for m in re.finditer(
        r"MapProp_([0-9a-f]{4}):\n\s+\.byte\s+\$([0-9a-f]{2})", open("field/data/map_prop_jp.asm").read())}
    rate = [int(v, 16) for v in re.findall(r"\$([0-9a-f]{2})", open("field/data/sub_battle_rate.asm").read().split("SubBattleRate:")[1])]
    alt = {v: n for n, v in SNES_ALT.items()}
    out.append("BtlBgV9:                                ; map, background, a bit per cell (0: none), background")
    for mid, parts in gf.rep_plan(".", rom, gf.SnesMaps("."), []):
        if mid >= len(rate) or not rate[mid] or mid not in prop:
            continue
        mine = prop[mid] & 15
        mine = TO[alt.get(mine, mine) if prop[mid] & 0x40 else mine] + 1
        cell, free, base = {}, set(), None
        for k, dx, dy in parts:
            m = gf.load_map(rom, k)
            ts = {28: 17, 29: 1, 30: 1, 31: 3}.get(m["ts"], m["ts"])
            p = struct.unpack_from("<I", g, BATTLE_BG + 4 * ts)[0] if ts < BATTLE_BG_N else 0
            if not p:
                continue
            p, ranges = p - 0x08000000, []
            base, p = g[p], p + 1
            while g[p]:
                ranges.append((g[p], g[p + 1], g[p + 2]))
                p += 3
            low, high = m["layers"][0], m["layers"][1] if len(m["layers"]) > 1 else None
            for y in range(32):
                for x in range(32):
                    gx, gy = x + dx, y + dy
                    if 0 <= gy < len(low) and 0 <= gx < len(low[0]):
                        t = low[gy][gx] or (high[gy][gx] if high else 0)
                        cell[x, y] = next((b for a, z, b in ranges if a <= t <= z), base)
                        if any(q[gy][gx] in (1, 2, 3) for q in m["planes"]):
                            free.add(cell[x, y])
        other = {b for b in cell.values() if b != base}
        if not cell or free <= {mine}:
            continue
        assert len(other) < 2, (mid, other)
        out.append("        .word   $%04x" % mid)
        if not other:
            out += ["        .byte   $%02x" % code(base), "        .word   0", "        .byte   0"]
            continue
        b = bytearray(128)
        for (x, y), v in cell.items():
            if v != base:
                b[(32 * y + x) >> 3] |= 1 << (x & 7)
        out += ["        .byte   $%02x" % code(base), "        .word   .loword(BtlBgV9_%03x)" % mid,
                "        .byte   $%02x" % code(other.pop())]
        bits += ["BtlBgV9_%03x:" % mid, byt(bytes(b))]
    out.append("        .word   $ffff")
    out += ["FormBg9:"] + [byt(bytes(code(b) | 0x80 if b else 0 for b in own))]
    return out + bits + [".popseg", ""]


def byt(b):
    return "\n".join("        .byte   " + ",".join("$%02x" % v for v in b[j:j + 32]) for j in range(0, len(b), 32))
