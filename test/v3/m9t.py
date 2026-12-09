import sys; sys.path.insert(0,'test')
from retro import Retro, CORES
e=Retro(CORES['.sfc'],sys.argv[1],'build/test/v3')
seq={900:'start',1100:'start',1300:'a'}
for f in range(2000):
    if f in seq: e.press(seq[f])
    e.run()
    if f>=1300 and f%50==0:
        W=e.wram()
        print(f,'7a',W[0x7a],'7b',W[0x7b],'ab',W[0xab],'ac',W[0xac],'d5',W[0xd5],'b1',W[0xb1],'d1',W[0xd1],'1700',W[0x1700:0x1703].hex(),'pos',W[0x1706],W[0x1707],'stack',W[0x1f00:0x1f10].hex() if False else '')
