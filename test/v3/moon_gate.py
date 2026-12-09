import sys, subprocess; sys.path.insert(0, 'test')
from retro import Retro, CORES
rom = 'build/test/v3/pool/moon.sfc'
subprocess.run(['python3', '-I', 'test/patch_event.py', 'rom/ff4u.sfc', rom, 'fefd2f3b00ff'], check=True)
for cleared in (0, 1):
    e = Retro(CORES['.sfc'], rom, 'build/test/v3')
    seq = {900: 'start', 1100: 'start', 1300: 'a'}
    for f in range(2300):
        if f in seq: e.press(seq[f])
        e.run()
    if cleared: e.poke(0x128c, bytes([e.wram()[0x128c] | 1]))
    e.press('left', 16); e.run(200)
    W = e.wram()
    print('cleared', cleared, 'world', W[0x1700], 'map', hex(W[0x1701] << 8 | W[0x1702]), 'pos', W[0x1706], W[0x1707])
    e.frame_png('build/test/v3/pool/gate_%d.png' % cleared)
W = e.wram()
for (x, y) in ((46, 59), (61, 23), (46, 58), (45, 59)):
    t = W[0x10000 + y * 256 + x]
    print((x, y), 'id', hex(t), 'props', W[0x19c80 + 2 * t:0x19c80 + 2 * t + 2].hex())
