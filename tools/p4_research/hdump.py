import sys,re; sys.path.insert(0,"/tmp/claude-0/s/986589557667/scratchpad/m1ai")
from thumbdis import *
T=0xf3b98; S=g[0xf3ab0:0xf3ab0+0xe8]
ops=[int(x,16) for x in sys.argv[1:]] if len(sys.argv)>1 else range(0,0xa0)
for op in ops:
    h=u32(T+8*op+4)-0x08000001
    txt=dis(h,60,True)
    print('==== op %02x size %d handler %x'%(op,S[op],h))
    print(txt)
    fns=[int(x,16) for x in re.findall(r'ldr r\d,=0x(080[0-9a-f]{5})',txt) if int(x,16) not in (0x0807f83d,0x0807f831,0x08068fe9)]
    for f in fns:
        if f&1:
            print('  ---- impl %x'%(f-0x08000001))
            print('\n'.join('    '+l for l in dis(f-0x08000001,70,True).split('\n')))
