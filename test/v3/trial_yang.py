import sys, subprocess; sys.path.insert(0, 'test')
from retro import Retro, CORES
rom = 'build/test/v3/pool/yang.sfc'
subprocess.run(['python3', '-I', 'test/patch_event.py', 'rom/ff4u.sfc', rom, 'fecd113a80ff'], check=True)
e = Retro(CORES['.sfc'], rom, 'build/test/v3')
seq = {900: 'start', 1100: 'start', 1300: 'a'}
for f in range(2200):
    if f in seq: e.press(seq[f])
    if f == 1350: e.poke(0x1007, (9999).to_bytes(2, 'little') * 2)
    e.run()
shots = 0
for step in range(7):
    W = e.wram()
    before = (W[0x1706], W[0x1707])
    e.press('up', 16); e.run(30)
    for k in range(3):
        e.press('a', 4); e.run(40)
        if step >= 4: e.frame_png('build/test/v3/pool/yang_s%d_%d.png' % (step, k)); print('   a', k, '%02x' % e.wram()[0x1294], e.wram()[0x09d3:0x09d5].hex())
    W = e.wram()
    inb = W[0x0100] if False else None
    print('step', step, 'pos', W[0x1706], W[0x1707], 'battle id', hex(W[0x1800] | W[0x1801] << 8), 'sw a0-a7 %02x' % W[0x1294], flush=True)
    if step % 4 == 0:
        e.frame_png('build/test/v3/pool/yang_%02d.png' % step)
    if W[0x1707] <= 19: break
