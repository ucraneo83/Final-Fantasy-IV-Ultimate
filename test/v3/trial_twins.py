"""R5: Palom and Porom's L/R swap (GBA script 1031 / natives 0xF7, 0xFB;
ex/sram9.asm TwinCheck9).

The new game: Cecil (11), Palom (8), Porom (9); the twins leave (special
$C8, $C9: as GBA map 398 does), Palom's entry switches set, the swap on
(TWIN_SW) with Porom's start as the destination (special $B8), warp to
Palom's first room (GBA 400, 11,11). Its entry brings Palom back alone.
Then L: Porom alone at GBA 406 (5,10); then R: Palom alone where she was.
"""
import re
import subprocess
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'tools')
from retro import Retro, CORES  # noqa: E402
import gba_events as ge  # noqa: E402
import gba_field as gf  # noqa: E402

g = open('vanilla_gba/ff4a.gba', 'rb').read()
ge.add_translated(g)
SNES = {k: gf.FIRST_ID + i for i, (k, _) in enumerate(gf.NEW_MAPS)}
asm = open('build/u/field9.asm').read()
tw_sw = int(re.search(r'^TWIN_SW = \$([0-9a-f]+)', asm, re.M).group(1), 16)
sets = next(c for c, ev in ge.TRIGGERS['gs400_entry'] if ev and ('add', 8) in ge.EVENTS[ev])
script = 'e70be801e708e709fdc8fdc9'
script += ''.join('f2%02x' % c[1] for c in sets if isinstance(c, tuple) and c[0] == 'set')
script += 'f2%02xfdb8' % tw_sw
script += 'fe%02x0b0b80ff' % (SNES[400] & 0xFF)
rom = 'build/test/v3/pool/twins.sfc'
subprocess.run(['python3', '-I', 'test/patch_event.py', 'rom/ff4u.sfc', rom, script], check=True)
e = Retro(CORES['.sfc'], rom, 'build/test/v3')
seq = {900: 'start', 1100: 'start', 1300: 'a'}
for f in range(2000):
    if f in seq:
        e.press(seq[f])
    e.run()
for k in range(6):                       # any message
    e.press('a', 4)
    e.run(30)


def state(tag):
    W = e.wram()
    ids = sorted(W[0x1000 + 0x40 * k] & 0x1F for k in range(5) if W[0x1000 + 0x40 * k])
    m = W[0x1701] << 8 | W[0x1702]
    print('%-8s map $%03x pos %d,%d party %s' % (tag, m, W[0x1706], W[0x1707], ids), flush=True)
    e.frame_png('build/test/v3/pool/twins_%s.png' % tag)
    return m, (W[0x1706], W[0x1707]), ids


a = state('palom')
e.run(60)
e.press('l', 12)
e.run(150)
b = state('L')
e.press('r', 12)
e.run(150)
c = state('R')
e.press("up", 16)                       # a step, then over and back again
e.run(30)
d0 = state('moved')
e.press('l', 12)
e.run(150)
d = state('L2')
e.press('r', 12)
e.run(150)
f = state('R2')
ok = (a[0] == SNES[400] and a[2] == [8] and b[0] == SNES[406] and b[1] == (5, 10)
      and b[2] == [9] and c[0] == SNES[400] and c[1] == a[1] and c[2] == [8]
      and d[0] == SNES[406] and d[1] == (5, 10) and f[1] == d0[1] and f[2] == [8])
print('->', 'ok' if ok else 'FAIL')
