import sys,struct
sys.path.insert(0,'/tmp/claude-0/s/986589557667/scratchpad/p4gba')
from common import *
import numpy as np
H=np.frombuffer(g[:0x200000],dtype='<u2').astype(np.int64)
def callers(target):
    hi=H[:-1]; lo=H[1:]
    m=((hi>>11)==0x1e)&((lo>>11)==0x1f)
    idx=np.nonzero(m)[0]
    off=((hi[idx]&0x7ff)<<12)|((lo[idx]&0x7ff)<<1)
    off=np.where(off&0x400000, off-0x800000, off)
    dest=idx*2+4+off
    return [int(i*2) for i in idx[dest==target]]
if __name__=='__main__':
    for t in sys.argv[1:]:
        print(t,[hex(x) for x in callers(int(t,16))])
