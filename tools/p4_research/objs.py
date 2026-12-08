import sys; sys.path.insert(0,'/tmp/claude-0/s/986589557667/scratchpad/p4gba')
from common import *
OBJT=0xdba00
def objset(k):
    e=u16(maprec(k)[0]+16)
    if not e: return e,[]
    p=u32(OBJT+8*e)-0x08000000; n=u16(OBJT+8*e+4)
    out=[]
    for i in range(n):
        r=g[p+12*i:p+12*i+12]
        if r[0]==0xff: break
        ref=u32(p+12*i+8)
        out.append((r[:8],ref))
    return e,out
def refstr(ref):
    hi,lo=ref>>16,ref&0xffff
    return 'script %d+%#x'%(hi,lo) if hi else 'script %d'%lo
if __name__=='__main__':
    for k in [int(x) for x in sys.argv[1:]]:
        e,o=objset(k); print(k,'objset',e,'count',len(o))
        for r,ref in o: print('   ',r.hex(' '),refstr(ref))
