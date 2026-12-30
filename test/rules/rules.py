"""Advance's battle code and ours on the same fighters, without an emulator.

Both games' own routines run in small interpreters (thumb.py, w65.py): every attack
(1-$AC), every item, and the physical blow with the status it may cause, each on random
fighters with the same dice. Damage, status, speed, defence, HP and MP have to come out
the same. KNOWN lists what only looks different, and why.
Run from the repo root: python3 -I test/rules/rules.py [-v] [attack ids in hex]
(ROM=path: another ROM of the same build tree)
"""
import collections
import os
import random
import re
import struct
import sys
sys.path[:0] = ['test/rules']
from thumb import Thumb  # noqa: E402
from w65 import W65  # noqa: E402

g=open('vanilla_gba/ff4a.gba','rb').read(); r=open(os.environ.get('ROM','rom/ff4u.sfc'),'rb').read()
SY={}
for l in open('battle/obj/battle_jpu.lst'):
    m=re.match(r'([0-9A-F]{6})r \d\s+(?:[0-9A-F]{2} )*\s*(\w+):',l)
    if m: SY.setdefault(m[2],0x38000+int(m[1],16))
u=lambda a:struct.unpack_from('<I',g,a)[0]
def p2(m,a,v): m[a]=v&255; m[a+1]=v>>8&255
def p4(m,a,v): struct.pack_into('<I',m,a,v&0xffffffff)
def h(m,a): return m[a]|m[a+1]<<8
def s4(m,a): return struct.unpack_from('<i',m,a)[0]
B,AC,D,REC=0x10000,0x20000,0x21000,0x30000; EW=0x2000000
class T(Thumb):
    def __init__(s,q):
        Thumb.__init__(s,g,bytes(0x8000),bytes(0x40000)); s.q=q; s.st=None
        F=lambda n:n*s.q>>8
        s.hook={0x80584f0:lambda t:F((t.R[0]&0xffff)+1) if t.R[0]&0xffff else 0,0x8059718:lambda t:F(t.R[0]&0xffff),0x8068fe8:lambda t:EW+REC,
          0x80a7714:s.state,0x80a3760:lambda t:1,0x80b6a5c:lambda t:EW+0x3f000}
        s.only=[(0x8086000,0x808c000),(0x808ee54,0x808eed0),(0x8057a00,0x8057ac0),(0x8059600,0x8059700),(0x80bbd00,0x80bbe00),(0x8000a80,0x8000b00),(0x80bbe00,0x80bc600),(0x80c1600,0x80c1800),(0x8000fb0,0x8001000),(0x80566a0,0x80566d0)]
        div=lambda t,k:s.dv(t,k)
        s.hook[0x8000a88]=lambda t:s.dv(t,0,1); s.hook[0x8000a90]=lambda t:s.dv(t,1,1); s.hook[0x8000a9c]=lambda t:s.dv(t,0,0)
    def dv(s,t,rem,sg):
        a,b=t.R[:2]
        if sg: a,b=[x-(1<<32) if x>>31 else x for x in (a,b)]
        q=int(a/b) if b else 0; return a-q*b if rem else q
    def state(s,t):
        s.log2=getattr(s,'log2',[]); s.log2.append((((t.R[0]&0xffffff)-AC)//144,t.R[1])); return 0
class W(W65):
    def __init__(s,q):
        W65.__init__(s,r,bytes(0x20000)); s.q=q; s.sram=bytearray(0x10000)
        def rxa(c):
            lo,hi=c.x&255,c.a&255; v=lo if hi==0 or lo==hi or lo==255 else lo+((hi-lo+1)*s.q>>8); s.M=False; s.seta(v&255); s.nz(v,False); s.X=True; rts(c)
        def rts(c): c.pc=c.pull(2)+1&0xffff
        s.hook={SY['RandXA']:rxa,SY['ApplyDmg']:rts,SY['ExecBtlGfx']:rts}
    def rd(s,a):
        a&=0xffffff; b=a>>16; o=a&0xffff
        if b in(0x7e,0x7f): return s.ram[a-0x7e0000]
        if 0x70<=b<0x78 and o<0x8000: return s.sram[o] if b==0x70 else 0
        if o>=0x8000: return s.rom[(0x400000 if b<0x80 else 0)+(b&0x7f)*0x8000+(o&0x7fff)]
        if o<0x2000 and b&0x40==0: return s.ram[o]
        if b&0x40==0 and o<0x4000 or b==0: return s.ram[o] if o<0x2000 or 0x2000<=o<0x4000 and False else s.reg[o]
        raise Exception('read %06x pc %02x%04x'%(a,s.pb,s.pc))
    def wr(s,a,v):
        a&=0xffffff
        if a>>16==0x70 and a&0xffff<0x8000: s.sram[a&0xffff]=v; return
        W65.wr(s,a,v)
def fighter(R,mon,**k):
    f=dict(level=R.randrange(1,99),hp=R.randrange(1,9999),mp=R.randrange(0,400),st=[R.randrange(1,99) for _ in range(5)],ea=0,sv=0,mult=R.randrange(1,20),hit=R.randrange(30,99),atk=R.randrange(1,200),
      ast=0,weak=0,weakx=0,mdm=R.randrange(0,8),mdr=R.randrange(0,60),mdf=R.randrange(0,60),strong=0,imm=0,dsv=0,dm=R.randrange(0,8),dr=R.randrange(0,60),df=R.randrange(0,60),sim=0,typ=0,boss=0,speed=16,status=[0,0,0,0],row=0)
    f['mhp']=min(9999,f['hp']+R.randrange(0,3000)); f['mmp']=f['mp']+R.randrange(0,300)
    f.update(k); return f
def put(t,w,i,f):
    a=AC+144*i; d=D+128*i; E=t.ew
    p4(E,a+16,EW+B); E[a+72]=i; p4(E,a+104,EW+d); p4(E,a+120,1)
    E[d]=f['level']; p4(E,d+4,f['hp']); p4(E,d+40,f['mhp']); p2(E,d+44,f['mp']); p2(E,d+46,f['mmp'])
    E[d+12],E[d+13],E[d+14],E[d+15],E[d+16],E[d+17],E[d+18],E[d+19],E[d+20]=f['mult'],f['atk'],f['hit'],f['dm'],f['df'],f['dr'],f['mdm'],f['mdf'],f['mdr']
    E[d+23]=f['boss']; E[d+24]=f['typ']; E[d+25]=f['ea']; E[d+26]=f['sv']; p2(E,d+28,f['ast']); E[d+30]=f['strong'] or (f['imm'] and f['imm']|128); E[d+31]=f['dsv']; p2(E,d+32,f['sim'])
    E[d+34]=f['weak'] or (f['weakx'] and f['weakx']|128); E[d+35],E[d+36],E[d+37],E[d+38]=f['st'][1:]; p2(E,d+48,f['status'][0]|f['status'][1]<<8); p2(E,d+50,f['status'][2]|f['status'][3]<<8); E[d+60]=f['speed']; E[d+61]=f['row']
    o=0x2000+128*i; M=w.ram
    M[o+1]=f['row']; M[o+2]=f['level']; M[o+3:o+7]=bytes(f['status']); p2(M,o+7,f['hp']); p2(M,o+9,f['mhp']); p2(M,o+11,f['mp']); p2(M,o+13,f['mmp']); M[o+0xf:o+0x14]=bytes(f['st']); M[o+0x14:o+0x19]=bytes(f['st'])
    M[o+0x19],M[o+0x1a],M[o+0x1b],M[o+0x1c],M[o+0x1d]=f['ea'],f['sv'],f['mult'],f['hit'],f['atk']; p2(M,o+0x1e,f['ast']); M[o+0x20],M[o+0x21]=f['weak'],f['weakx']
    M[o+0x22],M[o+0x23],M[o+0x24]=f['mdm'],f['mdr'],f['mdf']; M[o+0x25],M[o+0x26],M[o+0x27]=f['strong'],f['imm'],f['dsv']; M[o+0x28],M[o+0x29],M[o+0x2a]=f['dm'],f['dr'],f['df']; p2(M,o+0x2b,f['sim'])
    M[o+0x3b]=f['speed']; M[o+0x40]=f['typ']; M[o+0x70]=f['boss']<<7; p2(M,o+0x60,0x30)
def out(t,w,i):
    d=D+128*i; o=0x2000+128*i; E,M=t.ew,w.ram
    dm=h(M,0x34d4+2*i); k=dm>>14; v=dm&0x3fff; v=v if k&2 else -v
    if k==1 and not v: v=0
    x=s4(E,d+56) if h(E,d+52)&0x3f else 0
    G=(x,h(E,d+48),h(E,d+50),E[d+60],E[d+16],E[d+19],s4(E,d+4),h(E,d+44))
    S=(v,h(M,o+3),h(M,o+5),M[o+0x3b],M[o+0x2a],M[o+0x24],h(M,o+7),h(M,o+11))
    return G,S,bytes(E[d+76:d+83]),k
def magic(aid,att,tg,F,q,phases=8,item=False):
    t,w=T(q),W(q)
    for i in range(13):
        if i in F: put(t,w,i,F[i])
        else: w.ram[0x3540+i]=1
    E,M=t.ew,w.ram
    p4(E,B+0x67bc,EW+AC); p4(E,B+0x67d4,EW+AC+144*5); p4(E,B+0x67d8,EW+AC+144*13); p2(E,B+0x49b8,aid); E[B+0x5f0a]=len(tg)
    p4(E,B+0x5e6c,EW+B+0x9200); p4(E,B+0x9200,EW+AC+144*att)
    for k,i in enumerate(tg): p4(E,B+0x5ec8+4*k,EW+AC+144*i); p4(E,B+0x67b4,0)
    if 0x4d<=aid<0x5e: E[B+0x5e7c]|=1
    a,b=struct.unpack_from('<II',g,0xf4c28+8*aid); st=a if att<5 else b; f=u(0xf42c8+8*st+4)-1
    t.only.append((f,f+0x7c0)); act=EW+AC+144*att; t.err=None
    ph=-1
    for n in range(phases):
        E[B+0x8fe5]=0; k=E[AC+144*att+124]
        if n and k==ph: break
        ph=k
        try: t.call(f,act)
        except Exception as e: t.err=e; break
        if s4(E,AC+144*att+120)!=1: break
        if E[AC+144*att+124]==ph and E[AC+144*att+125]==ph+1: E[AC+144*att+124]=ph+1
    # snes
    M[0xcd]=att if att<5 else att-5|128; M[0xce]=tg[0] if tg[0]<5 else tg[0]-5|128; m=0
    for i in tg: m|=128>>(i if i<5 else i-5)
    M[0x26d3 if tg[0]>=5 else 0x26d4]=m; oo=0x2000+128*att; M[0x2680:0x2700]=M[oo:oo+128]; M[0x26d2]=aid if aid<256 else 0; M[0x26d3 if tg[0]>=5 else 0x26d4]=m; M[0x26d4 if tg[0]>=5 else 0x26d3]=0
    M[0x352a]=int(item); M[0x33c2]=0xf8 if att<5 else 0xc2; M[0x33c3:0x3400]=b'\xff'*61; M[0x3601]=255; M[0x289c]=255; w.err=None
    if 0x4d<=aid<0x5e: M[0x3584]=1
    try: w.call(SY['DoMagicCmd'],M=False,X=True,db=0x7e,limit=60000,sp=0x1fff)
    except Exception as e: w.err=e
    return t,w

def rnd(R,mon,rich):
    k={}
    el=lambda:1<<R.randrange(6)
    if R.random()<.35: k[R.choice(['strong','imm'])]=sum({el() for _ in range(3)})|(64 if R.random()<.4 else 0)
    if R.random()<.35: k[R.choice(['weak','weakx'])]=sum({el() for _ in range(3)})
    if R.random()<.3: k['typ']=1<<R.randrange(8)
    if mon and R.random()<.2: k['boss']=1
    if R.random()<.25: k['sim']=1<<R.randrange(16)
    if R.random()<.2: k['row']=128
    if rich and R.random()<.6:
        s=[0,0,0,0]
        for _ in range(R.randrange(1,3)): b=R.choice([0,1,2,4,5,8,9,10,11,12,13,14,15,20,22,26,27,28,30]); s[b>>3]|=1<<(b&7)
        k['status']=s
    if R.random()<.4: k['mdm']=R.randrange(0,3)
    k['speed']=R.choice([12,16,16,20,32])
    return k

NAMES = ['damage', 'status12', 'status34', 'speed', 'def', 'mdef', 'hp', 'mp']
# Advance shows a death, a change of form or MP by a state of the fighter, sets these in a later
# step of the scene, or keeps Sap as a timer without a flag; ours sets them at once
KNOWN = {}
for ids, what in (
        ('13 7b 91 92 a0 ad 58', 'status12'),           # deaths: a state there
        ('15 19 1a 70', 'status12'),                    # Mini, Toad, Pig: set after the light
        ('2a 4f 6b 6e', 'status12'), ('4f 6b', 'status34'),  # stone: the counter's bits stay here
        ('26 6d 87 88 89 8a', 'status34'),              # Sap: a timer there
        ('27 72 80 5e', 'status34'),                    # HP critical: marked at once there
        ('2b 7c 7f 8b 8f ac', 'hp'), ('2b 7c 7f 8b', 'status34'), ('7c', 'status12'),
        ('2e', 'mp'), ('4f 6e 85 91 a0 ad', 'damage'),  # 85, 6e, ad: in a later step
        ('5b', 'def'),                                  # Asura's Protect does nothing there: a slip
        ('61 63', 'status12'),                          # at several / at bosses: never asked for
        ('62', 'status12'),                             # its coin has the sides the other way
        ('73', 'speed'), ('73', 'status12'), ('73', 'status34'), ('7d', 'speed'), ('7d', 'status34'),  # everybody's, later
        ('94 95 96 97 98 99 9a 9b 9c 9d 9e 9f', 'absorb')):  # absorbed by who has such armour: nobody
    for i in ids.split():
        KNOWN.setdefault(int(i, 16), set()).add(what)
ITEMS_KNOWN = {0xB7: {'mp'}, 0xD1: {'mp'}, 0xD2: {'mp'}, 0xC1: {'damage'}, 0xC2: {'damage'}, 0xC4: {'damage'},
               0xC8: {'status12'}, 0xC9: {'hp', 'status34', 'status12'}, 0xCA: {'damage'}}
VERB = '-v' in sys.argv
bad = 0


def note(ok, text):
    global bad
    bad += not ok
    if VERB or not ok:
        print(('ok   ' if ok else 'BAD  ') + text, flush=True)


def fighters(R, z):
    return {i: fighter(R, i >= 5, **rnd(R, i >= 5, z % 2)) for i in (0, 1, 2, 5, 6, 7)}


def compare(name, known, runs):
    n, seen = 0, collections.Counter()
    ex = {}
    for t, w, who, F in runs:
        if t.err or w.err:
            if 'pc 080a6' in str(t.err) or 'pc 08093a' in str(t.err):                 # (a scene of Advance's that needs its party)
                continue
            seen['error'] += 1
            ex.setdefault('error', '%s | %s' % (t.err, w.err))
            continue
        n += 1
        for i in who:
            G, S, _, _ = out(t, w, i)
            for j, what in enumerate(NAMES):
                if G[j] == S[j] or what in known or 'absorb' in known and what == 'damage' and (F[i]['strong'] | F[i]['imm']) & 64:
                    continue
                seen[what] += 1
                ex.setdefault(what, 'Advance %x, ours %x (fighter %d: %s)' % (G[j] & 0xFFFF, S[j] & 0xFFFF, i, {
                    k: v for k, v in F[i].items() if v and k in ('status', 'typ', 'boss', 'sim', 'strong', 'imm', 'mdm', 'mdr', 'hp')}))
    note(not seen, '%s: %d times%s' % (name, n, ''.join('; %s %d x, first: %s' % (k, v, ex[k]) for k, v in seen.items())))


def attacks(ids, N):
    for aid in ids:
        a, b = struct.unpack_from('<II', g, 0xF4C28 + 8 * aid)
        if not (a or b):
            continue
        def runs():
            for z in range(N):
                side = 0 if a else 5
                R = random.Random(aid * 1000 + z * 2 + side)
                F = fighters(R, z)
                att = side + R.randrange(0, 2)
                F[att]['status'] = [0] * 4
                pool = [5, 6, 7] if (side == 0) == (R.random() < .7) else [0, 1, 2]
                pool = [i for i in pool if i != att or side == 0]
                tg = pool if R.random() < .3 and aid not in (0x2D, 0x2E, 0x8B) else [R.choice(pool)]
                t, w = magic(aid, att, tg, F, R.choice([0, 40, 100, 160, 230, 255]))
                yield t, w, {att, *tg}, F
        compare('attack %02x' % aid, KNOWN.get(aid, ()), runs())


def items(N):
    call0 = W.call
    for it in range(0xB0, 0xDE):
        aid = struct.unpack_from('<H', g, 0xECBE4 + 20 * it + 16)[0]
        if not aid or aid > 0xE0 or not struct.unpack_from('<I', g, 0xF4C28 + 8 * aid)[0]:
            continue
        def call(s, addr, **k):
            s.ram[0x26D2], s.ram[0x352A], s.ram[0x3584] = it, 1, 0
            return call0(s, addr, **k)
        def runs():
            for z in range(N):
                R = random.Random(it * 1000 + z)
                F = fighters(R, z)
                att = R.randrange(2)
                F[att]['status'] = [0] * 4
                tg = [R.choice([5, 6, 7] if R.random() < .5 else [0, 1, 2])]
                t, w = magic(aid, att, tg, F, R.choice([0, 40, 100, 160, 230, 255]))
                yield t, w, tg, F
        W.call = call
        compare('item %02x' % it, ITEMS_KNOWN.get(it, ()), runs())
    W.call = call0


def blows(N):
    cnt = collections.Counter()
    ex = {}
    for z in range(N):
        R=random.Random(z); q=R.choice([0,3,40,100,160,200,230,255]); att=R.choice([0,1,5,6]); tgt=R.choice([5,6,7] if att<5 else [0,1,2])
        def f(i):
            k={}
            if R.random()<.4: k['row']=128 if i<5 else 0
            s=[0]*4
            if R.random()<.6:
                for _ in range(R.randrange(1,3)): b=R.choice([1,4,5,10,15,19,20,26,27,28]); s[b>>3]|=1<<(b&7)
            s[2]&=~8 if i>=5 else 255
            if s[3]&12: s[3]|=12
            if i>=5: s[2]=0
            k['status']=s; el=lambda:1<<R.randrange(6)
            if R.random()<.4: k[R.choice(['strong','imm'])]=sum({el() for _ in range(2)})
            if R.random()<.4: k[R.choice(['weak','weakx'])]=sum({el() for _ in range(2)})
            if R.random()<.5: k['ea']=el()
            k['typ']=1<<R.randrange(8) if i>=5 and R.random()<.5 else 0; k['sv']=1<<R.randrange(8) if i<5 and R.random()<.5 else 0; k['dsv']=1<<R.randrange(8) if i<5 and R.random()<.5 else 0
            if R.random()<.5: k['ast']=1<<R.choice([1,2,8,12,13])
            if R.random()<.2: k['boss']=int(i>=5)
            if R.random()<.2: k['sim']=1<<R.randrange(16)
            return fighter(R,i>=5,**k)
        F={i:f(i) for i in (0,1,2,5,6,7)}
        dice = [R.random() for _ in range(300)]
        t,w=T(q),W(q); E,M=t.ew,w.ram
        for i in range(13):
            if i in F: put(t,w,i,F[i])
            else: M[0x3540+i]=1
        p4(E,B+0x67bc,EW+AC); p4(E,B+0x67d4,EW+AC+144*5); p4(E,B+0x67d8,EW+AC+144*13); E[B+0x5f0a]=1; p4(E,B+0x5ec8,EW+AC+144*tgt)
        for r in range(16): E[REC+20+72*r+10]=11                      # (no criticals: nobody's hands)
        for i in F: E[D+128*i+(24 if i<5 else 26)]=F[i]['dsv'] if i<5 else F[i]['typ']
        a,d=EW+AC+144*att,EW+AC+144*tgt; err=None; st=0
        try:
            t.call(0x808bcfc,EW+B,a,d); hit=t.R[0]&255
            if hit:
                n=E[B+0x8ffe]; t.call(0x808bc7c,EW+B,a,d,n)
                if not F[att]['status'][0]&0x30: it1 = iter(dice); t.hook[0x8059718] = lambda c: int(next(it1) * 99); t.call(0x808a590,EW+B,a,F[att]['ast'],n); st=t.R[0]&255
        except Exception as e: err='G %s'%e
        oa,od=0x2000+128*att,0x2000+128*tgt; M[0x2680:0x2700]=M[oa:oa+128]; M[0x2700:0x2780]=M[od:od+128]
        M[0xcd]=att if att<5 else att-5|128; M[0xce]=tgt if tgt<5 else tgt-5|128; M[0x33c2]=0xc0; M[0x33c3:0x3400]=b'\xff'*61; M[0x3601]=255; M[0x289c]=255
        got=[0]
        def struck(c, it2=iter(dice)):                       # (after the blow: ApplyDmg)
            def roll(c):
                c.M = False; v = int(next(it2) * 99); c.seta(v); c.nz(v, False); c.X = True; c.pc = c.pull(2) + 1 & 0xFFFF
            c.hook[SY['RandXA']] = roll
            c.pc = c.pull(2) + 1 & 0xFFFF
        w.hook[SY['ApplyDmg']] = struck
        w.hook[SY['ApplyAttackStatus']]=lambda c:(got.__setitem__(0,1),setattr(c,'pc',c.pull(2)+1&0xffff))
        try: w.call(SY['DoFightCmd'],M=False,X=True,db=0x7e,limit=60000)
        except Exception as e: err='S %s'%e
        cnt['error' if err else 'fights'] += 1
        if err:
            ex.setdefault('error', err)
            continue
        for i in (att, tgt):
            G, S, _, _ = out(t, w, i)
            for j in (0, 2):
                if G[j] != S[j]:
                    cnt[NAMES[j]] += 1
                    ex.setdefault(NAMES[j], 'fight %d: Advance %x, ours %x' % (z, G[j] & 0xFFFF, S[j] & 0xFFFF))
        if st != got[0] and F[att]['ast']:
            cnt['status inflicted'] += 1
            ex.setdefault('status inflicted', 'fight %d: Advance %d, ours %d' % (z, st, got[0]))
    note(not ex, 'blows: %s%s' % (dict(cnt), ''.join('; %s' % v for v in ex.values())))


def ready(F, q, att, tgt, count=1):
    """Both machines with the fighters F in place."""
    t, w = T(q), W(q)
    E, M = t.ew, w.ram
    for i in range(13):
        if i in F:
            put(t, w, i, F[i])
        else:
            M[0x3540 + i] = 1
    p4(E, B + 0x67BC, EW + AC)
    p4(E, B + 0x67D4, EW + AC + 144 * 5)
    p4(E, B + 0x67D8, EW + AC + 144 * 13)
    foes = [i for i in F if (i < 5) != (att < 5)]
    E[B + 0x5F0A] = E[B + 0x5F0B] = count or len(foes)
    for k, i in enumerate([tgt] if count else foes):
        p4(E, B + 0x5EC8 + 4 * k, EW + AC + 144 * i)
    o = 0x2000 + 128 * att
    M[0x2680:0x2700] = M[o:o + 128]
    M[0xCD] = att if att < 5 else att - 5 | 128
    M[0xCE] = tgt if tgt < 5 else tgt - 5 | 128
    p2(M, 0xA6, 128 * att)
    M[0x33C2:0x3400] = b'\xff' * 62
    M[0x3601] = 255
    return t, w


def go(w, name):
    w.call(SY[name], M=False, X=True, db=0x7E, limit=60000, sp=0x1FFF)


def commands():
    # Kick (0x87af8) and Dark Wave (0x8783c) on everybody
    for name, gba, sel in (('Kick', 0x8087AF8, 0), ('Dark Wave', 0x808783C, 1)):
        diff = []
        for z in range(60):
            R = random.Random(z)
            F = {i: fighter(R, i >= 5, status=[0] * 4, typ=R.choice([0, 0, 32, 128, 1]), mult=R.randrange(2, 20), dm=R.randrange(0, 5)) for i in (0, 5, 6, 7)}
            t, w = ready(F, R.randrange(256), 0, 5, 0)
            t.call(gba, EW + B, EW + AC)
            w.ram[0xC1] = sel
            go(w, 'DoMultiAttack')
            for i in (5, 6, 7):
                x, y = out(t, w, i)[:2]
                if x[0] != y[0]:
                    diff.append('fight %d: Advance %d, ours %d' % (z, x[0], y[0]))
        note(not diff, '%s: 60 times%s' % (name, ''.join('; ' + d for d in diff[:2])))
    # Steal (0x87c70): four in a hundred and one for each level above, 5 to 95
    diff = []
    for lv, mon in ((10, 10), (10, 30), (12, 10), (30, 10), (33, 10), (34, 10), (60, 10), (99, 70)):
        want = min(max(4 * (lv - mon), 5), 95) if lv > mon else 5
        got = 0
        for roll in range(101):
            F = {0: fighter(random.Random(1), 0, level=lv), 5: fighter(random.Random(2), 1, level=mon)}
            t, w = ready(F, 0, 0, 5)
            w.ram[0x272F], w.ram[0x2773], w.ram[0x34CA] = mon + 10, 0xC0, 0
            asked = []
            def dice(c):
                asked.append(c.a & 255)
                v = min(roll, c.a & 255)
                c.M = False
                c.seta(v)
                c.nz(v, False)
                c.X = True
                c.pc = c.pull(2) + 1 & 0xFFFF
            w.hook[SY['RandXA']] = dice
            go(w, 'Cmd_17')
            got += w.ram[0x34CA] == 0
        if got != want or asked[0] != 100:
            diff.append('level %d against %d: %d of 101, Advance %d' % (lv, mon, got, want))
    note(not diff, 'Steal: %s' % ('; '.join(diff) or 'the chances of 0x87cac'))
    # Recall (0xa2c72): the roll goes to 255, so half of them come to nothing
    F = {0: fighter(random.Random(1), 0), 5: fighter(random.Random(2), 1)}
    t, w = ready(F, 255, 0, 5)
    seen = []
    w.hook[SY['RandXA']] = lambda c: (seen.append(c.a & 255), setattr(c, 'M', False), c.seta(200), setattr(c, 'X', True), setattr(c, 'pc', c.pull(2) + 1 & 0xFFFF))
    go(w, 'Cmd_07')
    note(seen == [255], 'Recall: rolls 0-%s' % seen)
    # Salve (0x87a80): 12 to 19 HP for each, one Potion less
    F = {i: fighter(random.Random(i), 0, status=[0] * 4) for i in range(5)}
    t, w = ready(F, 100, 0, 0)
    M = w.ram
    M[0x1900:0x1A00] = random.Random(5).randbytes(256)
    M[0x321A:0x321E] = bytes((0, 0xCE, 3, 0))
    go(w, 'Cmd_0a')
    got = [h(M, 0x34D4 + 2 * i) for i in range(5)]
    note(all(0x8000 + 12 <= v <= 0x8000 + 19 for v in got) and M[0x321C] == 2, 'Salve: %s HP, Potions 3 -> %d' % ([v & 0x3FFF for v in got], M[0x321C]))
    # Odin (0xa68b4): 32 of 99, and not with a boss about
    for q, boss, want in ((0, 0, 1), (80, 0, 1), (86, 0, 0), (0, 1, 0)):
        F = {0: fighter(random.Random(1), 0, st=[99] * 5), 5: fighter(random.Random(2), 1, mdm=0, mdr=0), 7: fighter(random.Random(3), 1, boss=boss)}
        t, w = magic(0x58, 0, [5], F, q)
        note((w.ram[0x2283] >> 7) == want, 'Odin, roll %d%s: %s' % (99 * q >> 8, ', a boss about' if boss else '', 'strikes' if w.ram[0x2283] >> 7 else 'does not'))


def local(name):
    """the address of a cheap label (@afeb) of the battle code"""
    m = re.search(r'^([0-9A-F]{6})r \d[^\n]*?@%s:' % name, open('battle/obj/battle_jpu.lst').read(), re.M)
    return 0x38000 + int(m[1], 16)


def leave(c):
    c.pc = c.pull(2) + 1 & 0xFFFF


def cover():
    # Cover (0x869f8): who takes the blow, the one it was meant for or Cecil the paladin
    diff, took = [], 0
    for z in range(1500):
        R = random.Random(z)
        F = {i: fighter(R, i >= 5, status=[0] * 4) for i in (0, 1, 2, 5)}
        for i in (0, 1):                            # Cecil; the one attacked
            for k, b in ((0, 6), (0, 7), (0, 0), (0, 4), (1, 2), (1, 3), (1, 4), (1, 5), (2, 4), (2, 6), (2, 7), (3, 0), (3, 1)):
                if R.random() < (.05 if i == 0 or k < 3 else .4):
                    F[i]['status'][k] |= 1 << b
        att, tg = R.choice((5, 5, 5, 2, 0)), R.choice((1, 1, 1, 0))
        F[tg]['status'][0] &= 0x3F                  # (nobody strikes the dead: another is chosen before)
        if att == tg:
            continue
        t, w = ready(F, 100, att, tg)
        t.only.append((0x80A9378, 0x80A93B4))
        E, M = t.ew, w.ram
        E[REC + 20 + 10] = 12                       # (the first of the party: the paladin)
        for i in range(13):
            E[AC + 144 * i + 72] = i
            p4(E, AC + 144 * i + 120, int(i in F))
        E[B + 0x5F0A] = 1
        t.call(0x80869F8, EW + B, EW + AC + 144 * att)
        want = ((s4(E, B + 0x5EC8) & 0xFFFFFFFF) - EW - AC) // 144
        M[0x2700:0x2780] = M[0x2000 + 128 * tg:0x2080 + 128 * tg]
        M[0x26D1], M[0x355E], M[0xCD], M[0xCE], M[0xD2] = 0xC0, 0, att if att < 5 else att - 5 | 128, tg, att
        w.hook[local('afeb')] = leave
        w.call(local('af6f'), M=False, X=True, db=0x7E, limit=60000, sp=0x1FFF)
        took += want != tg
        if M[0xCE] != want:
            diff.append('fight %d (%d on %d): Advance %d, ours %d' % (z, att, tg, want, M[0xCE]))
    note(not diff and took > 50, 'Cover: 1500 times, %d taken by him%s' % (took, ''.join('; ' + d for d in diff[:2])))


def charmed():
    # a charmed one's magic (0x8b0e4): any of one list, white magic, or black where there is no white
    bad_ = []
    for white, black, want in ((range(5), range(3), 'white'), ((), (2, 9), 'black'), ((23,), (), 'white'), ((), (), None)):
        got = set()
        for z in range(120):
            R = random.Random(z)
            F = {i: fighter(R, i >= 5, status=[0] * 4) for i in (0, 1, 5)}
            t, w = ready(F, 0, 0, 5)
            M = w.ram
            M[0x3536:0x3538] = b'\0\0'
            for k in range(72):
                M[0x2C7A + 4 * k], M[0x2C7B + 4 * k] = 0x80, 0
            for base, some in ((0, white), (24, black)):
                for k in some:
                    M[0x2C7A + 4 * (base + k)], M[0x2C7B + 4 * (base + k)] = 0x50, 1 + base + k
            M[0x90] = 0

            def dice(c):
                lo, hi = c.x & 255, c.a & 255
                c.M = False
                c.seta(R.randint(lo, hi))
                c.nz(c.a & 255, False)
                c.X = True
                leave(c)
            w.hook[SY['RandXA']] = dice
            w.call(SY['GetCharmMagic'], M=False, X=True, db=0x7E, limit=200000, sp=0x1FFF)
            got.add(None if M[0x90] else 'white' if M[0x2052] <= 24 else 'black')
        if got != {want}:
            bad_.append('%d white, %d black spells: %s, Advance %s' % (len(white), len(black), sorted(map(str, got)), want))
    note(not bad_, 'Charmed: %s' % ('; '.join(bad_) or 'one list of magic'))

if __name__ == '__main__':
    ids = [int(a, 16) for a in sys.argv[1:] if a != '-v']
    attacks(ids or range(1, 0xAD), 8)
    if not ids:
        items(6)
        blows(700)
        commands()
        cover()
        charmed()
    print('->', '%d BAD' % bad if bad else 'ok')
    sys.exit(bool(bad))
