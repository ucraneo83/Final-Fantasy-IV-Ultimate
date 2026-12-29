# From FF5 Ultimate (test/thumb.py), the sister project: a small Thumb-1 interpreter.
# a small Thumb-1 interpreter: call(addr, r0..) on Advance's rom with its two work rams
import struct
class Thumb:
    def __init__(s,rom,iw,ew):
        s.rom=rom; s.iw=bytearray(iw); s.ew=bytearray(ew); s.hook={}; s.log=None; s.steps=0; s.only=None; s.skipped=set(); s.io=bytearray(0x400)
    def mem(s,a):
        t=a>>24
        if t==2: return s.ew,a&0x3ffff
        if t==3: return s.iw,a&0x7fff
        if 8<=t<=13: return s.rom,a&0x1ffffff
        if t==4: return s.io,a&0x3ff
        raise Exception('mem %08x pc %08x'%(a,s.pc))
    def r8(s,a): m,o=s.mem(a); return m[o]
    def r16(s,a): m,o=s.mem(a&~1); return m[o]|m[o+1]<<8
    def r32(s,a):
        m,o=s.mem(a&~3); v=m[o]|m[o+1]<<8|m[o+2]<<16|m[o+3]<<24; k=8*(a&3)
        return v if not k else (v>>k|v<<32-k)&0xffffffff
    def w(s,a,v,n):
        m,o=s.mem(a&~(n-1))
        if m is s.rom: raise Exception('rom write %08x pc %08x'%(a,s.pc))
        for i in range(n): m[o+i]=v>>8*i&255
        if s.log is not None: s.log.append((s.pc,a&~(n-1),n,v&((1<<8*n)-1)))
    def nz(s,v): s.N=v>>31&1; s.Z=v==0
    def add(s,a,b,c=0):
        r=a+b+c; v=r&0xffffffff; s.C=r>>32&1; s.V=(~(a^b)&(a^v))>>31&1; s.nz(v); return v
    def sub(s,a,b): return s.add(a,~b&0xffffffff,1)
    def cond(s,c):
        N,Z,C,V=s.N,s.Z,s.C,s.V
        return (Z,not Z,C,not C,N,not N,V,not V,C and not Z,not C or Z,N==V,N!=V,not Z and N==V,Z or N!=V)[c]
    def call(s,addr,*args,sp=0x03007e00,limit=3000000):
        R=s.R=[0]*16; R[:len(args)]=args; R[13]=sp; R[14]=0xfffffffe; s.pc=addr&~1; s.N=s.Z=s.C=s.V=0; n=0; M=0xffffffff
        while True:
            pc=s.pc
            if pc==0xfffffffe: break
            h=s.hook.get(pc)
            if s.only and not h and not any(x<=pc<y for x,y in s.only): h=lambda t:0; s.skipped.add(pc)
            if h: 
                R[0]=h(s)&M; s.pc=R[14]&~1; continue
            n+=1
            if n>limit: raise Exception('limit at %08x'%pc)
            m,o=s.mem(pc); i=m[o]|m[o+1]<<8; s.pc=pc+2; t=i>>13
            if t==0:
                op=i>>11&3; rd=i&7; rs=i>>3&7
                if op==3:
                    b=(i>>6&7) if i&0x400 else R[i>>6&7]
                    R[rd]=s.sub(R[rs],b) if i&0x200 else s.add(R[rs],b)
                else: R[rd]=s.shift(op,R[rs],i>>6&31,True); s.nz(R[rd])
            elif t==1:
                op=i>>11&3; rd=i>>8&7; k=i&255
                if op==0: R[rd]=k; s.nz(k)
                elif op==1: s.sub(R[rd],k)
                elif op==2: R[rd]=s.add(R[rd],k)
                else: R[rd]=s.sub(R[rd],k)
            elif t==2:
                if i>>12==5:
                    a=R[i>>3&7]+R[i>>6&7]&M; rd=i&7; k=i>>9&7
                    if k==0: s.w(a,R[rd],4)
                    elif k==1: s.w(a,R[rd],2)
                    elif k==2: s.w(a,R[rd],1)
                    elif k==3: v=s.r8(a); R[rd]=v|0xffffff00 if v&128 else v
                    elif k==4: R[rd]=s.r32(a)
                    elif k==5: R[rd]=s.r16(a)
                    elif k==6: R[rd]=s.r8(a)
                    else: v=s.r16(a); R[rd]=v|0xffff0000 if v&0x8000 else v
                elif i>>11==9: R[i>>8&7]=s.r32((pc+4&~3)+(i&255)*4)
                elif i>>10==17:
                    k=i>>8&3; rd=i&7|i>>4&8; rs=i>>3&15; v=(pc+4) if rs==15 else R[rs]
                    if k==0:
                        if rd==15: s.pc=(pc+4+v)&~1
                        else: R[rd]=R[rd]+v&M
                    elif k==1: s.sub(R[rd],v)
                    elif k==2:
                        if rd==15: s.pc=v&~1
                        else: R[rd]=v
                    else:
                        if i&128: R[14]=s.pc|1
                        s.pc=v&~1
                        if not v&1 and v!=0xfffffffe: raise Exception('arm code at %08x from %08x'%(v,pc))
                else:
                    k=i>>6&15; rd=i&7; a=R[rd]; b=R[i>>3&7]
                    if k in(0,8): v=a&b
                    elif k==1: v=a^b
                    elif k==2: v=s.shift(0,a,b&255,False)
                    elif k==3: v=s.shift(1,a,b&255,False)
                    elif k==4: v=s.shift(2,a,b&255,False)
                    elif k==5: v=s.add(a,b,s.C)
                    elif k==6: v=s.add(a,~b&M,s.C)
                    elif k==7:
                        q=b&31; v=(a>>q|a<<32-q)&M if q else a
                        if b&255: s.C=v>>31
                    elif k==9: v=s.sub(0,b)
                    elif k==10: v=s.sub(a,b)
                    elif k==11: v=s.add(a,b)
                    elif k==12: v=a|b
                    elif k==13: v=a*b&M
                    elif k==14: v=a&~b
                    else: v=~b&M
                    if k not in(5,6,9,10,11): s.nz(v)
                    if k not in(8,10,11): R[rd]=v
            elif t==3:
                a=R[i>>3&7]; k=i>>6&31; rd=i&7
                if i&0x1000:
                    if i&0x800: R[rd]=s.r8(a+k)
                    else: s.w(a+k,R[rd],1)
                elif i&0x800: R[rd]=s.r32(a+4*k)
                else: s.w(a+4*k,R[rd],4)
            elif t==4:
                if i&0x1000:
                    a=R[13]+(i&255)*4
                    if i&0x800: R[i>>8&7]=s.r32(a)
                    else: s.w(a,R[i>>8&7],4)
                else:
                    a=R[i>>3&7]+2*(i>>6&31)
                    if i&0x800: R[i&7]=s.r16(a)
                    else: s.w(a,R[i&7],2)
            elif t==5:
                if not i&0x1000: R[i>>8&7]=((pc+4&~3) if not i&0x800 else R[13])+(i&255)*4
                elif i>>8==0xb0: R[13]+=-(i&127)*4 if i&128 else (i&127)*4
                elif i&0x600==0x400:
                    L=[k for k in range(8) if i>>k&1]
                    if i&0x800:
                        a=R[13]
                        for k in L: R[k]=s.r32(a); a+=4
                        if i&256: s.pc=s.r32(a)&~1; a+=4
                        R[13]=a
                    else:
                        if i&256: L.append(14)
                        a=R[13]-4*len(L); R[13]=a
                        for k in L: s.w(a,R[k],4); a+=4
                else: raise Exception('op %04x at %08x'%(i,pc))
            elif t==6:
                if i&0x1000:
                    c=i>>8&15
                    if c==15: raise Exception('swi at %08x'%pc)
                    if s.cond(c): d=i&255; s.pc=pc+4+2*(d-256 if d&128 else d)
                else:
                    rb=i>>8&7; a=R[rb]
                    for k in range(8):
                        if i>>k&1:
                            if i&0x800: R[k]=s.r32(a)
                            else: s.w(a,R[k],4)
                            a+=4
                    if not(i&0x800 and i>>rb&1): R[rb]=a
            else:
                k=i>>11&3; d=i&0x7ff
                if k==0: s.pc=pc+4+2*(d-2048 if d&1024 else d)
                elif k==2: R[14]=pc+4+((d-2048 if d&1024 else d)<<12)&M
                elif k==3: v=R[14]+2*d&M; R[14]=pc+3; s.pc=v&~1
                else: raise Exception('op %04x at %08x'%(i,pc))
        s.steps=n; return R[0]
    def shift(s,op,v,k,imm):
        if op==0:
            if k==0: return v
            if k>32: s.C=0; return 0
            s.C=v>>(32-k)&1; return v<<k&0xffffffff
        if imm and k==0: k=32
        if k==0: return v
        if op==1:
            if k>32: s.C=0; return 0
            s.C=v>>(k-1)&1; return v>>k
        g=v-(1<<32) if v>>31 else v; k=min(k,32); s.C=g>>(k-1)&1; return g>>k&0xffffffff
def battle(p):
    d=open(p,'rb').read(); i=d.index(b'intWorkRam\0')+15; e=d.index(b'extWorkRam\0')+15
    return d[i:i+0x8000],d[e:e+0x40000]
