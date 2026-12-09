import sys; sys.path.insert(0,'test')
from retro import Retro, CORES
rom=sys.argv[1]
e=Retro(CORES['.sfc'],rom,'build/test/v3')
seq={900:'start',1100:'start',1300:'a'}
for f in range(1700):
    if f in seq: e.press(seq[f])
    e.run()
W=e.wram()
print('1700..',W[0x1700:0x1708].hex(),'0fdb..',W[0xfdb:0xfe8].hex(),'0711',W[0x711],'F9',W[0x1cba0:0x1cba4].hex(),'ext',W[0x1cbb0:0x1cbc0].hex())
print('buf row27',W[0x15c71+27*256:0x15c71+27*256+36].hex())
print('form',W[0x14800:0x14810].hex(),'prop',W[0xedb:0xeeb].hex())
e.frame_png('build/test/v3/m9d.png')
