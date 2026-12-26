"""Advance's Config screen (menu/config9.asm): a new game warped into Baron
Castle ($02A), the menu (X), Config (6 down), then:
  Auto-Dash (row 3): a new game's is OFF; right turns it ON (SRAM DASH9_CFG bit 0)
  Battle Speed (row 1): right adds 1 ($16ac)
  Window Color (row 5): A opens Advance's window, right on R raises its
  level and A keeps it: $16aa's red up; again, right on G and B (cancel):
  $16aa as before
And the screen shows Advance's rows (shots build/test/v3/pool/config9.png,
config9_color.png). Then the values as on Advance: A, left / right, A (kept) or B (not).

  python3 -I test/v3/config_menu.py [rom]"""
import ctypes as C
import sys
sys.path.insert(0, 'test')
from retro import Retro, CORES  # noqa: E402
sys.path.insert(0, 'test/v3')
import menu_frames  # noqa: E402

OUT = 'build/test/v3/pool'
ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
OPENING = bytes.fromhex("fa2ce91cfd00fec08c0b00")
CFG = 0x470E                    # DASH9_CFG: SRAM $70:470E
r = bytearray(open(ROM, 'rb').read())
i0 = r.find(OPENING)
assert i0 > 0
scr = bytes([0xFE, 0x2A, 8, 10, 0, 0xFF])
r[i0:i0 + len(scr)] = scr
open(OUT + '/config_t.sfc', 'wb').write(r)
e = Retro(CORES['.sfc'], OUT + '/config_t.sfc', 'build/test/v3')
for f in range(1760):
    if f in (900, 1100, 1300):
        e.press('start' if f < 1300 else 'a')
    e.run()


def sram(off):
    p = e.lib.retro_get_memory_data(0)
    return C.string_at(p + off, 1)[0]


def press(b, n=1, wait=24):
    for _ in range(n):
        e.press(b)
        e.run(wait)


press('x', wait=90)
press('down', 6)
press('a', wait=90)
e.frame_png(OUT + '/config9.png')
frames = menu_frames.broken(e.vram())
W = e.wram()
dash0, speed0, col0 = sram(CFG) & 1, W[0x16ac], W[0x16aa] | W[0x16ab] << 8
press('down', 3)                                  # row 3: Auto-Dash
press('right')
dash1 = sram(CFG) & 1
press('up', 2)                                    # row 1: Battle Speed
press('right')
speed1 = e.wram()[0x16ac]
press('down', 4)                                  # row 5: Window Color
press('a', wait=40)
press('right', 2)                                 # R + 2
e.frame_png(OUT + '/config9_color.png')
frames += menu_frames.broken(e.vram())
press('a', wait=40)                               # A: keep it
W = e.wram()
col1 = W[0x16aa] | W[0x16ab] << 8
press('a', wait=40)
press('down')
press('right', 2)                                 # G + 2, then B: cancel
press('b', wait=40)
W = e.wram()
col2 = W[0x16aa] | W[0x16ab] << 8
ok_dash = dash0 == 0 and dash1 == 1
ok_speed = speed1 == min(5, speed0 + 1)
ok_col = ((col1 & 31) > (col0 & 31) and (col1 >> 5 & 31) == (col0 >> 5 & 31)
          and abs((col1 >> 10) - (col0 >> 10)) <= 2    # (levels: blue 12 -> level 3 -> 13)
          and col2 == col1)
print('dash bit %d -> %d %s; battle speed %d -> %d %s; window colour $%04x -> $%04x, cancelled $%04x %s' % (
    dash0, dash1, 'ok' if ok_dash else 'FAIL', speed0, speed1, 'ok' if ok_speed else 'FAIL',
    col0, col1, col2, 'ok' if ok_col else 'FAIL'))
# Advance's way: A, the hand goes to the value, A keeps it, B does not
SEL = 0x1B56
press('up', 5)                                    # row 0: Battle Mode
steps = [e.wram()[0x16be]]
press('a', wait=40)
press('right', wait=40)
steps.append((e.wram()[SEL], e.wram()[0x16be]))
press('b', wait=40)
steps.append(e.wram()[0x16be])
press('a', wait=40)
press('right', wait=40)
press('a', wait=40)
steps.append(e.wram()[0x16be])
press('down')                                     # Battle Speed: to 6, no further
press('a', wait=40)
press('right', 7, 30)
press('a', wait=40)
steps.append(e.wram()[0x16ac])
press('down', 2)                                  # Auto-Dash off
press('a', wait=40)
press('left', wait=40)
e.frame_png(OUT + '/config9_value.png')
press('a', wait=40)
steps.append(sram(CFG) & 1)
frames += menu_frames.broken(e.vram())
ok_step = steps == [0, (1, 0), 0, 1, 5, 0]
print('the value step', steps, 'ok' if ok_step else 'FAIL')
print('broken window frames (Config, Window Color):', frames or 'none')
good = ok_dash and ok_speed and ok_col and ok_step and not frames
print('->', 'ok' if good else 'FAIL')
sys.exit(0 if good else 1)
