"""Menu screens from the Baron savestate, with a richer party poked in.
Usage: screens.py name:key,key,... ..."""
import sys; sys.path.insert(0,'test')
from retro import Retro, CORES
from PIL import Image
def setup(e):
    e.poke(0x1000, bytes([0x83,0x02]))
    e.poke(0x1560+2*24, bytes(range(0x01,0x01+18)))
    e.poke(0x1560+3*24, bytes(range(0x19,0x19+18)))
    e.poke(0x1560+4*24, bytes(range(0x31,0x31+16)))
    inv=bytearray()
    for k in range(48): inv+=bytes([0xce+(k%25), (k%30)+1])
    e.poke(0x1440, inv)
for arg in sys.argv[1:]:
    name, keys = arg.split(':')
    e=Retro(CORES['.sfc'],'rom/ff4u.sfc','build/test/v3')
    e.run(2); e.load_state('build/test/v3/field.state'); setup(e); e.run(5)
    for k in keys.split(','):
        if k.startswith('w'): e.run(int(k[1:])); continue
        e.press(k,4); e.run(40)
    e.run(30)
    e.frame_png(f'build/test/v3/{name}.png')
names=[a.split(':')[0] for a in sys.argv[1:]]
ims=[Image.open(f'build/test/v3/{n}.png') for n in names]
cols=min(4,len(ims)); rows=(len(ims)+cols-1)//cols
o=Image.new('RGB',(256*cols,224*rows))
for i,im in enumerate(ims): o.paste(im,(256*(i%cols),224*(i//cols)))
o.resize((o.width*2,o.height*2),Image.NEAREST).save('build/test/v3/sheet.png')
