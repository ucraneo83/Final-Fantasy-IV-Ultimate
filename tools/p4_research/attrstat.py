import sys; sys.path.insert(0,'/tmp/claude-0/s/986589557667/scratchpad/p4gba')
from render import *
from collections import Counter
import pickle
C0=Counter(); C1=Counter(); per={}
cache={}
for k in range(3,496):
    try: M=load_map(k)
    except Exception as e: print(k,'ERR',e); continue
    a=M['attr']
    if a is None: continue
    w,h=M['w'],M['h']; n=w*h
    A=np.frombuffer(a,np.uint8)
    if len(A)!=2*n: print(k,'attrlen',len(A),n); 
    c0=Counter(A[:n].tolist()); c1=Counter(A[n:2*n].tolist())
    C0.update(c0); C1.update(c1); per[k]=(sorted(c0.items()),sorted(c1.items()))
    cache[k]=M
pickle.dump(cache,open('maps.pkl','wb'))
print('plane0',sorted(C0.items()))
print('plane1',sorted(C1.items()))
for k in range(441,496): print(k,per.get(k))
