import sys; sys.path.insert(0,'test')
from retro import Retro, CORES
e=Retro(CORES['.sfc'],sys.argv[1],'build/test/v3')
seq={900:'start',1100:'start',1300:'a'}
for f in range(1700):
    if f in seq: e.press(seq[f])
    if f==1690: e.poke(0x1040, bytes([0x07, 0x06]))
    e.run()
for k in ['up','w90','a','w60']:
    if k.startswith('w'): e.run(int(k[1:]))
    else: e.press(k,4); e.run(30)
e.run(500)
for k in range(5,13):
    b=0x2000+k*0x80; e.poke(b+7, bytes([1,0])); e.poke(b+0x71, bytes([0]))
for i in range(40):
    e.press('a',4); e.run(60)
for i in range(12):
    e.press('a',4); e.run(60)
W=e.wram()
inv=bytes(W[0x1440:0x14a0])
print('inv', [(inv[i:i+2].hex()) for i in range(0,96,2) if inv[i]])
print('sw5d', W[0x1280+0x5d//8]>>(0x5d&7)&1, '1700', W[0x1700:0x1703].hex())
e.frame_png('build/test/v3/gw.png')
