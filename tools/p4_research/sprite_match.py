import sys,re; sys.path.insert(0,'tools')
import gba_field as gf
import numpy as np
rom=gf.Rom(open('vanilla_gba/ff4a.gba','rb').read())
src=open('field/gfx/map_sprite_gfx_jp.asm').read()
labs=[(int(m.group(1),16),m.start()) for m in re.finditer(r'^MapSpriteGfx_([0-9a-f]{4}):',src,re.M)]
B=lambda s: bytes(int(x,16) for x in re.findall(r'\$([0-9a-fA-F]{2})',s))
snes={i:B(src[st:(labs[k+1][1] if k+1<len(labs) else len(src))]) for k,(i,st) in enumerate(labs)}
def smask(b,f):
    m=np.zeros((16,16),bool)
    for q in range(4):
        tb=b[24*(4*f+q):24*(4*f+q)+24]
        for y in range(8):
            for x in range(8):
                bit=0x80>>x
                if tb[2*y]&bit or tb[2*y+1]&bit or tb[16+y]&bit: m[(q//2)*8+y,(q%2)*8+x]=True
    return m
def gmask(pr,f):
    p=rom.res(pr+1+f); m=np.zeros((16,16),bool)
    if p is None: return m
    for t in range(4):
        b=rom.g[p+32*t:p+32*t+32]
        if len(b)<32: break
        for y in range(8):
            for x in range(8):
                if b[y*4+x//2]>>(4*(x&1))&15: m[(t//2)*8+y,(t%2)*8+x]=True
    return m
ents=sorted(set((rom.u16(0x0D6CB8+4*i),rom.u16(0x0D6CB8+4*i+2)) for i in range(271)))
# frames per GBA sprite: count resources until next palette (entry ids are palettes)
pals=sorted(set(r for r,_ in ents))
nfr={}
for k,pr in enumerate(pals):
    nxt=pals[k+1] if k+1<len(pals) else pr+11
    nfr[pr]=min(nxt-pr-1,12)
n4={r for r,n in ents if n==4}
GM={pr:[gmask(pr,f) for f in range(nfr[pr])] for pr in pals if nfr[pr]>0 and pr in n4}
iou=lambda a,b: (a&b).sum()/((a|b).sum() or 1)
out={}
for i,b in sorted(snes.items()):
    nf=len(b)//96
    SM=[smask(b,f) for f in range(nf)]
    best=None
    for pr,G in GM.items():
        fr=[max(range(len(G)),key=lambda j: iou(SM[f],G[j])) for f in range(nf)]
        sc=np.mean([iou(SM[f],G[fr[f]]) for f in range(nf)])
        if best is None or sc>best[0]: best=(sc,pr,fr)
    out[i]=best
    print('%02x frames %d -> %x score %.2f %s'%(i,nf,best[1],best[0],best[2]))
import pickle; pickle.dump(out,open('/tmp/claude-0/s/986589557667/scratchpad/fmatch.pkl','wb'))
