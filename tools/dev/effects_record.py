"""Advance's battle effects as numbers (docs/notes/gba_effects.md): from the recordings
in build/eff/aNN_0.pkl (one battle each, the monster uses attack NN on one of the party)
to tools/gba_effects.json: which drawing and palette of the ROM's list, which of its tiles
where in every picture, how long each stays, how light the scenery is. No art.

  python3 tools/dev/effects_record.py            # all -> tools/gba_effects.json
"""
import collections
import json
import pickle
import struct
import sys
sys.path.insert(0, 'tools')
from gba_lz import lz77  # noqa: E402

LIST, END = 0x106238, 0x106B70
COMMON = 0x1E81D0, 0x1E8580
g = open('vanilla_gba/ff4a.gba', 'rb').read()
u32 = lambda p: struct.unpack_from('<I', g, p)[0]  # noqa: E731
# seen in longer recordings (four to nine casts each, 2026-12-26): what stays where it is
# whoever is hit, and what flies from the one who uses it (left to the SNES's own for now)
FIELD = {0x28, 0x2F, 0x40, 0x42, 0x43, 0x44, 0x52, 0x53, 0x54, 0x55, 0x56, 0x57, 0x59, 0x5D, 0x5E, 0x74, 0x87,
         0x96, 0x97, 0x9A, 0x9B, 0x9C, 0x9D, 0xA1, 0xB6, 0xC0}
FLIES = {0x0B, 0x2D, 0x2E, 0x48, 0x4C, 0x7A, 0x7E, 0x82, 0x85, 0x88, 0x94, 0x9F, 0xA0, 0xA3, 0xB7, 0xB8, 0x46}


# the same, used on monsters: not the mirror of it (Quake's rift opens in the middle of the
# field, the wave always comes from the right): recorded by itself (aNN_2)
MON = FIELD - {0xC0}
WASH = {0x52, 0x57}                             # a colour is added to the scenery's


TINTS = 0x1E7CC4                                # 8 palettes of 15 shades: who is hit, in one colour


MARK = bytes.fromhex("10325476" + "00" * 24 + "98badcfe")     # the tile that ends most drawings


def lists():
    draw, pal = [], []
    for p in range(LIST, END, 4):
        a = u32(p) - 0x8000000
        if 0 < a < len(g):
            if g[a] == 0x10:
                d = lz77(g, a)
                draw.append(d[8:-32] if d[-32:] == MARK else d[8:])
            elif g[a:a + 4] == b'\3\0\0\0':
                pal.append(g[a + 8:a + 40])
    draw.append(lz77(g, COMMON[0])[8:])          # (the battle's common drawing, not on the list)
    pal.append(g[COMMON[1] + 8:COMMON[1] + 40])
    return draw, pal


DRAW, PAL = lists()
# Edge's Blitz: 111 pieces of 8 x 8 at once and 138 tiles, too many. The first sparks show
# the next picture, the third bolt is the first two's again, and these neighbours (the
# drawing's tiles: left, right, below them; -1: nothing) are one sprite: 57 and 115.
BLITZ = {0: 1, 7: 8, 11: 1, 12: 1, 13: 2, 14: 3}
SQUARES = [
    (33, 34, 42, 43), (19, 20, 21, 22), (44, 45, 52, 53), (54, 55, 61, 62), (39, 40, 48, 49),
    (56, 57, 63, 64), (59, 60, 66, 67), (2, 3, 24, 6), (103, 104, 109, 110), (78, 79, 85, 86),
    (105, 106, 111, 112), (73, 74, 76, 77), (114, 115, 121, 122), (92, 93, 98, 99), (11, 12, 16, 17),
    (89, 90, 96, 32), (94, 95, 100, 35), (101, 38, 46, 47), (41, 102, 50, 108), (81, 82, 87, 88),
    (7, 8, 28, 29), (25, 26, 30, 31),
]
WHERE = collections.defaultdict(dict)           # tile -> {drawing: its number there}
for i, d in enumerate(DRAW):
    for k in range(len(d) // 32):
        if any(d[32 * k:32 * k + 32]):
            WHERE[d[32 * k:32 * k + 32]].setdefault(i, k)
PALS = {p: i for i, p in reversed(list(enumerate(PAL)))}


def own(q):                                     # an object of the effect
    return 0xC0 <= q[8] < 0x2C0 and 6 <= q[5] < 13


def casts(rec):
    out = []
    for n in (r[0] for r in rec if any(own(q) for q in r[1])):
        if out and n - out[-1][1] < 25:
            out[-1][1] = n
        else:
            out.append([n, n])
    return out


def party(rec):
    """top left of each of the five while nothing happens"""
    seen = collections.defaultdict(collections.Counter)
    for _, objs, _, _ in rec[40:80]:
        for pl in range(1, 6):
            b = [q[:2] for q in objs if q[5] == pl and q[8] < 0xC0]
            if b:
                seen[pl][min(x for x, _ in b), min(y for _, y in b)] += 1
    return [c.most_common(1)[0][0] for _, c in sorted(seen.items())]


def light(pr):
    return sum((c & 31) + (c >> 5 & 31) + (c >> 10 & 31) for c in struct.unpack_from('<240H', pr))


def rle(seq):
    out = []
    for v in seq:
        if out and out[-1][0] == v:
            out[-1][1] += 1
        else:
            out.append([v, 1])
    return out


def effect(n, side=0):
    try:
        rec, tiles, prs = pickle.load(open('build/eff/a%02x_%d.pkl' % (n, side), 'rb'))
    except OSError:
        return None
    runs = casts(rec)
    if not runs:
        return None
    a, b = runs[0]
    at = {r[0]: r for r in rec}
    use = collections.Counter(z for f in range(a, b + 1) for q in at[f][1] if own(q) for z in q[9] if any(tiles[z]))
    left, draws = {tiles[z] for z in use if tiles[z] in WHERE}, []
    while left:                                 # (the drawing, or two, that have them all)
        i = collections.Counter(i for t in left for i in WHERE[t]).most_common(1)[0][0]
        draws.append(i)
        left = {t for t in left if i not in WHERE[t]}
    # the target: whose place, taken off, makes the casts alike; else nobody
    who = party(rec)

    def corner(c):
        q = [q[:2] for q in at[c[0]][1] if own(q)]
        return min(x for x, _ in q), min(y for _, y in q)
    first = corner(runs[0])
    moves = {(c[0] - first[0], c[1] - first[1]) for c in map(corner, runs[1:])}
    steps = {(p[0] - w[0], p[1] - w[1]) for p in who for w in who if p != w}
    follows = any(m in steps for m in moves)
    mx = [(q[0] + q[2] / 2, q[1] + q[3] / 2) for f in range(a, b + 1) for q in at[f][1] if own(q)]
    cx, cy = sum(x for x, _ in mx) / len(mx), sum(y for _, y in mx) / len(mx)
    order = sorted(who, key=lambda w: abs(w[0] + 8 - cx) + abs(w[1] + 12 - cy))
    if follows:
        order = [w for w in order if all(m == (0, 0) or (w[0] + m[0], w[1] + m[1]) in who for m in moves)] or order
    # (the same attack on the monster, whose middle is at 40, 68: the mirrored picture says
    # how far from the target it is)
    up, best = 0, None
    try:
        r2, _, _ = pickle.load(open('build/eff/a%02x_2.pkl' % n, 'rb'))
        a2, b2 = casts(r2)[0]
        at2 = {q[0]: q for q in r2}
        m2 = [(q[0] + q[2] / 2, q[1] + q[3] / 2) for f in range(a2, b2 + 1) for q in at2[f][1] if own(q)]
        ex, ey = sum(x for x, _ in m2) / len(m2) - 40, sum(y for _, y in m2) / len(m2) - 68
        if abs(b2 - a2 - (b - a)) < 3:
            best = min(who, key=lambda w: abs(cx - w[0] - 8 + ex) + abs(cy - w[1] - 12 - ey))
            up = round(ey - (cy - best[1] - 12))
            order = [best] + [w for w in order if w != best]
    except (OSError, IndexError, ValueError, ZeroDivisionError):
        pass
    tx, ty = order[0]
    pics, time, lost = {}, [], 0
    for f in range(a, b + 1):
        objs = []
        for q in at[f][1]:
            if not own(q):
                continue
            k = next((k for k, z in enumerate(q[9]) if any(tiles[z]) and any(d in WHERE.get(tiles[z], ()) for d in draws)), None)
            if k is None:
                lost += any(any(tiles[z]) for z in q[9])
                continue
            d = next(d for d in draws if d in WHERE[tiles[q[9][k]]])
            # (its first tile's number: the one that makes all of its tiles right)
            cand = [t - k for t in range(len(DRAW[d]) // 32) if DRAW[d][32 * t:32 * t + 32] == tiles[q[9][k]]]
            t = max(cand, key=lambda t: sum(DRAW[d][32 * (t + j):32 * (t + j) + 32] == tiles[z] for j, z in enumerate(q[9])))
            objs.append((q[0] - tx, q[1] - ty, q[2], q[3], q[4], draws.index(d), t, q[5] - 6))
        time.append(pics.setdefault(tuple(objs), len(pics)))
    base = light(prs[at[max(1, a - 40)][2]])
    seen, swap = [], 0
    for f in range(a, b + 1):
        p = prs[at[f][2]][0x2C0:0x2E0]
        if p in PALS and PALS[p] not in seen:
            seen.append(PALS[p])
            swap = f - a                        # (the second one from here on)
    s0 = a
    while s0 > 1 and round(16 * light(prs[at[s0 - 1][2]]) / base) != 16 and a - s0 < 60:
        s0 -= 1
    e0 = b
    while e0 + 1 in at and round(16 * light(prs[at[e0 + 1][2]]) / base) != 16 and e0 - b < 60:
        e0 += 1
    kind = 'flies' if n in FLIES else 'field' if n in FIELD else 'target'
    if kind != 'target':
        tx = ty = 0
        pics = {tuple((o[0] + order[0][0], o[1] + order[0][1]) + o[2:] for o in p): i for p, i in pics.items()}
    up = up if abs(up) <= 12 else 0             # on a monster: how much lower
    shades = {tuple(sorted(struct.unpack_from('<15H', g, TINTS + 32 * i + 2))): i for i in range(8)}
    tint = [shades[s] for f in range(a, b + 1) for pl in range(1, 6)
            for s in [tuple(sorted(struct.unpack_from('<15H', prs[at[f][2]], 0x202 + 32 * pl)))] if s in shades]
    wash = []
    if n in WASH:                               # (each channel's middle difference)
        cols = lambda f: [(c & 31, c >> 5 & 31, c >> 10 & 31) for c in struct.unpack_from('<240H', prs[at[f][2]])]     # noqa: E731
        ref = cols(a - 2)
        for f in range(a, b + 1):
            now, add = cols(f), []
            for ch in range(3):
                d = sorted(y[ch] - x[ch] for x, y in zip(ref, now) if x[ch] < 14)
                add.append(max(0, d[len(d) // 2]))
            wash.append(add)
        wash = rle(wash)
    return dict(wash=wash, swap=swap, target=[order[0][0] + 8, order[0][1] + 12], tint=tint[0] if tint else -1, kind=kind, draw=draws, pal=seen, up=up, lost=lost, before=a - s0,
                light=rle(round(16 * light(prs[at[f][2]]) / base) for f in range(s0, e0 + 1)),
                time=rle(time), pics=[list(map(list, k)) for k in pics])


def joined(e):
    """an effect of 8 x 8 pieces (parts, pics: numbered) with SQUARES as 16 x 16"""
    parts, pics = [list(p) for p in e['parts']], []
    for i in range(len(e['pics'])):
        at = {}
        for k, x, y in e['pics'][BLITZ.get(i, i)]:
            at[x, y, parts[k][2], parts[k][4]] = (k, x, y)
        new = []
        for q in SQUARES:
            for x, y, f, t in [key for key in at if key[3] == q[0]]:
                need = []
                for j, u in enumerate(q):
                    dx, dy = j & 1, j >> 1
                    X = x + 8 * (dx if not f & 1 else -dx)
                    Y = y + 8 * (dy if not f & 2 else -dy)
                    if u >= 0:
                        need.append((X, Y, f, u))
                if all(n in at for n in need):
                    p = [16, 16, f, 0, list(q), parts[at[need[0]][0]][5]]
                    if p not in parts:
                        parts.append(p)
                    for n in need:
                        del at[n]
                    new.append([parts.index(p), x - 8 * (f & 1), y - 8 * (f >> 1 & 1)])
        pics.append(new + [list(v) for v in at.values()])
    kept = sorted({k for p in pics for k, _, _ in p})
    return dict(e, parts=[parts[k] for k in kept], pics=[[[kept.index(k), x, y] for k, x, y in p] for p in pics])


def main():
    out, known = {}, {}
    for n in range(1, 193):
        e = effect(n)
        if e is None:
            continue
        key = json.dumps([e[k] for k in ('draw', 'pal', 'time', 'pics', 'tint', 'light', 'swap', 'target')])
        if key in known:
            out['%02x' % n] = known[key]
            continue
        known[key] = '%02x' % n
        out['%02x' % n] = e
        blocks = {(o[2], o[3], o[5], o[6]) for p in e['pics'] for o in p}
        print('%02x draw %s pal %s %s pics %d objects %d (max %d) lost %d frames %d before %d' % (
            n, e['draw'], e['pal'], e['kind'] + ' %d' % e['up'], len(e['pics']), len(blocks),
            max(map(len, e['pics'])), e['lost'], sum(t[1] for t in e['time']), e['before']))
    # the wall of those who have Reflect (seen in a recording of its own, 2026-12-26): four
    # tiles of the battle's common drawing, above and turned over below, for 39 frames
    d, q = len(DRAW) - 1, len(PAL) - 1
    x, y = out['0a']['pics'][0][0][:2]
    out['c1'] = dict(wash=[], swap=0, target=out['0a']['target'], tint=-1, kind='target', draw=[d], pal=[q], up=0, lost=0,
                     before=0, light=[[16, 39]], time=[[0, 39]],
                     pics=[[[x - 8, y + 6, 16, 16, 0, 0, 57, 0], [x - 8, y + 22, 16, 16, 2, 0, 57, 0]]])
    out['c1']['mon'] = dict(out['c1'], pics=[[[x, y + 2, 16, 16, 0, 0, 57, 0], [x, y + 18, 16, 16, 2, 0, 57, 0]]])
    for n in sorted(MON):
        if '%02x' % n not in out or effect(n, 2) is None:
            continue
        e = out['%02x' % n] = out['%02x' % n] if isinstance(out['%02x' % n], dict) else dict(out[out['%02x' % n]])
        e['mon'] = effect(n, 2)
    for e in [e for e in out.values()] + [e['mon'] for e in out.values() if isinstance(e, dict) and 'mon' in e]:     # (each object once, the pictures by its number)
        if isinstance(e, dict):
            parts = {}
            e['pics'] = [[[parts.setdefault(tuple(o[2:]), len(parts))] + o[:2] for o in p] for p in e['pics']]
            e['parts'] = [list(p) for p in parts]
            del e['lost']
    out['44'] = dict(joined(out['44']), mon=joined(out['44']['mon']))
    s = json.dumps(out, separators=(',', ':'))
    open('tools/gba_effects.json', 'w').write(s.replace('"time"', '\n "time"').replace('},"', '},\n"') + '\n')
    print(len(out), 'attacks,', len(known), 'effects,', len(s), 'bytes')


if __name__ == '__main__':
    main()
