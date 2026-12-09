import sys; sys.path.insert(0,'test')
from retro import Retro, CORES
O=bytes.fromhex("fa2ce91cfd00fec08c0b00")
REC=bytes.fromhex("00000400800410092251002400")   # MapProp_0000
out='build/test/v3/bbg'
for rp,tag in (('rom/ff4-jp1.sfc','v'),('rom/ff4u.sfc','u')):
    rom=open(rp,'rb').read(); i0=rom.find(O); j0=rom.find(REC); assert j0>0
    for spec in sys.argv[1:]:
        bg=int(spec.rstrip('a')); alt=spec.endswith('a')
        r=bytearray(rom); s=bytes.fromhex('fe00101c00ec01ff'); r[i0:i0+len(s)]=s
        r[j0]=(r[j0]&0xb0)|bg|(0x40 if alt else 0)
        open(out+'/t.sfc','wb').write(r)
        e=Retro(CORES['.sfc'],out+'/t.sfc','build/test/v3')
        seq={900:'start',1100:'start',1300:'a'}
        for f in range(2300):
            if f in seq: e.press(seq[f])
            e.run()
        W=e.wram(); print(tag,spec,'1802',hex(W[0x1802]),'mold',W[0x29a4]&7,'hi',hex(W[0x1cb96]|W[0x1cb97]<<8) if len(W)>0x1cb97 else '')
        e.frame_png('%s/b_%s_%s.png'%(out,tag,spec))
        del e
