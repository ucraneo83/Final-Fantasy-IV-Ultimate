import sys; sys.path.insert(0,'test')
from retro import Retro, CORES
O=bytes.fromhex("fa2ce91cfd00fec08c0b00")
rom=open('rom/ff4u.sfc','rb').read(); i0=rom.find(O)
s=bytes.fromhex('fe1705040000e70efdbeff'); r=bytearray(rom); r[i0:i0+len(s)]=s
open('build/test/v3/world/t.sfc','wb').write(r)
e=Retro(CORES['.sfc'],'build/test/v3/world/t.sfc','build/test/v3')
seq={900:'start',1100:'start',1300:'a'}
for f in range(2100):
    if f in seq: e.press(seq[f])
    e.run()
def party(W): return [W[0x1000+0x40*k]&0x1f for k in range(5)]
W=e.wram(); print('menu open party',party(W)); e.frame_png('build/test/v3/roster_a.png')
for k in ['down']*5+['a']:
    e.press(k,4); e.run(20)
W=e.wram(); print('after add Yang',party(W), 'lvl', [W[0x1002+0x40*k] for k in range(5)]); e.frame_png('build/test/v3/roster_b.png')
e.press('up',4); e.run(20); e.press('a',4); e.run(30)
W=e.wram(); print('after Cid out',party(W)); e.frame_png('build/test/v3/roster_c.png')
e.press('b',4); e.run(200)
W=e.wram(); print('after exit map',W[0x1700:0x1703].hex(),party(W)); e.frame_png('build/test/v3/roster_d.png')
