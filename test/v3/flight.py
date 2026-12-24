"""The Lunar Whale's flight without a movie (ex/flight9.asm), both ways: the
globe it leaves sinks, the small one ahead has its own colours, then grows as
Advance's 27 pictures do and fades; the whale arrives. Until 2026-12-23 it was
garbage: 32 tiles of the SNES's moon map, long Advance's scenery.
Run from the repo root: python3 -I test/v3/flight.py [rom]
"""
import os
import subprocess
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'tools')
from retro import Retro, CORES  # noqa: E402
import gba_flight as F  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
G = open('vanilla_gba/ff4a.gba', 'rb').read()
SIZES = [[F.width(F.picture(G, F.ptr(G, F.GLOBES + 12 * n + 4) + 8 * k)) for k in range(F.FRAMES)] for n in (0, 1)]
bad = 0


def ok(c, what):
    global bad
    bad += not c
    if not c:
        print('BAD ', what)


def fly(world, start):
    """(frame, brightness aside: the box of the lit pixels round the middle
    column, mean colour of the small globe's cells) of every frame"""
    t = 'build/test/v3/flight%d_%d.sfc' % (world, os.getpid())
    subprocess.run(['python3', '-I', 'test/patch_event.py', ROM, t, 'fe%02x%s86ff' % (0xFB + world, start)],
                   check=True, stdout=subprocess.DEVNULL)
    e = Retro(CORES['.sfc'], t, 'build/test/v3')
    os.remove(t)
    go, seen, out, there = None, False, [], None
    for f in range(3200):
        if f in (900, 1100):
            e.press('start')
        elif f in (1300, 1420, 1500) and go is None:
            e.press('a')
        e.run()
        W = e.wram()
        if go is None:
            if f > 1300 and W[0x1700] == world and W[0x1704] == 6:
                go = f
            continue
        if f < go + 400:
            e.poke(0x6C3, b'\x01')                           # to the other world
        if f < go + 250:
            continue
        w, h, px = e.rgb()

        def lit(x, y):
            return max(px[3 * (w * y + x):3 * (w * y + x) + 3])
        if W[0x1700] != world:
            if there is None and lit(120, 200) > 100:
                there = f
            if there and f > there + 60:
                break
            continue
        run = [y for y in range(h) if lit(F.CX - 1, y)]
        mid = [px[3 * (w * y + x) + k] for y in range(108, 116) for x in range(116, 124) for k in range(3)]
        out.append((run, [sum(mid[k::3]) / 64 for k in range(3)], h))
    return out, there


for world, start, ahead in ((0, '96c7', 1), (2, '2014', 0)):
    out, there = fly(world, start)
    way = 'to %s' % ('Earth', 'the moon')[ahead]
    ok(there, way + ': the whale does not arrive')
    # space: the frames with a dark top left and the small globe in the middle
    tall = []
    for run, mid, h in out:
        a = b = None
        if F.CY in run or F.CY - 1 in run:
            a = b = F.CY if F.CY in run else F.CY - 1
            while a - 1 in run:
                a -= 1
            while b + 1 in run:
                b += 1
        tall.append((b - a + 1 if a is not None else 0, mid))
    small = [m for t, m in tall if 11 <= t <= 14]
    ok(len(small) > 60, way + ': the small globe is there for %d frames' % len(small))
    if small:
        r, g, b = small[len(small) // 2]
        ok(r > b + 30 if ahead else b > r + 30, way + ': the small globe is %d, %d, %d' % (r, g, b))
        k = max(i for i, (t, m) in enumerate(tall) if 11 <= t <= 14)
        grow = [t for t, m in tall[k:k + F.STEPS * (F.FRAMES - 1) - 12]]
        miss = [(f, t, SIZES[ahead][f // F.STEPS], SIZES[ahead][min(26, f // F.STEPS + 2)]) for f, t in enumerate(grow)
                if not SIZES[ahead][f // F.STEPS] - 4 <= t <= SIZES[ahead][min(26, f // F.STEPS + 2)] + 4]
        ok(len(miss) < 6, way + ': sizes unlike the pictures\': %s' % miss[:4])
        print(way, len(out), 'frames; the globe grows', grow[::24], 'arrives', bool(there))
print('flight:', 'all ok' if not bad else '%d BAD' % bad)
sys.exit(bool(bad))
