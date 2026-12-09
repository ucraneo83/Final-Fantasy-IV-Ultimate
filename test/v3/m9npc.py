import sys; sys.path.insert(0,'test')
from retro import Retro, CORES
e=Retro(CORES['.sfc'],sys.argv[1],'build/test/v3')
seq={900:'start',1100:'start',1300:'a'}
for f in range(1700):
    if f in seq: e.press(seq[f])
    e.run()
e.press('up',4); e.run(30)
W=e.wram()
nm=W[0x14c00:0x15800]
print('pos',W[0x1706],W[0x1707],'0c',W[0x0c],'0e',W[0x0e],'3d',W[0x3d:0x3f].hex(),'nonzero npcmap',[(i,hex(v)) for i,v in enumerate(nm) if v][:20])
print('row', W[0x1cbc0:0x1cbd0].hex(), 'F9', W[0x1cba0:0x1cba4].hex())
