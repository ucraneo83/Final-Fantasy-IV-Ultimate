import sys, subprocess; sys.path.insert(0, 'test')
from retro import Retro, CORES
rom = 'build/test/v3/pool/ending.sfc'
subprocess.run(['python3', '-I', 'test/patch_event.py', 'rom/ff4u.sfc', rom, 'e905fd39ff'], check=True)
e = Retro(CORES['.sfc'], rom, 'build/test/v3')
seq = {900: 'start', 1100: 'start', 1300: 'a'}
for f in range(1320):
    if f in seq: e.press(seq[f])
    e.run()
for t in range(0, 15000, 1000):
    e.run(1000)
    if t == 0: e.poke(0x1040, bytes([0x14])); e.poke(0x1080, bytes([0x12]))
    W = e.wram()
    print(t, 'cut', W[0x64], 'frame', W[0x68] | W[0x69] << 8, 'dur', W[0x6a] | W[0x6b] << 8, '7d25', W[0x7d25], flush=True)
    e.frame_png('build/test/v3/pool/end_%d.png' % t)
print('before key: world', e.wram()[0x1700])
W=e.wram(); print('dbg', W[0x1f00:0x1f03].hex())
e.held.add(__import__('retro').BUTTONS['a'])
for k in range(20):
    e.run(1); W = e.wram(); print('held', k, W[0x1f00:0x1f0d].hex(), W[0x1f10:0x1f13].hex())
e.held.clear(); e.run(600)
W = e.wram()
print('after: world', W[0x1700], 'pos', W[0x1706], W[0x1707], 'veh', W[0x1704], 'sw 1280+12/13: %02x %02x' % (W[0x128c], W[0x128d]))
e.frame_png('build/test/v3/pool/end_after.png')
