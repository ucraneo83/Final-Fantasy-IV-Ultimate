"""Advance's buttons in the menus (menu/btn9.asm): runs one of the menu tests
and watches every picture it makes: a button's sprites are where BTN says for
that screen, its pixels are Advance's (GBA ROM 0x3D2D84), the hand over it
aside; nothing else has their sprites meanwhile; and each place was seen.
Run from the repo root: python3 -I test/v3/buttons.py status_screen
"""
import atexit
import runpy
import sys
sys.path[:0] = ['test', 'test/v3', 'tools']
import retro  # noqa: E402
from gba_lz import lz77  # noqa: E402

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
LR = {('L', 8, 0), ('R', 232, 0)}
KEYS = {('A', 180, 189), ('B', 180, 205)}
BTN = {'status_screen': LR | {('A', 164, 205)}, 'equip_screen': LR, 'magic_screen': LR | KEYS, 'items_screen': KEYS,
       'config_menu': KEYS,
       'save_screen': {('A', 180, 77), ('B', 180, 101), ('A', 228, 133)}, 'shop_screen': {('A', 228, 197)},
       'fat_name': {('L', 8, 103), ('R', 168, 103), ('A', 192, 117), ('B', 192, 133)},
       'bestiary_list': {('L', 8, 71), ('R', 232, 71), ('A', 20, 197), ('B', 164, 197),
                         ('L', 0, 47), ('R', 112, 47), ('A', 4, 189), ('B', 60, 189)} | KEYS}
BTN['bestiary_pic'] = BTN['bestiary_list']
name = sys.argv[1]
seen, bad, looked = set(), [], [0]
R = retro.Retro
old = R.run


def look(e):
    W = e.wram()
    if e.frame is None or bytes(W[0xA104:0xA108]) != b'\xff\x7f\x39\x67':
        return                                              # (not a menu's colours)
    v = e.vram()
    if bytes(v[0x8E40:0x8E60]) != TILE:                      # (nor its tiles)
        return
    w, h, px = e.rgb()
    if max(px) < 248:                                       # a fade
        return
    hand = [(W[o], W[o + 1]) for o in range(0x300, 0x320, 4) if W[o + 1] < 0xE0]
    looked[0] += 1
    for b in range(4):
        o = 0x4C0 + 16 * b
        if W[o + 1] >= 0xE0:
            continue
        s = [(W[o + 4 * k], W[o + 4 * k + 1], W[o + 4 * k + 2], W[o + 4 * k + 3]) for k in range(4)]
        x, y = s[0][:2]
        if s != [(x + 8 * (k & 1), y + 8 * (k >> 1), 0x70 + 4 * b + k, 0x30) for k in range(4)]:
            if (W[0x1700], len(s)) and any(q[2] >> 2 == 0x1C + b and q[3] == 0x30 for q in s):
                bad.append('sprites %r' % s)
            elif any(q[2] in range(0x70, 0x80) and not q[3] & 1 for q in s):
                bad.append('others %r' % s)
            continue
        place = ('ABLR'[b], x, y)
        n = 0
        for j in range(16):
            for i in range(16):
                want = PIC[b][j][i]
                if want is None or any(hx <= x + i < hx + 16 and hy <= y + j < hy + 16 for hx, hy in hand):
                    continue
                q = 3 * ((y + j) * w + (x + i) * (w // 256))
                n += tuple(c >> 3 for c in px[q:q + 3]) != (want,) * 3
        pend = PEND.get(place, 0)
        PEND[place] = pend + 1 if n else 0
        if PEND[place] == (3 if n < 60 else 40):            # (all: a page drawn before it is sent)
            bad.append('%s: %d pixels not Advance\'s' % (place, n))
        if not n:
            seen.add(place)
        if place not in BTN[name] and not n:
            bad.append('%s at %d,%d' % place)


PEND = {}
TILE = None


def run(self, n=1, *a, **k):
    r = old(self, n, *a, **k)
    look(self)
    return r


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
R.run = run


def report():
    miss = BTN[name] - seen
    print('buttons: %d pictures, places %d of %d%s%s -> %s' % (
        looked[0], len(BTN[name] & seen), len(BTN[name]), ' missing %s' % sorted(miss) if miss else '',
        ''.join('\n  ' + b for b in sorted(set(bad))[:8]), 'BAD' if bad or miss else 'buttons ok'), flush=True)


atexit.register(report)
sys.argv = ['test/v3/%s.py' % name]
runpy.run_path(sys.argv[0], run_name='__main__')
