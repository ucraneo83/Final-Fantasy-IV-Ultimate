"""Battle test of formation N (512+): formation 8 (started by the test event
ec 08) becomes N's record. Usage: form9.py N [turns]"""
import re, subprocess, sys, os
sys.path.insert(0, 'test')
from retro import Retro, CORES
n = int(sys.argv[1], 0); turns = int(sys.argv[2]) if len(sys.argv) > 2 else 0
subprocess.run(['python3', '-I', 'test/patch_event.py', 'rom/ff4u.sfc', 'build/test/v3/f9.sfc', 'fec08c0b00ec08ff'], check=True)
t = open('build/u/battle9.asm').read()
rows = [bytes(int(x, 16) for x in re.findall(r'\$([0-9a-f]{2})', l)) for l in t.split('BattleProp9:')[1].split('BattleHi9:')[0].strip().splitlines()]
hi = [int(x, 16) for x in re.findall(r'\$([0-9a-f]{2})', t.split('BattleHi9:')[1].split('.export')[0])]
lst = open('ex/obj/ex_jpu.lst').read()
off = int(re.search(r'^([0-9A-F]{6})r \d +BattleHi9:', lst, re.M).group(1), 16)
r = bytearray(open('build/test/v3/f9.sfc', 'rb').read())
r[0x070040:0x070048] = rows[n - 512]
r[0x1B8000 + off + 8] = hi[n]
if os.environ.get('NOAI'):
    o2 = int(re.search(r'^([0-9A-F]{6})r \d +MonsterAI9Own:', lst, re.M).group(1), 16)
    for k in range(59): r[0x1B8000 + o2 + k] = 0
open('build/test/v3/f9.sfc', 'wb').write(r)
e = Retro(CORES['.sfc'], 'build/test/v3/f9.sfc', 'build/test/v3')
seq = {900: 'start', 1100: 'start', 1300: 'a'}
for f in range(2600):
    if f in seq: e.press(seq[f])
    if f == 1350: e.poke(0x1007, (9999).to_bytes(2, 'little') * 2)
    e.run()
def hp(W, k): b = 0x2000 + k * 0x80; return W[b + 7] | W[b + 8] << 8 | W[b + 0x71] << 16
W = e.wram(); print('formation', n, 'types', W[0x29ad:0x29b0].hex(), 'hi', e.wram()[0x1cb88:0x1cb8b].hex(), 'hp', [hp(W, k) for k in range(5, 13)])
e.frame_png('build/test/v3/f9a.png')
for k in range(turns):
    e.press('a', 4); e.run(20); e.press('a', 4); e.run(400)
W = e.wram(); print('after %d turns: cecil' % turns, W[0x2007] | W[0x2008] << 8, 'monsters', [hp(W, k) for k in range(5, 13)])
e.frame_png('build/test/v3/f9b.png')
