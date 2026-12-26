"""Advance's A, B, L, R as the menus have them: PIC, and TILE, the third tile of A in
vram at $8E40 whenever one of our menus is up (buttons.py, play_lib.py)."""
from gba_lz import lz77  # noqa: E402  (tools/ on the path)

G = open('vanilla_gba/ff4a.gba', 'rb').read()
D = lz77(G, 0x3D2D84)[8:]
GREY = {1: 31, 2: 28, 3: 23, 4: 15, 5: 9, 6: 0, 9: 26, 10: 25, 11: 21}
PIC = []                                                    # A, B, L, R: 16 x 16, None or 0-31
for b in range(4):
    p = [[None] * 16 for _ in range(16)]
    for t in range(4):
        for q in range(64):
            c = D[32 * (4 + 4 * b + t) + q // 2] >> 4 * (q & 1) & 15
            if c:
                p[t // 2 * 8 + q // 8][t % 2 * 8 + q % 8] = GREY[c]
    PIC.append(p)


def planar(b, t):
    o = bytearray(32)
    to = {None: 0, 31: 2, 0: 1, 28: 9, 23: 10, 15: 11, 9: 12, 26: 13, 25: 14, 21: 15}
    for y in range(8):
        for x in range(8):
            c = to[PIC[b][t // 2 * 8 + y][t % 2 * 8 + x]]
            for pl in range(4):
                o[(pl >> 1) * 16 + y * 2 + (pl & 1)] |= (c >> pl & 1) << (7 - x)
    return bytes(o)


TILE = planar(0, 2)
