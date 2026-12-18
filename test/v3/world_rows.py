"""World map rows (ex/world9.asm DecodeWorldRow9 / ModOverworld9): during
the opening's flight over the overworld, every row of the decoded row
buffer ($7F:5C71 + (row & 63) * $100) within 28 rows of the airship must be
the row tools/gba_world.py made (build/u/world9.asm, WorldRows9_0), but for
x 96-127, where the events' changes go (ModOverworld9). Until 2026-12-18
ModOverworld9's scratch bytes sat in the buffer's slot 63: rows 63, 127,
191, 255 lost x 207-238 (a band of sea across the flight).

  python3 -I test/v3/world_rows.py"""
import os
import re
import sys
sys.path.insert(0, 'test')
from retro import Retro, CORES  # noqa: E402

src = open('build/u/world9.asm').read()
blocks = dict(re.findall(r'^(WorldRow9_0_\d+):\n((?:\s+\.byte[^\n]*\n)+)', src, re.M))


def row(y):
    b = [int(x, 16) for x in re.findall(r'\$([0-9a-fA-F]{2})', blocks['WorldRow9_0_%d' % y])]
    out, i = [], 0
    while i < len(b):
        if b[i] == 0xFF:
            out += [b[i + 2]] * (b[i + 1] + 1)
            i += 3
        else:
            out.append(b[i])
            i += 1
    return out


e = Retro(CORES['.sfc'], 'rom/ff4u.sfc', 'build/test/v3')
ok, checked = True, 0
FRAMES = (1960, 2000, 2040, 2080, 2120)
for f in range(max(FRAMES) + 1):
    if f in (900, 1100):
        e.press('start')
    if f == 1300:
        e.press('a')
    e.run()
    if f not in FRAMES:
        continue
    W = e.wram()
    if W[0x1700] != 0 or W[0x1702] != 0:
        print('frame %d: not on the overworld' % f)
        ok = False
        continue
    y0 = W[0x1707]
    bad = []
    for y in range(y0 - 28, y0 + 29):
        want = row(y & 255)
        have = W[0x15C71 + (y & 63) * 0x100:0x15C71 + (y & 63) * 0x100 + 256]
        n = sum(1 for x in range(256) if not 96 <= x < 128 and have[x] != want[x])
        checked += 1
        if n:
            bad.append((y & 255, n))
    ok &= not bad
    print('frame %d, airship row %d: rows differing %s' % (f, y0, bad or 'none'), flush=True)
print('rows checked %d -> %s' % (checked, 'ok' if ok else 'FAIL'))
sys.exit(0 if ok else 1)
