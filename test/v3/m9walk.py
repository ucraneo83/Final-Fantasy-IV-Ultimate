import sys; sys.path.insert(0,'test')
from retro import Retro, CORES
e=Retro(CORES['.sfc'],sys.argv[1],'build/test/v3')
seq={900:'start',1100:'start',1300:'a'}
for f in range(1700):
    if f in seq: e.press(seq[f])
    e.run()
for k in sys.argv[2].split(','):
    if k.startswith('w'): e.run(int(k[1:])); continue
    e.press(k,4); e.run(30)
    W=e.wram(); x,y=W[0x1706],W[0x1707]
    print(k,'pos',x,y,'d2',W[0xd2],'a1',W[0xa1:0xa3].hex(),'tile',W[0x15c71+y*256+x])
e.frame_png('build/test/v3/m9w.png')
print('1700', e.wram()[0x1700:0x1703].hex())
