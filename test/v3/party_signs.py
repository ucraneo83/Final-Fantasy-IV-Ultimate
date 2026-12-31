"""The shadow under a figure of the party and the signs over it, as on Advance (ex/shade9.asm;
filmed there on 2026-12-30): the shadow 16 dots wide, 18 lines under the figure's top, on the
last of its eight sprites (behind it), its dots Advance's; none under the fallen; on the ground
under who floats. Blind, mute, asleep, slow, confused, cursed, doomed: which drawing, and where
from the figure. The signs are in the effects' last ten sprites and leave them when they go.
Run from the repo root: python3 -I test/v3/party_signs.py [rom]
"""
import os
import struct
import subprocess
import sys

import numpy as np

sys.path[:0] = ['test', 'tools']
from retro import CORES, Retro  # noqa: E402
import gba_sprites as gs  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
g = open('vanilla_gba/ff4a.gba', 'rb').read()
D = gs.lz77(g, gs.COMMON)[8:]
PAL = struct.unpack('<16H', g[gs.COMMON_PAL:gs.COMMON_PAL + 32])
# status: (byte, bit): Advance's tiles, left and top from the figure's
SIGNS = {'mute': (0x2003, 4, {32: (-8, 0), 33: (0, 0)}), 'blind': (0x2003, 2, {34: (0, 8), 35: (8, 8), 36: (0, 8), 37: (8, 8)}),
         'asleep': (0x2004, 16, {40: (0, 16), 41: (0, 16)}),
         'slowed': (0x2004, 32, {38: (-8, 8), 39: (-8, 16), -38: (16, 8), -39: (16, 16)}),       # (-: turned round)
         'cursed': (0x2004, 128, {48: (8, 0), 49: (16, 0), -49: (8, 0), -48: (16, 0)})}
bad = []


def check(ok, what):
    print('ok  ' if ok else 'BAD ', what, flush=True)
    if not ok:
        bad.append(what)


def advance(k):
    return [PAL[c] if c else -1 for c in (D[32 * k + i // 2] >> (4 * (i & 1)) & 15 for i in range(64))]


def dots(e, W, tile, flags):
    b = np.unpackbits(np.frombuffer(bytes(e.vram()[0x2000 * (flags & 1) + 32 * tile:][:32]), np.uint8)).reshape(32, 8)
    px = b[0:16:2] + 2 * b[1:16:2] + 4 * b[16:32:2] + 8 * b[17:32:2]
    if flags & 0x40:
        px = px[:, ::-1]
    if flags & 0x80:
        px = px[::-1]
    pal = np.frombuffer(bytes(W[0xEE50 + 32 * (flags >> 1 & 7):][:32]), '<u2') & 0x7FFF
    return [int(pal[c]) if c else -1 for c in px.reshape(64)]


def oam(W, k):
    return tuple(W[0x300 + 4 * k:0x304 + 4 * k])


rom = 'build/test/v3/pool/signs_%d.sfc' % os.getpid()
STATE = rom[:-4] + '.state'
subprocess.run([sys.executable, '-I', 'test/patch_event.py', ROM, rom, 'fe00101c00ec08ff'], check=True)
e = Retro(CORES['.sfc'], rom, 'build/test/v3')
os.remove(rom)
for f in range(1640):
    if f in (900, 1100, 1300):
        e.press('start' if f < 1300 else 'a')
    e.run()
e.save_state(STATE)


def frames(at=None, bit=0, n=150, last=60):
    e.load_state(STATE)
    for f in range(n):
        if at:
            e.poke(at, bytes([e.wram()[at] | bit]))
        e.poke(0x1007, (9999).to_bytes(2, 'little') * 2)
        e.run()
        if f >= n - last:
            yield e.wram()


def figure(W):
    """whose block has a figure -> (block's first sprite, left, top) (the first of the party in it)"""
    for b in (0x68, 0x78, 0x58, 0x70, 0x60):
        s = [oam(W, b + k) for k in range(1, 7)]
        if all(q[1] < 0xE0 for q in s):
            return b, min(q[0] for q in s), min(q[1] for q in s)


seen = 0
for W in frames():
    b, x, y = figure(W)
    s, size = oam(W, b + 7), W[0x500 + (b + 7) // 4] >> 6
    seen += s == (x, y + 18, 0x6E, 0x3D) and size == 2
check(seen == 60, 'the shadow under who stands: %d of 60 frames' % seen)
p = [dots(e, W, t, 0x3D) for t in (0x6E, 0x6F, 0x7E, 0x7F)]
check(p == [advance(50), advance(51), [-1] * 64, [-1] * 64], "its dots are Advance's")
n = sum(oam(W, b + 7)[1] < 0xE0 for W in frames(0x2003, 0x80))
check(n == 0, 'none under the fallen (%d)' % n)
seen, up = 0, set()
for W in frames(0x2004, 0x40):
    f = figure(W)
    if f:
        b, x, y = f
        up.add(y)
        seen += oam(W, b + 7) == (x, W[0xEFC6] + 18, 0x6E, 0x3D) and not any(oam(W, k)[1] < 0xE0 for k in range(78, 88))
check(seen == 60 and min(up) + 18 < W[0xEFC6] + 10, 'on the ground under who floats: %d of 60, his top %s of %d' % (seen, sorted(up)[:3], W[0xEFC6]))
for name, (at, bit, want) in SIGNS.items():
    got, wrong = set(), []
    for W in frames(at, bit):
        x, y = W[0xEFC5], W[0xEFC6]
        for k in range(78, 88):
            q = oam(W, k)
            if q[1] >= 0xE0:
                continue
            px = dots(e, W, q[2], q[3])
            t = [t for t, (dx, dy) in want.items() if (q[0], q[1]) == (x + dx & 255, y + dy)
                 and px == (advance(t) if t > 0 else np.array(advance(-t)).reshape(8, 8)[:, ::-1].reshape(64).tolist())]
            got |= set(t)
            if not t:
                wrong.append((q, q[0] - x, q[1] - y))
    check(got == set(want) and not wrong, "%s: Advance's tiles %s, where it has them %s" % (name, sorted(got), wrong[:3]))
for W in frames(0x2005, 1, last=20):
    pass
s = [oam(W, k) for k in range(78, 88) if oam(W, k)[1] < 0xE0]
check([(q[0] - W[0xEFC5], q[1] - W[0xEFC6]) for q in s] == [(0, -6), (8, -6)], "doom's counter: %s" % s)
e.poke(0x2005, b'\0')
for W in frames(n=30, last=1):
    pass
check(all(oam(W, k)[1] >= 0xE0 for k in range(78, 88)), 'and no sign left when it is over')
os.remove(STATE)
print('-> ok' if not bad else '-> %d BAD' % len(bad))
sys.exit(bool(bad))
