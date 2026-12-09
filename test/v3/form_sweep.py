"""G7: render GBA formations N..M (512-750) in a test battle, one png each
into build/test/v3/sweepf/. Usage: form_sweep.py first last"""
import re, sys, os, subprocess
sys.path.insert(0, 'test')
from retro import Retro, CORES
a, b = int(sys.argv[1]), int(sys.argv[2])
REDO = {int(x) for x in sys.argv[3:]}
os.makedirs('build/test/v3/sweepf', exist_ok=True)
t = open('build/u/battle9.asm').read()
rows = [bytes(int(x, 16) for x in re.findall(r'\$([0-9a-f]{2})', l)) for l in t.split('BattleProp9:')[1].split('BattleHi9:')[0].strip().splitlines()]
hi = [int(x, 16) for x in re.findall(r'\$([0-9a-f]{2})', t.split('BattleHi9:')[1].split('MonsterPosHi9')[0] if 'MonsterPosHi9' in t else t.split('BattleHi9:')[1].split('.export')[0])]
lst = open('ex/obj/ex_jpu.lst').read()
off = int(re.search(r'^([0-9A-F]{6})r \d +BattleHi9:', lst, re.M).group(1), 16)
OPEN = 'build/test/v3/sweepf/_%d_%d.sfc'
tmp = OPEN % (a, b)
for n in range(a, b + 1):
    if os.path.exists('build/test/v3/sweepf/%d.png' % n) and n not in REDO: continue
    subprocess.run(['python3', '-I', 'test/patch_event.py', 'rom/ff4u.sfc', tmp, 'fec08c0b00ec08ff'], check=True)
    r = bytearray(open(tmp, 'rb').read())
    r[0x070040:0x070048] = rows[n - 512]
    r[0x1B8000 + off + 8] = hi[n]
    open(tmp, 'wb').write(r)
    e = Retro(CORES['.sfc'], tmp, 'build/test/v3')
    seq = {900: 'start', 1100: 'start', 1300: 'a'}
    for f in range(2700):
        if f in seq: e.press(seq[f])
        e.run()
    from PIL import Image
    import numpy as np
    def ok(path):
        a = np.asarray(Image.open(path).convert('RGB')).astype(int)
        panel = a[160:220, 8:248]             # the party window: blue
        return ((panel[..., 2] > panel[..., 0] + 40) & (panel[..., 2] > 60)).mean() > 0.3
    path = 'build/test/v3/sweepf/%d.png' % n
    for k in range(40):
        e.frame_png(path)
        if ok(path):
            e.run(150); e.frame_png(path)          # the mosaic fades
            break
        e.run(37)
    W = e.wram()
    print(n, 'types', W[0x29ad:0x29b0].hex(), flush=True)
    del e
