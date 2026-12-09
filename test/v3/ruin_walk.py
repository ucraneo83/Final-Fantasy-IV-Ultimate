"""R2 test: a Lunar Ruins run from the entrance (map $188) down the floor
list by exit 0. Usage: ruin_walk.py [floors] [save_at_floor]"""
import sys, subprocess, json; sys.path.insert(0, 'test')
from retro import Retro, CORES
n = int(sys.argv[1]) if len(sys.argv) > 1 else 41
rom = 'build/test/v3/pool/ruin.sfc'
subprocess.run(['python3', '-I', 'test/patch_event.py', 'rom/ff4u.sfc', rom, 'fe888e0f80ff'], check=True)
e = Retro(CORES['.sfc'], rom, 'build/test/v3')
seq = {900: 'start', 1100: 'start', 1300: 'a'}
for f in range(2200):
    if f in seq: e.press(seq[f])
    if f == 1350: e.poke(0x1007, (9999).to_bytes(2, 'little') * 2)
    e.run()
S = bytes(e.sram()); lst = list(S[0x4610:0x4610 + 41]); cl = list(S[0x4640:0x464c])
print('list ', ' '.join('%02x' % v for v in lst))
print('cecil', ' '.join('%02x' % v for v in cl))
def here():
    W = e.wram(); S = bytes(e.sram())
    idx = W[0x1cba1]; cur = (0x80 | S[0x4600]) if idx >= 92 else idx
    return W, idx, cur
seen = []
for step in range(n):
    W, idx, cur = here()
    seen.append(cur)
    ext = W[0x1cbb0:0x1cbd0]; first, cnt = ext[30], ext[31]
    rec = W[0x19e80 + first * 5:0x19e80 + first * 5 + 5]
    print('floor %d: map %03x idx %d entry %02x pos %d,%d exit0 %s x%d' % (
        step + 1, W[0x1701] << 8 | W[0x1702], idx, cur, W[0x1706], W[0x1707], rec.hex(), cnt), flush=True)
    if cnt == 0: break
    x, y = rec[0], rec[1]
    moved = False
    for dx, dy, key in ((0, -1, "down"), (0, 1, "up"), (-1, 0, "right"), (1, 0, "left")):
        if not (0 <= x + dx < 64 and 0 <= y + dy < 64): continue
        e.poke(0x1706, bytes([x + dx, y + dy])); e.run(2)
        e.press(key, 20); e.run(150)
        W2, idx2, cur2 = here()
        if (idx2, cur2) != (idx, cur) or W2[0x1702] != W[0x1702]:
            moved = True; break
    if not moved:
        print('  could not take exit 0'); break
    e.run(100)
print('order ok' if seen == lst[:len(seen)] else 'ORDER MISMATCH', len(seen))
e.frame_png('build/test/v3/pool/ruin_end.png')
