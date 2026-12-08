import sys; sys.path.insert(0,'/tmp/claude-0/s/986589557667/scratchpad/p4gba')
from common import *
MSG={0x0b:4,0x0c:2,0x0d:4,0x0e:2,0x0f:4,0x10:2}
def parse(i):
    a,b=entry(i); d=g[a:b]; p=0; out=[]
    while p<len(d):
        op=d[p]; n=SZ[op] if op<len(SZ) else 0
        if n==0: out.append((p,op,None)); break
        out.append((p,op,d[p+1:p+n])); p+=n
    return out
def msgs(i):
    r=[]
    for p,op,a in parse(i):
        if a is not None and op in MSG:
            r.append(a[0]|a[1]<<8)
    return r
if __name__=='__main__':
    import collections
    T=texts()
    for i in range(747):
        m=msgs(i)
        if any(5000<=x<5100 or 5540<=x<5700 or 4300<=x<4340 for x in m):
            print(i, len(m), m[:12])
