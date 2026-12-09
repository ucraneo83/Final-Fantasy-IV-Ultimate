import sys, subprocess; sys.path.insert(0, 'test')
from retro import Retro, CORES
rom = 'build/test/v3/pool/hub.sfc'
subprocess.run(['python3', '-I', 'test/patch_event.py', 'rom/ff4u.sfc', rom, 'feb08c2580ff'], check=True)
for case in sys.argv[1:] or ('sealed', 'open', 'done'):
    e = Retro(CORES['.sfc'], rom, 'build/test/v3')
    seq = {900: 'start', 1100: 'start', 1300: 'a'}
    for f in range(2200):
        if f in seq: e.press(seq[f])
        e.run()
    W = e.wram()
    if case == 'open':
        e.poke(0x128c, bytes([W[0x128c] | 0x10])); e.poke(0x1001, bytes([4]))
    if case == 'done':
        e.poke(0x128c, bytes([W[0x128c] | 0x10])); e.poke(0x1001, bytes([4])); e.poke(0x128d, bytes([W[0x128d] | 0x10]))
    for k in range(3):
        e.press('up', 16); e.run(20)
        W = e.wram(); print(' step', k, W[0x1706], W[0x1707], 'evt', W[0x09d3:0x09d5].hex(), 'b2', W[0xb2] if False else '')
        e.frame_png('build/test/v3/pool/hub_%s_%d.png' % (case, k))
    for k in range(3):
        e.press('a', 4); e.run(40)
        e.frame_png('build/test/v3/pool/hub_%s_t%d.png' % (case, k))
    W = e.wram()
    print(case, 'map', hex(W[0x1701] << 8 | W[0x1702]), 'pos', W[0x1706], W[0x1707], flush=True)
    e.frame_png('build/test/v3/pool/hub_%s.png' % case)
