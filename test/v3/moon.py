import sys, subprocess; sys.path.insert(0, 'test')
from retro import Retro, CORES
x, y, veh = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 6
rom = 'build/test/v3/pool/moon.sfc'
subprocess.run(['python3', '-I', 'test/patch_event.py', 'rom/ff4u.sfc', rom, 'fefd%02x%02x%02xff' % (x, y, veh)], check=True)
e = Retro(CORES['.sfc'], rom, 'build/test/v3')
seq = {900: 'start', 1100: 'start', 1300: 'a'}
for f in range(2300):
    if f in seq: e.press(seq[f])
    e.run()
W = e.wram(); print('world', W[0x1700], 'pos', W[0x1706], W[0x1707], 'veh', W[0x1704])
e.frame_png('build/test/v3/pool/moon_%d_%d.png' % (x, y))
for k in sys.argv[4:]:
    e.press(k, 16); e.run(40); W = e.wram(); print(k, W[0x1700], W[0x1702], 'pos', W[0x1706], W[0x1707], 'veh', W[0x1704])
e.frame_png('build/test/v3/pool/moon_after.png')
