"""GBA FF4 Advance resources: TOSE compression, decoded by running the
ROM's own decompressor (Thumb code at 0x08000E7C) in a minimal ARMv4T
Thumb interpreter. Used by tools/gba_field.py (P4, field maps)."""
import struct
M32=0xffffffff
class Mem:
    def __init__(s, rom):
        s.rom=rom
        s.ew=bytearray(0x40000); s.iw=bytearray(0x8000); s.other={}
        s.log=None
    def _reg(s,a):
        r=a>>24
        if r in (8,9): return s.rom,(a-0x08000000)
        if r==2: return s.ew,a&0x3ffff
        if r==3: return s.iw,a&0x7fff
        return None,a
    def r8(s,a):
        b,o=s._reg(a)
        if b is None: return s.other.get(a,0)
        return b[o] if o<len(b) else 0
    def r16(s,a): a&=~1; return s.r8(a)|s.r8(a+1)<<8
    def r32(s,a): a&=~3; return s.r16(a)|s.r16(a+2)<<16
    def w8(s,a,v):
        b,o=s._reg(a)
        if b is None or b is s.rom: s.other[a]=v&0xff; return
        b[o]=v&0xff
    def w16(s,a,v): a&=~1; s.w8(a,v); s.w8(a+1,v>>8)
    def w32(s,a,v): a&=~3; s.w16(a,v); s.w16(a+2,v>>16)
class CPU:
    RET=0x0FFFFFF0
    def __init__(s,mem):
        s.m=mem; s.r=[0]*16; s.N=s.Z=s.C=s.V=0; s.r[13]=0x03007F00; s.steps=0
        s.hooks={}
    def setnz(s,v): s.N=v>>31&1; s.Z=int(v&M32==0)
    def add(s,a,b,c=0):
        r=a+b+c; res=r&M32; s.C=int(r>M32)
        s.V=int(((a^res)&(b^res))>>31&1); s.setnz(res); return res
    def sub(s,a,b,c=1):
        return s.add(a,(~b)&M32,c)
    def call(s,addr,*args,maxsteps=50_000_000):
        for i,a in enumerate(args): s.r[i]=a&M32
        s.r[14]=s.RET|1; s.r[15]=addr&~1
        while s.r[15]!=s.RET:
            s.step(); s.steps+=1
            if s.steps>maxsteps: raise RuntimeError('too many steps')
        return s.r[0]
    def step(s):
        r=s.r; m=s.m; pc=r[15]
        if pc in s.hooks:
            s.hooks[pc](s); return
        h=m.r16(pc); r[15]=pc+2; P=pc+4
        top=h>>13
        if h>>11==3:
            rd=h&7; rn=h>>3&7; v=h>>6&7
            op2=v if h>>10&1 else r[v]
            r[rd]=s.sub(r[rn],op2) if h>>9&1 else s.add(r[rn],op2); return
        if top==0:
            op=h>>11&3; off=h>>6&31; rs=h>>3&7; rd=h&7; v=r[rs]
            if op==0:
                if off: s.C=v>>(32-off)&1; v=(v<<off)&M32
            elif op==1:
                if off==0: off=32
                s.C=v>>(off-1)&1; v=v>>off if off<32 else 0
            else:
                if off==0: off=32
                sv=v-(1<<32) if v>>31 else v
                s.C=(sv>>(off-1))&1; v=(sv>>min(off,31))&M32
            r[rd]=v; s.setnz(v); return
        if top==1:
            op=h>>11&3; rd=h>>8&7; v=h&0xff
            if op==0: r[rd]=v; s.setnz(v)
            elif op==1: s.sub(r[rd],v)
            elif op==2: r[rd]=s.add(r[rd],v)
            else: r[rd]=s.sub(r[rd],v)
            return
        if h>>10==0x10:
            op=h>>6&15; rs=h>>3&7; rd=h&7; a=r[rd]; b=r[rs]
            if op==0: v=a&b; r[rd]=v; s.setnz(v)
            elif op==1: v=a^b; r[rd]=v; s.setnz(v)
            elif op in (2,3,4,7):
                n=b&0xff; v=a
                if n:
                    if op==2:
                        if n<32: s.C=v>>(32-n)&1; v=(v<<n)&M32
                        elif n==32: s.C=v&1; v=0
                        else: s.C=0; v=0
                    elif op==3:
                        if n<32: s.C=v>>(n-1)&1; v>>=n
                        elif n==32: s.C=v>>31; v=0
                        else: s.C=0; v=0
                    elif op==4:
                        sv=v-(1<<32) if v>>31 else v
                        if n<32: s.C=(sv>>(n-1))&1; v=(sv>>n)&M32
                        else: s.C=v>>31; v=M32 if v>>31 else 0
                    else:
                        n2=n&31
                        if n2: v=((v>>n2)|(v<<(32-n2)))&M32
                        s.C=v>>31
                r[rd]=v; s.setnz(v)
            elif op==5: r[rd]=s.add(a,b,s.C)
            elif op==6: r[rd]=s.sub(a,b,s.C)
            elif op==8: s.setnz(a&b)
            elif op==9: r[rd]=s.sub(0,b)
            elif op==10: s.sub(a,b)
            elif op==11: s.add(a,b)
            elif op==12: v=a|b; r[rd]=v; s.setnz(v)
            elif op==13: v=(a*b)&M32; r[rd]=v; s.setnz(v)
            elif op==14: v=a&~b&M32; r[rd]=v; s.setnz(v)
            else: v=(~b)&M32; r[rd]=v; s.setnz(v)
            return
        if h>>10==0x11:
            op=h>>8&3; rs=(h>>3&7)|(h>>6&1)<<3; rd=(h&7)|(h>>7&1)<<3
            sv=P if rs==15 else r[rs]
            if op==3:
                if not sv&1: raise RuntimeError('ARM bx to %x from %x'%(sv,pc))
                r[15]=sv&~1; return
            dv=P if rd==15 else r[rd]
            if op==0: res=(dv+sv)&M32
            elif op==1: s.sub(dv,sv); return
            else: res=sv
            if rd==15: r[15]=res&~1
            else: r[rd]=res
            return
        if h>>11==9:
            rd=h>>8&7; r[rd]=m.r32((P&~3)+(h&0xff)*4); return
        if h>>12==5:
            rd=h&7; rb=h>>3&7; ro=h>>6&7; a=(r[rb]+r[ro])&M32
            if h>>9&1==0:
                op=h>>10&3
                if op==0: m.w32(a,r[rd])
                elif op==1: m.w8(a,r[rd])
                elif op==2: r[rd]=m.r32(a)
                else: r[rd]=m.r8(a)
            else:
                op=h>>10&3
                if op==0: m.w16(a,r[rd])
                elif op==1: v=m.r8(a); r[rd]=(v-256)&M32 if v&0x80 else v
                elif op==2: r[rd]=m.r16(a)
                else: v=m.r16(a); r[rd]=(v-65536)&M32 if v&0x8000 else v
            return
        if top==3:
            b=h>>12&1; l=h>>11&1; off=h>>6&31; rb=h>>3&7; rd=h&7
            a=(r[rb]+(off if b else off*4))&M32
            if l: r[rd]=m.r8(a) if b else m.r32(a)
            else:
                if b: m.w8(a,r[rd])
                else: m.w32(a,r[rd])
            return
        if h>>12==8:
            l=h>>11&1; off=(h>>6&31)*2; rb=h>>3&7; rd=h&7; a=(r[rb]+off)&M32
            if l: r[rd]=m.r16(a)
            else: m.w16(a,r[rd])
            return
        if h>>12==9:
            l=h>>11&1; rd=h>>8&7; a=(r[13]+(h&0xff)*4)&M32
            if l: r[rd]=m.r32(a)
            else: m.w32(a,r[rd])
            return
        if h>>12==10:
            rd=h>>8&7; v=(h&0xff)*4
            r[rd]=((P&~3) if not h>>11&1 else r[13])+v&M32; return
        if h>>8==0xb0:
            v=(h&0x7f)*4; r[13]=(r[13]-v if h&0x80 else r[13]+v)&M32; return
        if h>>12==11 and (h>>9&3)==2:
            l=h>>11&1; R=h>>8&1; lst=h&0xff
            if not l:
                regs=[i for i in range(8) if lst>>i&1]+([14] if R else [])
                sp=r[13]-4*len(regs)
                for i,x in enumerate(regs): m.w32(sp+4*i,r[x])
                r[13]=sp
            else:
                sp=r[13]
                for i in range(8):
                    if lst>>i&1: r[i]=m.r32(sp); sp+=4
                if R: v=m.r32(sp); sp+=4; r[15]=v&~1
                r[13]=sp
            return
        if h>>12==12:
            l=h>>11&1; rb=h>>8&7; lst=h&0xff; a=r[rb]
            for i in range(8):
                if lst>>i&1:
                    if l: r[i]=m.r32(a)
                    else: m.w32(a,r[i])
                    a+=4
            if not (l and lst>>rb&1): r[rb]=a&M32
            return
        if h>>12==13:
            c=h>>8&15
            if c==15: raise RuntimeError('swi %x at %x'%(h&0xff,pc))
            N,Z,C,V=s.N,s.Z,s.C,s.V
            t=[Z,not Z,C,not C,N,not N,V,not V,C and not Z,(not C) or Z,N==V,N!=V,(not Z) and N==V,Z or N!=V][c]
            if t:
                off=h&0xff
                if off&0x80: off-=256
                r[15]=P+off*2
            return
        if h>>11==0x1c:
            off=h&0x7ff
            if off&0x400: off-=0x800
            r[15]=P+off*2; return
        if h>>11==0x1e:
            off=h&0x7ff
            if off&0x400: off-=0x800
            r[14]=(P+(off<<12))&M32; return
        if h>>11==0x1f:
            t=(r[14]+((h&0x7ff)<<1))&M32; r[14]=(pc+2)|1; r[15]=t; return
        raise RuntimeError('undefined %04x at %x'%(h,pc))

def decompress(rom, src_off, dst=0x02000000):
    """Run the ROM decompressor at 0x08000E7D on the resource at file
    offset src_off; returns the decoded bytes."""
    c=CPU(Mem(rom))
    hdr=c.m.r32(0x08000000+src_off); size=hdr>>8
    c.call(0x08000E7C, 0x08000000+src_off, dst)
    b,o=c.m._reg(dst)
    return bytes(b[o:o+size])
