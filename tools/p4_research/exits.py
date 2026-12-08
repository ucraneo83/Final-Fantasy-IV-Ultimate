import sys,pickle; sys.path.insert(0,'/tmp/claude-0/s/986589557667/scratchpad/p4gba')
from common import *
import numpy as np
T=texts()
maps=pickle.load(open('/tmp/claude-0/s/986589557667/scratchpad/p4gba/maps.pkl','rb'))
def title(k):
    t=u16(maprec(k)[0]+16); return T.get(2327+t,'')[:26] if t<360 else '#%x'%t
def exits(k):
    M=maps.get(k)
    if M is None or M['attr'] is None: return []
    w,h=M['w'],M['h']; A=np.frombuffer(M['attr'],np.uint8)
    out=[]
    for pl in (0,1):
        P=A[pl*w*h:(pl+1)*w*h].reshape(h,w) if len(A)>=(pl+1)*w*h else None
        if P is None: continue
        for y,x in zip(*np.nonzero((P>=0x40)&(P<0x50))):
            i=int(P[y,x])-0x40; out.append((i,pl,int(x),int(y)))
    p8=u32(maprec(k)[0]+8)-0x08000000
    res=[]
    for i,pl,x,y in sorted(out):
        q=p8+12*i; e=g[q:q+12]
        res.append(dict(i=i,plane=pl,x=x,y=y,dest=u16(q),dx=e[2],dy=e[3],dir=e[4],b5=e[5],name=u16(q+6),w8=u16(q+8),w10=u16(q+10)))
    return res
if __name__=='__main__':
    for k in [int(x) for x in sys.argv[1:]]:
        print(k,title(k))
        for e in exits(k): print('   exit %(i)d plane%(plane)d at (%(x)d,%(y)d) -> map %(dest)d (%(dx)d,%(dy)d) dir %(dir)d b5 %(b5)d name %(name)d w8 %(w8)x'%e, title(e['dest']) if e['dest']<499 else '')
