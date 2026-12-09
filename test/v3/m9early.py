import sys; sys.path.insert(0,'test')
from retro import Retro, CORES
e=Retro(CORES['.sfc'],sys.argv[1],'build/test/v3')
seq={900:'start',1100:'start',1300:'a'}
for f in range(1700):
    if f in seq: e.press(seq[f])
    e.run()
    if f in (10,500,1000,1290,1310,1330,1345,1360):
        W=e.wram(); print(f,'F9',W[0x1cba0:0x1cba4].hex(),'row',W[0x1cbc0:0x1cbc8].hex(),'1700',W[0x1700:0x1703].hex())
