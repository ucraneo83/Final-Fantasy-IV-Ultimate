"""The songs and sounds of the scenes beside Advance's, read from both games (no emulator):

- the story's: between two lines that follow each other in an event of the SNES (as built,
  build/u/event_script.asm) and in Advance's script the same songs and sounds, in the same
  order, but for the places in KNOWN. What only stops a sound or a song is left out: the
  SNES's rumbles are songs, Advance's are sounds, so they are not stopped in the same way;
- the new maps': every number their scripts play is a sound of ours, that is, one of the
  SNES's 128 or of tools/gba_music.py SCENE_SOUNDS, whose place in the sound program holds
  a script. (Until w72 Advance's 128, 131, 141, 142 and 149 went there as they were:
  silence, a running sound that nothing stopped, or a script read out of a sample.)

  python3 -I test/rules/scene_sounds.py [-v]
"""
import json
import re
import sys
from collections import Counter, defaultdict
sys.path.insert(0, 'tools')
import gba_actors as ga  # noqa: E402
import gba_script as gs  # noqa: E402
from dlg_align import EV_LEN  # noqa: E402
from gba_dlg import load_snes_cmds  # noqa: E402

IN_LINES = {k: [(SONG_, n) for kind, n, _ in v if kind == 'song'] for SONG_ in ('song',) for k, v in load_snes_cmds().items()}   # (lines that start one)
G = open('vanilla_gba/ff4a.gba', 'rb').read()
D = json.load(open('tools/dlg_map.json'))
SONG, SFX, MSG = 'song', 'sfx', 'line'


def snes():
    src, out = open('build/u/event_script.asm').read(), {}
    for m in re.finditer(r'EventScript_([0-9a-f]{4}):\n((?:\s+\.byte[^\n]*\n)*)', src):
        b = bytes(int(x, 16) for x in re.findall(r'\$([0-9a-f]{2})', m.group(2)))
        p, t, here = 0, [], None
        while p < len(b):
            c = b[p]
            n = EV_LEN.get(c, 1)
            a = b[p + 1] if p + 1 < len(b) else 0
            if c in (0xFA, 0xEA):
                t.append((SONG, a, p))
            elif c == 0xFB:
                t.append((SFX, a, p))
            elif c in (0xF0, 0xF1):
                t.append((MSG, frozenset(D['e1'].get(str(a + 256 * (c == 0xF1)), ())), p, 'e1:%d' % (a + 256 * (c == 0xF1))))
            elif c == 0xF6:
                t.append((MSG, frozenset(D['e2'].get(str(a), ())), p, 'e2:%d' % a))
            elif c in (0xEE, 0xEF):                         # (a line of the map's own: which map it is, below)
                t.append((MSG, (here, str(a)), p))
            elif c == 0xFE and b[p + 1] < 0xF0:
                here = b[p + 1] | (b[p + 4] >> 7) << 8
            p += n
        out[int(m.group(1), 16)] = t
    return out


def own_lines(t, lines):
    """the lines of the maps' own in event t: those of the map it is on; before it goes to one, of the map whose lines
    one of Advance's scripts has the most of, if there is only one such"""
    asked = [q[1][1] for q in t if q[0] == MSG and isinstance(q[1], tuple) and q[1][0] is None]
    others = [q[1] for q in t if q[0] == MSG and isinstance(q[1], frozenset)]

    def score(m):
        mine = [set(D['map'][m].get(a, ())) for a in asked]
        return max(sum(bool(x & y) for x in mine + others) for y in lines.values())
    first, all_ = None, {m: score(m) for m in D['map'] if all(D['map'][m].get(a) for a in asked)} if asked else {}
    if all_:
        top = max(all_.values())
        first = [m for m in all_ if all_[m] == top]
        first = first[0] if len(first) == 1 else None       # (more than one it may be: not judged)
    out = []
    for q in t:
        if q[0] == MSG and isinstance(q[1], tuple):
            m = first if q[1][0] is None else str(q[1][0])
            q = (MSG, frozenset(D['map'].get(m, {}).get(q[1][1], ())), q[2], 'map:%s:%s' % (m, q[1][1]))
        out.append(q)
    return out


def gba():
    out = {}
    n = int.from_bytes(G[gs.SCRIPT_COUNT:gs.SCRIPT_COUNT + 4], 'little')
    for sid in range(1, n + 1):
        t = []
        for p, (op, a, _) in sorted(gs.Script(G, sid).ops.items()):
            if op in gs.MSG_OPS:
                t.append((MSG, gs.u16(a, 0), p))
            elif op == 0x76:
                t.append((SONG, ga.song(gs.u16(a, 0)), p, gs.u16(a, 0)))
            elif op == 0x78:
                t.append((SFX, a[0], p))
        out[sid] = t
    return out

STOPS = {(SONG, 0), (SFX, 0), (SFX, 0x8D), (SFX, 0x8E)}
RUMBLE = "the SNES's rumble is a song (3F, 42-45), Advance's a sound"
PLACE = 'the same, a line earlier or later'
# (event, line before, line after): why it is not Advance's there
KNOWN = {
    (0x1B, 567, 568): "Advance shows a door open and somebody come in; the SNES's scene has nobody",
    (0x18, 653, 654): PLACE, (0x3A, 3830, 3831): PLACE, (0x3A, 3831, 3832): PLACE,
    (0x3B, 3908, 3909): PLACE,
    (0x52, 924, 919): PLACE,
    (0x62, 2965, 2966): PLACE, (0x62, 2971, 2972): PLACE, (0x62, 2972, 2973): PLACE,
    (0x7C, 3745, 3746): "an engine starts; Advance's scene has none", (0x82, 3731, 3732): RUMBLE,
    (0x83, 945, 946): PLACE, (0x83, 951, 952): PLACE, (0x83, 956, 957): PLACE, (0x83, 957, 958): PLACE,
    (0x95, 3649, 3650): "Cid's bomb: the SNES's own code plays its bang (special $1E: sound 23)",
    (0x96, 3665, 3666): RUMBLE, (0x96, 3666, 3667): "the film begins there",
    (0xB6, 3290, 3291): PLACE, (0xB6, 3294, 3295): "a roll of drums (Advance's song 203) before the song, which the SNES has not",
    (0xE6, 1905, 1906): RUMBLE, (0xE6, 1916, 1917): 'a step more', (0xE6, 1920, 1921): 'a step more',
    (0xE7, 3337, 3338): PLACE, (0xE7, 3358, 3359): RUMBLE,
}


def gaps(t):
    """(line, the next line, what plays between them, what these two lines start themselves)"""
    out, cur, last, own = [], [], None, []
    for q in t:
        if q[0] == MSG:
            more = IN_LINES.get(q[3], []) if len(q) > 3 else []
            if last is not None:
                out.append((last, q[1], [c for c in cur if c not in STOPS], own, more))
            cur, last, own = [], q[1], more
        else:
            cur.append(q[:2])
    return out


def show(c):
    return ' '.join(('song ' if k == SONG else '') + ('%02X' % n if n is not None else '??') for k, n in c) or 'nothing'


def story(v):
    S, B, there = snes(), gba(), defaultdict(list)
    lines = {sid: {q[1] for q in t if q[0] == MSG} for sid, t in B.items()}
    for sid, t in B.items():
        for a, b, c, *_ in gaps(t):
            there[a, b].append((sid, c))
    n, bad, seen = 0, 0, set()
    for ev, t in sorted(S.items()):
        t = own_lines(t, lines)
        mine = [q[1] for q in t if q[0] == MSG]
        for a, b, c, one, other in gaps(t):
            two = [(x, y) for x in a for y in b if (x, y) in there]
            if not two:
                continue
            # a line of a map is a number, any map's: of the scripts that have both only one with more of this event's
            best = max(sum(bool(m & lines[sid]) for m in mine) for p in two for sid, _ in there[p])
            theirs = [(p, sid, k) for p in two for sid, k in there[p] if sum(bool(m & lines[sid]) for m in mine) == best]
            n += 1
            ways = (c, one + c, c + other, one + c + other)          # (a line's own song starts with one of its pages)
            if any(k in ways for _, _, k in theirs):
                continue
            p, sid, k = theirs[0]
            if (ev,) + p in KNOWN:
                seen.add((ev,) + p)
                if v:
                    print('known: event $%02X, lines %d, %d: %s' % (ev, *p, KNOWN[(ev,) + p]))
                continue
            bad += 1
            print('BAD: event $%02X, lines %d, %d: %s; Advance (script %d): %s' % (ev, *p, show(c), sid, show(k)))
    old = set(KNOWN) - seen
    if old:
        print('BAD: known, but the same now: %s' % sorted(old))
    print('%d places between two lines, %d known to differ, %d bad' % (n, len(seen), bad))
    return bad + len(old), n


def maps():
    import gba_events as ev
    ev.add_translated(G)
    s = open('build/u/spc_data9.asm').read()
    d = bytes(int(x, 16) for x in re.findall(r'\$([0-9a-f]{2})', s[s.index('SPCData:'):]))
    M, p = bytearray(65536), 0
    while p + 4 <= len(d) and d[p] | d[p + 1]:
        n, a = d[p] | d[p + 1] << 8, d[p + 2] | d[p + 3] << 8
        M[a:a + n] = d[p + 4:p + 4 + n]
        p += 4 + n
    count, bad = Counter(q[1] for m in ga.MAPS.values() for q in m.code if q[0] == 'SFX'), 0
    for k in sorted(count):
        for i in (0, 2):
            at = M[0xFD00 + 4 * k + i] | M[0xFD01 + 4 * k + i] << 8
            q = M[at:at + 160]
            if not (0xB300 <= at < 0xCA70 and k < 0x80 or 0x19A9 <= at < 0x1D00 and k >= 0x80) or 0xF1 not in q:
                bad += 1
                print('BAD: the new maps play sound %02X %d times: no script at %04X' % (k, count[k], at))
                break
    print('%d sounds in the new maps, %d numbers, %d bad' % (sum(count.values()), len(count), bad))
    return bad, len(count)


if __name__ == '__main__':
    (b1, n1), (b2, n2) = story('-v' in sys.argv), maps()
    print('-> ok' if not b1 + b2 and n1 > 300 and n2 > 30 else '-> %d BAD' % (b1 + b2))
