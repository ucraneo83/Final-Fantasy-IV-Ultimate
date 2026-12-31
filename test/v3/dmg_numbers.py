"""The numbers of damage and healing as on Advance (ex/dmg9.asm; until w74 the SNES's: its own
drawing, all digits at once, in columns, 42 frames): their dots and colours beside its common
drawing of a battle, and each digit's way, frame by frame, as recorded there on 2026-12-30:
the first digit at once, each other one 5 frames later, 4 dots to the left a digit, all gone 44
frames after the last came. In a battle of the test's own the numbers are asked for as the game
does it ($f0d3-$f108), 1 to 4 digits; and one blow of the battle is watched as it is.
Run from the repo root: python3 -I test/v3/dmg_numbers.py [rom]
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
WAY = [-3, -6, -8, -10, -13, -14, -15, -16, -17, -17, -17, -16, -14, -13, -12, -10, -6, -3, 0,
       -2, -3, -3, -4, -3, -2, -2, 0]                       # (dots from where it comes to rest)
bad = []


def check(ok, what):
    print('ok  ' if ok else 'BAD ', what, flush=True)
    if not ok:
        bad.append(what)


def advance(k):
    """tile k of Advance's common drawing: its dots' colours, -1: clear"""
    d = gs.lz77(g, gs.COMMON)[8:]
    pal = struct.unpack('<16H', g[gs.COMMON_PAL:gs.COMMON_PAL + 32])
    px = [d[32 * k + i // 2] >> (4 * (i & 1)) & 15 for i in range(64)]
    return [pal[c] if c else -1 for c in px]


def sprites(W):
    """the numbers' sprites: [(x, y, tile, flags)]"""
    o = bytes(W[0x340:0x340 + 65 * 4])
    return [tuple(o[i:i + 4]) for i in range(0, 260, 4) if o[i + 1] < 0xE0 and 0x70 <= o[i + 2] < 0x7A and o[i + 3] in (0x31, 0x3D)]


def dots(e, W, tile, flags):
    d = np.frombuffer(bytes(e.vram()[0x2000 + 32 * tile:][:32]), np.uint8)
    b = np.unpackbits(d).reshape(32, 8)
    px = (b[0:16:2] + 2 * b[1:16:2] + 4 * b[16:32:2] + 8 * b[17:32:2]).reshape(64)
    pal = np.frombuffer(bytes(W[0xEE50 + 32 * (flags >> 1 & 7):][:32]), '<u2') & 0x7FFF
    return [int(pal[c]) if c else -1 for c in px]


rom = 'build/test/v3/pool/dmg_%d.sfc' % os.getpid()
STATE = rom[:-4] + '.state'
subprocess.run([sys.executable, '-I', 'test/patch_event.py', ROM, rom, 'fe00101c00ec08ff'], check=True)
e = Retro(CORES['.sfc'], rom, 'build/test/v3')
os.remove(rom)
for f in range(1700):
    if f in (900, 1100, 1300):
        e.press('start' if f < 1300 else 'a')
    e.run()
W = e.wram()
e.poke(0x1007, (9999).to_bytes(2, 'little') * 2)
for f in range(1200):                                        # (the first blow, as the game does it)
    e.run()
    if e.wram()[0xF107]:
        break
e.save_state(STATE)                                          # (here the battle waits for the numbers)
W = e.wram()
who = [i for i in range(13) if W[0xF0FA + i] != 1]
tile = [bytes(W[0xDBE7 + 5 * i:][:4]) for i in who]
seen = [sprites(W)]
base = [(W[0xF0D3 + i], W[0xF0E0 + i]) for i in who]
for f in range(80):
    e.run()
    if not e.wram()[0xF107]:
        break
    seen.append(sprites(e.wram()))
print('a blow: at %s, digits %s, %d frames' % (base, [t.hex() for t in tile], len(seen)))
n = max([sum(c != 0xFF for c in t) for t in tile] or [0])
miss = any(0x5C in t for t in tile)
check(who and any(seen[1:]) == (not miss) and len(seen) - 1 == (45 if miss else 44 + 5 * (n - 1)), "a blow's %s there for %d frames" % (
      '"Miss" is' if miss else 'number is', len(seen) - 1))

at = (100, 90)
first = {}
for back in (0, 1):
    for value, green in (('7', 0), ('29', 1), ('317', 0), ('9405', 1), ('2968', 0)):
        n = len(value)
        x, y = at
        e.load_state(STATE)
        e.poke(0x6CC0, bytes([back]))
        e.poke(0xF0FA, bytes([1] * 5 + [0] + [1] * 7))
        e.poke(0xF0D3 + 5, bytes([x]))
        e.poke(0xF0E0 + 5, bytes([y]))
        e.poke(0xF0ED + 5, bytes([0x3D if green else 0x31]))
        e.poke(0xDBE7 + 25, bytes([0xFF] * (4 - n) + [0x70 + int(c) for c in value]) + b'\xff')
        e.poke(0xF108, b'\0')
        e.poke(0xF107, b'\1')
        got = []
        for f in range(70):
            e.run()
            W = e.wram()
            if not W[0xF107]:
                break
            s = sprites(W)
            got.append(s)
            for q in s:
                if (q[2], q[3]) not in first:
                    first[q[2], q[3]] = dots(e, W, q[2], q[3])
        x0 = x - 4 * n if not back else 255 - x - 4 * n
        want = []
        for f in range(44 + 5 * (n - 1)):
            want.append([(x0 + 8 * k, y - 8 + WAY[min(f - 5 * k, len(WAY) - 1)], 0x70 + int(c), 0x3D if green else 0x31)
                         for k, c in enumerate(value) if f >= 5 * k])
        wrong = [f for f in range(max(len(got), len(want))) if f >= len(got) or f >= len(want) or sorted(got[f]) != sorted(want[f])]
        check(not wrong, '%s%s%s: %d frames, %d of them else%s' % (value, ' healed' if green else '', ', from behind' if back else '', len(got), len(wrong),
              '' if not wrong else ' (%d: %s, wanted %s)' % (wrong[0], got[wrong[0]:][:1], want[wrong[0]:][:1])))
e.poke(0x6CC0, b'\0')
gone = 0
for _ in range(12):
    e.load_state(STATE)
    e.poke(0xDBE7 + 25, bytes([0x79, 0x74, 0x70, 0x75, 0xFF]))
    e.poke(0xF0D3 + 5, bytes([100]))
    e.poke(0xF0E0 + 5, bytes([90]))
    e.poke(0xF0FA, bytes([1] * 5 + [0] + [1] * 7))
    e.poke(0xF108, b'\0')
    e.poke(0xF107, b'\1')
    for f in range(58):
        e.run()
        gone += e.wram()[0xF107] and not sprites(e.wram())
check(not gone, 'never gone for a frame while they are there (%d of 700)' % gone)
W = e.wram()
p = [dots(e, W, 0x5C + k, 0x31) for k in (0, 1)]
check(p == [advance(28), advance(29)], '"Miss" is Advance\'s "MISS"')
wrong = [k for k, p in first.items() if p != advance(k[0] - 0x70 + (11 if k[1] == 0x3D else 1))]
check(len(first) >= 12 and not wrong, "the dots and colours of %d digits are Advance's %s" % (len(first), wrong[:4]))
os.remove(STATE)
print('-> ok' if not bad else '-> %d BAD' % len(bad))
sys.exit(bool(bad))
