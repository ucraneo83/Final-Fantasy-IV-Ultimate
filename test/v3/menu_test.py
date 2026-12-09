import sys; sys.path.insert(0,'test')
from retro import Retro, CORES
e=Retro(CORES['.sfc'],'rom/ff4u.sfc','build/test/v3')
e.run(2)
e.load_state('build/test/v3/field.state')
e.run(5)
steps=[('x','menu')]+[(b,n) for b,n in (x.split(':') for x in sys.argv[1:])]
for b,n in steps:
    if b!='-': e.press(b,4)
    e.run(60)
    e.frame_png(f'build/test/v3/{n}.png')
    W=e.wram(); print(n, W[0x16a3:0x16a7].hex(), W[0x1e000:0x1e00a].hex())
