import sys; sys.path.insert(0,'test')
from retro import Retro, CORES
from PIL import Image
e=Retro(CORES['.sfc'],sys.argv[1],'build/test/v3')
seq={900:'start',1100:'start',1300:'a'}
for f in range(1700):
    if f in seq: e.press(seq[f])
    e.run()
e.poke(0x1440, bytes([0x0c,0x81, 0x1b,0x01, 0xce,0x05, 0x10,0x81]))
shots=[]
for k in ['x','w60','a','w60','a','w40','right','w40','down','w40']:
    if k.startswith('w'): e.run(int(k[1:])); continue
    e.press(k,4); e.run(20)
    if k in ('a','right','down'):
        e.run(30); e.frame_png('build/test/v3/d.png'); shots.append(Image.open('build/test/v3/d.png').copy())
o=Image.new('RGB',(256*len(shots),224))
for i,im in enumerate(shots): o.paste(im,(256*i,0))
o.resize((o.width*2,o.height*2)).save('build/test/v3/desc.png')
