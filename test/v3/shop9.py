import sys; sys.path.insert(0,'test')
from retro import Retro, CORES
e=Retro(CORES['.sfc'],'build/test/v3/shop9.sfc','build/test/v3')
seq={900:'start',1100:'start',1300:'a'}
for f in range(1700):
    if f==1250: e.poke(0x16a0, bytes([0x7f,0x96,0x98]))
    if f in seq: e.press(seq[f])
    e.run()

e.poke(0x16a0, bytes([0x7f,0x96,0x98]))
import os
if os.environ.get('GIL'): e.poke(0x16a0, bytes.fromhex(os.environ['GIL']))
if os.environ.get('FAT'): e.poke(0x1340, bytes.fromhex(os.environ['FAT']))
if os.environ.get('INV'): e.poke(0x1440, bytes.fromhex(os.environ['INV']))
for k in sys.argv[1].split(','):
    if k[0]=='w': e.run(int(k[1:])); continue
    e.press(k,4); e.run(30)
e.frame_png('build/test/v3/shop9.png'); W=e.wram(); print('inv', W[0x1440:0x1450].hex(), 'fat', W[0x1340:0x1348].hex(), 'gil', W[0x16a0:0x16a3].hex())
