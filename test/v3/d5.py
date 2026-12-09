import sys; sys.path.insert(0,'test')
from retro import Retro, CORES
e=Retro(CORES['.sfc'],sys.argv[1],'build/test/v3')
seq={900:'start',1100:'start',1300:'a'}
for f in range(int(sys.argv[3])):
    if f in seq: e.press(seq[f])
    e.run()
    if f==1500: e.frame_png(sys.argv[2]+'_a.png')
W=e.wram(); print('map',W[0x1700:0x1703].hex(),'pos',W[0x1706],W[0x1707])
e.frame_png(sys.argv[2]+'_b.png')
for k in ('up','up','up'): e.press(k,4); e.run(30)
W=e.wram(); print('after up',W[0x1706],W[0x1707])
e.frame_png(sys.argv[2]+'_c.png')
