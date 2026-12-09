import sys; sys.path.insert(0,'test')
from retro import Retro, CORES
O=bytes.fromhex("fa2ce91cfd00fec08c0b00")
for rp,tag in (('rom/ff4-jp1.sfc','v'),('rom/ff4u.sfc','u')):
    rom=open(rp,'rb').read(); i0=rom.find(O)
    s=bytes.fromhex('fefb637a00ff'); r=bytearray(rom); r[i0:i0+len(s)]=s
    open('build/test/v3/world/t.sfc','wb').write(r)
    e=Retro(CORES['.sfc'],'build/test/v3/world/t.sfc','build/test/v3')
    seq={900:'start',1100:'start',1300:'a'}
    for f in range(1900):
        if f in seq: e.press(seq[f])
        if 1300<=f<=1500:
            W=e.wram(); e.poke(0x1281, bytes([W[0x1281]|0x40]))
        e.run()
    W=e.wram(); print(tag,'map',W[0x1700:0x1703].hex(),'pos',W[0x1706],W[0x1707],'sw',hex(W[0x1281]))
    e.frame_png('build/test/v3/world/mist_%s.png'%tag)
    del e
