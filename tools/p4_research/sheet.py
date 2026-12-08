import sys; sys.path.insert(0,'/tmp/claude-0/s/986589557667/scratchpad/p4gba')
from render import render
from PIL import Image, ImageDraw
import os
ks=[int(x) for x in sys.argv[2:]]
ims=[]
for k in ks:
    p='/tmp/claude-0/s/986589557667/scratchpad/p4gba/m%d.png'%k
    if not os.path.exists(p): render(k,p)
    im=Image.open(p); d=ImageDraw.Draw(im); d.rectangle((0,0,40,12),fill=(255,255,255)); d.text((2,1),str(k),fill=(0,0,0)); ims.append(im)
W=sum(i.width for i in ims)+10*len(ims); H=max(i.height for i in ims)
o=Image.new('RGB',(W,H),(255,255,255)); x=0
for i in ims: o.paste(i,(x,0)); x+=i.width+10
o.thumbnail((2400,1200)); o.save(sys.argv[1]); print(o.size)
