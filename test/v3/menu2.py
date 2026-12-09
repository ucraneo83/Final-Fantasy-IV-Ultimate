import sys; sys.path.insert(0,'test')
from retro import Retro, CORES
O=bytes.fromhex("fa2ce91cfd00fec08c0b00")
for rp,tag in (('rom/ff4-jp1.sfc','v'),('rom/ff4u.sfc','u')):
    rom=open(rp,'rb').read(); i0=rom.find(O)
    s=bytes.fromhex('fe000f1000ff'); r=bytearray(rom); r[i0:i0+len(s)]=s
    open('build/test/v3/world/t.sfc','wb').write(r)
    e=Retro(CORES['.sfc'],'build/test/v3/world/t.sfc','build/test/v3')
    seq={900:'start',1100:'start',1300:'a'}
    for f in range(1800):
        if f in seq: e.press(seq[f])
        e.run()
    e.press('x',4); e.run(120)
    e.frame_png('build/test/v3/menu_%s.png'%tag)
    del e
