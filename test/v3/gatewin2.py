import sys; sys.path.insert(0,'test')
from retro import Retro, CORES
from PIL import Image
e=Retro(CORES['.sfc'],sys.argv[1],'build/test/v3')
seq={900:'start',1100:'start',1300:'a'}
for f in range(1700):
    if f in seq: e.press(seq[f])
    if f==1690:
        e.poke(0x1040, bytes([0x07, 0x06]))
        for b in (0x1000,0x1040):
            e.poke(b+7, (9999).to_bytes(2,'little')*2)
            e.poke(b+2, bytes([70]))
    e.run()
for k in ['up','w90','a','w60']:
    if k.startswith('w'): e.run(int(k[1:]))
    else: e.press(k,4); e.run(30)
e.run(300)
shots=[]
for i in range(16):
    if e.wram()[0x1700]==3 and i>3: pass
    for k in range(5,13):
        b=0x2000+k*0x80
        W=e.wram()
        if W[b+7]|W[b+8] or W[b+0x71]: e.poke(b+7, bytes([1,0])); e.poke(b+0x71, bytes([0]))
    e.press('a',4); e.run(150)
    W=e.wram(); print(i,'evt9',W[0x19c78],'09d3',W[0x9d3:0x9d5].hex(),'b1',W[0xb1],'1700',W[0x1700],'85',W[0x85])
    if i%2==1:
        e.frame_png('build/test/v3/g.png'); shots.append(Image.open('build/test/v3/g.png').copy())
o=Image.new('RGB',(256*len(shots),224))
for i,im in enumerate(shots): o.paste(im,(256*i,0))
o.save('build/test/v3/gw2.png')
