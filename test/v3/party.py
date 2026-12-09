import sys; sys.path.insert(0,'test')
from retro import Retro, CORES
O=bytes.fromhex("fa2ce91cfd00fec08c0b00")
rom=open('rom/ff4u.sfc','rb').read(); i0=rom.find(O)
s=bytes.fromhex('fe000f1000e702e940fdc2e940e702ff'); r=bytearray(rom); r[i0:i0+len(s)]=s
open('build/test/v3/world/t.sfc','wb').write(r)
e=Retro(CORES['.sfc'],'build/test/v3/world/t.sfc','build/test/v3')
seq={900:'start',1100:'start',1300:'a'}
def party(W): return [(W[0x1000+0x40*k]&0x1f, W[0x1007+0x40*k]|W[0x1008+0x40*k]<<8) for k in range(5)]
done=set()
for f in range(3600):
    if f in seq: e.press(seq[f])
    e.run()
    if f%300==0 and f>=1500:
        W=e.wram(); S=e.sram()
        rec=S[0x4000+2*0x40:0x4000+3*0x40]
        print(f,'party',party(W),'EXT9[2] id',rec[0]&0x1f,'hp',rec[7]|rec[8]<<8)
        if rec[0] and 'poke' not in done:
            import ctypes as C
            ptr=e.lib.retro_get_memory_data(0); C.memmove(ptr+0x4000+2*0x40+7, bytes([0x34,0x02]), 2)
            done.add('poke')
