import sys,re,pickle; sys.path.insert(0,'/tmp/claude-0/s/986589557667/scratchpad/p4gba')
import numpy as np
from collections import Counter
src=open('/home/user/Final-Fantasy-IV-Ultimate/field/data/sub_tilemap1_jp.asm').read()
def snes_layout(i):
    m=re.search(r'SubTilemap1_%04x:\n((?:\s+\.byte[^\n]*\n)+)'%i,src)
    b=bytes(int(x,16) for x in re.findall(r'\$([0-9a-f]{2})',m.group(1)))
    out=[];s=0
    while s<len(b):
        c=b[s];s+=1
        if c&0x80: n=b[s]+1;s+=1;out+= [c&0x7f]*n
        else: out.append(c)
    return np.array(out[:1024],np.uint8).reshape(32,32)
maps=pickle.load(open('/tmp/claude-0/s/986589557667/scratchpad/p4gba/maps.pkl','rb'))
def compare(gk,sl):
    S=snes_layout(sl); M=maps[gk]; best=None
    for li,L in enumerate(M['layers']):
        if L is None: continue
        h,w=L.shape
        for dy in range(-3,4):
            for dx in range(-3,4):
                # gba[y,x] vs snes[y+dy, x+dx]
                eq=tot=0; pairs=Counter()
                for y in range(h):
                    for x in range(w):
                        sy,sx=y+dy,x+dx
                        if 0<=sy<32 and 0<=sx<32:
                            tot+=1; eq+= int(L[y,x])==int(S[sy,sx]); pairs[(int(L[y,x]),int(S[sy,sx]))]+=1
                # mapping consistency: fraction explained by best mapping
                byg={}
                for (a,b),n in pairs.items(): byg.setdefault(a,Counter())[b]+=n
                cons=sum(c.most_common(1)[0][1] for c in byg.values())
                r=(cons/tot, eq/tot, li, dx, dy, w, h)
                if best is None or r>best: best=r
    return best
if __name__=='__main__':
    for a,b in zip(sys.argv[1::2],sys.argv[2::2]):
        print('GBA',a,'SNES layout',b, 'consistency %.3f identical %.3f layer %d dx %d dy %d gba %dx%d'%compare(int(a),int(b)))
