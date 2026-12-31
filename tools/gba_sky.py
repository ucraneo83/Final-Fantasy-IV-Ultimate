"""The flights through the solar system in the ending, as on Advance: before
the legend's verse (its native routine $BC) and as the moon departs ($C1).

  python3 -I tools/gba_sky.py <gba rom> <outdir>  -> sky9.asm

Advance turns every body in a plain circle seen from the side (measured frame
by frame, 1675 and 1008 frames, all within 3 dots): across it goes as a sine,
up and down and in size as a cosine; who is bigger stands before the others.
Its hardware scales one picture; the SNES gets a picture for each size, in
steps of 1/32. The moon that leaves is a picture of its own, 90 x 90, on the
layer that scales here too (mode 7).

SkyPics: the pictures, SKY_BIG and more 64 x 64 dots, the others 32 x 32;
SkyVerse, SkyMoon: a record each 2 frames, 6 entries of 4 bytes from the front
to the back: picture, x, y, bit 0 x / bits 1-3 body (0 Earth, 1-4 the moons and
planets, 5 the sun, 7 none). SkyLeave: the leaving moon, 6 bytes a record."""
import math
import os
import re
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gba_lz import lz77  # noqa: E402

SUN, EARTH, MOON = 0x2224C8, 0x22275C, 0x222970                 # pictures (8 bytes before each)
TELE_MOON = 0x204CD0                     # .. and the moon in the telescope of Agart, 16 x 16 (its native $ED)
SUN_PAL, EARTH_PAL, MOON_PAL, GREEN_PAL = 0x2229F4, 0x1EB15C, 0x1EB1E4, 0x222B0C
BIG, BIG_MAP, BIG_PAL = 0x222C2C, 0x223D04, 0x1EB184            # the leaving moon
STARS, STAR_PAL = 0x270B9C, 0x1EABAC
# the sky: cells of 8 x 8 (x, y, tile)
SKY = [(2, 1, 4), (14, 1, 1), (15, 1, 3), (1, 2, 5), (15, 2, 3), (28, 2, 4), (3, 3, 5), (7, 3, 3), (23, 3, 2),
       (1, 5, 3), (19, 6, 2), (19, 7, 4), (25, 7, 1), (11, 8, 4), (22, 8, 4), (17, 9, 3), (4, 10, 5), (20, 10, 3),
       (17, 11, 1), (28, 11, 2), (18, 12, 2), (25, 12, 2), (9, 13, 5), (12, 15, 1), (27, 15, 4), (3, 16, 2),
       (1, 17, 5), (27, 17, 5), (9, 18, 5), (22, 18, 1), (27, 18, 2)]
# the leaving moon: frame, 256 / size, middle on Advance's screen
LEAVE = [(1540, 6553, 123, 56), (1556, 6553, 115, 57), (1572, 5461, 108, 58), (1588, 5461, 99, 59),
         (1604, 3640, 88, 61), (1620, 3120, 78, 62), (1636, 2427, 66, 64), (1652, 1985, 56, 66),
         (1668, 1680, 47, 68), (1684, 1285, 36, 71), (1700, 1092, 28, 73), (1716, 910, 21, 75),
         (1732, 736, 15, 78), (1748, 630, 11, 80), (1764, 512, 9, 83), (1780, 439, 11, 86), (1796, 368, 15, 89),
         (1812, 315, 23, 92), (1828, 269, 36, 95), (1844, 234, 53, 98), (1860, 202, 75, 101), (1876, 175, 103, 104),
         (1892, 153, 138, 107), (1908, 134, 178, 109), (1924, 118, 227, 112), (1940, 104, 283, 115),
         (1956, 92, 350, 118), (1972, 82, 423, 120), (1988, 73, 509, 123), (2004, 65, 610, 125), (2020, 58, 719, 127)]
# where each body is at the first frame of both scenes (degrees before the place nearest to us)
START = dict(planet=90, green=135.2, earth=90, moon=92.2)
STEP = 2                                # frames a record
AT = 8, 32                              # Advance's 240 x 160 in the middle of 256 x 224
BANK = 0x8000


def sky(t, leaving):
    """The bodies at frame t: (size, order, name, x, y), the front ones first."""
    c = lambda p, p0: math.radians(360 * t / p - p0)
    out = []
    for name, r, d, p in (("planet", 127.7, 0.489, 4096 / 3), ("green", 63.9, 0.2445, 1024)):
        th = c(p, START[name])
        s = 1 + d * math.cos(th)
        out.append((s, s, name, 119.8 + r * math.sin(th), 47.8 + 31.7 * s))
    th = c(2048, START["earth"])
    e = 0.892 + 0.654 * math.cos(th)
    ex, ey = 119.5 + 191.3 * math.sin(th), 47.8 + 35.5 * e
    out.append((e, e, "earth", ex, ey))
    for name, turn in (("moon1", 180), ("moon2", 0)):
        if name == "moon2" and leaving:
            continue
        th = c(256, START["moon"] + turn)
        s = e * (1.12 + 0.116 * math.cos(th))
        out.append((s, e + math.cos(th) * 1e-3, name, ex + e * (30 * math.sin(th) - 1.2), ey + e * 3.55 * math.cos(th)))
    out.append((1, 1, "sun", 120, 80))
    return sorted(out, key=lambda b: -b[1])


def scaled(px, w, k, size):
    """A w x w picture at k / 32 in the middle of size x size, as Advance's
    hardware does it (the nearest dot)."""
    out = [[0] * size for _ in range(size)]
    for y in range(size):
        for x in range(size):
            u, v = math.floor((x - size / 2) * 32 / k) + w // 2, math.floor((y - size / 2) * 32 / k) + w // 2
            if 0 <= u < w and 0 <= v < w:
                out[y][x] = px[v][u]
    return out


def picture(tiles, w):
    n = w // 8
    return [[tiles[32 * (y // 8 * n + x // 8) + y % 8 * 4 + x % 8 // 2] >> 4 * (x & 1) & 15 for x in range(w)]
            for y in range(w)]


def planar(px, x0, y0):
    out = bytearray(32)
    for y in range(8):
        for x in range(8):
            v = px[y0 + y][x0 + x]
            for p in range(4):
                out[(p & 2) * 8 + 2 * y + (p & 1)] |= (v >> p & 1) << 7 - x
    return bytes(out)


def tiles4(px):
    return b"".join(planar(px, x, y) for y in range(0, len(px), 8) for x in range(0, len(px), 8))


def main():
    g = open(sys.argv[1], "rb").read()
    assert g[0xAC:0xB0] == b"BZ4E", "not FF4 Advance (USA)"
    verse = open(os.path.join(sys.argv[2], "verse9.asm")).read()
    height = int(re.search(r"VERSE9_HEIGHT = (\d+)", verse).group(1))
    asm = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ex", "verse9.asm")).read()
    delay = int(re.search(r"VERSE_DELAY\s*= (\d+)", asm).group(1))
    earth, moon = picture(lz77(g, EARTH)[8:], 32), picture(lz77(g, MOON)[8:], 16)
    pics, number = [], {}

    def pic(kind, s):
        k = round(s * 32)
        if (kind, k) not in number:
            number[kind, k] = None
        return kind, k

    def table(n, leaving):
        rec, worst = [], (0, 0)
        for t in range(0, n, STEP):
            line, r = [0] * 224, []
            for s, _, name, x, y in sky(t, leaving and t >= LEAVE[0][0]):
                x, y = round(x) + AT[0], round(y) + AT[1]
                if name == "sun":
                    r.append((None, x - 20, y - 20, 5))
                    for q in range(y - 20, y + 20):
                        line[q] += 5
                    continue
                kind = "earth" if name == "earth" else "moon"
                k = round(s * 32)
                half = 32 if kind == "earth" and k > 32 else 16
                w = k / 2 if kind == "earth" else k / 4         # half its breadth
                if x + w <= 0 or x - w >= 256:
                    continue
                r.append((pic(kind, s), x - half, y - half, {"earth": 0, "moon1": 1, "moon2": 2, "planet": 3, "green": 4}[name]))
                for q in range(y - half, y + half):
                    line[q] += half // 4
            assert len(r) <= 6
            worst = max(worst, (max(line), t))
            rec.append(r + [None] * (6 - len(r)))
        return rec, worst

    # both scenes last a little longer than they are shown (fades)
    tv, wv = table((delay + 224 + height) * 8 + 240 + 540, False)
    tl, wl = table(LEAVE[-1][0] + 2, True)
    print("sky9: tiles in a line at most", wv, wl, "records", len(tv), len(tl))
    small = sorted(k for k in number if k[0] == "moon") + sorted(k for k in number if k[0] == "earth" and k[1] <= 32)
    big = sorted(k for k in number if k[0] == "earth" and k[1] > 32)
    for n, (kind, k) in enumerate(small + big):
        number[kind, k] = n + 1
        pics.append(tiles4(scaled(earth, 32, k, 64 if k > 32 else 32) if kind == "earth" else scaled(moon, 16, k, 32)))
    assert len(pics) < 255
    L = ["; generated by tools/gba_sky.py from the GBA ROM: do not edit", "", "SKY_BIG = %d" % (len(small) + 1)]

    def put(name, data):
        L.append(name + ":")
        L.extend("        .byte   " + ",".join("$%02x" % v for v in data[i:i + 32]) for i in range(0, len(data), 32))
    seg, room = -1, 0
    for n, p in enumerate(pics):
        if len(p) > room:
            assert seg < 1
            seg, room = seg + 1, BANK
            L.append('.segment "ex_sky%d"' % seg)
        put("SkyPic%d" % (n + 1), p)
        room -= len(p)

    def records(rec):
        out = b""
        for r in rec:
            for e in r:
                if e is None:
                    out += bytes((0, 0, 0, 7 << 1))
                else:
                    p, x, y, body = e
                    out += bytes((number[p] if p else 0, x & 255, y & 255, (x >> 8 & 1) | body << 1))
        return out
    data, per = records(tv), BANK // 24 * 24
    L += ["SKY_BANK = $8000 + %d" % per, "SKY_VERSE = %d" % len(tv), "SKY_MOON = %d" % len(tl)]
    for i in range(0, len(data), per):
        L.append('.segment "ex_skyt%d"' % (i // per))
        put("SkyVerse" if i == 0 else "SkyVerse%d" % (i // per), data[i:i + per])
    assert len(data) <= 2 * per
    L.append('.segment "ex_skym"')
    put("SkyMoon", records(tl))
    out = bytearray()
    for t in range(LEAVE[0][0], LEAVE[-1][0] + 1, STEP):
        k = max(i for i in range(len(LEAVE) - 1) if LEAVE[i][0] <= t)
        (t0, a0, x0, y0), (t1, a1, x1, y1) = LEAVE[k:k + 2]
        q = (t - t0) / (t1 - t0)
        a, x, y = a0 * (a1 / a0) ** q, x0 + (x1 - x0) * q + AT[0], y0 + (y1 - y0) * q + AT[1]
        out += struct.pack("<3H", round(a), round(48 - x) & 0xFFFF, round(47 - y) & 0xFFFF)
    L.append("SKY_LEAVES = %d" % (LEAVE[0][0] // STEP))
    put("SkyLeave", bytes(out))
    # the leaving moon's picture: its map (32 x 32 cells) and tiles, as they are
    big_tiles, big_map = lz77(g, BIG)[8:], lz77(g, BIG_MAP)[12:12 + 1024]
    used = max(big_map) + 1
    L.append('.segment "ex_sky2"')
    put("SkyBigMap", big_map[:12 * 32])
    assert not any(big_map[12 * 32:])
    assert used <= 256 and not any(big_tiles[:64])
    L.append("SKY_BIGTILES = %d" % (64 * used))
    put("SkyBigTiles", big_tiles[:64 * used])
    # the sun, 40 x 40: a square of 32, 4 tiles beside it, 4 below
    sun = lz77(g, SUN)[8:]
    t = [planar(picture_of(sun, n), 0, 0) for n in range(24)]
    put("SkySun", b"".join(t[:16]) + b"".join(t[16:24]))
    put("SkyStars", b"".join(planar(picture_of(g[STARS:STARS + 160], n), 0, 0) for n in range(5)))
    put("SkySunPal", g[SUN_PAL:SUN_PAL + 6 * 32])
    put("SkyPals", b"".join(g[p:p + 32] for p in (EARTH_PAL, MOON_PAL, GREEN_PAL, STAR_PAL)))
    put("SkyBigPal", g[BIG_PAL:BIG_PAL + 96])
    stars = [(8 * x + AT[0], 8 * y + AT[1], k) for x, y, k in SKY]
    # above and below Advance's screen: some of the same again, elsewhere
    stars += [((8 * x + 100) % 256, 8 * y - 64 + 3, k) for x, y, k in SKY if 8 <= y < 11]
    stars += [((8 * x + 164) % 256, 8 * y + 100, k) for x, y, k in SKY if 11 <= y < 15]
    L.append("SKY_STARS = %d" % len(stars))
    put("SkyStarTbl", b"".join(bytes((x, y, 0x93 + k, 4 << 1)) for x, y, k in stars))
    # the telescope: the moon and the stars round it, Advance's circle round 120,80 on ours round 128,118
    tm = lz77(g, TELE_MOON)[8:]
    put("TeleMoon", b"".join(planar(picture_of(tm, k), 0, 0) for k in (4, 1, 2, 3)))
    spr = [(108 + 8 * (k & 1), 68 + 8 * (k >> 1), k, 0) for k in range(4)]
    spr += [(8 * x, 8 * y, 7 + k, 2) for x, y, k in SKY if (8 * x - 116) ** 2 + (8 * y - 76) ** 2 < 66 ** 2]
    put("TeleSpr", b"".join(bytes((x + 8, y + 38, k, f)) for x, y, k, f in spr))
    L.append("TELE_SPR = %d" % len(spr))
    L.append("SkyPicTbl:")
    L.append("        .res    3")
    L += ["        .faraddr SkyPic%d" % (n + 1) for n in range(len(pics))]
    open(os.path.join(sys.argv[2], "sky9.asm"), "w").write("\n".join(L) + "\n")


def picture_of(tiles, n):
    t = tiles[32 * n:32 * n + 32]
    return [[t[4 * y + x // 2] >> 4 * (x & 1) & 15 for x in range(8)] for y in range(8)]


if __name__ == "__main__":
    main()
