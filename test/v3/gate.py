import sys; sys.path.insert(0,'test')
from retro import Retro, CORES
from PIL import Image
e=Retro(CORES['.sfc'],sys.argv[1],'build/test/v3')
seq={900:'start',1100:'start',1300:'a'}
for f in range(1700):
    if f in seq: e.press(seq[f])
    if f==1690 and len(sys.argv)>2:
        e.poke(0x1040, bytes([0x07, 0x06]))     # slot 1: Yang, monk
    e.run()
shots=[]
for k in ['up','w90','a','w90','a','w400']:
    if k.startswith('w'): e.run(int(k[1:]))
    else: e.press(k,4); e.run(30)
    e.frame_png('build/test/v3/g.png'); shots.append(Image.open('build/test/v3/g.png').copy())
W=e.wram(); print('slots',[W[0x1000+0x40*i:0x1002+0x40*i].hex() for i in range(5)]); print('battle',hex(W[0x1800]),W[0x1801],'sw5d',W[0x1280+0x5d//8]>>(0x5d&7)&1)
o=Image.new('RGB',(256*len(shots),224))
for i,im in enumerate(shots): o.paste(im,(256*i,0))
o.save(sys.argv[3] if len(sys.argv)>3 else 'build/test/v3/gate.png')
