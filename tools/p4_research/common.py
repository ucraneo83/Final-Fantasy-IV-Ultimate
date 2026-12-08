import struct, sys
sys.path.insert(0,'/tmp/claude-0/s/986589557667/scratchpad/m1ai')
ROM="/home/user/Final-Fantasy-IV-Ultimate/vanilla_gba/ff4a.gba"
g=open(ROM,'rb').read()
def u8(a): return g[a]
def u16(a): return struct.unpack_from('<H',g,a)[0]
def u32(a): return struct.unpack_from('<I',g,a)[0]
def s16(a): return struct.unpack_from('<h',g,a)[0]
SZ=g[0xf3ab0:0xf3ab0+0xe8]
NENT=u32(0x392A5C)
def entry(i):
    a=0x393DC4+u32(0x392A60+4*i)
    b=0x393DC4+u32(0x392A60+4*i+4) if i+1<NENT else a+256
    return a,b
MAPT=0xE10B4
def maprec(k):
    a=MAPT+28*k
    return a,g[a:a+28]
_T=None
def texts():
    global _T
    if _T is None:
        _T={}
        for l in open('/home/user/Final-Fantasy-IV-Ultimate/build/gba/text.en.txt',encoding='utf-8'):
            i,_,t=l.rstrip('\n').partition('\t'); _T[int(i)]=t.replace('{156}',' ')
    return _T
sys.path.insert(0,'/home/user/Final-Fantasy-IV-Ultimate/tools')
from gba_monsters import lz77
RANGES=[(0,0x400,0xd2168),(0x400,0x1000,0xd5858),(0x1000,0x2000,0xd95a4)]
def res(i):
    for lo,hi,t in RANGES:
        if lo<=i<hi:
            p=u32(t+4*(i-lo)); return p-0x08000000 if p else None
    return None
def resdata(i):
    p=res(i)
    if p is None: return None
    if g[p]==0x10: return lz77(g,p)
    return None
