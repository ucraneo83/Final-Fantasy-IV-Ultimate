"""The edges of the dialogue box on Mesen, which draws a line as its registers are written:
the box is switched on and off by two interrupts (field/window.asm update_dlg_irq), whose
writes have to fall between two lines. Until w73 they ended 8 and 13 dots into the picture:
the map showed through at the left of the lines 19 and 84, in every box (snes9x takes
registers a line at a time and shows nothing of it; found 2026-12-30). With and without a
portrait, over some frames. Skipped where that Mesen is not (test/mesen_core.py).
Run from the repo root: python3 -I test/v3/dlg_edge.py [rom]
"""
import os
import subprocess
import sys
import numpy as np
os.environ['FF4_CORE'] = 'mesen'
sys.path.insert(0, 'test')
if not os.path.exists(os.environ.get('FF4U_MESEN_PY', os.path.expanduser('~/emu/harness/mesenh-exlo-py'))):
    print('dlg_edge: skipped (no Mesen for Python) -> ok')
    sys.exit()
from retro import CORES, Retro  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
OUT = 'build/test/v3/pool/dlg_edge.sfc'
bad = 0
for what, cmd, face in (('plain', 'dc02', False), ('portrait', 'f00e', True)):
    subprocess.run([sys.executable, '-I', 'test/patch_event.py', ROM, OUT, 'fe0b0f0700' + cmd + 'ff'], check=True)
    e = Retro(CORES['.sfc'], OUT, 'build/test/v3')
    for f in range(5000):
        if f % 40 == 0 and e.wram()[0x6DF] != 8:
            e.press('a', 3)
        e.run()
        W = e.wram()
        if W[0x1702] == 0x0B and W[0x6DF] == 8 and (not face or W[0x1AF55]):
            break
    e.run(6)
    lines = set()
    for _ in range(8):
        e.run(3)
        w, h, d = e.rgb()
        a = np.frombuffer(bytes(d), np.uint8).reshape(h, w, 3).astype(int)
        # (inside the frame all lines are alike at both borders: grey, white, grey, blue)
        for y in range(19, 87):
            if np.abs(a[y, 0:3] - a[50, 0:3]).max() > 40 or np.abs(a[y, 236:240] - a[50, 236:240]).max() > 40:
                lines.add(y)
    seen = bool(W[0x1AF55]) == face and W[0x6DF] == 8
    ok = seen and not lines
    bad += not ok
    print('ok  ' if ok else 'BAD ', '%s: a box up %s, lines with something else at an edge: %s' % (what, seen, sorted(lines)), flush=True)
    e.frame_png('build/test/v3/pool/dlg_edge_%s.png' % what)
    del e
print('-> ok' if not bad else '-> %d BAD' % bad)
sys.exit(bad > 0)
