"""The last scenes' lines for another party (FF4 Advance scripts 536, 537, 539).

Advance says each of these lines by who has a place in the scene (a variable
$30-$34 it sets as the scene starts: ex/cast9.asm); the SNES has one dialogue
for Kain, Rosa, Rydia and Edge. LINES: the SNES dialogue -> the pieces of
Advance's script that make it up, by their addresses: a message, or a chain of
"if place p is c" (op 25), or (op 97) "if c is in the party". compose() gives
the text with the codes $7F3 (one of several lines) and $7F4 (go on there).
"""
import gba_script as gs
import gba_text as gt

ALT, JUMP, END, PAGE = 0x7F3, 0x7F4, 0x0C, [0x16C, 0x156]
MSGS = {0x0B, 0x0C, 0x0D, 0x0E, 0x0F, 0x10, 0x12}
CLASS = {0: 9, 1: 1, 2: 5, 4: 10, 6: 4, 7: 6, 8: 7, 9: 8, 10: 12, 13: 11}     # GBA character -> SNES class
CLASS_OF = {1: 1, 2: 5, 3: 11, 4: 10, 6: 4, 7: 6, 8: 7, 9: 8, 10: 12}              # (op 97 / 98; 3: Rydia)
LINES = {
    "e2:1": (536, 0x80A, 0x810), "e2:7": (536, 0x90A, 0x965), "e2:50": (536, 0x987),
    "e2:133": (537, 0x3EF), "e2:134": (537, 0x443), "e2:137": (537, 0x4B0), "e2:138": (537, 0x4EF),
    "e2:139": (537, 0x543), "e2:140": (537, 0x597), "e2:146": (537, 0x639), "e2:149": (537, 0x694),
    "e2:56": (539, 0x478, 0x47E), "e2:65": (539, 0x4F3), "e2:66": (539, 0x54E, 0x5A9, 0x5AF),
    "e2:67": (539, 0x62B), "e2:70": (539, 0x6B7, 0x712), "e2:71": (539, 0x726, 0x72C),
    "e2:76": (539, 0x7F2, 0x84D, 0x8A8), "e1:333": (539, 0x944)}


def u16(a, i):
    return a[i] | a[i + 1] << 8


def branches(ops, p, sid):
    """[(conditions, string or None)], the last without conditions."""
    out, first = [], 5 if sid == 537 else 0
    while True:
        op, a, n = ops[p]
        if op == 0x97:                          # one of these in the party: there
            at = ops[u16(a, 1)]
            assert at[0] in MSGS
            out.append((((0x0F, CLASS[a[0]]),), u16(at[1], 0)))
            p = n
            continue
        cs, to = [], None
        while op == 0x25:
            assert a[0] == 0 and a[1] == 1, a.hex()     # (not equal: go on there)
            cs.append((first + u16(a, 2) - 0x30, CLASS[u16(a, 4)]))
            to, p = u16(a, 6), n
            op, a, n = ops[p]
        assert op in MSGS and len(cs) < 3
        out.append((tuple(cs), u16(a, 0)))
        if not cs:
            return out
        if ops[n][0] != 0x1E:                   # (nothing else to say)
            return out + [((), None)]
        p = to


def pieces(g, key):
    sid, *at = LINES[key]
    ops = gs.Script(g, sid).ops
    return [u16(ops[p][1], 0) if ops[p][0] in MSGS else branches(ops, p, sid) for p in at]


def two(c):
    return bytes((0xC0 | c >> 6, 0x80 | c & 0x3F))


def compose(g, key, text):
    """text(string number) -> its codes as bytes, ended by $0C."""
    page = b"".join(two(c) for c in PAGE)

    def say(n, k):                              # (a page it ends with: the next one starts it)
        s = b"" if n is None else text(n)[:-1]
        s = s[:-2] if s.endswith(two(0x16C)) else s
        return (page if k and s else b"") + s
    out = b""
    for k, p in enumerate(pieces(g, key)):
        if isinstance(p, int):
            out += say(p, k)
            continue
        said, last = [say(n, k) for _, n in p[:-1]], say(p[-1][1], k)
        head = 3 + 6 * len(said)
        size = head + len(last) + 4 + sum(len(s) + 4 for s in said)
        b, at = bytearray(two(ALT) + bytes((len(said),))), head + len(last) + 4
        for (cs, _), s in zip(p, said):
            rec = [v for c in cs for v in c] + [0xFF] * (4 - 2 * len(cs))
            b += bytes(rec) + (at - len(b) - 4).to_bytes(2, "little")
            at += len(s) + 4
        for s in [last] + said:
            b += s + two(JUMP)
            b += (size - len(b)).to_bytes(2, "little")
        assert len(b) == size
        out += bytes(b)
    return out + bytes((END,))


def party_lines(g, m):
    """Elsewhere: the lines Advance picks by who is in the party (op 97: go on
    there if he is; op 98: if he is not), the members being free to change
    since the Hall of Prayers. -> {SNES dialogue: [(conditions, its strings)],
    the last without conditions}, from tools/dlg_map.json's {dialogue: strings}."""
    say = {}
    for sid in range(1, 1036):
        if sid in (536, 537, 538, 539):
            continue
        try:
            ops = gs.Script(g, sid).ops
        except Exception:
            continue

        def msg(p):
            for _ in range(3):
                if p not in ops:
                    return None
                op, a, n = ops[p]
                if op in MSGS:
                    return u16(a, 0)
                if op not in (0x00, 0x08):
                    return None
                p = n
        for p, (op, a, n) in sorted(ops.items()):
            if op in (0x97, 0x98) and a[0] in CLASS_OF:
                there, here = msg(u16(a, 1)), msg(n)
                if there is not None and here is not None:
                    yes, no = (there, here) if op == 0x97 else (here, there)
                    say[yes] = say[no] = [(((0x0F, CLASS_OF[a[0]]),), yes), ((), no)]
    rosa, rydia = (0x0F, 5), (0x0F, 11)         # script 251, the dwarves' dancing girl .. asks for both
    say[853] = [((rosa, rydia), 853), ((rosa,), 6244), ((rydia,), 6243), ((), 6242)]
    out = {}
    for key, ts in m.items():
        for t in ts:
            if t in say and key not in LINES:
                assert key not in out, key
                out[key] = [(cs, [n if q == t else q for q in ts]) for cs, n in say[t]]
    return out


def whole(cases, text):
    """[(conditions, strings)] -> $7F3 and each case's whole dialogue."""
    said = [text(ts) for _, ts in cases]
    n = len(cases) - 1
    b, at = bytearray(two(ALT) + bytes((n,))), 3 + 6 * n + len(said[-1])
    for (cs, _), s in zip(cases[:-1], said):
        rec = [v for c in cs for v in c] + [0xFF] * (4 - 2 * len(cs))
        b += bytes(rec) + (at - len(b) - 4).to_bytes(2, "little")
        at += len(s)
    return bytes(b) + said[-1] + b"".join(said[:-1])


def default(g, key):
    """The strings said by the SNES's own four."""
    out = []
    for p in pieces(g, key):
        if isinstance(p, int):
            out.append(p)
        else:
            own = {0: 5, 1: 1, 2: 11, 3: 12, 5: 7, 6: 8, 7: 6, 8: 4, 9: 10}
            out.append(next(n for cs, n in p if all(c == own.get(w, c) for w, c in cs)))
    return [n for n in out if n is not None]
