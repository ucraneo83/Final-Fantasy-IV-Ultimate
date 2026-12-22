"""Both layers of a two-layer map follow the party: Kaipo's inn (map $010, 32 x
32), in at 20,14 and across to the bedroom (scripted steps: guards stand in
the way in a new game), then the menu and back. Until
2026-12-22 the back layer of a small map was only drawn around its entrance.
  python3 -I test/v3/inn_layers.py [rom]"""
import os
import subprocess
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'test/v3')
from play_lib import Player  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
OUT = 'build/test/v3/pool/'
os.makedirs(OUT, exist_ok=True)
rom = OUT + 'inn_layers.sfc'
subprocess.run(['python3', '-I', 'test/patch_event.py', ROM, rom, 'fe10140e00' + 'c0' * 2 + 'c3' * 18 + 'ff'], check=True)
p = Player('inn_layers', rom)
e = p.e
for f in range(1700):
    if f in (900, 1100):
        e.press('start')
    if f == 1300:
        e.press('a')
    e.run()
p.idle()
print('across', p.where(), flush=True)
if p.w.pos()[1:] != (2, 13):
    p.note('route', 0, 'not in the bedroom')
p.w.go(4, 12)
e.press('x', 3)
e.run(120)
e.press('b', 3)
e.run(150)
p.w.go(12, 12)
print('after the menu', p.where(), flush=True)
p.done()
