import sys; sys.path.insert(0,'test')
from retro import Retro, CORES
e=Retro(CORES['.sfc'],sys.argv[1],'build/test/v3')
seq={900:'start',1100:'start',1300:'a'}
for f in range(1700):
    if f in seq: e.press(seq[f])
    e.run()
inv0=bytes(e.wram()[0x1440:0x14a0])
for k in sys.argv[2].split(','):
    if k.startswith('w'): e.run(int(k[1:])); continue
    e.press(k,4); e.run(30)
W=e.wram(); inv=bytes(W[0x1440:0x14a0])
print('inv changes',[(i//2, inv0[i:i+2].hex(), inv[i:i+2].hex()) for i in range(0,96,2) if inv0[i:i+2]!=inv[i:i+2]])
print('08fb',hex(W[0x8fb]),'id8',W[0x1ca88],'trig',W[0x19d00:0x19d14].hex(),'0711',W[0x711],'0fe7',hex(W[0xfe7]))
