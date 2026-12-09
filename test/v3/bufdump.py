import sys; sys.path.insert(0,'test')
from retro import Retro, CORES
e=Retro(CORES['.sfc'],sys.argv[1],'build/test/v3')
seq={900:'start',1100:'start',1300:'a'}
for f in range(1700):
    if f in seq: e.press(seq[f])
    e.run()
W=e.wram()
print('pos',W[0x1706],W[0x1707],'F9',W[0x1cba0:0x1cba5].hex())
for y in range(24,33):
    row=[W[0x15c71+y*256+x] for x in range(12,22)]
    pr=[W[0x19c80+t*2]&3 for t in row]
    print(y,' '.join('%02x'%t for t in row),' pass',''.join('.' if p else '#' for p in pr))
e.frame_png('build/test/v3/bd.png')
