"""The live map as text: . passable, # wall, T trigger (event), E exit,
@ the party. From a state (argv[1]) or a fresh start into Edge's trial
(argv[1] = 'start': Cecil + Edge, warped to 385 16,21; state saved
build/test/v3/pool/edge_0.st)."""
import subprocess
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'tools')
from retro import Retro, CORES  # noqa: E402
from walk import Walker  # noqa: E402
import gba_field as gf  # noqa: E402

SNES = {k: gf.FIRST_ID + i for i, (k, _) in enumerate(gf.NEW_MAPS)}
GBA = {v: k for k, v in SNES.items()}
POOL = 'build/test/v3/pool/'
ROM = POOL + 'edge.sfc'


def boot(arg):
    if arg == 'start':
        script = 'e70be801e712fdbc' + 'fe%02x%02x1580ff' % (SNES[385] & 0xFF, 0x80 | 16)
        subprocess.run(['python3', '-I', 'test/patch_event.py', 'rom/ff4u.sfc', ROM, script],
                       check=True)
        e = Retro(CORES['.sfc'], ROM, 'build/test/v3')
        seq = {900: 'start', 1100: 'start', 1300: 'a'}
        for f in range(2000):
            if f in seq:
                e.press(seq[f])
            e.run()
        w = Walker(e)
        w.idle()
        e.run(150)
        w.idle()
        e.save_state(POOL + 'edge_0.st')
        return e
    e = Retro(CORES['.sfc'], ROM, 'build/test/v3')
    e.load_state(arg)
    e.run(30)
    return e


def dump(e):
    W = e.wram()
    m = W[0x1701] << 8 | W[0x1702]
    w, h = W[0x1FCBB0 - 0x180000 + 0] if False else W[0x1CBB0], W[0x1CBB1]
    px, py = W[0x1706], W[0x1707]
    trig = {}
    for i in range(0, 0x400, 5):
        r = W[0x1D400 + i:0x1D400 + i + 5]
        if r[0] == 0 and r[1] == 0 and r[2] == 0:
            continue
        trig[(r[0], r[1])] = 'E' if r[2] != 0xFF else 'T'
    print('map $%03x (GBA %s) %dx%d party %d,%d' % (m, GBA.get(m), w, h, px, py))
    print('    ' + ''.join(str(x // 10) for x in range(w)))
    print('    ' + ''.join(str(x % 10) for x in range(w)))
    for y in range(h):
        row = ''
        for x in range(w):
            meta = W[0x15C71 + y * 0x100 + x]
            p0, p1 = W[0x19C80 + meta * 2], W[0x19C81 + meta * 2]
            c = '.' if p0 & 3 else '#'
            if (x, y) in trig and p1 & 0x80:
                c = trig[(x, y)]
            elif (x, y) in trig:
                c = trig[(x, y)].lower()
            if (x, y) == (px, py):
                c = '@'
            row += c
        print('%3d %s' % (y, row))


if __name__ == '__main__':
    dump(boot(sys.argv[1] if len(sys.argv) > 1 else 'start'))
