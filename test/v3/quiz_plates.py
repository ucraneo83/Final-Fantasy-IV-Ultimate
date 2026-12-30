"""Floor 480 of the Lunar Ruins, the old man's quiz: a number plate stays as it is under whoever
steps on it (as on Advance; floor 466's go down), and every sprite there is one of Advance's
pictures in every frame. Until 2026-12-29 the plate was a scrap: its script asks for a person's
pose, past the plate's two pictures.
  python3 -I test/v3/quiz_plates.py [rom]"""
import ctypes
import os
import subprocess
import sys
sys.path[:0] = ['test', 'test/v3', 'tools']
from collections import Counter  # noqa: E402,F401
import gba_field as gf  # noqa: E402
import numpy as np  # noqa: E402
import trial_story as ts  # noqa: E402
import walk_steps_lib as ws  # noqa: E402
from play_lib import Player  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
rom = 'build/test/v3/pool/quiz_%d.sfc' % os.getpid()
subprocess.run([sys.executable, '-I', 'test/patch_event.py', ROM, rom, 'fede0e1180ff'], check=True, stdout=subprocess.DEVNULL)
p = Player('quiz', rom)
e = p.e
p.checks = False
index = [k for k, _ in gf.NEW_MAPS].index(480) - gf.N_REAL
for f in range(1500):
    if f in (700, 800, 900):
        e.press('start' if f < 900 else 'a', 3)
    ctypes.memmove(e.lib.retro_get_memory_data(0) + 0x4600, bytes([index]), 1)
    p.real(1)
    if f > 880 and f % 4 == 0:
        ts.fix(e)
src = open('test/v3/ruins_play.py').read()                  # (its player of such floors)
import floor_story as fs, gba_actors as ga, gba_events as ev, walk  # noqa: E401,E402,F401
exec(src[src.index('rom = gf.Rom('):src.index('def exit0')].replace('rom = gf.Rom(', 'gba = gf.Rom(', 1))
p.need('on floor 480', here() == 480)                        # noqa: F821

SHEET = {0xC5: 2179, 0xC6: 2182, 0xC7: 2185}                 # the plates: colours, raised, pressed
seen = Counter()
plates = {}
for n, r, way in [(n, r, w) for n, r in SHEET.items() for w in (1, 2)]:
    q = gba.res(r + way)                                     # noqa: F821
    px = np.zeros((16, 16), np.uint8)
    for k in range(4):
        b = np.frombuffer(gba.g[q + 32 * k:q + 32 * k + 32], np.uint8)     # noqa: F821
        px[k // 2 * 8:k // 2 * 8 + 8, k % 2 * 8:k % 2 * 8 + 8] = np.stack([b & 15, b >> 4], 1).reshape(8, 8)
    plates[px.tobytes()] = '%x %s' % (n, ('raised', 'pressed')[way - 1])
real = p.real


def tiles(v, w):
    """four tiles of vram as 16 x 16 colour numbers"""
    out = np.zeros((16, 16), np.uint8)
    for k in range(4):
        b = np.frombuffer(v[2 * (w + 16 * k):2 * (w + 16 * k) + 32], np.uint8)
        bits = [np.unpackbits(b[o::2][:8].reshape(8, 1), axis=1) for o in (0, 1, 16, 17)]
        out[k // 2 * 8:k // 2 * 8 + 8, k % 2 * 8:k % 2 * 8 + 8] = sum(x << i for i, x in enumerate(bits))
    return out.tobytes()


def look(n=1):
    real(n)
    if p.n % 8 == 0 and e.wram()[0x1700] == 3:
        v, W = bytes(e.vram()), e.wram()
        for k in range(64, 88, 2):                           # (the people's sprites, by their first tile)
            x, y, t, a = W[0x300 + 4 * k:0x304 + 4 * k]
            if y < 0xE0:
                w = plates.get(tiles(v, 0x4000 + (t | (a & 1) << 8) * 16))
                seen[w and w + (', stood on' if (x, y) == (0x70, 0x6D) else '')] += 1


p.real = look
p.checks = True
floor = Live(480)                                            # noqa: F821
floor.play(120)
e.run(120)
os.remove(rom)
wrong = sum(kind == 'shape' for kind, _ in p.found)
print('plates: %s; pictures that are not Advance\'s: %d' % ('; '.join(sorted(k for k in seen if k)) or 'none', wrong))
good = not p.found and any(k and k.endswith('raised, stood on') for k in seen) and not any(k and 'pressed' in k for k in seen)
print('-> ok' if good else '-> BAD')
sys.exit(not good)
