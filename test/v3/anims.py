"""The moving tiles (water, falls, lava, machines) and the towers' pulsing
lights of the maps drawn from Advance (2026-12-23):
  - each step lasts as long as Advance's, measured in its video memory
    (the water ran at half its speed or less, the lights stood still);
  - at every frame the tiles in vram and the colours are, whole, those of
    the step the animation is at, standing and while the party walks (the
    transfers fit in the vertical blank beside the others).
  python3 -I test/v3/anims.py [rom]"""
import os
import random
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, 'test')
sys.path.insert(0, 'test/v3')
from retro import Retro, CORES  # noqa: E402

ARGS = [a for a in sys.argv[1:] if a != '-one']
OUT = 'build/test/v3/pool/anims_'
# map, x, y; the frames each of its animations' steps last on Advance
MAPS = [(0x06F, 10, 17, ([6, 22], [])), (0x071, 6, 10, ([6, 22], [])), (0x0C7, 10, 4, ([6, 22], [])),
        (0x024, 6, 13, ([8, 22], [])), (0x026, 15, 14, ([8, 22], [])), (0x01A, 7, 10, ([8, 22], [])),
        (0x003, 15, 31, ([6, 22], [])), (0x006, 15, 21, ([22], [])), (0x00B, 14, 17, ([8, 22], [])),
        (0x0A1, 6, 12, ([8], [])), (0x144, 4, 4, ([8], [])), (0x0CB, 17, 10, ([8], [])),
        (0x121, 15, 5, ([22], [12])), (0x12F, 4, 24, ([], [12])), (0x0BC, 15, 15, ([20], [12])),
        (0x0BD, 9, 13, ([20], [12])), (0x107, 15, 19, ([8, 22], [])), (0x10A, 6, 8, ([8, 22], [])),
        (0x101, 6, 5, ([22], [])), (0x105, 6, 12, ([8, 22], [])), (0x147, 5, 7, ([22], [])),
        (0x138, 11, 2, ([22], []))]
T, F, EXT = 0x1AF60, 0x1AF68, 0x1CBB0


def table(rom, asm='build/u/field9.asm'):
    """where Anim9Data is in the ROM, and its bytes"""
    s = open(asm).read()
    pat, n = b'', 0
    for line in s[s.index('Anim9Data:'):].split('\n')[1:200]:
        if 'faraddr' in line:
            pat += b'...'
        elif '.byte' in line:
            pat += re.escape(bytes([int(line.split('$')[1], 16) if '$' in line else 0]))
    m = re.search(pat, rom, re.S)
    return m.start()


def one(path, m, x, y, want):
    r = '%s%03x.sfc' % (OUT, m)
    subprocess.run(['python3', '-I', 'test/patch_event.py', path, r, 'fe%02x%02x%02x%02xff' % (
        m & 255, x, y, 128 if m > 255 else 0)], check=True, stdout=subprocess.DEVNULL)
    rom = open(r, 'rb').read()
    base = table(rom)
    e, bad = Retro(CORES['.sfc'], r, 'build/test/v3'), set()

    def data(p, n):
        a = (p[2] & 0x7F) << 15 | (p[1] & 0x7F) << 8 | p[0]
        a += 0 if p[2] & 0x80 else 0x400000
        return rom[a:a + n]
    for f in range(1700):
        if f in (900, 1100):
            e.press('start')
        if f == 1300:
            e.press('a')
        e.run()
    W = e.wram()
    if (W[0x1702], W[0x1706], W[0x1707]) != (m & 255, x, y):
        bad.add('not there: %02x %d,%d' % (W[0x1702], W[0x1706], W[0x1707]))
    p = W[EXT + 24] | W[EXT + 25] << 8
    anims = []
    if p:
        p += base - 1
        for a in range(rom[p]):
            n = rom[p + 1]
            fr = []
            for k in range(n):
                q = p + 2 + 16 * k
                fr.append([(rom[t] | rom[t + 1] << 8, data(rom[t + 2:t + 5], rom[t + 5] | rom[t + 6] << 8))
                           for t in range(q + 2, q + 2 + 7 * rom[q + 1], 7)])
            anims.append(fr)
            p += 1 + 16 * n
    steps, prev, moved, checked = [[] for _ in anims], None, 0, 0
    lights, walk = [False] * len(anims), 'down'
    random.seed(m)
    start = bytes(e.wram()[0x1700:0x1708])
    for f in range(900):
        if f > 400 and f % 48 == 0:                          # then it walks about
            walk = random.choice(['left', 'right', 'up', 'down'])
        if f > 400:
            e.press(walk, 1)
        else:
            e.run()
        W = e.wram()
        if bytes(W[0x1700:0x1703]) != start[:3] or W[0x1DE80] == 0x42 and W[0x1DE81] == 0x56 and max(e.rgb()[2][::97]) < 9:
            break                                            # (out of the map, a fight)
        moved |= bytes(W[0x1706:0x1708]) != start[6:8]
        now, v = bytes(W[F:F + 8]), None
        for a, fr in enumerate(anims):
            if prev and prev[a] != now[a] and f < 400:
                steps[a].append(f)
            if now[a] >= len(fr):
                bad.add('animation %d at frame %d of %d' % (a, now[a], len(fr)))
                continue
            v = v or bytes(e.vram())
            for to, px in fr[now[a]]:
                if to & 0x8000:
                    lights[a] = True
                    got = bytes(W[0xCDB + (to & 0x1FF):0xCDB + (to & 0x1FF) + len(px)])
                else:
                    got = v[2 * to:2 * to + len(px)]
                checked += 1
                if got != px:
                    bad.add('animation %d (%d bytes): not its step\'s %s, %s' % (
                        a, len(px), 'colours' if to & 0x8000 else 'tiles', 'walking' if f > 400 else 'standing'))
        prev = now
    tiles = sorted({b - a for a, s in enumerate(steps) if not lights[a] for a, b in zip(s, s[1:])})
    lit = sorted({b - a for a, s in enumerate(steps) if lights[a] for a, b in zip(s, s[1:])})
    if (tiles, lit) != want:
        bad.add('steps of %s frames, lights %s; Advance: %s, %s' % ((tiles, lit) + tuple(want)))
    if not moved:
        bad.add('it did not walk')
    print('%s $%03x: %d animations, steps %s, lights %s, %d checks %s' % (
        'BAD ' if bad else 'ok  ', m, len(anims), tiles, lit, checked, '; '.join(sorted(bad))), flush=True)
    os.remove(r)


if '-one' in sys.argv:
    one(ARGS[0], *next(t for t in MAPS if '%03x' % t[0] == ARGS[1]))
    sys.exit()
ROM = ARGS[0] if ARGS else 'rom/ff4u.sfc'
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with ThreadPoolExecutor(4) as ex:
    R = list(ex.map(lambda t: subprocess.run(['python3', '-I', __file__, ROM, '%03x' % t[0], '-one'], capture_output=True, text=True), MAPS))
bad = 0
for t, r in zip(MAPS, R):
    l = [q for q in r.stdout.split('\n') if q[:4] in ('BAD ', 'ok  ')]
    bad += not l or l[0][:3] == 'BAD'
    print(l[0] if l else 'BAD  $%03x: %s' % (t[0], r.stderr.strip()[-90:]))
print('anims:', '%d BAD' % bad if bad else 'all ok')
sys.exit(bool(bad))
