import sys; sys.path.insert(0,'test')
from retro import Retro, CORES
from PIL import Image, ImageChops
O=bytes.fromhex("fa2ce91cfd00fec08c0b00")
rom=open(sys.argv[1],'rb').read(); i0=rom.find(O)
s=bytes.fromhex(sys.argv[2]); r=bytearray(rom); r[i0:i0+len(s)]=s
open('build/test/v3/world/t.sfc','wb').write(r)
e=Retro(CORES['.sfc'],'build/test/v3/world/t.sfc','build/test/v3')
seq={900:'start',1100:'start',1300:'a'}
for f in range(1800):
    if f in seq: e.press(seq[f])
    e.run()
ims=[]
for k in range(4):
    e.frame_png('build/test/v3/world/an%d.png'%k); ims.append(Image.open('build/test/v3/world/an%d.png'%k).convert('RGB'))
    e.run(13)
for k in range(1,4):
    d=ImageChops.difference(ims[0],ims[k]).getbbox(); n=sum(1 for p in ImageChops.difference(ims[0],ims[k]).getdata() if p!=(0,0,0))
    print('frame',k,'changed px',n,'bbox',d)
