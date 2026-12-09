"""Run an event test ROM to frame N, then press keys and shoot.
evshots.py rom start_frame name:keys ..."""
import sys; sys.path.insert(0,'test')
from retro import Retro, CORES
from PIL import Image
rom=sys.argv[1]; F=int(sys.argv[2])
e=Retro(CORES['.sfc'],rom,'build/test/v3')
seq={900:'start',1100:'start',1300:'a'}
for f in range(F):
    if f in seq: e.press(seq[f])
    e.run()
names=[]
for arg in sys.argv[3:]:
    name,keys=arg.split(':')
    for k in filter(None,keys.split(',')):
        if k.startswith('w'): e.run(int(k[1:])); continue
        e.press(k,4); e.run(40)
    e.run(20); e.frame_png(f'build/test/v3/{name}.png'); names.append(name)
ims=[Image.open(f'build/test/v3/{n}.png') for n in names]
cols=min(4,len(ims)); rows=(len(ims)+cols-1)//cols
o=Image.new('RGB',(256*cols,224*rows))
for i,im in enumerate(ims): o.paste(im,(256*(i%cols),224*(i//cols)))
o.resize((o.width*2,o.height*2),Image.NEAREST).save('build/test/v3/sheet.png')
