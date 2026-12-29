# From FF5 Ultimate (test/w65.py), the sister project: a small 65816 interpreter.
# a small 65816 interpreter (native mode): call(addr) runs a routine to its rts/rtl; multiply/divide registers as the SNES has them
class W65:
    def __init__(s,rom,wram=None):
        s.rom=rom; s.ram=bytearray(wram or 0x20000); s.sram=bytearray(0x10000); s.hook={}; s.log=None; s.reg=bytearray(0x10000)
    def rd(s,a):
        a&=0xffffff; b=a>>16; o=a&0xffff
        if b in(0x7e,0x7f): return s.ram[a-0x7e0000]
        if b&0x40==0 or b&0x7f>=0x70 and b<0xc0:
            if b&0x40==0:
                if o<0x2000: return s.ram[o]
                if o>=0x8000: return s.rom[(b&0x3f)<<16|o]
                if 0x6000<=o<0x8000: return s.sram[(b&3)<<13|o-0x6000]
                return s.reg[o]
        if b>=0xc0: return s.rom[a-0xc00000]
        raise Exception('read %06x pc %06x'%(a,s.pb<<16|s.pc))
    def wr(s,a,v):
        a&=0xffffff; b=a>>16; o=a&0xffff
        if s.log is not None: s.log.append((s.at,a,v))
        if b in(0x7e,0x7f): s.ram[a-0x7e0000]=v; return
        if b&0x40==0:
            if o<0x2000: s.ram[o]=v; return
            if 0x6000<=o<0x8000: s.sram[(b&3)<<13|o-0x6000]=v; return
            if o<0x6000:
                r=s.reg; r[o]=v
                if o==0x4203: p=r[0x4202]*v; r[0x4216]=p&255; r[0x4217]=p>>8
                elif o==0x4206:
                    n=r[0x4204]|r[0x4205]<<8; q,m=(0xffff,n) if v==0 else divmod(n,v)
                    r[0x4214]=q&255; r[0x4215]=q>>8; r[0x4216]=m&255; r[0x4217]=m>>8
                return
        raise Exception('write %06x pc %06x'%(a,s.pb<<16|s.pc))
    def r2(s,a): return s.rd(a)|s.rd(a+1)<<8
    def rn(s,a,w): return s.r2(a) if w else s.rd(a)
    def wn(s,a,v,w):
        s.wr(a,v&255)
        if w: s.wr(a+1,v>>8&255)
    def push(s,v,n):
        for k in reversed(range(n)): s.ram[s.sp]=v>>8*k&255; s.sp=s.sp-1&0xffff
    def pull(s,n):
        v=0
        for k in range(n): s.sp=s.sp+1&0xffff; v|=s.ram[s.sp]<<8*k
        return v
    def nz(s,v,w): s.N=v>>(15 if w else 7)&1; s.Z=(v&(0xffff if w else 255))==0
    def getp(s): return s.N<<7|s.V<<6|(not s.M)<<5|(not s.X)<<4|s.D<<3|s.I<<2|bool(s.Z)<<1|s.C
    def setp(s,p):
        s.N=p>>7;s.V=p>>6&1;s.M=not p&32;s.X=not p&16;s.D=p>>3&1;s.I=p>>2&1;s.Z=bool(p&2);s.C=p&1
        if not s.X: s.x&=255; s.y&=255
    def geta(s): return s.a if s.M else s.a&255
    def seta(s,v): s.a=v&0xffff if s.M else s.a&0xff00|v&255
    def adc(s,b,sub=False):
        w=s.M; m=0xffff if w else 255; a=s.geta()
        if s.D: raise Exception('decimal')
        if sub: b=~b&m
        r=a+b+s.C; v=r&m; s.C=int(r>m); s.V=(~(a^b)&(a^v))>>(15 if w else 7)&1; s.seta(v); s.nz(v,w)
    def cmp(s,a,b,w): m=0xffff if w else 255; s.C=int((a&m)>=b); s.nz((a&m)-b&m,w)
    def call(s,addr,a=0,x=0,y=0,M=False,X=True,db=0x7e,dp=0,sp=0x1fff,limit=400000,far=False):
        s.a,s.x,s.y,s.db,s.dp,s.sp=a,x,y,db,dp,sp-0x100; s.M,s.X=M,X; s.N=s.V=s.D=s.I=s.C=0; s.Z=False
        s.pb=addr>>16; s.pc=addr&0xffff; top=s.sp; s.push(0xff if far else 0,1 if far else 0); s.push(0xfffe,2); n=0
        while True:
            at=s.at=s.pb<<16|s.pc
            if s.pc==0xffff and s.sp==top: break
            h=s.hook.get(at)
            if h: h(s); continue
            n+=1
            if n>limit: raise Exception('limit at %06x'%at)
            s.step()
        s.steps=n
    def f(s,n):
        v=0
        for k in range(n): v|=s.rd(s.pb<<16|s.pc)<<8*k; s.pc=s.pc+1&0xffff
        return v
    def ea(s,m,X=0):
        # address of an operand by mode
        if m=='d': return s.dp+s.f(1)&0xffff
        if m=='dx': return s.dp+s.f(1)+s.x&0xffff
        if m=='dy': return s.dp+s.f(1)+s.y&0xffff
        if m=='a': return s.db<<16|s.f(2)
        if m=='ax': return (s.db<<16|s.f(2))+s.x
        if m=='ay': return (s.db<<16|s.f(2))+s.y
        if m=='l': return s.f(3)
        if m=='lx': return s.f(3)+s.x
        if m=='di': return s.db<<16|s.r2(s.dp+s.f(1))
        if m=='diy': return (s.db<<16|s.r2(s.dp+s.f(1)))+s.y
        if m=='dxi': return s.db<<16|s.r2(s.dp+s.f(1)+s.x&0xffff)
        if m in('dl','dly'):
            q=s.dp+s.f(1); v=s.r2(q)|s.rd(q+2)<<16; return v+(s.y if m=='dly' else 0)
        if m=='s': return s.sp+s.f(1)&0xffff
        if m=='siy': return (s.db<<16|s.r2(s.sp+s.f(1)&0xffff))+s.y
    G={0x01:'dxi',0x03:'s',0x05:'d',0x07:'dl',0x0d:'a',0x0f:'l',0x11:'diy',0x12:'di',0x13:'siy',0x15:'dx',0x17:'dly',0x19:'ay',0x1d:'ax',0x1f:'lx'}
    B={0x10:('N',0),0x30:('N',1),0x50:('V',0),0x70:('V',1),0x90:('C',0),0xb0:('C',1),0xd0:('Z',0),0xf0:('Z',1)}
    RMW={0x06:'d',0x0e:'a',0x16:'dx',0x1e:'ax'}
    def rmw(s,k,v,w):
        m=0xffff if w else 255; t=0x8000 if w else 128
        if k==0: s.C=int(v&t!=0); v=v<<1&m
        elif k==1: c=s.C; s.C=int(v&t!=0); v=v<<1&m|c
        elif k==2: s.C=v&1; v>>=1
        elif k==3: c=s.C; s.C=v&1; v=v>>1|(t if c else 0)
        s.nz(v,w); return v
    def step(s):
        o=s.f(1); w=s.M; xw=s.X; m=0xffff if w else 255; xm=0xffff if xw else 255
        if o in s.B:
            d=s.f(1); n,v=s.B[o]
            if int(bool(getattr(s,n)))==v: s.pc=s.pc+(d-256 if d&128 else d)&0xffff
            return
        lo=o&0x1f; hi=o>>5
        if lo in s.G and o!=0x89 or lo==9:
            if lo==9:
                if o==0x89: v=s.f(2 if w else 1); s.Z=(s.geta()&v)==0; return
                v=s.f(2 if w else 1)
            else:
                e=s.ea(s.G[lo])
                if hi==4: s.wn(e,s.a,w); return
                v=s.rn(e,w)
            if hi==0: r=s.geta()|v
            elif hi==1: r=s.geta()&v
            elif hi==2: r=s.geta()^v
            elif hi==3: return s.adc(v)
            elif hi==5: r=v
            elif hi==6: return s.cmp(s.a,v,w)
            else: return s.adc(v,True)
            s.seta(r); s.nz(r,w); return
        if lo in s.RMW and hi<4 or lo in s.RMW and hi>=6:
            e=s.ea(s.RMW[lo]); v=s.rn(e,w)
            if hi<4: v=s.rmw(hi,v,w)
            else: v=v+(1 if hi==7 else -1)&m; s.nz(v,w)
            s.wn(e,v,w); return
        if o in(0x0a,0x2a,0x4a,0x6a): s.seta(s.rmw(hi,s.geta(),w)); return
        if o in(0x1a,0x3a): v=s.geta()+(1 if o==0x1a else -1)&m; s.seta(v); s.nz(v,w); return
        T={0xa0:('y','#'),0xa4:('y','d'),0xac:('y','a'),0xb4:('y','dx'),0xbc:('y','ax'),0xa2:('x','#'),0xa6:('x','d'),0xae:('x','a'),0xb6:('x','dy'),0xbe:('x','ay')}
        if o in T:
            r,k=T[o]; v=s.f(2 if xw else 1) if k=='#' else s.rn(s.ea(k),xw); setattr(s,r,v); s.nz(v,xw); return
        T={0x84:('y','d'),0x8c:('y','a'),0x94:('y','dx'),0x86:('x','d'),0x8e:('x','a'),0x96:('x','dy')}
        if o in T: r,k=T[o]; s.wn(s.ea(k),getattr(s,r),xw); return
        T={0xc0:('y','#'),0xc4:('y','d'),0xcc:('y','a'),0xe0:('x','#'),0xe4:('x','d'),0xec:('x','a')}
        if o in T: r,k=T[o]; s.cmp(getattr(s,r),s.f(2 if xw else 1) if k=='#' else s.rn(s.ea(k),xw),xw); return
        T={0x64:'d',0x74:'dx',0x9c:'a',0x9e:'ax'}
        if o in T: s.wn(s.ea(T[o]),0,w); return
        T={0x24:'d',0x2c:'a',0x34:'dx',0x3c:'ax'}
        if o in T: v=s.rn(s.ea(T[o]),w); s.Z=(s.geta()&v)==0; s.N=v>>(15 if w else 7)&1; s.V=v>>(14 if w else 6)&1; return
        if o in(0x04,0x0c,0x14,0x1c):
            e=s.ea('d' if o in(4,0x14) else 'a'); v=s.rn(e,w); s.Z=(s.geta()&v)==0; s.wn(e,v|s.geta() if o<0x10 else v&~s.geta(),w); return
        T={0xe8:('x',1),0xca:('x',-1),0xc8:('y',1),0x88:('y',-1)}
        if o in T: r,d=T[o]; v=getattr(s,r)+d&xm; setattr(s,r,v); s.nz(v,xw); return
        if o==0x18: s.C=0
        elif o==0x38: s.C=1
        elif o==0x58: s.I=0
        elif o==0x78: s.I=1
        elif o==0xd8: s.D=0
        elif o==0xf8: s.D=1
        elif o==0xb8: s.V=0
        elif o==0xea: pass
        elif o==0xaa: s.x=s.a&xm; s.nz(s.x,xw)
        elif o==0xa8: s.y=s.a&xm; s.nz(s.y,xw)
        elif o==0x8a: s.seta(s.x); s.nz(s.geta(),w)
        elif o==0x98: s.seta(s.y); s.nz(s.geta(),w)
        elif o==0x9b: s.y=s.x; s.nz(s.y,xw)
        elif o==0xbb: s.x=s.y; s.nz(s.x,xw)
        elif o==0xba: s.x=s.sp&xm; s.nz(s.x,xw)
        elif o==0x9a: s.sp=s.x
        elif o==0x5b: s.dp=s.a; s.nz(s.a,True)
        elif o==0x7b: s.a=s.dp; s.nz(s.a,True)
        elif o==0x1b: s.sp=s.a
        elif o==0x3b: s.a=s.sp; s.nz(s.a,True)
        elif o==0xeb: s.a=s.a>>8|(s.a&255)<<8; s.nz(s.a&255,False)
        elif o==0xc2: s.setp(s.getp()&~s.f(1))
        elif o==0xe2: s.setp(s.getp()|s.f(1))
        elif o==0x08: s.push(s.getp(),1)
        elif o==0x28: s.setp(s.pull(1))
        elif o==0x48: s.push(s.geta(),2 if w else 1)
        elif o==0x68: v=s.pull(2 if w else 1); s.seta(v); s.nz(v,w)
        elif o==0xda: s.push(s.x,2 if xw else 1)
        elif o==0xfa: s.x=s.pull(2 if xw else 1); s.nz(s.x,xw)
        elif o==0x5a: s.push(s.y,2 if xw else 1)
        elif o==0x7a: s.y=s.pull(2 if xw else 1); s.nz(s.y,xw)
        elif o==0x8b: s.push(s.db,1)
        elif o==0xab: s.db=s.pull(1); s.nz(s.db,False)
        elif o==0x4b: s.push(s.pb,1)
        elif o==0x0b: s.push(s.dp,2)
        elif o==0x2b: s.dp=s.pull(2); s.nz(s.dp,True)
        elif o==0xf4: s.push(s.f(2),2)
        elif o==0x62: d=s.f(2); s.push(s.pc+d&0xffff,2)
        elif o==0x80: d=s.f(1); s.pc=s.pc+(d-256 if d&128 else d)&0xffff
        elif o==0x82: d=s.f(2); s.pc=s.pc+d&0xffff
        elif o==0x4c: s.pc=s.f(2)
        elif o==0x5c: v=s.f(3); s.pb=v>>16; s.pc=v&0xffff
        elif o==0x6c: s.pc=s.r2(s.f(2))
        elif o==0x7c: s.pc=s.r2(s.pb<<16|s.f(2)+s.x&0xffff)
        elif o==0xdc: q=s.f(2); s.pb=s.rd(q+2); s.pc=s.r2(q)
        elif o==0x20: v=s.f(2); s.push(s.pc-1&0xffff,2); s.pc=v
        elif o==0xfc: v=s.f(2); s.push(s.pc-1&0xffff,2); s.pc=s.r2(s.pb<<16|v+s.x&0xffff)
        elif o==0x22: v=s.f(3); s.push(s.pb,1); s.push(s.pc-1&0xffff,2); s.pb=v>>16; s.pc=v&0xffff
        elif o==0x60: s.pc=s.pull(2)+1&0xffff
        elif o==0x6b: s.pc=s.pull(2)+1&0xffff; s.pb=s.pull(1)
        elif o in(0x54,0x44):
            d=s.f(1); q=s.f(1); k=1 if o==0x54 else -1; s.db=d
            while True:
                s.wr(d<<16|s.y,s.rd(q<<16|s.x)); s.x=s.x+k&xm; s.y=s.y+k&xm; s.a=s.a-1&0xffff
                if s.a==0xffff: break
        else: raise Exception('op %02x at %06x'%(o,s.at))


def symbols(dbg):
    """the labels' and constants' values in an ld65 debug file"""
    import re
    out = {}
    for m in re.finditer(r'name="([^"]+)"[^\n]*?val=0x([0-9A-F]+)[^\n]*', open(dbg).read()):
        if 'type=imp' not in m[0]:
            out.setdefault(m[1], int(m[2], 16))
    return out
