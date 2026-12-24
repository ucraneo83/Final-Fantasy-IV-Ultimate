"""The Lunar Whale's flight between Earth and the moon, as on Advance: the
globe it leaves sinks, the other grows, before the stars.

Advance has 27 pictures of each globe (0x0CB570: palette, list of (tiles, map),
count; the moon the same), from 12 pixels across to over 200, six frames each,
and the stars as a map of six tiles. Here mode 7 scales one picture of each
(the largest that fits 16 x 16 cells, so 256 tiles) along the same sizes; the
smallest one is a sprite, as are the stars.

  python3 -I tools/gba_flight.py <gba rom> <outdir>  -> flight9.asm

FlightPic9: Earth, the moon (16 KB each, tiles row by row); FlightPal9: 48
colours each, then the small sprite's 48; FlightObj9: OBJ tiles 0-3 (the small globe) of each; FlightStar9:
OBJ tiles 4-9, FlightStarPal9; FlightOam9: 544 bytes each (the small one of
each); FlightSize9: the matrix's A = D per frame while a globe grows, of the
moon, of Earth; FlightSink9: A = D while it sinks, Earth, the moon."""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gba_lz import lz77  # noqa: E402

GLOBES = 0x0CB570                       # Earth's palette, list, count; the moon's
STARS, STAR_MAP, STAR_PAL = 0x1EABBC, 0x1EABF8, 0x1EAB9C
FRAMES, STEPS, SINK, SMALL = 27, 6, 22, 0
CX, CY = 120, 112                       # the growing globe's middle (Advance: 120, 80)
STAR_TILE, STAR_PALETTE = 4, 3


def ptr(g, a):
    return struct.unpack_from("<I", g, a)[0] - 0x08000000


def picture(g, a):
    """(w, h, {(x, y): (tile's 64 colours, 0 = see through; palette)})"""
    t, m = lz77(g, ptr(g, a))[8:], ptr(g, a + 4)
    n, w, h = struct.unpack_from("<IBB", g, m + 4)
    out = {}
    for k in range(n):
        e = struct.unpack_from("<H", g, m + 12 + 2 * k)[0]
        b = t[32 * (e & 1023):32 * (e & 1023) + 32]
        px = [v for q in b for v in (q & 15, q >> 4)]
        if e & 0x400:
            px = [px[y * 8 + 7 - x] for y in range(8) for x in range(8)]
        if e & 0x800:
            px = [px[(7 - y) * 8 + x] for y in range(8) for x in range(8)]
        out[k % w, k // w] = (px, e >> 12)
    return w, h, out


def width(p):
    w, h, c = p
    xs = [8 * x + i % 8 for (x, y), (px, _) in c.items() for i, v in enumerate(px) if v]
    return max(xs) - min(xs) + 1


def planar(px):
    out = bytearray(32)
    for i, v in enumerate(px):
        for p in range(4):
            if v >> p & 1:
                out[(p >> 1) * 16 + 2 * (i // 8) + (p & 1)] |= 0x80 >> i % 8
    return bytes(out)


def globe(g, n):
    """-> picture (16 KB), palette (48), OBJ tiles (4) and their palettes, A = D
    per frame growing, and sinking"""
    pal, lst, count = (ptr(g, GLOBES + 12 * n), ptr(g, GLOBES + 12 * n + 4),
                       struct.unpack_from("<I", g, GLOBES + 12 * n + 8)[0])
    assert count == FRAMES
    pics = [picture(g, lst + 8 * k) for k in range(FRAMES)]
    big = max(k for k in range(FRAMES) if pics[k][0] <= 16)
    w, h, c = pics[big]
    dx, dy = (16 - w) // 2, (16 - h) // 2
    out = bytearray(0x4000)
    for (x, y), (px, p) in c.items():
        assert p < 3
        a = 64 * (16 * (y + dy) + x + dx)
        out[a:a + 64] = bytes(v and v + 16 * p for v in px)
    assert not any(out[:64]), "tile 0 is all that is outside the globe"
    size = [width(p) for p in pics]
    grow = []
    for f in range(STEPS * (FRAMES - 1)):
        k, r = divmod(f, STEPS)
        grow.append(round(256 * size[big] / (size[k] * (size[k + 1] / size[k]) ** (r / STEPS))))
    cols = [struct.unpack_from("<H", g, pal + 8 + 2 * i)[0] for i in range(96)]
    small = [pics[SMALL][2][q] for q in ((0, 0), (1, 0), (0, 1), (1, 1))]
    own = sorted({p for _, p in small})                     # (3 on, the small ones' own)
    assert len(own) <= STAR_PALETTE
    near = [c for p in own for c in cols[16 * p:16 * p + 16]]
    print("globe %d: sizes %s, picture %d (%d across)" % (n, size, big, size[big]))
    return bytes(out), cols[:48] + near + [0] * (48 - len(near)), \
        [planar(px) for px, _ in small], [own.index(p) for _, p in small], grow, round(256 * size[big] / size[SINK])


def stars(g):
    """sprites (x, y, tile): Advance's 160 lines in the middle of 224, the rest
    above and below them"""
    n, w, h = struct.unpack_from("<IBB", g, STAR_MAP + 4)
    out = []
    for k in range(n):
        e = struct.unpack_from("<H", g, STAR_MAP + 12 + 2 * k)[0]
        if e & 1023:
            x, y = k % w * 8, k // w * 8
            out += [(x, y + d, STAR_TILE + (e & 1023) - 1) for d in (32, -128, 192) if -7 < y + d < 224]
    return out


def main():
    g = open(sys.argv[1], "rb").read()
    assert g[0xAC:0xB0] == b"BZ4E", "not FF4 Advance (USA)"
    G = [globe(g, 0), globe(g, 1)]
    t = lz77(g, STARS)[8:]
    star = [planar([v for q in t[32 * k:32 * k + 32] for v in (q & 15, q >> 4)]) for k in range(1, 6)]
    st = stars(g)
    assert len(st) <= 124, len(st)

    def oam(pals):
        o = bytearray()
        for k, p in enumerate(pals):
            o += bytes((CX - 8 + k % 2 * 8, CY - 9 + k // 2 * 8, k, p << 1))
        for x, y, n in st:
            o += bytes((x, (y - 1) & 255, n, STAR_PALETTE << 1))
        return bytes(o.ljust(512, b"\xe0") + bytes(32))
    L = ["; generated by tools/gba_flight.py from the GBA ROM: do not edit", ""]

    def put(name, data):
        L.append(name + ":")
        L.extend("        .byte   " + ",".join("$%02x" % v for v in data[i:i + 16]) for i in range(0, len(data), 16))
    words = lambda v: struct.pack("<%dH" % len(v), *v)  # noqa: E731
    L.append('.segment "ex_flight"')
    put("FlightPic9", G[0][0] + G[1][0])
    L.append('.segment "ex_movie"')
    put("FlightPal9", words(G[0][1]) + words(G[1][1]))
    put("FlightObj9", b"".join(G[0][2]) + b"".join(G[1][2]))
    put("FlightStar9", b"".join(star))
    put("FlightStarPal9", g[STAR_PAL:STAR_PAL + 32])
    put("FlightOam9", oam(G[0][3]) + oam(G[1][3]))
    put("FlightSize9", words(G[0][4]) + words(G[1][4]))
    put("FlightSink9", words([G[0][5], G[1][5]]))
    L.append("FLIGHT_GROW = %d" % len(G[0][4]))
    open(os.path.join(sys.argv[2], "flight9.asm"), "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
