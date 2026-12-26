"""Advance's opening film, measured -> tools/gba_intro.json (tools/gba_intro.py builds from it).

  python3 tools/dev/intro_record.py

The film is played on Advance four times, in copies of the ROM whose scenes' cameras are 8 pixels left
or right and 32 above or below (the scenes' first records, 0x0CD33C): together they see what the SNES's
bigger screen shows. The sprites of the four are joined in the maps' own pixels, followed from frame to
frame, and each way is cut into pieces of even speed. Kept are numbers only: map, cameras, and per
sprite where its picture is in the ROM (bank, tile), when and where it goes; how far the colours are
on their way to black or white (n / 32), the text's strength (n / 16), and the sounds.

parts: page (index: 0x0CDF1C ..) or map (index: scene 0x0CD33C; map)
  fade   [frame, BG to black 0 / white 1, n, sprites to, n]
  at, cam  the two layers' (the upper one first) first scroll, then [frames, dx, dy]
  text   [frame, strength]
  tracks [first frame, camera, cells wide, high, priority, bank kind, bank, colour row,
          [frames, tile, flips, x, y (/ 256), speeds (/ 256), ..]]
"""
import json
import os
import struct
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor

sys.path[:0] = ['test', 'tools']
import numpy as np  # noqa: E402

import gba_field  # noqa: E402
from gba_lz import lz77  # noqa: E402

ROM, WORK = 'vanilla_gba/ff4a.gba', 'build/test/v3'
SCENES, START, END = 0x0CD33C, 995, 11760
CORNERS = ((-8, -32), (8, -32), (-8, 32), (8, 32), (0, 0))
# the film's parts: Advance's frame, what (a page or a scene of the table)
PARTS = [(995, 'page', 0), (1398, 'map', 0), (1849, 'page', 1), (2500, 'map', 2), (2959, 'page', 2), (3299, 'map', 1),
         (3636, 'map', 3), (4019, 'page', 3), (4429, 'map', 4), (4951, 'map', 5), (5509, 'page', 4), (5875, 'map', 6),
         (6990, 'page', 5), (7400, 'map', 7), (7741, 'page', 6), (8087, 'map', 8), (9224, 'page', 7), (9635, 'map', 9),
         (10214, 'page', 8), (10824, 'map', 10), (11566, 'end', 0)]
# (heard: the numbers its sound players start, less the film's first frame; 0: the engine stops)
SOUNDS = [[502, 210], [4210, 26], [4879, 57], [6444, 213], [6616, 214], [6644, 215], [6657, 213], [6671, 215], [7331, 216],
          [7331, 217], [8221, 0], [8739, 218], [9209, 0], [10441, 210]]
SHAPES = ((1, 1), (2, 2), (4, 4), (8, 8)), ((2, 1), (4, 1), (4, 2), (8, 4)), ((1, 2), (1, 4), (2, 4), (4, 8))


def u16(b, i):
    return b[i] | b[i + 1] << 8


def rgb(b):
    v = np.frombuffer(bytes(b), '<u2').astype(int)
    return np.stack([v & 31, v >> 5 & 31, v >> 10 & 31], -1)


def record(n):
    """a run with the camera at corner n -> frame: registers, sprites, colours"""
    from retro import Retro, CORES
    dx, dy = CORNERS[n]
    g = bytearray(open(ROM, 'rb').read())
    for i in range(11):
        p = struct.unpack_from('<I', g, SCENES + 4 * i)[0] - 0x8000000
        r = struct.unpack_from('<5i', g, p)
        assert r[1] == 1
        struct.pack_into('<2i', g, p + 12, r[3] + 16 * dx, r[4] + 16 * dy)
    copy = '%s/intro_%d.gba' % (WORK, n)
    open(copy, 'wb').write(g)
    e = Retro(CORES['.gba'], copy, WORK)
    out = {}
    for f in range(END):
        if f == 600:
            e.press('a', 4)
        e.run()
        if f < START - 5:
            continue
        io, oam = bytes(e.read(0x4000000, 0x60)), bytes(e.read(0x7000000, 0x400))
        v, seen = bytes(e.read(0x6010000, 0x8000)), []
        for i in range(128):
            a, b, c = struct.unpack_from('<3H', oam, 8 * i)
            if a & 0x300 == 0x200:
                continue
            w, h = SHAPES[a >> 14][b >> 14]
            y, x = (a & 255) - 256 * (a & 255 >= 160), (b & 511) - 512 * (b & 511 >= 256)
            if y + 8 * h <= 0 or y >= 160 or x + 8 * w <= 0 or x >= 240:
                continue
            t = c & 1023
            px = v[32 * t:32 * (t + w * h)]
            if any(px):
                seen.append((i, x, y, w, h, b >> 12 & 3, c >> 12, c >> 10 & 3, px))
        out[f] = (io, seen, bytes(e.read(0x5000000, 0x400)))
    os.remove(copy)
    return out


def unwrap(v):
    out = [v[0]]
    for x in v[1:]:
        out.append(out[-1] + ((x - out[-1] + 256) % 512 - 256))
    return out


def piece(xs):
    """the longest beginning of xs that goes evenly, as (x * 256 + f + v * k) >> 8 -> n, f, v"""
    best = (1, 128, 0)
    for f in (0, 32, 64, 96, 128, 160, 192, 224, 255):
        lo, hi, n = -4096, 4096, 1
        for k in range(1, min(len(xs), 255)):
            d = (xs[k] - xs[0]) * 256 - f
            a, b = max(lo, -(-d // k)), min(hi, (d + 255) // k)
            if a > b:
                break
            lo, hi, n = a, b, k + 1
        if n > best[0]:
            best = (n, f, min(max(0, lo), hi))
    return best


def follow(runs, frames, kind, cam):
    """the sprites of a part, joined and followed; in front first"""
    tracks, live = [], []
    for z, f in enumerate(frames):
        seen = {}
        for n in runs:
            dx, dy = (0, 0) if kind == 'page' else CORNERS[n]
            for i, x, y, w, h, fl, p, pr, px in runs[n][f][1]:
                seen.setdefault((x + dx + cam[0][z], y + dy + cam[1][z], w, h, fl, p, pr, px), []).append((n, i))
        near = sorted((abs(k[0] - t['p'][0]) + abs(k[1] - t['p'][1]) + (0 if k[7] == t['p'][7] else 2) + (k[4] != t['p'][4]), a, k)
                      for a, t in enumerate(live) for k in seen
                      if k[2:4] == t['p'][2:4] and k[5:7] == t['p'][5:7] and max(abs(k[0] - t['p'][0]), abs(k[1] - t['p'][1])) <= 8)
        got, used, after = {}, set(), []
        for _, a, k in near:
            if a not in got and k not in used:
                got[a] = k
                used.add(k)
        for a, t in enumerate(live):
            if a in got:
                t['p'] = got[a]
                t['way'].append(got[a])
                t['oam'].append(seen[got[a]])
                after.append(t)
        for k in seen:
            if k not in used:
                t = dict(start=z, p=k, way=[k], oam=[seen[k]])
                tracks.append(t)
                after.append(t)
        live = after
    n, at = len(tracks), defaultdict(list)
    before = [[0] * n for _ in range(n)]
    for a, t in enumerate(tracks):
        for q in range(0, len(t['oam']), 4):
            for r, i in t['oam'][q]:
                at[t['start'] + q, r].append((i, a))
    for v in at.values():
        v.sort()
        for x in range(len(v)):
            for y in range(x + 1, len(v)):
                before[v[x][1]][v[y][1]] += 1
    order = sorted(range(n), key=lambda a: (-sum(before[a][b] > before[b][a] for b in range(n)), a))
    return [tracks[a] for a in order]


def pieces(track, cams, both):
    """its way in even pieces, seen from the layer that makes the fewest of it"""
    best, s, way = None, track['start'], track['way']
    for c in (0, 1) if both else (0,):
        xy = [[k[j] - cams[0][j][s + q] + cams[c][j][s + q] for q, k in enumerate(way)] for j in (0, 1)]
        seg, q = [], 0
        while q < len(way):
            m = 1
            while q + m < len(way) and (way[q + m][7], way[q + m][4]) == (way[q][7], way[q][4]):
                m += 1
            e = 0
            while e < m:
                (nx, fx, vx), (ny, fy, vy) = piece(xy[0][q + e:q + m]), piece(xy[1][q + e:q + m])
                k = min(nx, ny)
                seg.append((k, way[q + e][7], way[q + e][4], xy[0][q + e] * 256 + fx, xy[1][q + e] * 256 + fy, vx, vy))
                e += k
            q += m
        if best is None or len(seg) < len(best[1]):
            best = (c, seg)
    return best


def blend(p, full):
    """p is the colours `full` some way to black or white -> which (0, 1), n / 32"""
    best = None
    for t in (0, 31):
        d = (t - full).reshape(-1).astype(float)
        if d.any():
            k = ((p - full).reshape(-1) * d).sum() / (d * d).sum()
            e = np.abs(p - (full + (t - full) * k)).mean()
            if best is None or e < best[0] - 1e-9:
                best = (e, t // 31, k)
    assert best[0] < 1.5, best
    return best[1], int(round(min(1, max(0, best[2])) * 32))


def main():
    g = open(ROM, 'rb').read()
    rom, u32 = gba_field.Rom(g), lambda a: struct.unpack_from('<I', g, a)[0]
    with ProcessPoolExecutor(5) as ex:
        runs = dict(enumerate(ex.map(record, range(5))))
    plain = runs[4]
    banks = {}
    for name, a, n in (('spr', 0x0CD104, 18), ('moon', 0x0CE00C, 10), ('cloud', 0x0CE084, 10)):
        for i in range(n):
            gfx, pal = u32(a + 12 * i) - 0x8000000, u32(a + 12 * i + 4) - 0x8000000
            banks[name, i] = (bytes(lz77(g, gfx))[8:], rgb(g[pal + 8:pal + 8 + 2 * u32(pal + 4)]))
    parts = []
    for (s, kind, idx), (t, _, _) in zip(PARTS, PARTS[1:]):
        fr = range(s, t)
        cams = [[unwrap([u16(plain[f][0], r + q) & 511 for f in fr]) for q in (0, 2)] for r in (0x1C, 0x18)]
        if kind == 'page':
            cams = [[[0] * len(fr)] * 2] * 2
        out = dict(kind=kind, index=idx, frames=t - s)
        colours = {f: rgb(plain[f][2]) for f in fr}
        if kind == 'page':
            ref = [rgb(g[p + 8:p + 8 + n]) for p, n in ((u32(0x0CDF1C + 12 * idx + 4) - 0x8000000, 192),
                                                        (u32(0x0CDF94 + 12 * idx + 4) - 0x8000000, 32))]
            sel, ref = [*range(128, 224), *range(16)], np.concatenate(ref)
        else:
            out['map'] = struct.unpack_from('<3i', g, u32(SCENES + 4 * idx) - 0x8000000)[2]
            pal = gba_field.load_tileset(rom, gba_field.load_map(rom, out['map'])['ts'])[0]
            on = [r for r in range(1, 8) if any(pal[r])]
            sel, ref = [q for r in on for q in range(16 * r, 16 * r + 16)], np.concatenate([rgb(struct.pack('<16H', *pal[r])) for r in on])
        tracks = follow({4: plain} if kind == 'page' else {n: runs[n] for n in range(4)}, fr, kind, cams[0])
        whole = {}                                      # row of the sprites' colours -> as in the ROM
        for k in tracks:
            r = k['p'][5]
            for b, _ in Counter(colours[f][256 + 16 * r:272 + 16 * r].tobytes() for f in fr if f >= s + k['start']).most_common(40):
                z = np.frombuffer(b, int).reshape(16, 3)
                if r not in whole and any((q[16 * j:16 * j + 16] == z).all() for _, q in banks.values() for j in range(len(q) // 16)):
                    whole[r] = z
        last, out['fade'] = None, []
        for z, f in enumerate(fr):
            a = blend(colours[f][sel], ref)
            b = blend(np.concatenate([colours[f][256 + 16 * r:272 + 16 * r] for r in whole]), np.concatenate(list(whole.values()))) if whole else a
            v = (a if a[1] else (0, 0)) + (b if b[1] else (0, 0))
            if v != last:
                out['fade'].append([z, *v])
                last = v
        if kind == 'page':
            out['text'] = []
            for z, f in enumerate(fr):
                k = min(16, plain[f][0][0x52] & 31) if u16(plain[f][0], 0x50) == 0x3E41 else 0
                if not out['text'] or out['text'][-1][1] != k:
                    out['text'].append([z, k])
        else:
            out['at'] = [[c[0][0], c[1][0]] for c in cams]
            out['cam'] = []
            for c in cams:
                q = []
                for d in zip(*(np.diff([v[0]] + v).tolist() for v in c)):
                    if q and q[-1][1:] == list(d):
                        q[-1][0] += 1
                    else:
                        q.append([1, *d])
                out['cam'].append(q)

        def place(px, row):
            for (name, i), (z, q) in banks.items():
                j = z.find(px)
                while j >= 0 and j % 32:
                    j = z.find(px, j + 1)
                for r in range(len(q) // 16) if j >= 0 else ():
                    if (q[16 * r:16 * r + 16] == whole[row]).all():
                        return name, i, r, j // 32
            raise SystemExit('a picture that is not in the ROM')
        out['tracks'], known = [], {}
        for k in tracks:
            cam, seg = pieces(k, cams, cams[0] != cams[1])
            row, way, bank = k['p'][5], [], None
            for n, px, fl, x, y, vx, vy in seg:
                w = known.get((px, row)) or known.setdefault((px, row), place(px, row))
                assert bank in (None, w[:3])
                bank = w[:3]
                way += [n, w[3], fl, x, y, vx, vy]
            out['tracks'].append([k['start'], cam, k['p'][2], k['p'][3], k['p'][6], *bank, way])
        parts.append(out)
        print('%5d %s %d: %d frames, %d sprites, %d pieces' % (
            s - START, kind, idx, t - s, len(tracks), sum(len(k[8]) // 7 for k in out['tracks'])), flush=True)
    small = lambda v: json.dumps(v, separators=(',', ':'))      # noqa: E731
    text = []
    for p in parts:
        head = {k: v for k, v in p.items() if k != 'tracks'}
        text.append(small(head)[:-1] + ',"tracks":[\n' + ',\n'.join(map(small, p['tracks'])) + ']}')
    with open('tools/gba_intro.json', 'w') as f:
        f.write('{"about": "Advance\'s opening film, measured (tools/dev/intro_record.py): see tools/gba_intro.py",\n'
                '"sounds": %s,\n"parts": [\n%s\n]}\n' % (json.dumps(SOUNDS), ',\n'.join(text)))


if __name__ == '__main__':
    main()
