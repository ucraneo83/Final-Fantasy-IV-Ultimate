import sys; sys.path.insert(0,'test')
from retro import Retro, CORES
e=Retro(CORES['.sfc'],'build/test/v3/sweep/t.sfc','build/test/v3')
seq={900:'start',1100:'start',1300:'a'}
for f in range(1700):
    if f in seq: e.press(seq[f])
    e.run()
W=e.wram()
print('pal0', W[0x0cdb:0x0cdb+32].hex())
print('pal1', W[0x0cfb:0x0cfb+32].hex())
print('1700',W[0x1700:0x1703].hex(),'fdb', W[0x0fdb:0x0fe8].hex())
x,y=W[0x1706],W[0x1707]
for yy in range(0,12): print(' '.join('%02x'%W[0x15c71+yy*256+xx] for xx in range(0,20)))
