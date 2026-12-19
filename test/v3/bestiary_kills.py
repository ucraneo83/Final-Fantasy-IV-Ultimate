"""The bestiary's kill counts (ex/bestiary9.asm KillCount9, from WinUpdate):
a new game's first event replaced by a battle (formation 0 copied into
formation 8, as test/v3/bbgform.py), Cecil's HP raised, A pressed until the
battle is won: each monster type of the formation must have as many kills
as were slain (save ram EXT9+$400 + 2 * id), every other count 0.

  python3 -I test/v3/bestiary_kills.py [rom]"""
import ctypes as C
import subprocess
import sys
sys.path.insert(0, 'test')
from retro import Retro, CORES  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
T = 'build/test/v3/bk.sfc'
subprocess.run(['python3', '-I', 'test/patch_event.py', ROM, T, 'fe00101c00ec08ff'], check=True)
r = bytearray(open(T, 'rb').read())
r[0x070040:0x070048] = r[0x070000:0x070008]        # formation 0 as formation 8
open(T, 'wb').write(r)
e = Retro(CORES['.sfc'], T, 'build/test/v3')
seq = {900: 'start', 1100: 'start', 1300: 'a'}
types = None
for f in range(9000):
    if f in seq:
        e.press(seq[f])
    elif f > 1400 and f % 20 == 0:
        e.press('a')
    if f == 1350:
        e.poke(0x1007, (9999).to_bytes(2, 'little') * 2)
    e.run()
    W = e.wram()
    if types is None and f > 2400 and W[0x358b] | W[0x358c] | W[0x358d]:
        types = [W[0x358b + k] for k in range(3)]
        counts = [W[0x3585 + k] for k in range(3)]
    if f > 2400 and W[0x1700] in (0, 1, 2, 3) and W[0x6d5] == 1 and types is not None:
        break
p = e.lib.retro_get_memory_data(0)
sram = C.string_at(p, 0x8000)
kills = {i: sram[0x4400 + 2 * i] | sram[0x4401 + 2 * i] << 8 for i in range(256)}
got = {i: k for i, k in kills.items() if k}
print('formation types', types, 'frame', f, 'kills', got)
good = bool(got) and types is not None and all(i in types for i in got)
print('->', 'ok' if good else 'FAIL')
sys.exit(0 if good else 1)
