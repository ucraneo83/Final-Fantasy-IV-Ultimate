"""Every chest of the Lunar Ruins' floors that the run's order may leave out: its picture
stands where Advance has it, and it gives what it holds. 451's was bare floor until
2026-12-29 (its number is on two cells). The floors by their own number, no walk.
Run from the repo root: python3 -I test/v3/ruin_chest.py [map ..]
"""
import ctypes
import os
import subprocess
import sys
sys.path[:0] = ['test', 'test/v3', 'tools']
import gba_field as gf  # noqa: E402
from retro import Retro, CORES  # noqa: E402

rom = gf.Rom(open('vanilla_gba/ff4a.gba', 'rb').read())
IDX = [a for a, _ in gf.NEW_MAPS]
bad = 0
for k in [int(a) for a in sys.argv[1:]] or [451]:
    m = gf.load_map(rom, k)
    x0, y0 = gf.bbox(m)[:2]
    cells = {}
    for P in m['planes']:
        for y, row in enumerate(P):
            for x, v in enumerate(row):
                if 0x20 <= v < 0x40 and v - 0x20 < len(m['chests']):
                    cells.setdefault(v - 0x20, (x, y))
    for i, (x, y) in sorted(cells.items()):
        c = m['chests'][i]
        P1, P2 = m['planes']
        n = next(((dx, dy, d) for dx, dy, d in ((0, 1, 'up'), (1, 0, 'left'), (-1, 0, 'right'), (0, -1, 'down'))
                  if P1[y + dy][x + dx] == 0), None)
        if not c['item'] or n is None:
            continue
        r = 'build/test/v3/pool/rc_%d.sfc' % os.getpid()
        i9 = IDX.index(k)
        mid = gf.FIRST_ID + min(i9, gf.N_REAL)
        d = {'up': 0, 'right': 1, 'down': 2, 'left': 3}[n[2]]
        ev = 'e70be801fdbde714e710e711fe%02x%02x%02x%02xff' % (mid & 255, d << 6 | x + n[0] - x0, y + n[1] - y0, 0x80)
        subprocess.run([sys.executable, '-I', 'test/patch_event.py', 'rom/ff4u.sfc', r, ev], check=True, stdout=subprocess.DEVNULL)
        e = Retro(CORES['.sfc'], r, 'build/test/v3')
        for f in range(1500):
            if f in (700, 800, 900):
                e.press('start' if f < 900 else 'a', 3)
            if i9 >= gf.N_REAL:                              # (which floor the one number for them all is)
                ctypes.memmove(e.lib.retro_get_memory_data(0) + 0x4600, bytes((i9 - gf.N_REAL,)), 1)
            e.run()
            W = e.wram()
            if f > 1000 and (W[0x1701] << 8 | W[0x1702]) == mid and W[0x6D5]:
                break
        os.remove(r)
        e.run(60)
        a = bytes(e.wram()[0x1440:0x14A0])
        for t in range(8):
            e.press(n[2], 2)
            e.run(12)
            e.press('a', 4)
            e.run(110)
            b = bytes(e.wram()[0x1440:0x14A0])
            if a != b:
                break
        new = {b[j] | (b[j + 1] & 0x80) << 1 for j in range(0, 96, 2) if b[j:j + 2] != a[j:j + 2]}
        want = c['item'] + 0x10 if c['item'] >= 0xFC else c['item']
        bad += want not in new
        print('%s map %d, chest %d,%d: %03x, got %s' % ('ok  ' if want in new else 'BAD ', k, x, y, want, ['%03x' % q for q in new]), flush=True)
        del e
print('->', '%d BAD' % bad if bad else 'ok')
sys.exit(bool(bad))
