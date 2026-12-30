"""FF4 Advance monster AI -> SNES AI scripts (P3 M1).

Converts the GBA AI bytecode of the new monsters (224-282 -> ff4u
$100-$13A) into SNES-format tables for build/u/ai9.asm: AIScript9,
AICondScript9, AICond9, AIAction9 (separate from the SNES tables, which
are full; the battle copies a monster's AI into RAM at its start, so ids
$100+ simply read these), plus new AICondHP thresholds (24-bit).

GBA facts (read from its interpreter at 0x07F044; opcode handlers
0x0F3B98, sizes 0x0F3AB0; docs/notes/gba_data.md "Monsters"):
  script bank: count 0x392A5C, offsets 0x392A60, data 0x393DC4; script id
    k (1-based) = entry k - 1
  main AI table 0x106E98: per monster u16 script id, u16 start offset
  reaction table 0x10731C: per monster u16 start offset, u16 script id
  conditions jump when true; a6 ends a turn; ad is a turn sequence
  (32-entry jump table); be n selects the target; cd shows a message.
Opcodes with no SNES counterpart are dropped (an entry whose condition
cannot be expressed is left out; the notes list them).

Usage: python3 -I gba_ai.py <gba> [monster id ...]   (prints conversions)
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gba_data import rip_records  # noqa: E402

AI_BANK = 0x392A5C
g = b""
SZ = MAIN_TBL = REACT_TBL = HPTBL = COND = CONDSCR = ACT1 = None
FORMS = []
NFORM = 751
FORMPTR = 0xFDEB8


def load(rom):
    """Read the ROM and the ripped SNES AI tables (module globals)."""
    global g, SZ, MAIN_TBL, REACT_TBL, HPTBL, COND, CONDSCR, ACT1, FORMS, OFF, BASE
    g = rom
    SZ = g[0xF3AB0:0xF3AB0 + 0xE6]
    REACT_TBL = 0x10731C
    MAIN_TBL = REACT_TBL - 4 * 286
    HPTBL = [b[0] | b[1] << 8 for b in rip_records("battle/data/ai_cond_hp_jp.asm", "AICondHP")]
    COND = [bytes(c) for c in rip_records("battle/data/ai_cond.asm", "AICond")]
    CONDSCR = [tuple(x for x in c if x != 0xFF) for c in rip_records("battle/data/ai_cond_script.asm", "AICondScript")]
    ACT1 = [bytes(a) for a in rip_records("battle/data/ai_action1_jp.asm", "AIAction1")]
    n = struct.unpack_from("<I", g, AI_BANK)[0]
    OFF = struct.unpack_from("<%dI" % n, g, AI_BANK + 4)
    BASE = AI_BANK + 4 + 4 * n
    FORMS = [gform(k) for k in range(NFORM)]


def entry(k):
    return BASE + OFF[k], BASE + (OFF[k + 1] if k + 1 < len(OFF) else 0)



def u16(a, k=0): return a[k] | a[k + 1] << 8
def u32(a, k=0): return u16(a, k) | u16(a, k + 2) << 16

def script(i):
    a, b = entry(i - 1); return g[a:b]
def main_ref(m):
    i, o = struct.unpack_from('<HH', g, MAIN_TBL + 4 * m); return i, o
def react_ref(m):
    o, i = struct.unpack_from('<HH', g, REACT_TBL + 4 * m); return (i, o) if i else None

def parse(d):
    out = {}; p = 0
    while p < len(d):
        op = d[p]
        if op == 0xff: out[p] = (0xff, b'', p + 1); p += 1; continue
        n = SZ[op]; out[p] = (op, d[p + 1:p + n], p + n); p += n
    return out

# ---------------------------------------------------------------- mappings
# be n -> SNES f9 target (None = SNES default, random character)
TARGET = {0: None, 1: 0x24, 2: 0x16, 6: 0x16, 3: 0x18, 7: 0x18, 4: 0x28, 5: 0x17,
          8: 0x29, 9: 0x19, 10: 0x1a, 11: 0x1b}
TARGET_GUESS = {9, 11}            # by analogy only (no SNES pair seen)
# b6 reaction-flag mask -> SNES condition
REACT = {0x0d: '0a000000', 0x01: '0719c000', 0x02: '0719c200', 0x04: '0719c400', 0x4f: '0a000000',
         0x10: '071ac200', 0x20: '070bc000', 0x80: '071bc000'}
# flags a monster's turn sets or clears (ops 2F / 30) -> the SNES switch
# gba_actors.py gives them on their maps (its check_ai): caught Platinum
# Toad, the lost old man's battle, Cecil's trial
AI_FLAGS = {0x9EA: 160, 0x9DF: 160, 0x8B0: 177}
# lines the SNES never had: battle_text's entries after its own 186 (gba_names.py)
MSG_EXTRA = [0x14AC, 0x14AD, 0x14AE, 0x14AF, 0x14E1, 0x14E2, 0x14E3, 0x14E4,
             0x1507, 0x1508, 0x1509, 0x150A, 0x150B, 0x150C,
             # Mysidia's prayer against Zeromus, said by who stands in (ex/cast9.asm CastLine9):
             # Rosa, Kain, Rydia, Edge for Palom, Porom, Yang, Edward, Cid
             0x17E9, 0x17E3, 0x17E5, 0x17E4, 0x17EF, 0x17EC, 0x17EE, 0x17ED, 0x1801, 0x17FE,
             0x1800, 0x17FF, 0x17FB, 0x17F5, 0x17F7, 0x17F6, 0x180A, 0x1807, 0x1809, 0x1808]
# $F0 nn for the new monsters (ex/pose9.asm): nn = the picture (at once, then
# 30 frames; + $20: 15; + $40: it flickers between the two), or a scene
SCENES = {0x43: 0x80, 0x3A: 0x81, 0x17: 0x82, 0x40: 0x83, 0x44: 0x84}
SCENE_PARTS = {0x3B, 0x3C, 0x3D, 0x42, 0x45}       # (the rest of a scene; 0x42: the SNES's own change of form)
MSG_BASE = 0x10a                  # cd m  <->  f1/f2 (m - 0x10a)
# cf/d0 graphics ids seen next to SNES f0 nn (pairs from the aligned scripts)
GFX = {0x13a: 5, 0x13b: 6, 0x13c: 7, 0x13d: 8, 0x13e: 9, 0x13f: 10, 0x140: 11,
       0x120: 1, 0xa1: 0, 0x122: 0x13, 0x121: 0x14, 0xaa: 0x12, 0x123: 0x16, 0xb1: 0x15,
       0x126: 0x11, 0xbb: 0x10, 0x144: 0x0d, 0x12f: 0x43}

def gform(k):
    p = struct.unpack_from('<I', g, FORMPTR + 4 * k)[0] - 0x08000000; out = []
    while True:
        grp, mid = struct.unpack_from('<HH', g, p)
        if grp == 0xFF: return out
        out.append((grp & 0x0f, mid)); p += 8
CUR = {'m': None}
def slot_monster(slot):
    """monster id in type slot `slot` of every GBA formation containing the current monster"""
    ids = set()
    for f in FORMS:
        if any(mid == CUR['m'] for _, mid in f):
            ids |= {mid for s_, mid in f if s_ == slot}
    return ids

NEW_HP = []                       # thresholds added to AICondHP (index 17+)


def hp_cond(v):
    if v in HPTBL:
        return '011700%02x' % HPTBL.index(v), None
    if v not in NEW_HP:
        NEW_HP.append(v)
    return '011700%02x' % (len(HPTBL) + NEW_HP.index(v)), None

class Walker:
    """Enumerate the decision paths of a GBA script from one entry point."""
    def __init__(self, code, ops):
        self.code, self.ops = code, ops
        self.paths = []           # (conds, turns, notes)
    def run(self, pc):
        self.walk(pc, [], [[]], [], frozenset())
        return self.paths

    def walk(self, pc, conds, turns, notes, seen):
        while True:
            if pc not in self.ops:
                notes = notes + ['jump into operand/end %x' % pc]; break
            if pc in seen:
                notes = notes + ['loop at %x' % pc]; break
            seen = seen | {pc}
            op, a, nxt = self.ops[pc]
            br = self.branch(op, a)
            if br is not None:
                c, target, negated, note = br
                if c and c in conds and not negated:   # already known true on this path
                    pc = target; continue
                cc = conds + ([c] if c else []) ; nn = notes + ([note] if note else [])
                if negated:   # "if not C goto T": fall-through has C, target has nothing
                    self.walk(nxt, cc, [t[:] for t in turns], nn, seen)
                    pc = target; notes = notes + ([note] if note else []); continue
                self.walk(target, cc, [t[:] for t in turns], nn, seen)
                pc = nxt; continue
            if op == 0xc5: pc = u16(a); continue
            if op == 0xad:                        # turn sequence (SNES $FE lists)
                tbl = [u16(a, 2 * i) for i in range(32)]
                tbl = tbl[:max([i + 1 for i, t in enumerate(tbl) if t] or [0])]
                steps = []
                for i, t in enumerate(tbl):
                    sub = Walker(self.code, self.ops)
                    sub.walk(t if t else nxt, [], [[]], [], frozenset())
                    steps.append(sub.paths)
                # one SNES entry per condition set found inside the steps (e.g. var tests),
                # each step contributing its matching path or its unconditional one
                keys = []
                for sp in steps:
                    for c, _, _ in sp:
                        if c and tuple(c) not in keys: keys.append(tuple(c))
                if keys: notes = notes + ['conditions inside sequence steps (SNES restarts the list when the entry changes)']
                for key in keys + [()]:
                    tt = [t[:] for t in turns]; nn = list(notes)
                    for i, sp in enumerate(steps):
                        cand = [p for p in sp if tuple(p[0]) == key] or [p for p in sp if not p[0]] or sp[-1:]
                        sc, st, sn = cand[0]
                        nn += sn
                        if i: tt = tt + [[]]
                        tt[-1] = tt[-1] + st[0]
                        tt += [x for x in st[1:]]
                    self.paths.append((conds + list(key), tt, nn))
                return
            if op in (0xa6, 0xe5, 0xff, 0xa7, 0xc6):
                break
            t, note = self.action(op, a)
            if t: turns[-1] = turns[-1] + t
            if op == 0xa9:                       # who leaves reads no further (0xB9990)
                break
            if note: notes = notes + [note]
            pc = nxt
        self.paths.append((conds, turns, notes))

    def branch(self, op, a):
        """-> (snes cond hex or None, target, negated, note) for conditional jumps."""
        if op == 0xb1:
            w, mask = a[0], u16(a, 1)
            lo, hi = mask & 0xff, mask >> 8
            if lo and hi: return '?b1%s' % a[:3].hex(), u16(a, 3), False, 'status mask %04x spans 2 bytes' % mask
            return '0017%02x%02x' % (2 * w + (1 if hi else 0), hi or lo), u16(a, 3), False, None
        if op == 0xb6:
            m = u16(a)
            if m in REACT: return REACT[m], u16(a, 2), False, None
            return '?b6%04x' % m, u16(a, 2), False, 'reaction flag %04x unmapped' % m
        if op == 0xb8: return '0719c2%02x' % a[0], u16(a, 1), False, None
        if op == 0xbc:
            c, n = hp_cond(u32(a)); return c, u16(a, 4), False, n
        if op == 0xbd: return '0500%02x%02x' % (a[1], a[0]), u16(a, 2), False, None
        if op == 0xc7: return '0b000000', u16(a), False, None
        if op == 0xc8: return '06000000', u16(a), False, None
        if op == 0xc9:
            ids = slot_monster(a[0])
            if len(ids) == 1 and min(ids) < 0x100: return '040001%02x' % min(ids), u16(a, 1), False, None
            return '?c9slot%d' % a[0], u16(a, 1), False, \
                'type-absent test on GBA slot %d: monster ids %s in its formations' % (a[0], sorted(ids))
        if op == 0xcb:
            return '020000%02x' % a[1], u16(a, 2), bool(a[0]), None
        if op == 0xb4:   # all living characters have status (SNES target $98 = all + characters)
            w, mask = a[0], u16(a, 1); lo, hi = mask & 0xff, mask >> 8
            if not (lo and hi): return '0098%02x%02x' % (2 * w + (1 if hi else 0), hi or lo), u16(a, 3), False, None
        if op == 0xe2 and a[0] == 0: return '0a000000', u16(a, 1), False, None  # native 0: damaged
        if op in (0xb3, 0xb4, 0xb5, 0xba, 0xd6, 0xe2, 0xe3):
            j = {0xb3: 4, 0xb4: 3, 0xb5: 3, 0xba: 1, 0xd6: 1, 0xe2: 1, 0xe3: 2}[op]
            return '?%02x%s' % (op, a[:j].hex()), u16(a, j), False, 'condition %02x %s unmapped' % (op, a.hex())
        return None

    def action(self, op, a):
        """-> (list of SNES action items, note). Items: ('t',f9 arg) ('a',attack) ('m',f?,arg) ('x',bytes)"""
        if op == 0xc0 or op == 0xc1: return [('a', 0xc0)], None
        if op == 0xc2 and a[0] == 0x7b: return [('t', 0x16), ('a', 0x7b)], None    # vanish: himself
        if op == 0xc2 or op == 0xc3: return [('a', a[0])], None
        if op == 0xac: return [('n',)], None
        if op == 0xa9: return [('a', 0xad)], None   # leave battle / vanish (SNES attack $AD; 6 aligned pairs)
        if op == 0xa8: return [('a', 0xae)], None   # escape (SNES attack $AE; 8 aligned pairs)
        if op == 0xbe:
            if a[0] not in TARGET: return [], 'target %d unmapped' % a[0]
            t = TARGET[a[0]]
            return ([('t', t)] if t is not None else []), ('target %d guessed' % a[0] if a[0] in TARGET_GUESS else None)
        if op == 0xcd:
            if u16(a) in MSG_EXTRA:
                return [('m', 186 + MSG_EXTRA.index(u16(a)))], None
            m = u16(a) - MSG_BASE
            if 0 <= m < 0xc0: return [('m', m)], None
            return [], 'message %x has no SNES id' % u16(a)
        if op in (0x2F, 0x30) and u16(a) in AI_FLAGS:       # ($F8: ex/items.asm AiSwitch)
            f = AI_FLAGS[u16(a)]
            return [('x', bytes([0xF8, (f & 0x7F) | (0x80 if op == 0x2F else 0)]))], None
        if op == 0xca: return [('x', bytes([0xf4, 0x80 | a[0]]))], None
        if op == 0xe0: return [('x', bytes([0xee, a[0]]))], None   # intellect/spell power (SNES $EE)
        if op in (0xcf, 0xd0, 0xd1):
            gid = u16(a)
            pics = pictures(CUR['m'])
            if gid in pics:
                n = pics.index(gid) | (0x40 if op == 0xCF else 0x20 if op == 0xD1 and a[2] < 20 else 0)
                return [('x', bytes([0xF0, n]))], None
            if gid in GFX: return [('x', bytes([0xf0, GFX[gid]]))], None
            return [], 'graphics %02x %x unmapped' % (op, gid)
        if op in (0xD2, 0xD3):              # the mist cannot be struck (SNES attacks $A9, $AA)
            return [('a', 0xA9 if op == 0xD2 else 0xAA)], None
        if op == 0xb0 and u32(a) in SCENES and CUR['m'] >= 224:
            return [('x', bytes([0xF0, SCENES[u32(a)]]))], None
        if op == 0xb0 and u32(a) in SCENE_PARTS and CUR['m'] >= 224:
            return [], None
        if op == 0xb0 and u32(a) in (0x39, 0x4A):     # Zeromus EG (ex/grim9.asm): his turn; he is cured
            return [('x', bytes([0xF8, 0x7E if u32(a) == 0x39 else 0x7D]))], None
        if op == 0xb0 and u32(a) in (0, 1, 4):
            return [], None   # native 0/4: clear/set the chain flag (c1 also sets it); 1: clear react2 bit 2
        if op in (0xae, 0xaf, 0xce, 0xaa, 0xab, 0xd8, 0xd9, 0xb7, 0xb9, 0xbb, 0xe1):
            return [], None                  # bookkeeping / timing, no SNES counterpart needed
        return [], 'op %02x %s unmapped' % (op, a.hex())

def turn_bytes(items):
    """GBA turn items -> SNES action bytes for one turn (adds $FD/$FB/$FC chains)."""
    if any(it[0] == 'a' for it in items):
        items = [it for it in items if it[0] != 'n']     # idle filler next to real actions
    else:
        items = [it for it in items if it[0] != 'n'] + [('n',)]
    has_atk = any(it[0] == 'a' for it in items)
    def mb(p):
        if p[0] == 't': return bytes([0xf9, p[1]])
        if p[0] == 'm': return bytes([0xf2 if has_atk else 0xf1, p[1]])
        return p[1]
    units, pend = [], b''
    for it in items:
        if it[0] in ('a', 'n'):
            units.append(pend + bytes([0xe1 if it[0] == 'n' else it[1]])); pend = b''
        else: pend += mb(it)
    if pend: units[-1] += pend
    if len(units) == 1: return units[0]
    return b'\xfd' + b'\xfb'.join(units) + b'\xfc'

PICS = {}


def pictures(m):
    """The GBA pictures (ids of its graphics table) new monster m shows, its own
    first: those its scripts change to. Ramuh's own is empty (he appears)."""
    if m < 224 or m is None:
        return []
    if m not in PICS:
        ids = set()
        for i in {main_ref(m)[0]} | ({react_ref(m)[0]} if react_ref(m) else set()):
            ids |= {u16(a) for op, a, _ in parse(script(i)).values() if op in (0xCF, 0xD0, 0xD1)}
        PICS[m] = sorted(ids) if m == 268 else [m] + sorted(ids - {m})
    return PICS[m]


# the ghosts of Edward's trial: his song (variable 3: ex/pose9.asm Sing9) lays
# them to rest; blows only scatter them (GBA natives 1, 2, count of hits)
HIT = b"\x0a\x00\x00\x00"


def var(n, v):
    return bytes([2, 0, n, v])


def line(m):
    return bytes([0xF2, 186 + MSG_EXTRA.index(m)])


REST = line(0x14E3) + line(0x14E4) + b"\xf9\x16\x7b\xff"
GHOST = b"\xf0\x80"
OWN = {
    # (before the ghost has scattered once, a song is lost on it)
    235: (None, [([var(3, 1), var(0, 1)], REST),
                 ([var(3, 1)], b"\xf7\x80\xe1\xff"),
                 ([HIT, "hp 20000"], b"\xf4\x81" + GHOST + b"\xe1\xff")]),
    282: ([([], b"\xe1\xff")],
          [([var(3, 1)], REST),
           ([HIT, var(1, 2), var(0, 0)], b"\xf4\x81\xf5\x80" + GHOST + b"\xe1\xff"),
           ([HIT, var(1, 2), var(0, 1)], b"\xf4\x82\xf5\x80" + GHOST + line(0x14E1) + b"\xe1\xff"),
           ([HIT, var(1, 2), var(0, 2)], b"\xf4\x83\xf5\x80" + GHOST + line(0x14E2) + b"\xe1\xff"),
           ([HIT], b"\xf5\x01\xe1\xff")]),
}


def convert_part(code, start, react=False):
    ops = parse(code)
    paths = Walker(code, ops).run(start)
    entries, notes = [], []
    for conds, turns, nt in paths:
        if react and not any(turns): continue      # reaction path that does nothing
        each = [x for x in turns[0][:1] if x == ('x', b'\xF8\x7E')]
        turns = [t if t[:1] == each else each + t for t in turns] if each else turns     # (every turn runs the script from its top)
        tb = [turn_bytes(t) for t in turns]
        for n in range(1, len(tb)):          # a sequence that repeats a shorter cycle
            if len(tb) % n == 0 and tb == tb[:n] * (len(tb) // n): tb = tb[:n]; break
        acts = b'\xfe'.join(tb) + b'\xff'
        cs = []
        for c in conds:
            if not react and c[:2] == '07' and c[2:4] in ('19', '1a', '1b', '0b'):
                c = '08' + c[2:]   # flag tested by the main script: SNES cond $08 (attacked this round)
            c = bytes.fromhex(c) if '?' not in c else c
            if c not in cs: cs.append(c)
        # "attacked with magic" + "magic of element e" -> one condition
        for k in (7, 8):
            gen = bytes([k, 0x19, 0xc2, 0])
            if gen in cs and any(isinstance(c, bytes) and c[:3] == gen[:3] and c[3] for c in cs):
                cs.remove(gen)
        if len(cs) > 4: nt = nt + ['%d conditions (SNES max 4)' % len(cs)]
        entries.append((cs, acts)); notes += nt
    # drop entries unreachable after an unconditional one
    out = []
    for e in entries:
        out.append(e)
        if not e[0]: break
    return out, notes

def convert(m):
    main, react, notes = convert_(m)
    # (vanished, he needs not leave as well: the SNES would wait for a dead one)
    one = lambda l: [(c, a.replace(b"\xf9\x16\xf9\x16", b"\xf9\x16").replace(b"\x7b\xfb\xae", b"\x7b")) for c, a in l]
    return one(main), one(react), notes


def convert_(m):
    CUR['m'] = m
    i, o = main_ref(m)
    main, n1 = convert_part(script(i), o)
    r = react_ref(m)
    react, n2 = [], []
    if r:
        react, n2 = convert_part(script(r[0]), r[1], react=True)
    if m in OWN:
        def cond(c):
            return bytes.fromhex(hp_cond(int(c[3:]))[0]) if isinstance(c, str) else c
        main, react = ([([cond(c) for c in cs], ac) for cs, ac in own] if own is not None else old
                       for own, old in zip(OWN[m], (main, react)))
        n1, n2 = [], []
    return main, react, n1 + n2


def build(rom, first=224, count=59):
    """SNES AI tables for GBA monsters first .. first + count - 1:
    (scripts, condition sets, conditions, actions, per monster (main,
    reaction or None), new HP thresholds, notes). Entries whose conditions
    cannot be expressed are left out."""
    load(rom)
    # condition set 0 = "always": the SNES AI skips evaluating set 0 (any
    # other set with condition $FF... would dispatch through entry $FF)
    always = bytes.fromhex("ffffffff")
    conds, csets, acts, scripts, refs, notes, old_refs = [always], [(0,)], [], [], [], {}, {}

    def idx(lst, v):
        if v not in lst:
            lst.append(v)
        return lst.index(v)

    def script_of(entries):
        out = bytearray()
        for cs, ac in entries:
            if any(isinstance(c, str) for c in cs):
                continue
            ids = tuple(idx(conds, c) for c in cs[:4] if c != always) or (0,)
            out += bytes([idx(csets, ids), idx(acts, ac)])
            if not cs:
                break
        out.append(0xFF)
        return idx(scripts, bytes(out))

    for m, (main, react) in originals().items():
        old_refs[m] = (script_of(main), script_of(react) if react else None)
    for k in range(count):
        main, react, nt = convert(first + k)
        refs.append((script_of(main), script_of(react) if react else None))
        if nt:
            notes[first + k] = nt
    return scripts, csets, conds, acts, refs, list(NEW_HP), notes, old_refs


# ---------------------------------------------------------------- original monsters
CONFUSED, ASLEEP = "00170108", "00170220"
FOUGHT, MAGIC, ALONE = "0719c000", "0719c200", "0b000000"


def snes_scripts(m, moon):
    """the SNES's own (main, reaction) entries of original monster m:
    [(condition hex tuple, actions)], with the earth's or the moon's actions"""
    d = "battle/data/"
    rec = lambda f, l: [bytes(x) for x in rip_records(d + f, l)]
    p, scr = rec("monster_prop_jp.asm", "MonsterProp")[m], rec("ai_script_jp.asm", "AIScript")
    act = rec("ai_action%d_jp.asm" % (moon + 1), "AIAction%d" % (moon + 1))
    ks, q = [p[8]], 10
    for bit, n in ((0x80, 3), (0x40, 3), (0x20, 1), (0x10, 1), (0x08, 1), (0x04, 1)):
        if p[9] & bit:
            if bit == 4:
                ks.append(p[q])
            q += n
    out = []
    for k in ks:
        s = scr[k]
        out.append([(tuple(COND[c].hex() for c in CONDSCR[s[i]]) if s[i] else (), act[s[i + 1]].rstrip(b"\xff") + b"\xff")
                    for i in range(0, len(s) - 1, 2)])
    return (out + [[]])[:2]


def originals():
    """Original monsters that act differently on Advance (test/rules/ai_scripts.py
    compares all 224): {id: (main, reaction)} as convert() gives them. The SNES's
    own entries, but for what Advance has otherwise. Not taken over: Dark
    Bahamut's second turn (0x84 for ever, once his Reflect is gone) and the
    white magic Advance casts on a hero where a monster was meant ($08, $09
    without a target), slips of Advance's."""
    moon = {131, 138, 140, 149, 155}
    new = {}

    def ed(m, main=None, react=None):
        a, b = snes_scripts(m, int(m in moon))
        a = main(a) if main else a
        b = react(b) if react else b
        assert [a, b] != snes_scripts(m, int(m in moon)), m
        new[m] = tuple([(tuple(bytes.fromhex(c) for c in cs if c != "ffffffff"), ac) for cs, ac in e] for e in (a, b))

    def drop(*cs):
        def go(e):
            assert any(c == cs for c, _ in e), (cs, e)
            return [x for x in e if x[0] != cs]
        return go

    def put(cs, ac):
        def go(e):
            assert any(c == cs for c, _ in e), (cs, e)
            return [(c, bytes.fromhex(ac) + b"\xff" if c == cs else a) for c, a in e]
        return go
    AC = lambda c, a: (c, bytes.fromhex(a) + b"\xff")
    for m in (34, 46, 84):                              # ice does not cost them their turn
        ed(m, drop("0819c202"))
    ed(36, drop(MAGIC, ALONE), lambda e: [AC((MAGIC, ALONE), "6b"), AC((MAGIC,), "c0")])
    ed(41, put((CONFUSED,), "f92492"))
    ed(44, lambda e: put(("06000000",), "c0")(drop("050000f7")(e)))      # the last one still fights the party
    ed(67, react=lambda e: [AC((FOUGHT, ALONE), "68"), AC((FOUGHT,), "c0"), AC((MAGIC, ALONE), "85"), AC((MAGIC,), "c0")])
    ed(75, react=lambda e: [AC((FOUGHT, ALONE), "68"), AC((MAGIC, ALONE), "85")])
    # Evil Doll: answers -ra magic only once her Puppeteer is gone
    ed(100, react=lambda e: [(("04000146",) + c, a) for c, a in e])
    ed(104, lambda e: [AC((CONFUSED,), "f92494")] + e)
    ed(131, put((), "c0fec0fe03fec0"))                  # Confuse: one of the party
    ed(138, put((CONFUSED,), "f9186e"))                 # confused: every other monster
    ed(140, put((CONFUSED,), "f91871fef918c0"))
    ed(155, put((CONFUSED,), "f918c0"))
    ed(149, lambda e: [AC((ALONE,), "96")] + put(("02000001",), "f91826")(e), lambda e: drop(ALONE)(e)[::-1])
    ed(165, put((ALONE,), "23"))
    ed(191, put((), "affec0f401"))                      # Demon Wall: a step, then a blow
    for m in (208, 209):
        ed(m, drop(CONFUSED))
    return new


# monsters whose SNES script is another thing than Advance's (story battles,
# two bodies): the battle decides, as before
MOON_BATTLE = {171, 172, 181, 199, 201, 204, 216}


def _spells(ac):
    """the attack ids of an action list (commands and their operands out)"""
    out, i = set(), 0
    while i < len(ac):
        if 0xE8 <= ac[i] <= 0xFA and ac[i] not in (0xFB, 0xFC, 0xFD, 0xFE, 0xFF):
            i += 2
            continue
        if ac[i] < 0xE1:
            out.add(ac[i])
        i += 1
    return out


def moon_table(rom):
    """per original monster: 1 = its action numbers are the moon's
    (AIAction2), 0 = the earth's, 255 = either. The SNES goes by the place;
    Advance gave every monster its own script, and its new battles mix them."""
    load(rom)
    d = "battle/data/"
    rec = lambda f, l: [bytes(x) for x in rip_records(d + f, l)]
    prop, scr = rec("monster_prop_jp.asm", "MonsterProp"), rec("ai_script_jp.asm", "AIScript")
    acts = (rec("ai_action1_jp.asm", "AIAction1"), rec("ai_action2_jp.asm", "AIAction2"))
    size = ((0x80, 3), (0x40, 3), (0x20, 1), (0x10, 1), (0x08, 1), (0x04, 1))
    out = []
    for m in range(224):
        p = prop[m]
        ks, q = [p[8]], 10
        for bit, n in size:
            if p[9] & bit:
                if bit == 4:
                    ks.append(p[q])
                q += n
        main, react, _ = convert(m)
        want = set().union(*[_spells(ac) for _, ac in main + react]) if main + react else set()
        far = []
        for act in acts:
            ids = [scr[k][i + 1] for k in ks for i in range(0, len(scr[k]) - 1, 2)]
            far.append(len(set().union(*[_spells(act[a]) for a in ids]) ^ want)
                       if all(a < len(act) for a in ids) else 999)
        # (sure only when one of them is Advance's to the letter, or the only one that can be:
        # Zeromus's shade, 7 and 10 off, had the earth's, and nobody prayed)
        sure = min(far) == 0 or max(far) == 999
        out.append(255 if m in MOON_BATTLE or far[0] == far[1] or not sure else int(far[1] < far[0]))
    return out


if __name__ == "__main__":
    rom = open(sys.argv[1], "rb").read()
    load(rom)
    for a in sys.argv[2:]:
        print(a, convert(int(a)))
