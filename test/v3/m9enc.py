import sys; sys.path.insert(0,'test')
from retro import Retro, CORES
e=Retro(CORES['.sfc'],sys.argv[1],'build/test/v3')
seq={900:'start',1100:'start',1300:'a'}
for f in range(1700):
    if f in seq: e.press(seq[f])
    e.run()
for i in range(120):
    e.press('up' if (i//4)%2==0 else 'down',4); e.run(24)
    W=e.wram()
    if W[0x1800] or W[0x1801]:
        print('step',i,'battle',hex(W[0x1800]),W[0x1801],'B10',W[0x1ca8c]); break
e.run(400)
W=e.wram(); print('after: 1800',hex(W[0x1800]),'1801',W[0x1801],'types',W[0x29ad:0x29b0].hex())
e.frame_png('build/test/v3/enc.png')
