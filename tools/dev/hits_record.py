"""Advance's weapons as numbers (docs/notes/gba_effects.md): from the recordings in
build/eff/wIII_JJJ.pkl (one battle each: Kain strikes the monster with items III and JJJ
in his hands) to tools/gba_hits.json: for every weapon the SNES drawing it has and the
number of its palette in the ROM's list; the hits Advance drew anew: which drawing, which
of its tiles where in every picture, which picture in every frame. No art.

  python3 tools/dev/hits_record.py                # all -> tools/gba_hits.json
"""
import collections
import glob
import json
import os
import pickle
import re
import struct
import sys
sys.path[:0] = ['tools', 'tools/dev']
from effects_record import DRAW, PAL, WHERE     # noqa: E402

WEAPONS = (0x1E8890, 0x1E9420)                  # their drawings in the ROM
MIDDLE = (40, 68)                               # of the monster


def near(row, cols):
    """the palette of the list that is nearest in these colours (the game may be flashing)"""
    rgb = lambda c: (c & 31, c >> 5 & 31, c >> 10 & 31)     # noqa: E731
    def far(p):
        q = struct.unpack('<16H', p)
        return sum(abs(a - b) for c in cols for a, b in zip(rgb(q[c]), rgb(row[c])))
    k = min(range(len(PAL)), key=lambda i: far(PAL[i]))
    return k, far(PAL[k])


def gba_tile(b):
    return bytes(b)


def snes_weapons():
    """tile (as Advance's 4 bits) -> its number among the SNES's weapon tiles"""
    s = bytes(int(v, 16) for ln in open('btlgfx/gfx/weapon_gfx.asm') if '.byte' in ln
              for v in re.findall(r'\$([0-9a-fA-F]{2})\b', ln))
    out = {}
    for k in range(0, len(s) - 23, 24):
        d, t = s[k:k + 24], bytearray()
        for y in range(8):
            px = [(d[2 * y] >> 7 - x & 1) | (d[2 * y + 1] >> 7 - x & 1) << 1 | (d[16 + y] >> 7 - x & 1) << 2 for x in range(8)]
            t += bytes(px[2 * i] | px[2 * i + 1] << 4 for i in range(4))
        if any(t):
            out.setdefault(bytes(t), k // 24)
    return out


def used(tiles):
    return sorted({b & 15 for t in tiles for b in t} | {b >> 4 for t in tiles for b in t} - {0})


def main():
    ST, hits, of, known = snes_weapons(), [], {}, {}
    for f in sorted(glob.glob('build/eff/w*.pkl')):
        right, left = (int(v, 16) for v in re.match(r'w(\w+)_(\w+)', os.path.basename(f)).groups())
        rec, tiles, prs = pickle.load(open(f, 'rb'))
        wp, wg, start, end, rows, spots = collections.Counter(), collections.Counter(), None, None, [], set()
        for n, objs, pr, _ in rec:
            row, mine = lambda pl: struct.unpack_from('<16H', prs[pr], 0x200 + 32 * pl), []     # noqa: E731
            for q in objs:
                real = [tiles[z] for z in q[9] if any(tiles[z])]
                if q[8] >= 768 and q[5] == 12 and any(t in ST for t in real):
                    start = start or n
                    for z, t in enumerate(tiles[z] for z in q[9]):
                        if t in ST:
                            wg[(ST[t] - (q[8] + z - 768)) // 4 * 4 if q[8] < 776 else -1] += 1
                    wp[near(row(12), [c for c in used(real) if c])] += 1
                elif 192 <= q[8] < 448 and q[5] == 6 and q[0] < 130 and any(t in WHERE for t in real):
                    mine.append(q)
                    spots |= {t for t in real}
            rows.append((n, mine, pr))
        if start is None:
            print('%03x %03x nothing' % (right, left))
            continue
        gfx = wg.most_common(1)[0][0]
        pal, off = wp.most_common(1)[0][0]
        me = left if left else right            # (arrows with the first bow; bows with the first arrows)
        if left == 0x54 and right != 0x4D:
            me = right
        entry = [gfx // 4 if gfx >= 0 else -1, pal, 0, 0]
        cols = [c for c in used(spots) if c] if spots else []
        if spots and not left:
            left_, ds = set(spots) & set(WHERE), []
            while left_:
                d = max(collections.Counter(i for t in left_ for i in WHERE[t]).items(), key=lambda v: (v[1], -v[0]))[0]
                ds.append(d)
                left_ = {t for t in left_ if d not in WHERE[t]}
            back = gfx // 4 == 13 or me == 0x39     # (it comes back: one picture stays meanwhile)
            if set(spots) <= set(WHERE) and gfx // 4 != 11:     # (a shuriken flies as the SNES's)
                hp = collections.Counter(near(struct.unpack_from('<16H', prs[p], 0x2C0), cols) for _, m, p in rows if m)
                (hpal, hoff), end = hp.most_common(1)[0][0], max(n for n, m, _ in rows if m)
                pics, time = {(): 0}, []
                for n, m, _ in rows:
                    if not start <= n <= end:
                        continue
                    pic = []
                    for x, y, w, h, fl, _, _, _, _, vr in (q[:10] for q in m):
                        at = max(((k, t) for k in range(len(ds)) for t in range(-3, len(DRAW[ds[k]]) // 32)), key=lambda v: sum(
                            DRAW[ds[v[0]]][32 * (v[1] + j):32 * (v[1] + j) + 32] == tiles[z]
                            for j, z in enumerate(vr) if any(tiles[z]) and v[1] + j >= 0))
                        pic.append((x, y, w, h, fl) + at)
                    pic = tuple((MIDDLE[0] + 8 - x - w, y - MIDDLE[1] + 12, w, h, fl ^ 1, k, t) for x, y, w, h, fl, k, t in pic)
                    time.append(pics.setdefault(pic, len(pics)))
                if back:
                    one = next(p for p, i in pics.items() if i)
                    pics, time = {(): 0, one: 1}, [1]
                key = json.dumps([ds, back, time, list(pics)])
                if key not in known:
                    parts = {}
                    ps = [[[parts.setdefault(o[2:7], len(parts))] + list(o[:2]) for o in p] for p in pics]
                    known[key] = len(hits) + 1
                    hits.append(dict(kind='target', back=int(back), draw=ds, cols=cols, time=time, pics=ps, parts=[list(p) + [0] for p in parts]))
                entry[2:] = [known[key], hpal]
                off = (off, hoff)
        of['%03x' % me] = entry
        if left == 0x54:
            of['%03x' % right] = entry
        print('%03x %03x gfx %d pal %d hit %d pal %d off by %s cols %s' % (right, left, *entry, off, cols))
    s = json.dumps(dict(hits=hits, of=of), separators=(',', ':')).replace('},{', '},\n{').replace(',"of"', ',\n"of"')
    open('tools/gba_hits.json', 'w').write(s + '\n')
    print(len(of), 'weapons,', len(hits), 'hits,', len(s), 'bytes')


if __name__ == '__main__':
    main()
