"""The battle's background by the ground he stands on, on the SNES's maps too, as on Advance
(tools/gba_actors.py BtlBgV9, ex/vm9.asm BattleBg9): the water caves, the way to the moon's
core. On six maps a battle is started on a dry cell and on a wet (or the other) one; $1802
must name the background Advance's rule gives. The SNES had one a map.

  python3 test/v3/bg_ground.py
"""
import os
import re
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
sys.path[:0] = ['test', 'tools']
from retro import Retro, CORES
MAPS = (0x03A, 0x06F, 0x072, 0x0C7, 0x16E, 0x171, 0x06C)     # (the last: the map's own)


def table():
    t = open('build/u/vm9.asm').read()
    out = {}
    for m, a, n, b in re.findall(r'\.word\s+\$(\w{4})\n\s+\.byte\s+\$(\w\w)\n\s+\.word\s+(\S+)\n\s+\.byte\s+\$?(\w+)', t[t.index('BtlBgV9:'):]):
        bits = None
        if n != '0':
            lab = re.search(r'\((\w+)\)', n)[1] + ':'
            bits = [int(v, 16) for v in re.findall(r'\$(\w\w)\b', t[t.index('\n' + lab) + len(lab):][:128 * 4 + 200])][:128]
        out[int(m, 16)] = (int(a, 16), bits, int(b, 16))
    return out


def one(a):
    mid, x, y, want = a
    rom = 'build/test/v3/pool/bgv_%d.sfc' % os.getpid()
    ev = 'fe%02x%02x%02x%02xec01ff' % (mid & 255, x, y, 0x80 if mid >= 256 else 0)
    subprocess.run([sys.executable, '-I', 'test/patch_event.py', 'rom/ff4u.sfc', rom, ev], check=True, stdout=subprocess.DEVNULL)
    e = Retro(CORES['.sfc'], rom, 'build/test/v3')
    for f in range(1330):
        if f in (700, 800, 900):
            e.press('start' if f < 900 else 'a', 3)
        e.run()
    os.remove(rom)
    W = e.wram()
    if len(sys.argv) > 1:
        e.frame_png('build/test/v3/pool/bgv_%03x_%d_%d.png' % (mid, x, y))
    return mid, x, y, W[0x1802] & 0x3F, want


if __name__ == '__main__':
    T, todo = table(), []
    for m in MAPS:
        if m not in T:
            prop = open('field/data/map_prop_jp.asm').read()
            v = int(re.search(r'MapProp_%04x:\n\s+\.byte\s+\$(\w\w)' % m, prop)[1], 16)
            todo.append((m, 8, 8, v & 15 | (v & 0x40) >> 1))
            continue
        a, bits, b = T[m]
        for w, on in ((a, 0), (b, 1)):
            if bits is None:
                if not on:
                    todo.append((m, 8, 8, a))
                continue
            c = [(k & 31, k >> 5) for k in range(1024) if (bits[k >> 3] >> (k & 7) & 1) == on and 2 < k & 31 < 28 and 2 < k >> 5 < 28]
            todo.append((m,) + c[len(c) // 2] + (w,))
    bad = 0
    with ProcessPoolExecutor(5) as ex:
        for mid, x, y, got, want in ex.map(one, todo):
            print('%s $%03x at %d,%d: $1802 %02x, Advance %02x' % ('ok  ' if got == want else 'FAIL', mid, x, y, got, want), flush=True)
            bad += got != want
    print('%d maps go by the ground -> %s' % (len(T), '%d BAD' % bad if bad else 'ok'))
