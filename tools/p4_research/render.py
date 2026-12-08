import sys; sys.path.insert(0,'/tmp/claude-0/s/986589557667/scratchpad/p4gba')
from common import *
from temu import decompress
import numpy as np
from PIL import Image
def tileset(ts):
    d=u32(0xe4748+4*ts)-0x08000000
    pal_id,cnt,gfx_id,meta_id,p1,p2=u16(d),g[d+2],u16(d+4),u16(d+6),u32(d+8),u32(d+12)
    return dict(desc=d,pal=pal_id,cnt=cnt,gfx=gfx_id,meta=meta_id,p1=p1,p2=p2)
def load_tileset(ts):
    t=tileset(ts)
    pp=res(t['pal']); n=t['cnt']
    pal=np.zeros((16,16,3),np.uint8)
    for i in range(n):
        c=u16(pp+2*i); row=1+i//16; col=i%16
        pal[row,col]=[(c&31)<<3,(c>>5&31)<<3,(c>>10&31)<<3]
    gfx=decompress(res(t['gfx']))
    mp=res(t['meta'])
    meta=[[u16(mp+8*m+2*k) for k in range(4)] for m in range(256)]
    return t,pal,gfx,meta
def tile_img(gfx,pal,e):
    t=(e&0x3ff)-0x200; pr=e>>12
    out=np.zeros((8,8,4),np.uint8)
    if e==0: return out
    if t<0 or (t+1)*32>len(gfx): out[:,:,0]=255; out[:,:,3]=255; return out
    b=np.frombuffer(gfx[t*32:t*32+32],np.uint8)
    px=np.stack([b&15,b>>4],1).reshape(8,8)
    out[:,:,:3]=pal[pr][px]; out[:,:,3]=np.where(px==0,0,255)
    if e&0x400: out=out[:,::-1]
    if e&0x800: out=out[::-1]
    return out
def meta_img(gfx,pal,meta,m):
    o=np.zeros((16,16,4),np.uint8)
    for k,(y,x) in enumerate(((0,0),(0,8),(8,0),(8,8))):
        o[y:y+8,x:x+8]=tile_img(gfx,pal,meta[m][k])
    return o
def load_map(k):
    a,r=maprec(k)
    ts=u16(a); tm=u16(a+2); at=u16(a+4); fl=u16(a+20)
    d=decompress(res(tm)); w,h=struct.unpack_from('<HH',d)
    p=4; layers=[]
    for bit in (1,2):
        if fl&bit: layers.append(np.frombuffer(d[p:p+w*h],np.uint8).reshape(h,w)); p+=w*h
        else: layers.append(None)
    attr=decompress(res(at)) if at!=0xffff and res(at) else None
    return dict(ts=ts,w=w,h=h,layers=layers,attr=attr,flags=fl)
def over(dst,src):
    a=src[:,:,3:4]/255.0
    dst[:,:,:3]=(dst[:,:,:3]*(1-a)+src[:,:,:3]*a).astype(np.uint8)
def render(k,path,order=(1,0)):
    M=load_map(k); t,pal,gfx,meta=load_tileset(M['ts'])
    W,H=M['w'],M['h']
    img=np.zeros((H*16,W*16,4),np.uint8); img[:,:,3]=255
    cache={}
    for li in order:
        L=M['layers'][li]
        if L is None: continue
        for y in range(H):
            for x in range(W):
                m=int(L[y,x])
                if m not in cache: cache[m]=meta_img(gfx,pal,meta,m)
                over(img[y*16:y*16+16,x*16:x*16+16],cache[m])
    Image.fromarray(img[:,:,:3]).save(path)
    return M
if __name__=='__main__':
    k=int(sys.argv[1]); M=render(k,sys.argv[2])
    print(k,M['w'],M['h'],M['ts'],hex(M['flags']))
