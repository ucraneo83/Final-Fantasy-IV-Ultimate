"""Equip menu with 9-bit items poked in: who can equip each (ItemMask9).
Usage: eq9.py job name:keys ..."""
import sys; sys.path.insert(0,'test')
from retro import Retro, CORES
from PIL import Image
job=int(sys.argv[1])
def setup(e):
    e.poke(0x1000, bytes([0x83,0x02]))
    j=e.wram()[0x1001]; e.poke(0x1001, bytes([(j&0xf0)|job]))
    ids=[0x111,0x112,0x113,0x10c,0x10e,0x114,0x117,0x116,0x13e,0x131,0x136,0x12e,0x130]
    inv=bytearray()
    for k in range(48):
        if k<len(ids): i=ids[k]; inv+=bytes([i&0xff, 1|((i>>8)<<7)])
        else: inv+=bytes([0,0])
    e.poke(0x1440, inv)
for arg in sys.argv[2:]:
    name, keys = arg.split(':')
    e=Retro(CORES['.sfc'],'rom/ff4u.sfc','build/test/v3')
    e.run(2); e.load_state('build/test/v3/field.state'); setup(e); e.run(5)
    for k in keys.split(','):
        if k.startswith('w'): e.run(int(k[1:])); continue
        e.press(k,4); e.run(40)
    e.run(30)
    e.frame_png(f'build/test/v3/{name}.png')
    print(name, 'hands', e.wram()[0x1033:0x1037].hex(), 'inv', e.wram()[0x1440:0x1448].hex())
names=[a.split(':')[0] for a in sys.argv[2:]]
ims=[Image.open(f'build/test/v3/{n}.png') for n in names]
o=Image.new('RGB',(256*len(ims),224))
for i,im in enumerate(ims): o.paste(im,(256*i,0))
o.resize((o.width*2,o.height*2),Image.NEAREST).save('build/test/v3/sheet.png')
