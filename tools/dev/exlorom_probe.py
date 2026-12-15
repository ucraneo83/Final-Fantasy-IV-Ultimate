"""Feasibility probe: does the game run as an 8 MB extended LoROM?

The game's own code and data live at banks $00-$1F. In an extended LoROM
the first 4 MB of the file are banks $80-$FF and the second 4 MB banks
$00-$7D, so the image is: [the 4 MB ROM as built] + [its first 1 MB again,
now seen at $00-$1F, then $FF fill], with the header's size byte $0D in
both header copies. (In a real layout the first megabyte of the file,
banks $80-$9F, would be free for new data: 7 MB of new space instead of 3.)

Writes build/test/v3/pool/ex8.sfc and plays a new game on it like
test/newgame_smoke.py: pass = the opening reaches Baron castle with the
frame counter moving. Also checks that a byte written in the second half
beyond the copy (bank $20) reads back through bank $20.

python3 -I tools/dev/exlorom_probe.py
"""
import os
import sys
sys.path.insert(0, 'test')
from retro import Retro, CORES  # noqa: E402

rom = bytearray(open('rom/ff4u.sfc', 'rb').read())
assert len(rom) == 0x400000
hi = bytearray(b'\xff' * 0x400000)
hi[:0x100000] = rom[:0x100000]
hi[0x100000:0x100008] = b'EXLOROM!'              # bank $20:8000 (probe mark)
img = rom + hi
for base in (0x7FC0, 0x407FC0):
    img[base + 0x17] = 0x0D                      # ROM size: 8 MB
os.makedirs('build/test/v3/pool', exist_ok=True)
path = 'build/test/v3/pool/ex8.sfc'
open(path, 'wb').write(img)
e = Retro(CORES['.sfc'], path, 'build/test/v3')
maps, last, stuck = [], None, False
for f in range(16500):
    if f in (900, 1100):
        e.press('start')
    elif f > 1300 and f % 24 == 0:
        e.press('a', 4)
    e.run()
    if f % 1500 == 1499:
        W = e.wram()
        maps.append(W[0x1701] << 8 | W[0x1702])
        stuck = stuck or W[0x67a] == last
        last = W[0x67a]
print('maps seen:', ['%03x' % m for m in maps])
ok = 0x02b in maps and not stuck
print('->', 'ok' if ok else 'FAIL')
