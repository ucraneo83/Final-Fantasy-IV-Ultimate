"""The battle's time gauges (ex/gauge9.asm), five characters in a fight, every
picture looked at: each row's gauge is the one its character's timer asks for
(empty, white, yellow; Advance's shape) at the lines and columns of the
window on the screen, the target window too; the bar never goes back while it
fills; a fallen character's is empty; palette 3 is nobody else's; the memory
it keeps ($7FFE00) is written by nothing else. Shots gauge_*.png.
Run from the repo root: python3 -I test/v3/gauge.py [rom]
"""
import os
import subprocess
import sys
sys.path.insert(0, 'test')
import numpy as np  # noqa: E402
from retro import Retro, CORES  # noqa: E402

SRC = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
ROM = 'build/test/v3/pool/gauge.sfc'
subprocess.run(['python3', '-I', 'test/patch_event.py', SRC, ROM, 'fe00101c00ec35ff'], check=True)
F, D, W5, YEL, WIN = (23, 23, 23), (18, 18, 18), (31, 31, 31), (31, 28, 0), None
ORDER = (1, 3, 0, 4, 2)
END1 = ['      FF', '     FFD', '    FFD ', '    FFF ', '    FFD ', '     FFD', '      FF']
END2 = ['FD      ', 'FFD     ', ' FFD    ', ' FFF    ', ' FFD    ', 'FFD     ', 'FD      ']


def shape(w):
    """7 lines of 48 letters for a gauge of w pixels, -1 yellow"""
    out = []
    for y in range(7):
        mid = 'F' * 32 if y in (0, 6) else ' ' * 32
        if w < 0 and y == 3:
            mid = 'Y' * 32
        elif w >= 0 and y in (2, 3, 4):
            mid = ('W' if y == 3 else 'F') * w + ' ' * (32 - w)
        out.append(END1[y] + mid + END2[y])
    return out


COL = {'F': F, 'D': D, 'W': W5, 'Y': YEL}


def same(a, x, y, w):
    """the picture (31 levels) at x, y is that gauge"""
    ground = a[y + 1, x + 24]                                # (the window's colour, by its line)
    for j, line in enumerate(shape(w)):
        for i, c in enumerate(line):
            want = COL.get(c)
            got = a[y + j, x + i]
            if want is None:
                if (got != ground).any():
                    return False
            elif tuple(got) != want:
                return False
    return True


e = Retro(CORES['.sfc'], ROM, 'build/test/v3')
bad, looks, seen, up, late, table = [], {'main': 0, 'target': 0}, set(), None, {}, None
hist = {}
KEYS = {260: 'up', 300: 'a', 440: 'a', 540: 'a', 760: 'b', 860: 'b', 960: 'up', 1000: 'up', 1040: 'a'}


def note(t, s):
    if len(bad) < 12:
        bad.append('%d: %s' % (t, s))
        e.frame_png('build/test/v3/pool/gauge_bad_%02d.png' % len(bad))


for f in range(6000):
    if f in (900, 1100, 1300):
        e.press('start' if f < 1300 else 'a')
    if f == 1330:
        C = bytes(e.wram()[0x1000:0x1040])
        for k, (cid, cls) in enumerate([(1, 0), (2, 1), (6, 5), (4, 3), (7, 6)]):
            m = bytearray(C)
            m[0:2] = bytes([0x40 | cid, cls])
            e.poke(0x1000 + 64 * k, bytes(m))
        e.poke(0x1440, bytes(b for n in range(24) for b in (0xCE + n % 12, 9)))
    e.run()
    if f < 1340:
        continue
    W = e.wram()
    if up is None:
        if W[0x1DE80] | W[0x1DE81] << 8 == 0x5642 and W[0x2007]:
            up = f
        continue
    t = f - up
    if t in KEYS:
        e.press(KEYS[t], 3)
    elif t > 1100 and t % 60 == 0:
        e.press('a', 3)
    if t == 1900:                                            # Kain falls
        e.poke(0x2083, bytes([0x80]))
        e.poke(0x2087, b'\0\0')
    if t < 100:
        continue
    if t > 4000 or W[0x1700] == 9:
        break
    tb = bytes(W[0x1FE20:0x1FE20 + 61])
    key = tb[:5] + tb[6:10] + b''.join(tb[10 + 10 * r:13 + 10 * r] + tb[15 + 10 * r:20 + 10 * r] for r in range(5)) + tb[60:]
    table = table or key
    if key != table:
        note(t, 'its hdma table was written over')
        break
    v = np.frombuffer(bytes(e.vram()[0xE000:0x10000]), '<u2')
    p3 = v[(v >> 10 & 7) == 3] & 0x3FF
    if len(p3) and not ((p3 >= 0xB6) & (p3 <= 0xC1)).all():
        note(t, 'other text in palette 3')
    # what the timers ask for, by row
    want = []
    for c in ORDER:
        r = 0x2000 + 0x80 * c
        if not W[r] or W[0xF2C1 + c]:
            continue
        g = W[0x1FE60 + 2 * c] | W[0x1FE61 + 2 * c] << 8
        fl = W[0x2A09 + 21 * c]
        dead = W[r + 3] & 0xC0
        if dead and g:
            late[c, 'dead'] = late.get((c, 'dead'), 0) + 1
            if late[c, 'dead'] == 7:
                note(t, 'a gauge for the fallen')
        if not dead and bool(fl) != bool(g & 0x8000):
            late[c] = late.get(c, 0) + 1
            if late[c] == 7:
                note(t, 'character %d: flags %02x, gauge %04x' % (c, fl, g))
        else:
            late[c] = 0
        h = hist.setdefault(c, [0, 0])
        if not dead and 0 < g < h[0] < 0x8000:
            note(t, 'character %d: back from %d to %d' % (c, h[0], g))
        h[0] = g
        want.append(-1 if g & 0x8000 else g)
        seen.add(-1 if g & 0x8000 else g)
    if t % 3:
        continue
    w, h, px = e.rgb()
    a = np.frombuffer(bytes(px), np.uint8).reshape(h, w, 3) >> 3
    if a.max() < 31 or w != 256:
        continue
    for where, x, y0 in (('main', 192, 152), ('target', 96, 160)):
        # its first frame's top line there?
        if not (a[y0, x + 6:x + 41] == 23).all():
            continue
        ok = all(
                 same(a, x, y0 + 12 * r, g) for r, g in enumerate(want))
        looks[where] += 1
        late[where] = 0 if ok else late.get(where, 0) + 1
        if late[where] == (11 if os.environ.get('FF4_CORE') == 'mesen' else 7):      # (Mesen: 9 at most, 27 frames,
                                                             # then right: its vblank has less time. A row waits its turn, then for time in a
                                                             # vblank: 21 frames at most; 1120 pictures)
            note(t, '%s window: not %s' % (where, want))
        if ok and looks[where] in (40, 200):
            e.frame_png('build/test/v3/pool/gauge_%s_%d.png' % (where, looks[where]))
print('pictures %s; widths seen %d, yellow %s' % (looks, len([s for s in seen if s >= 0]), -1 in seen))
good = not bad and looks['main'] > 100 and looks['target'] > 20 and len(seen) > 16 and -1 in seen
print('\n'.join(bad))
print('->', 'ok' if good else 'BAD')
sys.exit(not good)
