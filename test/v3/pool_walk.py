"""R1 test: load pool floor j through the virtual id ($1DB) at its arrival
point, check the map index and take a picture. Usage: pool_walk.py j..."""
import sys, json, subprocess, ctypes as C; sys.path.insert(0, 'test')
from retro import Retro, CORES
arr = json.load(open('build/test/v3/pool_arrivals.json'))
for j in map(int, sys.argv[1:]):
    k, x, y = arr[str(j)][0], arr[str(j)][1], arr[str(j)][2] if arr[str(j)][1] is not None else 0
    if x is None:
        x, y = 10, 10
    rom = 'build/test/v3/pool/p%d.sfc' % j
    subprocess.run(['python3', '-I', 'test/patch_event.py', 'rom/ff4u.sfc', rom,
                    'fedb%02x%02x80ff' % (0x80 | x, y)], check=True)
    e = Retro(CORES['.sfc'], rom, 'build/test/v3')
    sp = e.lib.retro_get_memory_data(0)
    seq = {900: 'start', 1100: 'start', 1300: 'a'}
    for f in range(2100):
        if f in seq: e.press(seq[f])
        if f >= 1250: C.memmove(sp + 0x4600, bytes([j]), 1)
        e.run()
    W = e.wram()
    ok = W[0x1702] == 0xdb and W[0x1cba1] == 92 + j and W[0x1cba0] == 1
    e.frame_png('build/test/v3/pool/p%d_a.png' % j)
    moves = []
    for d in ('down', 'down', 'up', 'up', 'left', 'right'):
        e.press(d, 16); e.run(10); W = e.wram(); moves.append((W[0x1706], W[0x1707]))
    print('floor', j, 'gba', k, 'map', hex(W[0x1701] << 8 | W[0x1702]), 'idx', W[0x1cba1],
          'ok' if ok else 'BAD', 'start', (x, y), 'walk', moves, flush=True)
