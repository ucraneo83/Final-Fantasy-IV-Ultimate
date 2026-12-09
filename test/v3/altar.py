import sys; sys.path.insert(0,'test')
from retro import Retro, CORES
O=bytes.fromhex("fa2ce91cfd00fec08c0b00")
rom=open('rom/ff4u.sfc','rb').read(); i0=rom.find(O)
s=bytes.fromhex('fe1705060000e70eff'); r=bytearray(rom); r[i0:i0+len(s)]=s
open('build/test/v3/world/t.sfc','wb').write(r)
e=Retro(CORES['.sfc'],'build/test/v3/world/t.sfc','build/test/v3')
seq={900:'start',1100:'start',1300:'a'}
for f in range(1900):
    if f in seq: e.press(seq[f])
    if 1300<f<1500:
        W=e.wram(); e.poke(0x1289, bytes([W[0x1289]|1]))
    e.run()
W=e.wram(); print('pos',W[0x1706],W[0x1707])
e.press('up',8); e.run(150)
e.frame_png('build/test/v3/altar.png')
