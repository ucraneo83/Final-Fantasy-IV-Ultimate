import sys; sys.path.insert(0,'test')
from retro import Retro, CORES
O=bytes.fromhex("fa2ce91cfd00fec08c0b00")
rom=open(sys.argv[1],'rb').read(); i0=rom.find(O)
s=bytes.fromhex(sys.argv[2]); r=bytearray(rom); r[i0:i0+len(s)]=s
open('build/test/v3/world/t.sfc','wb').write(r)
e=Retro(CORES['.sfc'],'build/test/v3/world/t.sfc','build/test/v3')
seq={900:'start',1100:'start',1300:'a'}
for f in range(1800):
    if f in seq: e.press(seq[f])
    e.run()
tag=sys.argv[3]; n=0
for k in sys.argv[4].split(','):
    d,c=k[0],int(k[1:])
    m={'u':'up','d':'down','l':'left','r':'right','a':'a','w':None}[d]
    for _ in range(c):
        W=e.wram(); p0=(W[0x1706],W[0x1707])
        if m: e.press(m,16)
        e.run(16)
        W=e.wram()
        if W[0x1700:0x1703].hex() not in ('000000','010100','020200'): break
        if m and (W[0x1706],W[0x1707])==p0:
            for _ in range(80): e.press('a',4); e.run(20)    # a battle: fight
            e.run(200)
    W=e.wram(); print(k,'map',W[0x1700:0x1703].hex(),'pos',W[0x1706],W[0x1707],'battle?',W[0x85])
    e.frame_png('build/test/v3/world/%s_%d.png'%(tag,n)); n+=1
