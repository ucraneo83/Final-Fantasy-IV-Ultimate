"""Advance's opening film, for the SNES: at power-on "Square Enix presents", then
ten pages of text over a sea of clouds and eleven scenes on the game's own maps,
three minutes; again whenever the title is left alone.

  python3 -I tools/gba_intro.py <gba rom> <outdir>  -> intro9.asm, intro9_*.bin

tools/gba_intro.json says where everything is and when (measured on Advance by
tools/dev/intro_record.py: positions, times, fades; world pixels). The pictures,
maps, colours and the text come from the user's own ROM, here:
  scenes   0x0CD33C  (the map of each: tools/gba_field.py's maps and tile sets)
  sprites  0x0CD104  (graphics, colours, cells) x 18
  pages    0x0CDF1C gradient, 0x0CDF94 cloud plane, 0x0CE00C moon, 0x0CE084 clouds
           (colours, graphics, map or cells; x 10); texts 0x0CDEF4

ex/intro9.asm plays it. A page is mode 1 down to the horizon (BG2 the gradient,
BG1 the small clouds, sprites the moon and the text) and mode 7 below it (the
plane, in Advance's perspective: scale 10100 / (line - 41.5), height 164). A scene
is two layers of 64 x 64 cells and sprites. The SNES shows 256 x 224 of what
Advance shows 240 x 160 of: 8 pixels more on each side, 32 above and below.
Every part begins and ends black, there its graphics are sent.
"""
import json
import os
import struct
import sys
from collections import Counter

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gba_field  # noqa: E402
import gba_font  # noqa: E402
import gba_text  # noqa: E402
from gba_lz import lz77  # noqa: E402

SCENES, SPRITES, GRADIENT, PLANE, MOON, CLOUDS = 0x0CD33C, 0x0CD104, 0x0CDF1C, 0x0CDF94, 0x0CE00C, 0x0CE084
TEXTS, TITLE_PAL, TITLE_GFX, TITLE_MAP = 0x0CDEF4, 0x232F74, 0x232F9C, 0x2332F0
LEFT, TOP = 8, 32                       # what the SNES shows more
HORIZON = 76                            # Advance's first line of the plane
MID = 150                               # the line the plane's stretching goes from
# tile set -> what is round the map: its corner's cell, this cell, the nearest one (else nothing)
OUTSIDE = {1: "corner", 2: "corner", 17: 1, 14: "edge", 33: "edge"}
NEWLINE, NEXT = 0x156, 0x16C
SONG = 0x01
TEXT_ROW = 7                            # the sprites' colours for the text
# Advance's sounds -> the SNES's: 26 and 57 are the same, 210-218 were made for this film: the ones
# nearest to them (their spectra compared, each played alone on Advance); the ships' engines go on
# until 0. 139 and 140 are Advance's own (tools/gba_film_sounds.py)
SOUNDS = {0: 0, 26: 26, 57: 57, 210: 139, 213: 27, 214: 140, 215: 69, 216: 71, 218: 81}
BANKS, BANK_SIZE = 23, 0x8000
# the plane is hazy towards the horizon: bands of lines from line 75 (heights: 0x0CDEB4), in each
# every colour this much of the way to the plane's brightest one (measured)
HAZE = ((4, .955), (3, .87), (3, .80), (3, .72), (4, .66), (4, .56), (5, .50), (5, .425), (6, .36), (6, .29),
        (7, .205), (7, .115), (8, .03))
HAZE_LINES = 72                         # .. sent line by line: three HDMA channels, a colour each


def rgb(b):
    v = np.frombuffer(bytes(b), "<u2").astype(int)
    return np.stack([v & 31, v >> 5 & 31, v >> 10 & 31], -1)


def words(c):
    c = np.asarray(c).astype(int)
    return (c[:, 0] | c[:, 1] << 5 | c[:, 2] << 10).astype("<u2").tobytes()


def fade(c, to, n):
    """colours n / 32 of the way to black (0) or white (1)"""
    return np.rint(c + (31 * to - c) * n / 32).astype(int)


def planar(px):
    return gba_field.snes_4bpp([[int(v) for v in r] for r in px])


def cells4(b):
    """GBA 4bpp tiles -> n x 8 x 8"""
    a = np.frombuffer(bytes(b), np.uint8)
    a = a[:len(a) // 32 * 32].reshape(-1, 32)
    return np.stack([a & 15, a >> 4], -1).reshape(-1, 8, 8)


class Film:
    def __init__(self, g):
        self.g, self.rom = g, gba_field.Rom(g)
        self.u32 = lambda a: struct.unpack_from("<I", g, a)[0]
        self.banks, self.used, self.blobs = [[] for _ in range(BANKS)], [0] * BANKS, {}
        self.cache = {}

    # --- the ROM's resources
    def three(self, table, i):
        return [self.u32(table + 12 * i + 4 * k) - 0x8000000 for k in range(3)]

    def pal(self, a):
        return rgb(self.g[a + 8:a + 8 + 2 * self.u32(a + 4)])

    def lz(self, a, head):
        if a not in self.cache:
            self.cache[a] = bytes(lz77(self.g, a))[head:]
        return self.cache[a]

    def sprite(self, kind, i):
        gfx, pal, _ = self.three({"spr": SPRITES, "moon": MOON, "cloud": CLOUDS}[kind], i)
        return cells4(self.lz(gfx, 8)), self.pal(pal)

    # --- what goes to the ROM
    def blob(self, data, same_bank=False):
        """data in a bank of its own segment; -> its label"""
        if data in self.blobs:
            return self.blobs[data]
        for b in range(BANKS):
            if self.used[b] + len(data) <= BANK_SIZE:
                break
        else:
            raise SystemExit("gba_intro: no room")
        name = "I9_%d" % len(self.blobs)
        self.banks[b].append((name, data))
        self.used[b] += len(data)
        self.blobs[data] = name
        return name


class Sprites:
    """a part's sprite tiles: 16 x 16 and 8 x 8 blocks in two tables of 16 x 16 tiles"""

    def __init__(self):
        self.vram = [None] * 512
        self.big, self.small = {}, {}
        self.pics, self.lists = {}, []

    def _big(self, px):
        k = px.tobytes()
        if k not in self.big:
            t = next(t for t in range(0, 512, 2) if not t >> 4 & 1 and all(
                self.vram[t + d] is None for d in (0, 1, 16, 17)))
            for d, (y, x) in ((0, (0, 0)), (1, (0, 8)), (16, (8, 0)), (17, (8, 8))):
                self.vram[t + d] = planar(px[y:y + 8, x:x + 8])
            self.big[k] = t
        return self.big[k]

    def _small(self, px):
        k = px.tobytes()
        if k not in self.small:
            t = next(t for t in range(512) if self.vram[t] is None)
            self.vram[t] = planar(px)
            self.small[k] = t
        return self.small[k]

    def picture(self, px, flips=0):
        """px (whole cells) -> number of its list of sprites (dx, dy, tile, flags)"""
        k = (px.shape, px.tobytes(), flips)
        if k in self.pics:
            return self.pics[k]
        h, w = px.shape
        out, done = [], np.zeros((h // 8, w // 8), bool)
        for y in range(0, h, 8):
            for x in range(0, w, 8):
                if done[y // 8, x // 8] or not px[y:y + 8, x:x + 8].any():
                    continue
                b = px[y:y + 16, x:x + 16]
                if b.shape == (16, 16) and not done[y // 8:y // 8 + 2, x // 8:x // 8 + 2].any() and sum(
                        bool(b[j:j + 8, i:i + 8].any()) for j in (0, 8) for i in (0, 8)) > 1:
                    t, n = self._big(b), 16
                    done[y // 8:y // 8 + 2, x // 8:x // 8 + 2] = True
                else:
                    t, n = self._small(b[:8, :8]), 8
                    done[y // 8, x // 8] = True
                dx = w - n - x if flips & 1 else x
                dy = h - n - y if flips & 2 else y
                assert dx < 128 and dy < 128
                out.append((dx, dy, t & 255, t >> 8 | (n == 16) << 1 | (flips & 1) << 6 | (flips >> 1 & 1) << 7))
        self.lists.append(out)
        self.pics[k] = len(self.lists) - 1
        return self.pics[k]

    def data(self):
        n = max((i for i, v in enumerate(self.vram) if v), default=-1) + 1
        return b"".join(v or bytes(32) for v in self.vram[:n])


def byt(b):
    return ["        .byte   " + ",".join("$%02x" % v for v in b[i:i + 24]) for i in range(0, len(b), 24)]


def tracks_of(film, part, spr, rows, prio3):
    """the sprites' tracks -> [(start, camera, attributes, [(n, picture, x, y, vx, vy)])]"""
    out = []
    for start, cam, w, h, prio, kind, bank, row, seg in part["tracks"]:
        if part["kind"] == "page" and kind == "cloud":
            continue                                    # (BG1)
        cells, pal = film.sprite(kind, bank)
        r = rows.setdefault((kind, bank, row), len(rows))
        L = []
        for i in range(0, len(seg), 7):
            n, tile, flips, x, y, vx, vy = seg[i:i + 7]
            c = cells[tile:tile + w * h]
            if len(c) < w * h:
                c = np.concatenate([c, np.zeros((w * h - len(c), 8, 8), np.uint8)])
            px = c.reshape(h, w, 8, 8).swapaxes(1, 2).reshape(8 * h, 8 * w)
            L.append((n, spr.picture(px, flips), x, y, vx, vy))
        cam = 1 if part["kind"] == "page" else cam       # (the first one is the small clouds')
        out.append((start, cam, r << 1 | (0x30 if prio in prio3 else 0x20), L))
    return out


def scene(film, part, spr, dma, rows):
    """the two layers -> colours of the BG rows, animations"""
    rom, g = film.rom, film.g
    m = gba_field.load_map(rom, part["map"])
    pal, gfx, meta = gba_field.load_tileset(rom, m["ts"])
    tiles, out = cells4(gfx), {bytes(32): 0}
    order = [bytes(32)]
    ext = []
    for (x, y), runs in zip(part["at"], part["cam"]):
        X, Y = [x], [y]
        for n, dx, dy in runs:
            X.append(X[-1] + n * dx)
            Y.append(Y[-1] + n * dy)
        ext.append(((min(X) - LEFT) // 8, (max(X) - LEFT + 255) // 8, (min(Y) - TOP) // 8, (max(Y) - TOP + 224) // 8))
    # the cells seen, per layer (0 the lower one: the second camera)
    seen = {}
    for n, (x0, x1, y0, y1) in ((1, ext[0]), (0, ext[1])):
        turn = 64 if x0 >= 32 else 0                    # (Advance's scroll is modulo 512: left of the map)
        assert x1 - x0 < 64 and y1 - y0 < 64, (part["map"], ext)
        if not m["flags"] >> n & 1:
            continue
        L = m["layers"][n]
        for cy in range(y0, y1 + 1):
            for cx in range(x0, x1 + 1):
                x, y = (cx - turn) // 2, cy // 2
                if 0 <= x < m["w"] and 0 <= y < m["h"]:
                    c = L[y][x]
                elif OUTSIDE.get(m["ts"]) == "corner":
                    c = L[0][0]
                elif OUTSIDE.get(m["ts"]) == "edge":
                    c = L[min(max(y, 0), m["h"] - 1)][min(max(x, 0), m["w"] - 1)]
                elif m["ts"] in OUTSIDE and n == 0:
                    c = OUTSIDE[m["ts"]]
                else:
                    continue
                e = meta[c][(cy & 1) * 2 + (cx & 1)]
                t = (e & 0x3FF) - 0x200
                if e & 0x3FF and 0 <= t < len(tiles):
                    seen[n, cx & 63, cy & 63] = e
    # animated tiles first, a run for each group
    groups, number = [], {}
    used = {(e & 0x3FF) for e in seen.values()}
    for frames in gba_field.load_anims(rom, m["ts"]):
        dst = sorted({d + k for tr, _ in frames for n, _, _, d in tr for k in range(n)} & used)
        if not dst:
            continue
        pics = []
        for tr, dur in frames:
            src = {d + k: (res, s + k) for n, res, s, d in tr for k in range(n)}
            pics.append((dur, [cells4(g[rom.res(src[d][0]) + 32 * src[d][1]:][:32])[0] for d in dst]))
        assert len({d for d, _ in pics}) == 1
        at = len(order)
        for d, px in zip(dst, pics[0][1]):
            number[d] = len(order)
            order.append(planar(px))
        groups.append((pics[0][0], 16 * at, [b"".join(map(planar, p)) for _, p in pics]))
    maps = np.zeros((2, 64, 64), int)
    for (n, cx, cy), e in seen.items():
        t = e & 0x3FF
        if t not in number:
            b = planar(tiles[t - 0x200])
            if b not in out:
                out[b] = len(order)
                order.append(b)
            number[t] = out[b]
        maps[n, cy, cx] = number[t] | (e >> 12 & 7) << 10 | (n and 0x2000) | (e >> 10 & 1) << 14 | (e >> 11 & 1) << 15
    assert len(order) <= 1024, len(order)
    dma.append((0x0000, b"".join(order)))
    for n, at in ((1, 0x4000), (0, 0x5000)):
        q = maps[n]
        for k, (y, x) in enumerate(((0, 0), (0, 32), (32, 0), (32, 32))):       # (the maps are cleared before)
            v = q[y:y + 32, x:x + 32]
            r = np.nonzero(v.any(1))[0]
            if len(r):
                dma.append((at + 0x400 * k + 32 * int(r[0]), v[r[0]:r[-1] + 1].astype("<u2").tobytes()))
    c = np.zeros((128, 3), int)
    for r in range(1, 8):
        c[16 * r:16 * r + 16] = rgb(struct.pack("<16H", *pal[r]))
        c[16 * r] = 0
    return c, groups


def line_px(film, font, codes):
    """a line of the dialogue font -> 16 rows (1 ink, 2 shadow)"""
    while font[codes[-1]][0] and not any(map(any, font[codes[-1]][1])):
        codes.pop()
    w = sum(font[c][0] for c in codes)
    px, x = np.zeros((16, (w + 15) // 8 * 8), np.uint8), 0
    for c in codes:
        cw, rows = font[c]
        for y, r in enumerate(rows[:16]):
            for i, v in enumerate(r):
                if v:
                    px[y, x + i] = v
        x += cw
    return w, px


def texts(film, i, font, ptrs):
    """page i -> texts, each a list of (x, y, pixels, colours by pixel value - 1)"""
    if i == 0:                                          # a picture
        gfx, m = cells4(film.lz(TITLE_GFX, 8)), film.lz(TITLE_MAP, 0)
        pal = film.pal(TITLE_PAL)
        cells = np.frombuffer(m[-2048:], "<u2").reshape(32, 32)
        px = np.zeros((256, 256), np.uint8)
        for cy in range(32):
            for cx in range(32):
                e = int(cells[cy, cx])
                d = gfx[e & 0x3FF] if e & 0x3FF < len(gfx) else np.zeros((8, 8), np.uint8)
                d = d[:, ::-1] if e & 0x400 else d
                px[8 * cy:8 * cy + 8, 8 * cx:8 * cx + 8] = d[::-1] if e & 0x800 else d
        ys = np.nonzero(px.any(1))[0]
        cut = next(y for y in range(ys[0], ys[-1]) if not px[y].any())
        out = []
        for a, b in ((ys[0], cut), (next(y for y in range(cut, 256) if px[y].any()), ys[-1] + 1)):
            xs = np.nonzero(px[a:b].any(0))[0]
            q = px[a:b, xs[0]:xs[-1] + 1]
            q = np.pad(q, ((0, -q.shape[0] % 8), (0, -q.shape[1] % 8)))
            vals = sorted(set(q.flat) - {0})
            z = np.zeros_like(q)
            for n, v in enumerate(vals):
                z[q == v] = n + 1
            out.append((int(xs[0]), int(a) - 8, z, [pal[v] for v in vals]))         # (its scroll)
        return [out]
    codes, all_, line = list(gba_text.codes(film.g, ptrs[film.u32(TEXTS + 4 * i)])), [], []
    pages = [[]]
    for c in codes + [NEWLINE]:
        if c in (NEWLINE, NEXT):
            if line:
                pages[-1].append(line)
            line = []
            if c == NEXT:
                pages.append([])
        else:
            line.append(c)
    for p in pages:
        out = []
        for n, line in enumerate(p):
            w, px = line_px(film, font, line)
            out.append((120 - w // 2, 70 + 20 * n - 10 * (len(p) - 1), px, [np.array([31] * 3), np.array([0] * 3)]))
        all_.append(out)
    return all_


def plane(film):
    """the cloud plane as mode 7 has it: map in the low bytes, pixels in the high ones"""
    gfx, _, mp = film.three(PLANE, 0)
    px, m = film.lz(gfx, 8), film.lz(mp, 12)
    assert len(px) == 256 * 64 and len(m) == 1024, (len(px), len(m))
    m = np.frombuffer(m, np.uint8).reshape(32, 32)
    out = np.zeros((16384, 2), np.uint8)
    out[:, 0] = np.tile(m, (4, 4)).reshape(-1)
    out[:, 1] = (np.frombuffer(px, np.uint8) & 15) + 112
    return out.tobytes()


def stretch():
    """HDMA tables: M7A and M7D for the lines from the horizon down"""
    a, d = [], []
    height, scale = 164, lambda line: 10100 / (line - 41.5)
    for line in range(HORIZON, 160 + TOP):
        pa = scale(line)
        a.append(int(round(pa)))
        u = line - MID
        f = -height * (pa - scale(MID)) / 256           # pixels of the plane from line MID's
        d.append(int(round(256 * f / u)) if u else int(round(256 * height * (scale(MID) - scale(MID + 1)) / 256)))
    head = bytes([HORIZON + TOP, 0, 0])
    out = []
    for v in (a, d):
        t = head
        for i in range(0, len(v), 127):
            q = v[i:i + 127]
            t += bytes([0x80 | len(q)]) + struct.pack("<%dH" % len(q), *q)
        out.append(t + b"\0")
    return out


def haze(line):
    """how much of it there is on one of Advance's lines (between the bands' middles, evenly)"""
    at, xs, ks = 75, [], []
    for n, k in HAZE:
        xs.append(at + (n - 1) / 2)
        ks.append(k)
        at += n
    return float(np.interp(line, xs + [at + 4], ks + [0]))


def hazy(c, to, n):
    """the plane's 16 colours, n / 32 of the way to white -> those at the horizon, the three HDMA
    tables (each line three of the 15 colours are brought to where they should be there)"""
    def at(line, j):
        return fade(np.rint(c[j] + (c[15] - c[j]) * haze(line)), to, n)
    first = np.array([c[0]] + [at(HORIZON, j) for j in range(1, 16)])
    out = b""
    for ch in range(3):
        d = bytes([HORIZON + TOP, 113, 113]) + words([first[1]]) + bytes([0x80 | HAZE_LINES])
        for i in range(HAZE_LINES):
            j = 1 + (3 * i + ch) % 15
            d += bytes([112 + j] * 2) + words([at(HORIZON + i + 2, j)])
        out += d + b"\0"
    return first, out


def page(film, part, spr, dma, rows, font, ptrs):
    i = part["index"]
    gfx, pal, mp = film.three(GRADIENT, i)
    c = np.zeros((128, 3), int)
    grad = film.pal(pal)
    c[16:16 + len(grad)] = grad
    c[112:128] = film.pal(film.three(PLANE, i)[1])[:16]
    cells, m = cells4(film.lz(gfx, 8)), np.frombuffer(film.lz(mp, 0)[-4096:], "<u2").reshape(32, 64)
    order = [bytes(32)]

    def tile(px):
        b = planar(px)
        if b not in order:
            order.append(b)
        return order.index(b)
    bg2 = np.zeros((32, 32), int)
    first = cells[int(m[0, 0]) & 0x3FF]
    for y in range(32):
        if y < TOP // 8:                                # above Advance's screen: its first line
            e, d = int(m[0, 0]), np.repeat(first[:1], 8, 0)
        else:
            e = int(m[y - TOP // 8, 0])
            d = cells[e & 0x3FF]
            d = d[::-1] if e & 0x800 else d
        bg2[y] = tile(d) | ((e >> 12 & 7) + 1) << 10
    # the small clouds, all at one speed: a layer
    _, cp = film.sprite("cloud", i)
    layer = np.zeros((32, 512), np.uint8)
    T = [t for t in part["tracks"] if t[5] == "cloud"]
    lead = max(T, key=lambda t: (-t[0], sum(t[8][::7])))
    assert lead[0] == 0

    def run(t):                                         # x at each frame
        out = []
        for k in range(0, len(t[8]), 7):
            n, _, _, x, _, vx, _ = t[8][k:k + 7]
            out += [(x + vx * j) >> 8 for j in range(n)]
        return out
    way = run(lead)
    if len(way) < part["frames"]:
        other = max(T, key=lambda t: (t[0] + len(run(t)), len(run(t))))
        q = run(other)
        if other[0] + len(q) > len(way):
            d = way[-1] - q[len(way) - 1 - other[0]]
            way += [v + d for v in q[len(way) - other[0]:]]
        way += [way[-1]] * (part["frames"] - len(way))
    base = way[0]
    cells_, _ = film.sprite("cloud", i)
    y0 = 56
    for start, _, w, h, _, _, _, _, seg in T:
        x = (seg[3] >> 8) - (way[min(start, len(way) - 1)] - base)
        px = cells_[seg[1]:seg[1] + w * h].reshape(h, w, 8, 8).swapaxes(1, 2).reshape(8 * h, 8 * w)
        y = (seg[4] >> 8) - y0
        for r in range(8 * h):
            for k in range(8 * w):
                if px[r, k] and 0 <= y + r < 32:
                    layer[y + r, (x + k + LEFT) % 512] = px[r, k]
    bg1 = np.zeros((32, 64), int)
    for cy in range(4):
        for cx in range(64):
            px = layer[8 * cy:8 * cy + 8, 8 * cx:8 * cx + 8]
            if px.any():
                bg1[(y0 + TOP) // 8 + cy, cx] = tile(px) | 0x2000
    c[1:16] = cp[1:16]
    assert len(order) <= 256, len(order)
    dma += [(0x5000, b"".join(order)), (0x4400, bg2.astype("<u2").tobytes()),
            (0x4800, bg1[:, :32].astype("<u2").tobytes() + bg1[:, 32:].astype("<u2").tobytes())]
    # .. its way, as the first camera
    cam = []
    for a, b in zip([base] + way, way):
        if cam and cam[-1][1] == a - b:
            cam[-1][0] += 1
        else:
            cam.append([1, a - b, 0])
    # the text: a row of colours, a piece of the sprites
    tr, on, colours = [], None, []
    spans = []
    for f, k in part["text"]:
        if k and on is None:
            on = f
        if not k and on is not None:
            spans.append((on, f))
            on = None
    pages = texts(film, i, font, ptrs)
    assert len(pages) == len(spans), (i, len(pages), spans)
    hist = np.bincount(np.frombuffer(film.lz(film.three(PLANE, i)[0], 8), np.uint8) & 15, minlength=16)
    for (a, b), lines in zip(spans, pages):
        col, n = [], 1
        for x, y, px, cs in lines:
            mid = y + 8
            if mid < HORIZON:                           # what is behind it, for its fades
                e = int(m[mid // 8, 0])
                back = grad[16 * (e >> 12 & 7) + int(cells[e & 0x3FF][mid % 8, 0])]
            else:
                back = (c[112:128] * hist[:, None]).sum(0) / hist.sum()
                back = back + (c[127] - back) * haze(mid)
            q = np.where(px > 0, px + n - 1, 0).astype(np.uint8)
            w16 = np.pad(q, ((0, 0), (0, -q.shape[1] % 112)))
            for x0 in range(0, w16.shape[1], 112):
                s = w16[:, x0:x0 + 112]
                if s.any():
                    k = spr.picture(s)
                    tr.append((a, 0, None, [(min(255, b - f), k, (x + x0) << 8, y << 8, 0, 0) for f in range(a, b, 255)]))
            for v in cs:
                col.append((n, v, back))
                n += 1
        colours.append((a, b, col))
    return c, cam, tr, colours


def main():
    g, out = open(sys.argv[1], "rb").read(), sys.argv[2]
    assert g[0xAC:0xB0] == b"BZ4E", "not FF4 Advance (USA)"
    film = Film(g)
    doc = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "gba_intro.json")))
    _, font = gba_font.read_font(g, gba_font.FONTS["font_dlg"])
    ptrs = gba_text.strings(g)
    sea = film.blob(plane(film))
    heads, body, clock = [], [], 0
    for n, part in enumerate(doc["parts"]):
        spr, dma, rows, is_page = Sprites(), [], {}, part["kind"] == "page"
        if is_page:
            bg, cam, tr, colours = page(film, part, spr, dma, rows, font, ptrs)
            groups, cams, at = [], [cam, []], [[0, 0], [0, 0]]
            tr = [(s, 1, None, L) for s, _, _, L in tr]
        else:
            bg, groups = scene(film, part, spr, dma, rows)
            cams, at, tr, colours = part["cam"], part["at"], [], []
        tr += tracks_of(film, part, spr, rows, {0} if not is_page else ())
        text_row = TEXT_ROW
        tr = [(s, k, text_row << 1 | 0x30 if a is None else a, L) for s, k, a, L in tr]
        assert len(tr) <= 32 and len(rows) <= (7 if colours else 8) and len(spr.lists) < 255, (len(tr), len(rows))
        obj = np.zeros((128, 3), int)
        for (kind, bank, row), r in rows.items():
            obj[16 * r:16 * r + 16] = film.sprite(kind, bank)[1][16 * row:16 * row + 16]
            obj[16 * r] = 0
        dma.append((0x6000, spr.data()))
        L = ["Intro9_%d:" % n, "        .byte   %d" % is_page, "        .word   %d" % part["frames"],
             "        .word   " + ",".join("$%04x" % (v & 0xFFFF) for a in at for v in a)]
        lab = lambda s: "I9P%d_%s" % (n, s)             # noqa: E731
        L.append("        .word   " + ",".join(".loword(%s)" % lab(s) for s in ("dma", "fade", "trk", "cam0", "cam1", "pic", "anm")))
        L.append(lab("dma") + ":")
        for v, d in ([(0, None)] if is_page else []) + dma:
            L.append("        .word   $%04x" % v)
            L.append("        .faraddr %s" % (sea if d is None else film.blob(d)))
            L.append("        .word   %d" % (0x8000 if d is None else len(d)))
        L.append("        .word   $ffff")

        # the colours, frame by frame
        def text_at(f):
            k = 0
            for a, v in part.get("text", ()):
                if a <= f:
                    k = v
            return k

        def with_text(f):
            q = np.zeros((16, 3), int)
            for a, b, col in colours:
                if a <= f < b or (a == colours[0][0] and f < a):
                    for i, v, back in col:
                        q[i] = np.rint(back + (v - back) * text_at(f) / 16).astype(int)
            return q
        L.append(lab("fade") + ":")
        frames = {f: (tb, kb, to, ko) for f, tb, kb, to, ko in part["fade"]}
        steps, rowlabels, last, mists = [], {}, (None, None), {}
        state = None
        for f in sorted(set(frames) | {a for a, _ in part.get("text", ())}):
            state = frames.get(f, state)
            tb, kb, to, ko = state
            plain = (not tb or not kb) and (not to or not ko) and abs(kb - ko) <= 2
            light = 15 - int(round(max(kb, ko) * 15 / 32)) if plain else 15
            if plain:
                a, b = bg, obj.copy()
            else:
                a, b = fade(bg, tb, kb), fade(obj, to, ko)
            tx = with_text(f)
            if colours:
                b[16 * text_row:16 * text_row + 16] = tx if plain else fade(tx, to, ko)
            a[0] = 31 * tb * kb // 32 if not plain else 0
            mist = "0"
            if is_page:
                n2 = 0 if plain else kb // 2 * 2
                if n2 not in mists:
                    mists[n2] = hazy(bg[112:128], 1, n2)
                a = a.copy()
                a[113:128] = fade(np.rint(bg[113:128] + (bg[127] - bg[113:128]) * haze(HORIZON)), 0 if plain else tb, 0 if plain else kb)
                mist = film.blob(mists[n2][1])
            whole = words(np.concatenate([a, b]))
            less = whole[:256 + 32 * text_row] + whole[256 + 32 * text_row + 32:]
            if last[0] == less and light and colours:
                key = whole[256 + 32 * text_row:256 + 32 * text_row + 32]
                steps.append((f, light, 2, rowlabels.setdefault(key, lab("tx%d" % len(rowlabels))), mist))
            elif last[1] == whole:
                steps.append((f, light, 0, "0", mist))
            else:
                steps.append((f, light, 1, film.blob(whole), mist))
            last = (less, whole)
        for i in range(1, len(steps) - 1):          # a 2 / 32 for one frame would be a whole step of the
            (_, before, *_), (f, light, *q), (g2, after, *_) = steps[i - 1:i + 2]    # SNES's light: a flicker
            if light < min(before, after) and g2 == f + 1:
                steps[i] = (f, min(before, after), *q)
        for f, light, mode, src, mist in steps:
            L += ["        .word   %d" % f, "        .byte   %d,%d" % (light, mode), "        .faraddr %s,%s" % (src, mist)]
        L.append("        .word   $ffff")
        for b, name in rowlabels.items():
            L += [name + ":"] + byt(b)
        # who moves where
        L.append(lab("trk") + ":")
        for k, (s, cam_, a, _) in enumerate(tr):
            L += ["        .word   $%04x,.loword(%s)" % (s | cam_ << 15, lab("s%d" % k)), "        .byte   $%02x" % a]
        L.append("        .word   $ffff")
        for k, (_, _, _, seg) in enumerate(tr):
            L.append(lab("s%d" % k) + ":")
            for m, p, x, y, vx, vy in seg:
                L += byt(struct.pack("<BB", m, p) + (x & 0xFFFFFF).to_bytes(3, "little") + (y & 0xFFFFFF).to_bytes(3, "little")
                         + struct.pack("<hh", vx, vy))
            L.append("        .byte   0")
        for k in (0, 1):
            L.append(lab("cam%d" % k) + ":")
            for m, dx, dy in cams[k]:
                while m:
                    L += byt(struct.pack("<Bbb", min(m, 255), dx, dy))
                    m -= min(m, 255)
            L.append("        .byte   0")
        L.append(lab("pic") + ":")
        L += ["        .word   .loword(%s)" % lab("p%d" % k) for k in range(len(spr.lists))]
        for k, q in enumerate(spr.lists):
            L += [lab("p%d" % k) + ":"] + byt(b"".join(bytes(e) for e in q) + b"\x80")
        L.append(lab("anm") + ":")
        for dur, at_, pics in groups:
            L += ["        .byte   %d,%d" % (len(pics), dur), "        .word   $%04x,%d" % (at_, len(pics[0]))]
            L += ["        .faraddr %s" % film.blob(p) for p in pics]
        L.append("        .byte   0")
        body.append(L)
        heads.append("Intro9_%d" % n)
        clock += part["frames"]
        print("intro part %d: %s, %d frames, %d tiles, %d sprite tiles, %d tracks, %d colour steps" % (
            n, part["kind"], part["frames"], len(dma[0][1]) // 32, sum(v is not None for v in spr.vram), len(tr), len(steps)))
    L = ["; generated by tools/gba_intro.py from the GBA ROM: do not edit", "", "INTRO9_PARTS = %d" % len(heads),
         "INTRO9_HORIZON = %d" % (HORIZON + TOP), "INTRO9_MID = %d" % (MID + TOP), "INTRO9_SONG = %d" % SONG,
         "INTRO9_TEXTROW = %d" % TEXT_ROW,
         "INTRO9_HAZE = %d" % (5 + 1 + 4 * HAZE_LINES + 1), ""]
    size = 0
    for b, blobs in enumerate(film.banks):
        L.append('.segment "ex_intro%d"' % b)
        data = b"".join(d for _, d in blobs)
        size += len(data)
        open(os.path.join(out, "intro9_%d.bin" % b), "wb").write(data)
        at = 0
        for name, d in blobs:
            L += ['%s:  .incbin "../build/u/intro9_%d.bin", %d, %d' % (name, b, at, len(d))]
            at += len(d)
    # the parts' lists: a bank or two of their own
    room = [0, 0, 0]
    for q in body:
        est = 0
        for s in q:
            s = s.strip()
            est += {".byte": 1, ".word": 2, ".faraddr": 3}.get(s.split()[0], 0) * (s.count(",") + 1) if s.startswith(".") else 0
        b = next(i for i in range(3) if room[i] + est <= BANK_SIZE - 0x100)
        room[b] += est
        L += ['.segment "ex_intro_l%d"' % b] + q
    L += ['.segment "ex_intro"', "Intro9Parts:"] + ["        .faraddr %s" % h for h in heads]
    a, d = stretch()
    L += ["Intro9A:"] + byt(a) + ["Intro9D:"] + byt(d)
    L.append("Intro9Mode:")
    L += byt(bytes([HORIZON + TOP, 0x01, 1, 0x07, 0]))
    L.append("Intro9Snd:")
    for f, s in doc["sounds"]:
        if s in SOUNDS:
            L += ["        .word   %d" % f, "        .byte   %d" % SOUNDS[s]]
    L += ["        .word   $ffff"]
    open(os.path.join(out, "intro9.asm"), "w").write("\n".join(L) + "\n")
    print("intro: %d KB of pictures and colours, lists %s bytes" % (size >> 10, room))


if __name__ == "__main__":
    main()
