"""NPCs' second walking frames (tools/gba_sprites.py walk_frames, ex/
sprite9.asm NpcPose9): walking up or down, the SNES draws the first frame
with its legs mirrored; Advance has its own second frames (GBA 1 and 3),
now in tiles $10-$17 of the NPC's slot. The opening: Baigan leads Cecil up
the castle's carpet ($08A); Advance shows its back frames 2 and 3 in turn
(pixel for pixel, GBA sprite 1333). Here, for each frame of the walk, the
picture at Baigan's place is matched against GBA frames 2, 3 and frame 2
with its legs mirrored (the SNES's way): GBA 3 must appear, the mirrored
legs never (ff4u_w14 showed them: play-test, "something felt off while he
was walking").

  python3 -I test/v3/npc_walk.py [rom]"""
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'tools')
import numpy as np  # noqa: E402
from retro import Retro, CORES  # noqa: E402
import gba_field as gf  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
g = open('vanilla_gba/ff4a.gba', 'rb').read()
rom = gf.Rom(g)


def rgb(c):
    return tuple(((c >> s & 31) << 3) | ((c >> s & 31) >> 2) for s in (0, 5, 10))


PR = 1333                                   # Baigan's GBA sprite
pal = [rgb(rom.u16(rom.res(PR) + 2 * i)) for i in range(16)]


def frame(f):
    p = rom.res(PR + 1 + f)
    a, m = np.zeros((16, 16, 3), int), np.zeros((16, 16), bool)
    for t in range(4):
        b = g[p + 32 * t:p + 32 * t + 32]
        for y in range(8):
            for x in range(8):
                c = b[y * 4 + x // 2] >> (4 * (x & 1)) & 15
                if c:
                    a[t // 2 * 8 + y, t % 2 * 8 + x], m[t // 2 * 8 + y, t % 2 * 8 + x] = pal[c], True
    return a, m


a2, m2 = frame(2)
a3, m3 = frame(3)
ah, mh = a2.copy(), m2.copy()
ah[8:], mh[8:] = a2[8:, ::-1], m2[8:, ::-1]
TEMPS = [('2', a2, m2), ('3', a3, m3), ('2 legs mirrored', ah, mh)]


def find(img):
    best = None
    for name, a, m in TEMPS:
        for y in range(85, 102):
            for x in range(104, 121):
                nd = int(((np.abs(img[y:y + 16, x:x + 16] - a).sum(-1) > 24) & m).sum())
                if best is None or nd < best[0]:
                    best = (nd, name)
    return best


e = Retro(CORES['.sfc'], ROM, 'build/test/v3')
seen, last = {}, []
for f in range(13000):                      # the walk: the last 41 frames before
    if f in (900, 1100, 1300) or (f > 1400 and f % 40 == 0):     # the hall ($02A)
        e.press('start' if f < 1300 else 'a')
    e.run()
    if f < 9000:
        continue
    w, h, px = e.rgb()
    last = (last + [bytes(px)])[-41:]
    W = e.wram()
    if W[0x1700] == 3 and not W[0x1701] & 1 and W[0x1702] == 0x2A:
        break
for px in last:
    nd, name = find(np.frombuffer(px, np.uint8).reshape(h, w, 3).astype(int))
    if nd <= 4:
        seen[name] = seen.get(name, 0) + 1
good = seen.get('3', 0) > 0 and seen.get('2', 0) > 0 and not seen.get('2 legs mirrored')
print('Baigan walking up, 41 frames to %d: %s %s' % (f, seen, 'ok' if good else 'FAIL'))
print('->', 'ok' if good else 'FAIL')
sys.exit(0 if good else 1)
