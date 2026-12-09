import sys; sys.path.insert(0,'test')
from retro import Retro, CORES
e=Retro(CORES['.sfc'],sys.argv[1],'build/test/v3')
seq={900:'start',1100:'start',1300:'a'}
for f in range(int(sys.argv[2]) if len(sys.argv)>2 else 1700):
    if f in seq: e.press(seq[f])
    e.run()
W=e.wram()
print('prop29',W[0xedb+58:0xedb+60].hex(),'d5',W[0xd5],'b1',W[0xb1],'1700',W[0x1700:0x1708].hex(),'a1',W[0xa1:0xa9].hex())
print('props', W[0xedb:0xedb+64].hex())
