"""Dialogue page turn (field/window.asm OpenDlgWindow, ULTIMATE): Advance
replaces the window's page in one frame; the SNES scrolled it up 4 px a frame
for 16 frames. Dialogue 33 (7 pages, Cecil's with his portrait) on a new
game warped to hub 351, as test/v3/face_test.py: for three page turns, the
window scroll ($BB) must go from its value straight to +64, with no value in
between, and the window on screen must not change after that frame (no
scrolling text).

  python3 -I test/v3/page_turn.py"""
import os
import subprocess
import sys
sys.path.insert(0, 'test')
from retro import Retro, CORES  # noqa: E402

OUT = 'build/test/v3/pool'
os.makedirs(OUT, exist_ok=True)
rom = OUT + '/page_turn.sfc'
script = 'e70be801e714e710' + 'fe898c2580' + 'f021' + 'ff'
subprocess.run(['python3', '-I', 'test/patch_event.py', 'rom/ff4u.sfc', rom, script], check=True)
e = Retro(CORES['.sfc'], rom, 'build/test/v3')
for f in range(1400):
    if f in (900, 1100):
        e.press('start')
    if f == 1300:
        e.press('a')
    e.run()


def window():
    """The dialogue window's inside (lines 30-97, columns 12-243): text and
    portrait, not the map around it."""
    w, h, px = e.rgb()
    return b"".join(bytes(px[(y * w + 12) * 3:(y * w + 244) * 3]) for y in range(30, 98))


def still():
    for i in range(300):
        e.run(1)
        W = e.wram()
        if W[0x6df] == 8 and W[0x6ed] == 0 and i > 30:
            return True
    return False


ok = still()
for turn in range(3):
    e.run(20)
    W = e.wram()
    b0 = W[0x6bb]
    e.press('a', 2)
    seen, final_at = [], None
    for i in range(40):
        e.run(1)
        b = e.wram()[0x6bb]
        if b != (seen[-1] if seen else b0):
            seen.append(b)
        if b == (b0 + 64) & 0xFF and final_at is None:
            final_at = i
            e.run(3)                         # (a portrait comes 2 frames later: FaceTail9)
            shot = window()
            e.frame_png('%s/page_turn_%d.png' % (OUT, turn))
    e.run(20)
    same = final_at is not None and window() == shot
    good = seen == [(b0 + 64) & 0xFF] and same
    ok &= good
    print('turn %d: scroll %d -> %s (frame %s), window then still %s %s' % (
        turn, b0, seen, final_at, same, 'ok' if good else 'FAIL'), flush=True)
print('->', 'ok' if ok else 'FAIL')
sys.exit(0 if ok else 1)
