import os
import sys; sys.path.insert(0,'test')
from retro import Retro, CORES
from PIL import Image
e=Retro(CORES['.sfc'],'build/test/v3/bt_ff4u.sfc','build/test/v3')
seq={900:'start',1100:'start',1300:'a'}
for f in range(2600):
    if f in seq: e.press(seq[f])
    if f==1350:
        inv=bytearray()
        for k in range(48): inv+=bytes([(0xb0+k*3)&0xff or 1, (k%20)+1])
        if os.environ.get('INV'):
            b=bytes.fromhex(os.environ['INV']); inv[:len(b)]=b
        e.poke(0x1440, inv)
        if os.environ.get('HANDS'):
            e.poke(0x1033, bytes.fromhex(os.environ['HANDS']))
        if os.environ.get('HP'):
            e.poke(0x1007, int(os.environ['HP']).to_bytes(2,'little'))
        if os.environ.get('JOB'):
            j=e.wram()[0x1001]; e.poke(0x1001, bytes([(j&0xf0)|int(os.environ['JOB'])]))
        if os.environ.get('STATUS'):
            e.poke(0x1003, bytes([int(os.environ['STATUS'],16)]))
        if os.environ.get('MAGE'):
            e.poke(0x1000, bytes([0x83,0x02]))
            e.poke(0x1560+2*24, bytes(range(0x01,0x01+18)))
            e.poke(0x1560+3*24, bytes(range(0x19,0x19+18)))
            e.poke(0x1560+4*24, bytes(range(0x31,0x31+16)))
            e.poke(0x1009, bytes([200,0,200,0]))
    e.run()
e.save_state('build/test/v3/battle.state')
names=['b0']; e.frame_png('build/test/v3/b0.png')
for i,arg in enumerate(sys.argv[1:]):
    for k in filter(None,arg.split(',')):
        if k.startswith('w'): e.run(int(k[1:])); continue
        e.press(k,4); e.run(30)
        if os.environ.get('DUMP'): print(k, e.vram()[0xAFF0:0xB000].hex())
    e.run(30)
    if os.environ.get('SHOW'): W=e.wram(); print('hp',W[0x2007]|W[0x2008]<<8,'mp',W[0x200b],'inv',W[0x321a:0x322a].hex(),'hands',W[0x32da:0x32e2].hex(),'rec',W[0x2033:0x2037].hex())
    n=f'b{i+1}'; e.frame_png(f'build/test/v3/{n}.png'); names.append(n)
import os
if os.environ.get('DUMP'):
    V=e.vram(); W=e.wram()
    print('tile FF', V[0xAFF0:0xB000].hex())
    import struct
    ids=[struct.unpack('<H',W[0x1d000+i*18:0x1d002+i*18])[0] for i in range(160)]
    print('queued ids', sorted(set(hex(i) for i in ids if i<0x300)))
    print('buf row', W[0xc52a+0x40:0xc52a+0x40+0x40].hex())
ims=[Image.open(f'build/test/v3/{n}.png') for n in names]
o=Image.new('RGB',(256*len(ims),224))
for i,im in enumerate(ims): o.paste(im,(256*i,0))
o.resize((o.width*2,448),Image.NEAREST).save('build/test/v3/sheet.png')
