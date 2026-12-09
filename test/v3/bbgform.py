"""Battle background tier test: formation N (0-511, its record copied into
formation 8, started by the test event) on battle background BG.
Usage: bbgform.py N BG [tag] -> build/test/v3/bbg/f_<N>_<BG>.png"""
import sys, subprocess; sys.path.insert(0, 'test')
from retro import Retro, CORES
n, bg = int(sys.argv[1]), int(sys.argv[2])
REC = bytes.fromhex("00000400800410092251002400")   # MapProp_0000
subprocess.run(['python3', '-I', 'test/patch_event.py', (sys.argv[3] if len(sys.argv) > 3 else 'rom/ff4u.sfc'), 'build/test/v3/bf.sfc', 'fe00101c00ec08ff'], check=True)
r = bytearray(open('build/test/v3/bf.sfc', 'rb').read())
r[0x070040:0x070048] = r[0x070000 + 8 * n:0x070008 + 8 * n]
j0 = r.find(REC); r[j0] = (r[j0] & 0xb0) | bg
open('build/test/v3/bf.sfc', 'wb').write(r)
e = Retro(CORES['.sfc'], 'build/test/v3/bf.sfc', 'build/test/v3')
seq = {900: 'start', 1100: 'start', 1300: 'a'}
for f in range(2500):
    if f in seq: e.press(seq[f])
    if f == 1350: e.poke(0x1007, (9999).to_bytes(2, 'little') * 2)
    e.run()
W = e.wram(); hi = W[0x1cb96] | W[0x1cb97] << 8
free = 0x200 - hi
print('formation', n, 'mold', W[0x29a4] & 7, 'types', W[0x29ad:0x29b0].hex(), 'hi', hex(hi),
      'tier', 416 if free >= 256 else 288 if free >= 128 else 160)
e.frame_png('build/test/v3/bbg/f_%d_%d%s.png' % (n, bg, '_v' if len(sys.argv) > 3 else ''))
