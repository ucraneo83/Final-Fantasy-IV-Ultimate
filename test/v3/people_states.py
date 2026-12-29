"""Who says what when: every person's first line in every state of the story's switches, our script
(build/u/npc_script.asm) against Advance's (its map scripts, tests of flags and jumps). Until 2026-12-28
the four Sylphs round Yang said he was all better as soon as Rydia could call them, and the last one
feared for him when he had long gone (seen playing it; the SNES has the lines in that order).

People are paired by the lines they share, switches with Advance's flags by who agrees best; KNOWN are the
people looked at by hand: Advance keeps the line in another handler of the map, or the state cannot be.

  python3 -I test/v3/people_states.py [-v]
"""
import itertools
import json
import re
import struct
import sys
from collections import Counter, defaultdict
sys.path[:0] = ['test', 'tools']
import gba_field as gf  # noqa: E402
import gba_script as gs  # noqa: E402
import levels  # noqa: E402

KNOWN = {
    # (another handler of Advance's map has the line, for that part of the story)
    (0x003, 0x0E0), (0x017, 0x0DC), (0x017, 0x0E0), (0x026, 0x07A), (0x02C, 0x016), (0x02C, 0x017), (0x049, 0x017),
    (0x06F, 0x066), (0x08B, 0x08B), (0x09F, 0x061), (0x0AC, 0x026), (0x125, 0x12B), (0x149, 0x18B),
    # (Tellah's and Baigan's numbers, there for a scene; paired with somebody else)
    (0x00B, 0x066), (0x02B, 0x01A), (0x02B, 0x066), (0x02C, 0x01A), (0x041, 0x066), (0x0C3, 0x066), (0x0C4, 0x066),
    (0x0D0, 0x066),
    # (a state that cannot be: a later switch without the one before)
    (0x00E, 0x037), (0x102, 0x16F), (0x15C, 0x163),
    # (Advance asks first, or says two lines the other way round; seen played)
    (0x052, 0x0A4), (0x140, 0x153), (0x140, 0x154)}
g = open('vanilla_gba/ff4a.gba', 'rb').read()
D = json.load(open('tools/dlg_map.json'))
F_ = 'field/data/'
NPC, PROP = gf.asm_blocks(F_ + 'npc_prop_jp.asm', 'NPCProp'), gf.asm_blocks(F_ + 'map_prop_jp.asm', 'MapProp')
SCR = gf.asm_blocks('build/u/npc_script.asm', 'NPCScript')
EV = gf.asm_blocks(F_ + 'event_script_jp.asm', 'EventScript')
WIDE = {0xE7: 2, 0xE8: 2, 0xE1: 1, 0xE2: 3, 0xEB: 1, 0xFE: 5, 0xDA: 1, 0xDB: 1}   # event commands' bytes


def u16(a, i):
    return a[i] | a[i + 1] << 8


def lines(ev, args, m):
    """Advance's lines an event says ($EE n: the person's own n-th, $EF: the map's, $F0, $F1, $F6: anybody's)"""
    b, i, out, here = EV.get(ev, b''), 0, [], D['map'].get(str(m), {})
    while i < len(b) and b[i] != 0xFF:
        o, n = b[i], b[i + 1] if i + 1 < len(b) else 0
        if o == 0xEE and n < len(args):
            out += here.get(str(args[n]), [])
        elif o == 0xEF:
            out += here.get(str(n), [])
        elif o in (0xF0, 0xF1):
            out += D['e1'].get(str(n + 256 * (o - 0xF0)), [])
        elif o == 0xF6:
            out += D['e2'].get(str(n), [])
        i += WIDE.get(o, 2) if o >= 0xDA and o != 0xE0 else 1
    return out


def ours(n, m):
    """[(conditions, lines)] of npc n, the first that holds counts"""
    b, i, last, blocks, cond = SCR.get(n, b''), 0, 0, [], []
    while i < len(b):
        if b[i] == 0xFE:
            cond.append((b[i + 1], 1))
            i += 2
        elif b[i] == 0xFF:
            blocks.append((cond, b[i + 1] if i + 1 < len(b) else 0))
            cond, i = [], i + 2
            last = i
        else:
            cond.append((b[i], 0))
            i += 1
    return [(c, lines(e, b[last:], m)) for c, e in blocks]


def first(x):
    return x[0] if x else None


def says(blocks, on):
    return next((first(x) for c, x in blocks if all((s in on) == bool(v) for s, v in c)), None)


CACHE = {}


def script(i):
    if i not in CACHE:
        CACHE[i] = gs.Script(g, i)
    return CACHE[i]


def paths(s, p):
    """[(flags as they must be, lines)]: every way through a handler"""
    out, todo = [], [(p, {}, (), ())]
    while todo and len(out) < 300:
        p, F, seen, said = todo.pop()
        while p in s.ops and p not in seen and len(seen) <= 200:
            op, a, nxt = s.ops[p]
            seen += (p,)
            if op in gs.MSG_OPS:
                said += (u16(a, 0),)
                if op == 0x10:                                # (and that is all)
                    break
            elif op in (0x31, 0x97, 0x98, 0x9A):
                if op == 0x31:
                    f, to, v = u16(a, 1), u16(a, 3), a[0] & 1
                else:
                    f, to, v = ('who', op == 0x9A, a[0]), u16(a, 3 if op == 0x9A else 1), int(op != 0x98)
                if f not in F:
                    todo.append((to, {**F, f: v}, seen, said))
                    F = {**F, f: 1 - v}
                elif F[f] == v:
                    p = to
                    continue
            elif op in (0x1E, 0x1F, 0x43):
                p = u16(a, 0)
                continue
            elif op in (0xA5, 0x03, 0x04):
                break
            p = nxt
        out.append((F, first(said), said))
    return out


def handlers(k):
    """the talk handlers of Advance's map k: {(script, place)}"""
    U = lambda a: struct.unpack_from('<H', g, a)[0]           # noqa: E731
    V = lambda a: struct.unpack_from('<I', g, a)[0]           # noqa: E731
    e, out, ids = U(gs.MAPT + 28 * k + 16), set(), set()
    p, n = (V(gs.OBJECTS + 8 * e) - 0x08000000, U(gs.OBJECTS + 8 * e + 4)) if e else (0, 0)
    for i in range(n):
        r = g[p + 12 * i:p + 12 * i + 12] if p > 0 else b''
        if len(r) < 12 or r[0] == 0xFF:
            break
        ref = V(p + 12 * i + 8)
        i, at = (ref >> 16, ref & 0xFFFF) if ref >> 16 else (ref & 0xFFFF, 0)
        if i:
            ids.add(i)
            if r[0]:
                out.add((i, at))
    for i in ids:                                             # (and those its script puts there)
        s = script(i)
        for op, a, _ in s.ops.values():
            at = u16(a, 8) if op in (0x65, 0x66) and len(a) >= 10 else u16(a, 2) if op == 0x42 else None
            if at in s.ops:
                out.add((i, at))
    return out


def pairs():
    maps = defaultdict(list)
    for j, _ in levels.the_plan():
        maps[j[0]] += [p[0] for p in j[1]]
    for m, ks in sorted(maps.items()):
        p = PROP.get(m)
        if not p:
            continue
        half = 256 if m >= 256 or p[10] & 0x80 else 0
        r, ids = NPC.get(p[3] + half, b''), set()
        for j in range(0, len(r) - 3, 4):
            if not r[j]:
                break
            ids.add(r[j] + half)
        them = [w for k in ks for i, at in sorted(handlers(k)) for w in [paths(script(i), at)] if any(q[2] for q in w)]
        for n in sorted(ids):
            b = ours(n, m)
            said = {x for _, ls in b for x in ls}
            fit = [(len(said & {x for q in w for x in q[2]}), w) for w in them] if said else []
            best = max((f for f, _ in fit), default=0)
            if best:
                ways = [q[:2] for f, w in fit if f == best for q in w]
                yield (m, n), b, sorted({s for c, _ in b for s, _ in c}), ways, sorted(
                    {f for F, _ in ways for f in F if isinstance(f, int)})


def differ(q, flag):
    """the states in which our line is none of Advance's (its flags without a switch: either way)"""
    _, b, sw, ways, _ = q
    bad = []
    for bits in itertools.product((0, 1), repeat=len(sw)):
        on = {s for s, v in zip(sw, bits) if v}
        if {0x4E, 0x54} <= set(sw) and on & {0x4E, 0x54, 0x48} in ({0x4E}, {0x54}, {0x48, 0x4E}):
            continue                                          # (Yang's waking sets both)
        a = says(b, on)
        want = {flag[s][0]: v if flag[s][1] else 1 - v for s, v in zip(sw, bits) if s in flag}
        may = {x for F, x in ways if all(v == F.get(f, v) for f, v in want.items())}
        if a is not None and a not in may:
            bad.append(([hex(s) for s, v in zip(sw, bits) if v], a, sorted(x for x in may if x)))
    return bad


def match(Q):
    """our switches with Advance's flags: {switch: (flag, same way round?)}"""
    # known from the scenes: $48 Yang has got up for the Giant, $54 Rydia can call the Sylphs
    flag = {0x48: (0x44C, 1), 0x54: (0x516, 1)}
    for turn in range(8):
        vote = defaultdict(Counter)
        for q in Q:
            for s in q[2]:
                if s in flag or len(q[2]) > 7:
                    continue
                for f in q[4]:
                    if all(v[0] != f for v in flag.values()):
                        for same in (0, 1):
                            other = len(differ(q, {**flag, s: (f, 1 - same)}))
                            vote[s][f, same] += (other - len(differ(q, {**flag, s: (f, same)}))) / 2 ** len(q[2])
        new = 0
        for s, c in sorted(vote.items()):
            (k, v), *rest = c.most_common(2)
            if v >= (0.9 if turn < 3 else 0.4) and (not rest or v > rest[0][1] + 0.2) and all(
                    x[0] != k[0] for x in flag.values()):
                flag[s] = k
                new += 1
        if not new and turn >= 3:
            break
    return flag


Q = list(pairs())
flag = match(Q)
print('%d people, %d of them by the switches; %d switches known on Advance' % (
    len(Q), sum(bool(q[2]) for q in Q), len(flag)))
bad = {}
for q in Q:
    b = differ(q, flag)
    if b:
        bad[q[0]] = b
if '-v' in sys.argv:
    for (m, n), b in sorted(bad.items()):
        print('(0x%03X, 0x%03X)' % (m, n), 'known' if (m, n) in KNOWN else 'NEW', b[:2])
new = sorted(set(bad) - KNOWN)
for m, n in new:
    print('BAD  $%03x npc %03x: in the state %s line %d, on Advance %s' % (m, n, *bad[m, n][0]))
print('->', '%d BAD' % len(new) if new else 'ok')
sys.exit(bool(new))
