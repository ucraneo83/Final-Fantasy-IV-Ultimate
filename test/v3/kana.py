"""The battle's text tiles all arrive (ex/btl_vwf.asm BtlVwfNmi): five characters
with their commands, lists and turns; no picture may have a letter's cell that
still shows the font's own tile (kana). On a busy frame the nmi sent 40 tiles
past the vblank and the last ones were lost: the fifth command of the third
character was kana (found 2026-12-23, there since the battle's GBA font).
Run from the repo root: python3 -I test/v3/kana.py [rom]
"""
import re
import subprocess
import sys
sys.path.insert(0, 'test')
import numpy as np  # noqa: E402
from retro import Retro, CORES  # noqa: E402

SRC = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
ROM = 'build/test/v3/pool/kana.sfc'
subprocess.run(['python3', '-I', 'test/patch_event.py', SRC, ROM, 'fe00101c00ec35ff'], check=True)
FONT = bytes(int(x, 16) for x in re.findall(r'\$([0-9a-f]{2})\b', open('build/u/window_gfx.asm').read().split('WindowGfx:')[1]))
KANA = list(range(0x99, 0xB6)) + list(range(0xCA, 0xE8))
e = Retro(CORES['.sfc'], ROM, 'build/test/v3')
up, hits, looks = None, [], 0
KEYS = {260: 'up', 300: 'a', 440: 'a', 700: 'b', 800: 'b', 900: 'up', 940: 'up', 980: 'a', 1040: 'a'}
for f in range(4400):
    if f in (900, 1100, 1300):
        e.press('start' if f < 1300 else 'a')
    if f == 1330:
        C = bytes(e.wram()[0x1000:0x1040])
        for k, (cid, cls) in enumerate([(1, 0), (2, 1), (6, 5), (4, 3), (7, 6)]):
            m = bytearray(C)
            m[0:2] = bytes([0x40 | cid, cls])
            e.poke(0x1000 + 64 * k, bytes(m))
        e.poke(0x1440, bytes(b for n in range(24) for b in (0xCE + n % 12, 9)))
    e.run()
    if f < 1340:
        continue
    W = e.wram()
    if up is None:
        if W[0x1DE80] | W[0x1DE81] << 8 == 0x5642 and W[0x2007]:
            up = f
        continue
    t = f - up
    if t in KEYS:
        e.press(KEYS[t], 3)
    elif t > 1100 and t % 60 == 0:
        e.press('a', 3)
    if t > 2600:
        break
    if t % 40 == 39:                                         # nobody falls
        for k in range(5):
            e.poke(0x2007 + 0x80 * k, bytes([200, 0]))
    v = bytes(e.vram())
    ids = np.frombuffer(v[0xE000:0xE000 + 2 * 0x340], '<u2') & 0x3FF
    looks += bool(np.isin(ids, KANA).any())
    lost = {int(i) for i in ids if int(i) in KANA and v[0xA000 + 16 * i:0xA010 + 16 * i] == FONT[16 * i:16 * i + 16]}
    if lost:
        hits.append((t, len(lost)))
        if len(hits) == 1:
            e.frame_png('build/test/v3/pool/kana_bad.png')
print('%d pictures, %d with kana %s' % (looks, len(hits), hits[:8]))
good = looks > 1500 and not hits
print('->', 'ok' if good else 'BAD')
sys.exit(not good)
