"""Secret blocks with Advance's open picture (tools/gba_field.py SECRET_PATCH,
Converter.secret_patches): the Baron Castle courtyard's gate ($024) and the
Baron Castle hall's stone door ($02A, its own GBA script's patches: in
ff4u_w13 Cecil walked through it shut, play-test). The courtyard's gates: the
SNES opens them with event command $D5 (the 2 x 2 block $60-$63 becomes
$64-$67); on the GBA-drawn map $64-$67 had the closed picture again, so the
gate never looked open (play-test 2026-12-18). Now they are Advance's open
gate (its story scenes' map patch). A new game warped below the inner gate
runs $D5 (the opening's first commands replaced, as test/g2_sweep.py): the
block's layout ids must be $64-$67, BG1's tile words in vram theirs, and
those pictures must differ from the closed ones ($60-$63).
Shot in build/test/v3/pool/secret_gate.png.

  python3 -I test/v3/secret_gate.py [rom]"""
import os
import sys
sys.path.insert(0, 'test')
from retro import Retro, CORES  # noqa: E402

OUT = 'build/test/v3/pool'
os.makedirs(OUT, exist_ok=True)
OPENING = bytes.fromhex("fa2ce91cfd00fec08c0b00")
ROM = open(sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc', 'rb').read()
I0 = ROM.find(OPENING)
assert I0 > 0
LAYOUT, FORM9 = 0x15C71, 0x14400
CASES = [(0x024, 15, 16), (0x02A, 14, 6)]


def tile_cell(x, y):
    return 0x1800 + (y & 15) * 64 + (x & 15) * 2 + (0x400 if x & 16 else 0)


good = True
for MID, BX, BY in CASES:
    scr = bytes([0xFE, MID, BX, BY + 2, 0, 0xD5, 0xFF])
    r = bytearray(ROM)
    r[I0:I0 + len(scr)] = scr
    path = OUT + '/secret_gate_t.sfc'
    open(path, 'wb').write(r)
    e = Retro(CORES['.sfc'], path, 'build/test/v3')
    for f in range(1700):
        if f in (900, 1100, 1300):
            e.press('start' if f < 1300 else 'a')
        e.run()
    e.run(30)
    e.frame_png(OUT + '/secret_gate_%03x.png' % MID)
    W, V = e.wram(), e.vram()
    cells = [(BX + i, BY + j) for j in range(2) for i in range(2)]
    ids = [W[LAYOUT + y * 0x100 + x] for x, y in cells]

    def words(m):
        return [W[FORM9 + p * 0x200 + 2 * m] | W[FORM9 + p * 0x200 + 2 * m + 1] << 8 for p in range(4)]

    in_vram = True
    for (x, y), t in zip(cells, ids):
        a = tile_cell(x, y) * 2
        got = [V[a] | V[a + 1] << 8, V[a + 2] | V[a + 3] << 8, V[a + 64] | V[a + 65] << 8,
               V[a + 66] | V[a + 67] << 8]
        in_vram &= got == words(t)
    differ = all(words(0x64 + j) != words(0x60 + j) for j in range(4))
    ok = ids == [0x64, 0x65, 0x66, 0x67] and in_vram and differ
    good &= ok
    print('map $%03x block %d,%d: ids %s, drawn %s, open picture differs from the shut one %s %s' % (
        MID, BX, BY, [hex(t) for t in ids], in_vram, differ, 'ok' if ok else 'FAIL'))
    del e
print('->', 'ok' if good else 'FAIL')
sys.exit(0 if good else 1)
