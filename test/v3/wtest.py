import sys; sys.path.insert(0,'test')
from retro import Retro, CORES
O=bytes.fromhex("fa2ce91cfd00fec08c0b00")
out=sys.argv[1]
for rp in ('rom/ff4-jp1.sfc','rom/ff4u.sfc'):
    rom=open(rp,'rb').read(); i0=rom.find(O)
    for name,scr in (('ow','fefb669e00ff'),('ug','fefc6b5380ff'),('moon','fefd202080ff')):
        r=bytearray(rom); s=bytes.fromhex(scr); r[i0:i0+len(s)]=s
        open(out+'/t.sfc','wb').write(r)
        e=Retro(CORES['.sfc'],out+'/t.sfc','build/test/v3')
        seq={900:'start',1100:'start',1300:'a'}
        for f in range(1800):
            if f in seq: e.press(seq[f])
            e.run()
        W=e.wram(); print(rp,name,'map',W[0x1700:0x1703].hex(),'pos',W[0x1706],W[0x1707])
        e.frame_png('%s/%s_%s.png'%(out,name,'u' if 'u.sfc' in rp else 'v'))
        del e
