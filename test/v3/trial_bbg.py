"""The battle backgrounds of the new maps are Advance's (ex/vm9.asm BattleBg9;
until 2026-12-25 they all had the lunar core's): by the map's tile set and, for
some sets, the tile stood on (GBA code 0x0A7788, tables 0x0F6780).

  python3 test/v3/trial_bbg.py [map x y] [--shots]

A battle is started on each of these cells: $1802 must name the background that
the rule gives, and the picture above the windows must be nearer to Advance's
picture of it than to those of the others.
"""
import ctypes
import os
import struct
import subprocess
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'tools')
from concurrent.futures import ThreadPoolExecutor  # noqa: E402
import retro  # noqa: E402,F401  (its limit on emulators: FF4_JOBS)

CELLS = [(360,), (383,), (398,), (415,), (447,), (463,), (371,), (441,), (443,), (389,), (449,), (434,),
         (420, 7, 24), (420, 7, 22), (396, 22, 15), (444, 16, 16), (444, 17, 14), (431, 22, 15)]


def one(k, *at):
    import numpy as np
    from PIL import Image
    import gba_field as gf
    from gba_battle_bg import SNES_TO_GBA, load
    from retro import Retro, CORES
    g = open('vanilla_gba/ff4a.gba', 'rb').read()
    m = gf.load_map(gf.Rom(g), k)
    x0, y0, w, h = gf.bbox(m)
    x, y = at or (x0 + w // 2, y0 + h // 2)
    ts = {28: 17, 29: 1, 30: 1, 31: 3}.get(m['ts'], m['ts'])
    p = struct.unpack_from('<I', g, 0xF6780 + 4 * ts)[0] - 0x8000000 if ts < 28 else -1
    want = 1
    if p > 0:
        want, p = g[p], p + 1
        t = m['layers'][0][y][x] or m['layers'][1][y][x]
        while g[p]:
            if g[p] <= t <= g[p + 1]:
                want = g[p + 2]
            p += 3
    i = [a for a, _ in gf.NEW_MAPS].index(k)
    n = gf.FIRST_ID + min(i, gf.N_REAL)
    rom = 'build/test/v3/pool/bbg_%d_%d_%d.sfc' % (k, x, y)
    ev = 'fe%02x%02x%02x%02xec01ff' % (n & 255, x - x0, y - y0, 0x80 if n >= 256 else 0)
    subprocess.run([sys.executable, '-I', 'test/patch_event.py', 'rom/ff4u.sfc', rom, ev], check=True)
    e = Retro(CORES['.sfc'], rom, 'build/test/v3')
    for f in range(1330):
        if f in (700, 800, 900):
            e.press('start' if f < 900 else 'a', 3)
        e.run()
        if 860 < f < 1100 and i >= gf.N_REAL:   # (a pool floor: which one)
            ctypes.memmove(e.lib.retro_get_memory_data(0) + 0x4600, bytes([i - gf.N_REAL]), 1)
    b = e.wram()[0x1802] & 0x3F
    alt = {4: 17, 7: 18, 11: 19, 8: 20, 12: 21, 0: 22}
    got = SNES_TO_GBA[alt[b & 31] if b & 32 else b & 31] + 1
    W, H, px = e.rgb()
    pic = np.frombuffer(bytes(px), np.uint8).reshape(H, W, 3).astype(int)
    c = pic[8:136:4, 104:200:4]                 # (between the monsters and the party)
    dist = {q: np.abs(c - load(g, q - 1)[0:128:4, 104:200:4]).mean() for q in range(1, 23)}
    best = min(dist, key=dist.get)
    if '--shots' in sys.argv:
        Image.fromarray(pic.astype(np.uint8)).save('build/test/v3/pool/bbg_%d_%d_%d.png' % (k, x, y))
    os.remove(rom)
    ok = got == want == best
    print('%d (%d,%d): Advance %d, $1802 %02x = %d, looks like %d (%.0f) %s' % (
        k, x, y, want, b, got, best, dist[best], 'ok' if ok else 'FAIL'))
    return ok


def main():
    a = [int(v) for v in sys.argv[1:] if v.isdigit()]
    if a:
        return not one(*a)

    def run(c):
        r = subprocess.run([sys.executable, __file__] + [str(v) for v in c] + sys.argv[1:], capture_output=True, text=True)
        print(''.join(q + '\n' for q in r.stdout.splitlines() if 'Advance' in q) or r.stderr[-400:], end='', flush=True)
        return r.returncode == 0
    with ThreadPoolExecutor(3) as ex:
        bad = sum(not v for v in ex.map(run, CELLS))
    print('-> %s' % ('ok' if not bad else '%d FAILED' % bad))
    return bad != 0


if __name__ == '__main__':
    sys.exit(main())
