"""The world map's vehicles from the GBA (G5): the Enterprise, the Falcon, the
hovercraft (flying, hanging, hoisted), hook, drills, shadows, the Lunar Whale
and the small pictures of the zoomed map are resource 1818 (193 tiles, OBJ
tiles 16 on, 16 a row) in the colours of 1817; the Red Wings' airship is 2018
(the Enterprise's 32 tiles; the SNES shows the Enterprise in other colours);
the ship 1819-1825, the dwarves' tank 1826-1832, the black chocobo in the air
1464, 1471-1476; the yellow chocobo 1450, 1451, 1453, 1455, 1456. All have the SNES's outlines, so each SNES tile has its own.

  python3 -I tools/gba_vehicle.py <gba rom> <outdir>  -> vehicle9.asm

VehicleGfx9: the SNES's 256 tiles ($30-$12f) as 4bpp; RedWings9: 24 tiles
that take the ship's place where there is no ship; palettes: VehiclePal9
(OBJ 7), ShipPal9, TankPal9, ChocoPal9 (OBJ 5, one of them); YellowGfx9, 16
tiles ($20-$2f), YellowPal9 (OBJ 4)."""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gba_field as gf  # noqa: E402

SHEET, COLOURS, RED, SHIP, TANK, CHOCO = 1818, 1817, 2018, 1819, 1826, 1464
# OBJ palette 7 is also the smoke's (3 bits a pixel): its greys, orange and red
# stay where the SNES has them, the nearest of Advance's
FIRST = [0, 1, 2, 7, 5, 4, 11, 9]                    # new colour number -> resource 1817's
ORDER = FIRST + [c for c in range(1, 16) if c not in FIRST]


def tile(g, a):
    return [[g[a + 4 * y + x // 2] >> 4 * (x & 1) & 15 for x in range(8)] for y in range(8)]


def snes_tile(s, t):
    b = s[24 * t:24 * t + 24]
    return [[(b[2 * y] >> 7 - x & 1) | (b[2 * y + 1] >> 7 - x & 1) << 1 | (b[16 + y] >> 7 - x & 1) << 2
             for x in range(8)] for y in range(8)]


def bytes4(px):
    out = bytearray(32)
    for y in range(8):
        for x in range(8):
            for p in range(4):
                if px[y][x] >> p & 1:
                    out[(p >> 1) * 16 + 2 * y + (p & 1)] |= 0x80 >> x
    return bytes(out)


def pieces():
    """{SNES tile - $30: tile of the sheet}"""
    m = {0: 170, 2: 172, 4: 174, 6: 111, 11: 63, 19: 167}
    m.update({12 + k: 160 + k for k in range(7)})                                    # shadows
    m.update({20: 106, 21: 107, 22: 122, 23: 123, 254: 28})                          # the whale from afar, the hook
    m.update({250: 104, 251: 105, 252: 120, 253: 121})                               # the hovercraft half hoisted
    m.update({192: 44, 193: 60, 194: 45, 195: 61, 196: 46, 197: 62})                 # drills
    for first, row in ((24, 64), (72, 0), (168, 32)):                                # hovercraft, Enterprise, Falcon
        for k in range(6):
            for q, d in enumerate((0, 1, 16, 17)):
                m[first + 4 * k + q] = row + 2 * k + d
    for k in range(4):                                                               # the hovercraft on the hook
        for q, d in enumerate((0, 1, 16, 17)):
            m[144 + 4 * k + q] = 96 + 2 * k + d
    for k in range(3):                                                               # the whale: up (its left half
        m.update({218 + k: 128 + k, 222 + k: 144 + k, 226 + k: 132 + k})             # and a bit; the rest mirrored)
    m.update({230: 148, 231: 149, 232: 150, 233: 151})
    for k in range(4):                                                               # to the side
        m.update({234 + k: 136 + k, 238 + k: 152 + k, 242 + k: 140 + k, 246 + k: 156 + k})
    return m


def convert(g, root):
    rom = gf.Rom(g)
    src = open(os.path.join(root, "field/gfx/vehicle_gfx.asm")).read()
    s = bytes(int(v, 16) for v in re.findall(r"\$([0-9a-f]{2})\b", src[src.index("VehicleGfx:"):]))
    at = rom.res(SHEET) + 8
    new = {c: k for k, c in enumerate(ORDER)}
    col = [rom.u16(rom.res(COLOURS) + 2 * c) if k else 0 for k, c in enumerate(ORDER)]
    sheet = [[[new[c] for c in r] for r in tile(g, at + 32 * t)] for t in range(192)]
    tiles = [snes_tile(s, t) for t in range(256)]
    same = {}
    for n, t in pieces().items():
        a = sum((p > 0) == (q > 0) for r1, r2 in zip(tiles[n], sheet[t]) for p, q in zip(r1, r2))
        same[n] = a
        tiles[n] = sheet[t]
    # the whale from the front: the sheet's is 3 cells wide, half a cell off
    def pixel(x, y):
        return sheet[y // 8 * 16 + x // 8][y % 8][x % 8]
    for r, row in enumerate(((202, 203, 204), (206, 207, 208), (210, 211, 212), (214, 215, 216))):
        for c, n in enumerate(row):
            px = [[pixel(92 + 8 * c + x, 32 + 8 * r + y) if 96 <= 92 + 8 * c + x < 120 else 0 for x in range(8)]
                  for y in range(8)]
            same[n] = sum((p > 0) == (q > 0) for r1, r2 in zip(tiles[n], px) for p, q in zip(r1, r2))
            tiles[n] = px

    def frames(first, n0, count):
        for k in range(count):
            a = rom.res(first + k)
            for q in range(4):
                px = tile(g, a + 32 * q)
                same[n0 + 4 * k + q] = sum((p > 0) == (v > 0) for r1, r2 in zip(tiles[n0 + 4 * k + q], px)
                                           for p, v in zip(r1, r2))
                tiles[n0 + 4 * k + q] = px
    frames(SHIP + 1, 48, 6)
    frames(CHOCO + 7, 96, 6)
    frames(TANK + 1, 120, 6)
    # the smallest pictures from far above, and shadows, which Advance lacks: in its colours
    old = {4: (0, 0x7FFF, 0x027F, 0x027F, 0x0179, 0x2FFF, 0x294A), 5: (0, 0x7EF7, 0x7D08, 0x021F, 0x5D5D, 0x7DCE, 0x294A),
           6: (0, 0x275E, 0x000F, 0x0017, 0x01BB, 0x4210, 0x7FFF)}

    def near(c):
        return min(range(1, 16), key=lambda k: sum(((c >> b & 31) - (col[k] >> b & 31)) ** 2 for b in (0, 5, 10)))
    for n, p in ((1, 5), (3, 4), (5, 4), (7, 6), (8, 4), (9, 4), (10, 4)):
        tiles[n] = [[near(old[p][v - 1]) if v else 0 for v in r] for r in tiles[n]]
    red = [[[new[c] for c in r] for r in tile(g, rom.res(RED) + 8 + 32 * (2 * k + d))] for k in range(6) for d in (0, 1, 16, 17)]

    def pal(i):
        a = rom.res(i)
        return [0] + [rom.u16(a + 2 * c) for c in range(1, 16)]
    return tiles, red, col, pal(SHIP), pal(TANK), pal(CHOCO), same


def yellow(g):
    """the chocobo to ride: front, back, side, side; its colours ordered as the
    SNES's palette 4 (black, white, orange, orange, red, yellow, grey), which
    the explosions of the opening use too"""
    rom = gf.Rom(g)
    a = rom.res(1450)
    c = [rom.u16(a + 2 * k) for k in range(16)]
    order = [0]
    for want in (0, 0x7FFF, 0x027F, 0x027F, 0x0179, 0x2FFF, 0x294A):
        order.append(min((k for k in range(1, 16) if k not in order),
                         key=lambda k: sum(((c[k] >> b & 31) - (want >> b & 31)) ** 2 for b in (0, 5, 10))))
    order += [k for k in range(1, 16) if k not in order]
    new = {k: n for n, k in enumerate(order)}
    return ([[[new[v] for v in r] for r in tile(g, rom.res(f) + 32 * q)] for f in (1451, 1453, 1455, 1456) for q in range(4)],
            [0] + [c[k] for k in order[1:]])


def main():
    g = open(sys.argv[1], "rb").read()
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    tiles, red, col, ship, tank, choco, same = convert(g, root)
    low = {n: v for n, v in same.items() if v < 58}
    print("vehicles: %d of 256 tiles from the GBA, outlines unlike the SNES's in: %s" % (len(same), low or "none"))
    out = ["; the world map's vehicles (tools/gba_vehicle.py)", ".pushseg", '.segment "ex_font"']
    birds, gold = yellow(g)
    for name, t in (("VehicleGfx9", tiles), ("RedWings9", red), ("YellowGfx9", birds)):
        out.append(name + ":")
        out += ["        .byte   " + ",".join("$%02x" % v for v in bytes4(px)) for px in t]
    for name, p in (("VehiclePal9", col), ("ShipPal9", ship), ("TankPal9", tank), ("ChocoPal9", choco), ("YellowPal9", gold)):
        out += [name + ":", "        .word   " + ",".join("$%04x" % v for v in p)]
    out.append(".popseg")
    open(os.path.join(sys.argv[2], "vehicle9.asm"), "w").write("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
