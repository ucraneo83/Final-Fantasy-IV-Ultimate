"""Menu window frames on screen (BG1 map at VRAM $6000), for the menu tests.

broken(vram): the windows whose frame is broken: from each top-left corner
($f7), the top edge to $f9, both sides down to $fc / $fe and the bottom
edge must be unbroken (windows running past the 28 rows shown, as the
Item screen's scrolling list, are left out). Text once overwrote a side (the bestiary entry's
"Cancel"), and two-row text (the SNES's mark row above each line) blanked
a border cell above it (the bestiary list's L and R).
"""


def broken(V):
    def t(x, y):
        a = (0x6000 + y * 32 + x) * 2
        if V[a + 1] & 0x1C == 0x10 and y == 0 or V[a + 1] & 0x1C == 0x10 and V[a + 1] & 1:
            return 0xf8                 # a button (palette 4: L, R) on a top edge
        return (V[a] | V[a + 1] << 8) & 0x3ff
    out = []
    for y0 in range(28):
        for x0 in range(32):
            if t(x0, y0) != 0xf7:
                continue
            x1 = x0 + 1
            over = False                # a window over this one's top right (Status)
            while x1 < 32 and (t(x1, y0) == 0xf8 or t(x1, y0) == 0xf7):
                over |= t(x1, y0) == 0xf7
                x1 += 1
            y1 = y0 + 1
            while y1 < 28 and t(x0, y1) == 0xfa:
                y1 += 1
            if y1 >= 28:
                continue                # (past the screen: not judged)
            ok = (x1 < 32 and y1 < 28 and t(x1, y0) == 0xf9 and t(x0, y1) == 0xfc
                  and sum(t(x1, y) != 0xfb for y in range(y0 + 1, y1)) == over
                  and all(t(x1, y) in (0xfb, 0xfe) for y in range(y0 + 1, y1))
                  and all(t(x, y1) == 0xfd for x in range(x0 + 1, x1)) and t(x1, y1) == 0xfe)
            if not ok:
                out.append((x0, y0))
    return out
