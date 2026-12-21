"""The main menu's party blocks as Advance (W3 L2, menu/menu.asm
DrawCharBlock): three lines: name and class; "Lv nn HP cur/ max"; "MP cur/
max" (the SNES had Lv, HP and MP on a line each), from column 6, and the
portraits 8 pixels left (x 8 front row). A new game warped into Baron
Castle, the menu (X): Cecil's block (slot 0, the middle one, BG3 buffer
$7E:D600 row 13) has the level's digits at columns 8-9, "/" at column 16
on rows 13 and 14 and not on row 15, the HP digits right of the level on
the same row, and his portrait's sprites start at x 8.
Run from the repo root: python3 -I test/v3/main_blocks.py
"""
import sys
sys.path.insert(0, 'test')
from retro import Retro, CORES  # noqa: E402

OUT = 'build/test/v3/pool'
OPENING = bytes.fromhex("fa2ce91cfd00fec08c0b00")
r = bytearray(open('rom/ff4u.sfc', 'rb').read())
i0 = r.find(OPENING)
assert i0 > 0
scr = bytes([0xFE, 0x2A, 8, 10, 0, 0xFF])
r[i0:i0 + len(scr)] = scr
open(OUT + '/blocks_t.sfc', 'wb').write(r)
e = Retro(CORES['.sfc'], OUT + '/blocks_t.sfc', 'build/test/v3')
for f in range(1760):
    if f in (900, 1100, 1300):
        e.press('start' if f < 1300 else 'a')
    e.run()
e.press('x')
e.run(90)
e.frame_png(OUT + '/main_blocks.png')
W = e.wram()


def cell(row, col):
    a = 0xD600 + row * 64 + col * 2
    return W[a] | (W[a + 1] & 3) << 8


lv, hp, mhp = W[0x1002], W[0x1007] | W[0x1008] << 8, W[0x1009] | W[0x100A] << 8
digits = [cell(13, c) for c in (8, 9)]
want_lv = [0x80 + lv // 10 if lv >= 10 else 0xFF, 0x80 + lv % 10]
hp_cells = [cell(13, c) for c in (12, 13, 14, 15)]
want_hp = [0x80 + int(ch) if ch != ' ' else 0xFF for ch in '%4d' % hp]
max_cells = [cell(13, c) for c in (17, 18, 19, 20)]
want_max = [0x80 + int(ch) if ch != ' ' else 0xFF for ch in '%4d' % mhp]
slash = [cell(13, 16), cell(14, 16), cell(15, 16)]
ox = sorted(set(W[0x300 + 4 * i] for i in range(128) if W[0x301 + 4 * i] < 224 and 0x60 <= W[0x301 + 4 * i] < 0x80))
ok = (digits == want_lv and hp_cells == want_hp and max_cells == want_max
      and slash[0] == 0xC7 and slash[1] == 0xC7 and slash[2] != 0xC7 and ox and ox[0] == 8)
print('level cells %s (want %s), hp %s (want %s), max %s (want %s), "/" rows 13-15 %s, portrait x %s' % (
    [hex(x) for x in digits], [hex(x) for x in want_lv], [hex(x) for x in hp_cells], [hex(x) for x in want_hp],
    [hex(x) for x in max_cells], [hex(x) for x in want_max], [hex(x) for x in slash], ox[:4]))
print('->', 'ok' if ok else 'FAIL')
sys.exit(0 if ok else 1)
