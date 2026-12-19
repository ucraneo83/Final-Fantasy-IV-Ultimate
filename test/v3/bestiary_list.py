"""Advance's bestiary list (menu/bestiary9.asm): kills put in save ram
(Goblin 513, Helldiver 2, Insectus 768, GBA monster 260: 5), Config ->
Bestiary: the screen must show every text tile it uses as drawn (VRAM =
the VWF stage for each BG1 cell's tile: a batch sent out of vblank was
lost once, leaving the Config screen's text), R must turn to the second
page (entries 10-18), B go back to Config's Bestiary row.
Shot in build/test/v3/pool/bestiary_list.png.

  python3 -I test/v3/bestiary_list.py [rom]"""
import ctypes as C
import sys
sys.path.insert(0, 'test')
from retro import Retro, CORES  # noqa: E402

OUT = 'build/test/v3/pool'
ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
OPENING = bytes.fromhex("fa2ce91cfd00fec08c0b00")
r = bytearray(open(ROM, 'rb').read())
i0 = r.find(OPENING)
scr = bytes([0xFE, 0x2A, 8, 10, 0, 0xFF])
r[i0:i0 + len(scr)] = scr
open(OUT + '/bl_t.sfc', 'wb').write(r)
e = Retro(CORES['.sfc'], OUT + '/bl_t.sfc', 'build/test/v3')
for f in range(1760):
    if f in (900, 1100, 1300):
        e.press('start' if f < 1300 else 'a')
    e.run()
p = e.lib.retro_get_memory_data(0)


def kill(gid, n):
    off = 0x4400 + 2 * gid if gid < 256 else 0x4710 + 2 * (gid - 256)
    C.memmove(p + off, bytes([n & 255, n >> 8]), 2)


kill(0, 513)
kill(2, 2)
kill(4, 768)
kill(260, 5)


def press(b, n=1, wait=24):
    for _ in range(n):
        e.press(b)
        e.run(wait)


press('x', wait=90)
press('down', 6)
press('a', wait=90)
press('down', 6)
press('a', wait=90)
e.frame_png(OUT + '/bestiary_list.png')
V, W = e.vram(), e.wram()
bad = 0
seen = 0
for y in range(28):
    for x in range(32):
        a = (0x6000 + y * 32 + x) * 2
        t = (V[a] | V[a + 1] << 8) & 0x3ff
        if 256 <= t < 576:
            seen += 1
            va = (0x2000 + t * 8) * 2
            st = 0x1c000 + (t - 256) * 16
            bad += V[va:va + 16] != W[st:st + 16]
top0 = W[0x1b82] | W[0x1b83] << 8
press('r', wait=40)
W = e.wram()
top1 = W[0x1b82] | W[0x1b83] << 8
press('b', wait=90)
W = e.wram()
row = W[0x1b48]
good = seen > 40 and bad == 0 and top0 == 0 and top1 == 9 and row == 6
print('text tiles on screen %d, not as drawn %d; page %d -> %d; back on Config row %d %s' % (
    seen, bad, top0, top1, row, 'ok' if good else 'FAIL'))
print('->', 'ok' if good else 'FAIL')
sys.exit(0 if good else 1)
