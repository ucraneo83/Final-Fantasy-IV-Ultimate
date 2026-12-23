import sys, ctypes as C; sys.path.insert(0,'test')
from retro import Retro, CORES
O=bytes.fromhex("fa2ce91cfd00fec08c0b00")
rom=open('rom/ff4u.sfc','rb').read(); i0=rom.find(O)
s=bytes.fromhex('fefb669e00ff'); r=bytearray(rom); r[i0:i0+len(s)]=s
open('build/test/v3/world/t.sfc','wb').write(r)
e=Retro(CORES['.sfc'],'build/test/v3/world/t.sfc','build/test/v3')
seq={900:'start',1100:'start',1300:'a'}
for f in range(1900):
    if f in seq: e.press(seq[f])
    e.run()
sp=e.lib.retro_get_memory_data(0)
C.memmove(sp+0x4400, b'ULTIMATE', 8)          # marker in the live extension
e.press('x',4); e.run(60)
for _ in range(8): e.press('down',4); e.run(12)                       # (Save: the ninth command)
e.press('a',4); e.run(90)                         # save menu
e.frame_png('build/test/v3/save1.png')
e.press('a',4); e.run(60)                         # save 1 (empty: at once)
e.frame_png('build/test/v3/save2.png')
e.press('a',4); e.run(120)                        # "Data saved.": A
e.frame_png('build/test/v3/save3.png')
S=bytes(e.sram()); print('slot1 ext marker',S[0x2400:0x2408],'sig',S[0x27fe:0x2800].hex(),'slot1 main sig',S[0x7fe:0x800].hex())
open('build/test/v3/saved.srm','wb').write(S)
del e
# load: fresh boot with that SRAM, live extension cleared
e=Retro(CORES['.sfc'],'build/test/v3/world/t.sfc','build/test/v3')
sp=e.lib.retro_get_memory_data(0)
S=bytearray(S); S[0x4000:0x4800]=bytes(0x800); C.memmove(sp, bytes(S), len(S))
e.run(1300)
e.press('a',4); e.run(30)                         # title -> its menu
e.press('a',4); e.run(150)                        # Load Game -> load menu
print('cursor slot', e.wram()[0x1a3c])             # (save 1: the last written)
e.frame_png('build/test/v3/load1.png')
e.press('a',4); e.run(390)                        # loaded at once
S2=bytes(e.sram()); W=e.wram()
print('after load: live ext marker',S2[0x4400:0x4408],'map',W[0x1700:0x1703].hex(),'pos',W[0x1706],W[0x1707])
e.frame_png('build/test/v3/load3.png')
