import sys; sys.path.insert(0,'test')
from retro import Retro, CORES
e=Retro(CORES['.sfc'],'rom/ff4u.sfc','build/test/v3')
e.run(2)
e.load_state('build/test/v3/field.state')
e.run(5)
e.poke(0x1e7fe, bytes(1)); e.poke(0x1e800, bytes(256))
e.press('x',4)
N=int(sys.argv[1]) if len(sys.argv)>1 else 40
for i in range(N):
    e.run(1)
W=e.wram()
n=W[0x1e7fe]
print('crumbs',n, list(W[0x1e801:0x1e801+n]))
print('timer',W[0x16a3:0x16a7].hex())
e.frame_png('build/test/v3/menu.png')
W=e.wram()
import struct
print('str', W[0x1e110:0x1e110+16].hex())
st=W[0x1c000:0x1e000]
def show(tile,n):
    for r in range(8):
        line=''
        for t in range(n):
            o=(tile-256+t)*16+r*2
            p0,p1=st[o],st[o+1]
            for b in range(7,-1,-1):
                v=((p0>>b)&1)|(((p1>>b)&1)<<1)
                line+='.#o@'[v] if v!=1 else ' '
        print(line)
show(640,12)
V=e.vram()
print('vram $3400:', V[0x6800:0x6800+48].hex())
print('stage     :', st[(640-256)*16:(640-256)*16+48].hex())
print('q', W[0x1e008:0x1e00a].hex(), W[0x1e010:0x1e020].hex(), 'active', W[0x1e1a8:0x1e1aa].hex(), '$88', W[0x188])
