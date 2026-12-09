import sys; sys.path.insert(0,'test')
from retro import Retro, CORES
e=Retro(CORES['.sfc'],sys.argv[1],'build/test/v3')
seq={900:'start',1100:'start',1300:'a'}
shots=0; last=None
for f in range(int(sys.argv[3])):
    if f in seq: e.press(seq[f])
    elif f>1400 and f%40==0: e.press('a',2)
    e.run()
    if f%150==0 and f>1400:
        W=e.wram(); mp=W[0x1700:0x1703].hex()
        if mp!=last: print(f,'map',mp,'pos',W[0x1706],W[0x1707])
        last=mp
        if mp.endswith('0024') or mp=='030024':
            e.frame_png('%s/%05d.png'%(sys.argv[2],f)); shots+=1
print('shots',shots)
