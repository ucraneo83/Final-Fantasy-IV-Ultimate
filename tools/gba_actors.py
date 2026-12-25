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
import struct

import gba_script as gs

VM_MAPS = set(range(362, 377))                  # Cecil's trial
SELF = 0xFFFF
# GBA song number -> SNES song: $97 + the Music Player's order (tools/
# gba_music.py SONGS), one number more from $B4 on and another from $BA on (two
# songs its list leaves out); checked against both games' maps
JINGLES = {0xCA: 0x29, 0x47: 0, 0x49: 0}        # "... has joined", "Obtained ...!"; silence
SPRITES = 0x0D6CB8                              # entry 28 + id: palette, tiles a frame
# where a command names a place in a script: u16 offset, u16 script / u16 offset
REFS = {0x1E: (0,), 0x1F: (0,), 0x31: (3,), 0x41: (2,), 0x42: (2,), 0x43: (0,), 0x19: (2, 6), 0x65: (8,), 0x66: (8,)}
SHORT = {0x25: (6,), 0x15: (0,), 0x67: (4,), 0x69: (4,), 0x97: (1,), 0x98: (1,), 0x9A: (3,)}
MSGS = {0x0B, 0x0C, 0x0D, 0x0E, 0x0F, 0x10, 0x12}

OPS = ("END YGOTO GOTO LOCK UNLOCK WAIT IFSW SETSW CLRSW EV PEND IFRES MOVE UNBLOCK START WAITOBJ FACE DEL "
       "HIDE SHOW PLACE TILE LEAVE CAM SONG SFX LOOK SETV ADDV IFV READY BLINK BATTLE SPIN REST").split()
OP = {n: i for i, n in enumerate(OPS)}
CMP = {0: 0, 1: 1, 2: 2, 3: 3, 4: 4, 5: 5}      # ==, !=, >, <, >=, <=


def u16(b, i):
    return b[i] | b[i + 1] << 8


def song(n):
    from gba_music import SONGS
    if n in JINGLES:
        return JINGLES[n]
    i = n - 0x97 - (n >= 0xB4) - (n >= 0xBA)
    return SONGS[i] if 0 <= i < len(SONGS) else None


class Map:
    """One map's script: self.code is a list of labels ("L", key) and
    commands (name, args...); args may be ("ref", key), ("event", name)."""

    def __init__(self, g, t, ev, k, warn):
        self.g, self.t, self.ev, self.k, self.warn = g, t, ev, k, warn
        self.sid = gs.map_script_id(g, k)
        self.code, self.sprites, self.nev, self.scripts = [], [], 0, {}
        self.live = {}                          # script -> its reached offsets
        self.reach(self.sid, 0)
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
                assert p in s.ops, "script %d has no command at %x" % (sid, p)
                live.add(p)
                op, a, nxt = s.ops[p]
                for o in REFS.get(op, ()):      # (u16 offset, u16 script)
                    if op not in (0x65, 0x66) or u16(a, o) or u16(a, o + 2):
                        todo.append(self.target(sid, u16(a, o), u16(a, o + 2)))
                for o in SHORT.get(op, ()):     # (u16 offset)
                    todo.append((sid, u16(a, o)))
                if op in (0xA5, 0x1E, 0x1F, 0x19, 0x43) or op == 0x5F and u16(a, 0) == SELF:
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
            if s.ops[p][0] in MSGS:
                q = s.ops[p][2]
                while q in s.ops and s.ops[q][0] == 0x09:
                    q = s.ops[q][2]
                if q in s.ops and s.ops[q][0] == 0x15:
                    said[p] = q
        texts = []

        def flush():
            if texts:
                out.append(("EV", self.event([("text", n) for n in texts])))
                texts.clear()
        prev_end = False
        for p in order:
            op, a, nxt = s.ops[p]
            if p in targets or p == 0:
                flush()
            if op not in MSGS and op not in (0x08, 0x09, 0x0A):
                flush()
            out.append(("L", (sid, p)))
            prev_end = op in (0xA5, 0x1E, 0x1F, 0x19, 0x43) or op == 0x5F and u16(a, 0) == SELF
            if op == 0xA5:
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
                out.append(("EV", self.event([("yesno", u16(a, 0), [("special", 0xB9)], [])])))
            elif op in MSGS:
                texts.append(u16(a, 0))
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
            elif op == 0x21:
                out.append(("SETV", u16(a, 0), u16(a, 2)))
            elif op in (0x27, 0x28):
                out.append(("ADDV", u16(a, 0), 1))
            elif op == 0x2A:
                out.append(("ADDV", u16(a, 0), 0xFFFF))
            elif op == 0x25:
                assert u16(a, 2) != 1
                out.append(("IFV", CMP[a[1]], u16(a, 2), u16(a, 4) if a[0] else u16(a, 4) & 0xFF,
                            self.ref(sid, u16(a, 6), 0xFFFF)))
            elif op in (0x2F, 0x30):
                out.append(("SETSW" if op == 0x2F else "CLRSW", self.t.switch(u16(a, 0))))
            elif op == 0x31:
                out.append(("IFSW", a[0], self.t.switch(u16(a, 1)), self.ref(sid, u16(a, 3), u16(a, 5))))
            elif op in (0x03, 0x04):
                out.append(("PEND", self.event([("gbawarp_any", u16(a, 0), a[2], a[3], gs.FACING.get(a[4], 2))])))
            elif op == 0x7F:
                out.append(("BATTLE", self.event([("battle", u16(a, 0))])))
            elif op == 0x37:
                if not window:                  # (the message waits for its key)
                    out.append(("WAIT", u16(a, 0)))
            elif op == 0x3B:
                out.append(("MOVE", a[0], a[1], a[2]))
            elif op == 0x3E:
                out.append(("UNBLOCK", u16(a, 0)))
            elif op == 0x39:                    # a cell animation
                if a[0] in (0x24, 0x29):        # one who is hit turns round
                    out.append(("SPIN",))
                else:
                    self.warn.append("vm %d: op 39 %02X" % (self.k, a[0]))
            elif op in (0x3A, 0x4C):
                pass
            elif op == 0x41:
                out.append(("START", u16(a, 0), self.ref(sid, u16(a, 2), u16(a, 4))))
            elif op == 0x44:
                out.append(("WAITOBJ", u16(a, 0)))
            elif op in (0x49, 0x4B):            # now / once its script is over
                out.append(("FACE" if op == 0x49 else "REST", u16(a, 0), a[2] >> 1 & 3))
            elif op == 0x4A:
                out.append(("FACE", SELF, a[0] >> 1 & 3))
            elif op in (0x58, 0x5D):            # Advance's fade before a warp:
                pass                            # the SNES's warp has its own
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
                if m & ~0x101:
                    self.warn.append("vm %d: op %02X %s" % (self.k, op, a.hex()))
            elif op == 0x64:
                out.append(("LOOK", a[0]))
            elif op in (0x65, 0x66):
                kind, i, x, y, f = a[:5]
                talk = ("ref", None)
                if u16(a, 8) or u16(a, 10):
                    talk = self.ref(sid, u16(a, 8), u16(a, 10))
                out.append(("PLACE", kind, i, self.sprite(i), ("x", x), ("y", y), f, int(op == 0x66), a[6], a[7], talk))
            elif op in (0x67, 0x69):
                out.append(("TILE" if op == 0x67 else "LEAVE", ("x", a[0]), ("y", a[1]), a[2], a[3],
                            self.ref(sid, u16(a, 4), 0xFFFF)))
            elif op == 0x6E:                    # map tiles
                out.append(("EV", self.event([("patch", a[0], a[1], a[2], a[3], a[4], u16(a, 5))])))
            elif op == 0x70:
                out.append(("CAM", u16(a, 0)))
            elif op == 0x76:
                n = song(u16(a, 0))
                if n is None:
                    self.warn.append("vm %d: song %02X" % (self.k, a[0]))
                else:
                    out.append(("SONG", n))
            elif op == 0x78:
                out.append(("SFX", a[0]))
            else:
                self.warn.append("vm %d: op %02X %s" % (self.k, op, a.hex()))
        flush()
        assert prev_end, (self.k, sid)


MAPS = {}


def compile_map(g, t, ev, k):
    m = MAPS[k] = Map(g, t, ev, k, ev.TRANSLATE_WARN)
    return m


# argument sizes: w a u16, b a byte, a an address (in the script's bank)
ARGS = {"YGOTO": "a", "GOTO": "a", "WAIT": "w", "IFSW": "bsa", "SETSW": "s", "CLRSW": "s", "EV": "w", "PEND": "w",
        "IFRES": "ba", "MOVE": "bbb", "UNBLOCK": "w", "START": "wa", "WAITOBJ": "w", "FACE": "wb", "REST": "wb", "DEL": "w",
        "HIDE": "w", "SHOW": "w", "PLACE": "bbbbbbbbba", "TILE": "bbbba", "LEAVE": "bbbba", "CAM": "w",
        "SONG": "b", "SFX": "b", "LOOK": "b", "SETV": "bw", "ADDV": "bw", "IFV": "bbwa", "BLINK": "w",
        "BATTLE": "w"}


def lab(k, key):
    return "Vm%d_%d_%x" % ((k,) + key)


def art(g, maps):
    """The people's frames in each map's four object palettes -> ({map: (palette
    bytes, [(label, bytes, frames, palette, tiles a frame)])}, {label: data}).
    A map with up to four GBA palettes has them as they are."""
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
        res = [rom.u16(SPRITES + 4 * (28 + i)) for i in m.sprites]
        tiles = [rom.u16(SPRITES + 4 * (28 + i) + 2) for i in m.sprites]
        groups = []                             # [set of palettes]
        for r in res:
            if pal(r) not in [p for gr in groups for p in gr]:
                groups.append([pal(r)])

        def cost(a, b):
            ca, cb = np.array(rgb(a)[1:], float), np.array(rgb(b)[1:], float)
            d = ((ca[:, None] - cb[None]) ** 2).sum(-1)
            return d.min(0).sum() + d.min(1).sum()
        while len(groups) > 4:                  # the two nearest share one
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
        table = []
        for i, r, n in zip(m.sprites, res, tiles):
            j = ents.index(r)
            nf = min((ents[j + 1] if j + 1 < len(ents) else r + 7) - r - 1, 8 if n == 4 else 4)
            if nf > 1:                          # (some have room for two in vram)
                n = min(n, abs(rom.res(r + 2) - rom.res(r + 1)) // 32)
            gi, remap = maps_[pal(r)]
            name = "VmSpr%d_%s" % (r, "0" if remap == list(range(16)) else "%d_%d" % (k, gi))
            if name not in data:
                b = bytearray()
                for f in range(nf):
                    p = rom.res(r + 1 + f)
                    for q in range(n):
                        tb = g[p + 32 * q:p + 32 * q + 32]
                        b += planar([[remap[tb[y * 4 + x // 2] >> (4 * (x & 1)) & 15] for x in range(8)]
                                     for y in range(8)])
                data[name] = bytes(b)
            table.append((name, len(data[name]), nf, gi, n))
        out[k] = (b"".join(pals + [bytes(32)] * (4 - len(pals))), table)
    return out, data


def assemble(g, new_maps, ev_index, crop):
    """-> the lines of build/u/vm9.asm."""
    arts, data = art(g, MAPS)
    out = ["; generated by tools/gba_actors.py from the GBA ROM: do not edit", ""]
    out += ["VM_%s = %d" % (n, i) for i, n in enumerate(OPS)]
    out += ["", ".pushseg", '.segment "ex_vm"', "; per new map (F9_IDX): its record, 0 none", "Vm9Maps:"]
    out += ["        .faraddr %s" % ("Vm%d" % k if k in MAPS else "0") for k, _ in new_maps]
    out += ['.segment "ex_vmd"']
    used, bank, size = 0, 0, {"a": 2, "w": 2, "b": 1, "s": 2}
    for k, m in sorted(MAPS.items()):
        x0, y0 = crop(k)
        out += ["Vm%d:" % k, "        .word   .loword(%s), .loword(Vm%d_spr)" % (lab(k, (m.sid, 0)), k)]
        out += [byt(arts[k][0]), "Vm%d_spr:" % k]
        for name, n, nf, gi, tl in arts[k][1]:  # 8 bytes: tiles, size, frames, palette, tiles a frame
            out += ["        .faraddr %s" % name, "        .word   $%04x" % n,
                    "        .byte   %d,$%02x,%d" % (nf, (gi + 4) << 1, tl)]
        for c in m.code:
            if c[0] == "L":
                out.append(lab(k, c[1]) + ":")
                continue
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
                elif t == "s":                  # a switch: its byte, its bit
                    line.append("        .byte   %d,$%02x" % (a >> 3, 1 << (a & 7)))
                else:
                    line.append("        .byte   $%02x" % (a & 0xFF))
            out += line
    banks, room = [[]], 0x8000
    for name, d in sorted(data.items()):
        if len(d) > room:
            banks.append([])
            room = 0x8000
        room -= len(d)
        banks[-1].append(name)
    for i, names in enumerate(banks):
        out.append('.segment "ex_vmg%d"' % i)
        for n in names:
            out += [n + ":", byt(data[n])]
    out += [".popseg", ""]
    return out, "vm maps %d, sprites %d in %d banks" % (len(MAPS), len(data), len(banks))


def byt(b):
    return "\n".join("        .byte   " + ",".join("$%02x" % v for v in b[j:j + 32]) for j in range(0, len(b), 32))
