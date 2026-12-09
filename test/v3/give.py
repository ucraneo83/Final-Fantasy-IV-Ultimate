import sys; sys.path.insert(0,'test')
from retro import Retro, CORES
e=Retro(CORES['.sfc'],'build/test/v3/give.sfc','build/test/v3')
seq={900:'start',1100:'start',1300:'a'}
for f in range(1700):
    if f in seq: e.press(seq[f])
    e.run()
W=e.wram(); print('inv', W[0x1440:0x1450].hex())
for k in ['x','w60','a','w60']:
    if k[0]=='w': e.run(int(k[1:])); continue
    e.press(k,4); e.run(30)
e.frame_png('build/test/v3/give.png')
