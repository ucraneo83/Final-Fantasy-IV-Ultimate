import sys; sys.path.insert(0,'test')
from retro import Retro, CORES
O=bytes.fromhex("fa2ce91cfd00fec08c0b00")
rom=open('rom/ff4u.sfc','rb').read(); i0=rom.find(O)
s=bytes.fromhex(sys.argv[1]); r=bytearray(rom); r[i0:i0+len(s)]=s
open('build/test/v3/world/t.sfc','wb').write(r)
e=Retro(CORES['.sfc'],'build/test/v3/world/t.sfc','build/test/v3')
seq={900:'start',1100:'start',1300:'a'}
for f in range(1800):
    if f in seq: e.press(seq[f])
    e.run()
W=e.wram()
x,y=W[0x1706],W[0x1707]
print('pos',x,y)
for yy in range(y-3,y+4):
    b=0x15c71+(yy&0x3f)*256
    print(yy,' '.join('%02x'%W[b+((x+dx)&0xff)] for dx in range(-6,7)))
print('planes TL',W[0x14800:0x14810].hex(),'BL',W[0x14900:0x14910].hex())
print('9c40',W[0x19c40:0x19c60].hex())
nz=[]
for line in range(64):
    b=0x15c71+line*256
    nz.append(sum(1 for v in W[b:b+256] if v))
print('nonzero per buffer line',nz)
n=W[0x1c000]; print('calls',n)
print([ (W[0x1c002+4*i]|W[0x1c003+4*i]<<8, hex(W[0x1c004+4*i]|W[0x1c005+4*i]<<8)) for i in range(1,min(n,40)+1)])
