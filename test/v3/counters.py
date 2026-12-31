"""Talking across a counter, and walls that open (2026-12-22, play-test):
  - each cell the SNES game lets one talk across (tile property byte 1, bit 5:
    counters; water: the battle background) keeps that bit on the maps drawn
    from the GBA (lost from the first of them on: no inn, no shop);
  - a wall that event $D5 opens has another picture open ($64-$67) than shut
    ($60-$63) on every map where something opens it;
  - Baron's inn, played: A across the counter speaks to the innkeeper; A at
    the crossed swords opens the wall.
  python3 -I test/v3/counters.py [rom]"""
import subprocess
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'tools')
import numpy as np  # noqa: E402
import gba_field as gf  # noqa: E402
from retro import Retro, CORES  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
OPENS = (0x00B, 0x018, 0x01A, 0x01C, 0x01D, 0x024, 0x02A, 0x02E, 0x042, 0x049, 0x05A, 0x05C, 0x064, 0x097, 0x109, 0x10A)
OUT = 'build/test/v3/pool/counter'
bad = 0


def verdict(good, text):
    global bad
    bad += not good
    print('%s %s' % ('ok  ' if good else 'BAD ', text), flush=True)


rom = gf.Rom(open('vanilla_gba/ff4a.gba', 'rb').read())
snes, conv = gf.SnesMaps('.'), gf.Converter(rom)
cells = maps = 0
lost, shut = {}, []
for mid, parts in gf.rep_plan('.', rom, snes, []):
    want = {p for p, v in snes.cells(mid).items() if v[1] & 0x20}
    if not want and mid not in OPENS:
        continue
    c = None
    for bg, split in ((gf.BG2_REP.get(mid), True), (gf.BG2_REP.get(mid), False), (None, True), (None, False)):
        try:
            c = conv.compose(mid, parts, snes, (), bg, split=split)
            break
        except ValueError:
            pass
    if c is None:
        conv.legacy = True
        c = conv.compose(mid, parts, snes)
        conv.legacy = False
    prop, lay = c['tset'][2048:2560], bytes(c['layout'])
    d = [p for p in want if p[0] < c['W'] and p[1] < c['H'] and lay[p[1] * c['W'] + p[0]] and
         not prop[2 * lay[p[1] * c['W'] + p[0]] + 1] & 0x20 and         # (0: outside the picture; and the rows it
         not (mid in gf.GOES_ON and not any(prop[2 * lay[p[1] * c['W'] + p[0]]:][:2]))]     # goes on in: closed, nobody there)
    cells, maps = cells + len(want), maps + bool(want)
    if d:
        lost[mid] = d
    if mid in OPENS:
        w = np.frombuffer(c['tset'][:2048], '<u2').reshape(4, 256)
        if all((w[:, 0x60 + j] == w[:, 0x64 + j]).all() for j in range(4)):
            shut.append(mid)
verdict(not lost, '%d cells to talk across (or water) on %d maps%s' % (
    cells, maps, ', lost: ' + ' '.join('$%03x %s' % (m, v[:3]) for m, v in list(lost.items())[:8]) if lost else ''))
verdict(not shut, '%d maps with a wall that opens%s' % (len(OPENS), ', looking shut: ' + ' '.join('$%03x' % m for m in shut) if shut else ''))


def warp(x, y):
    r = OUT + '.sfc'
    subprocess.run(['python3', '-I', 'test/patch_event.py', ROM, r, 'fe0b%02x%02x00ff' % (x, y)], check=True, stdout=subprocess.DEVNULL)
    e = Retro(CORES['.sfc'], r, 'build/test/v3')
    for f in range(1720):
        if f in (900, 1100):
            e.press('start')
        if f == 1300:
            e.press('a')
        e.run()
    return e


e = warp(14, 17)                                             # below the inn's counter
for _ in range(3):
    e.press('up', 10)
    e.run(14)
e.press('a', 4)
e.run(60)
e.frame_png(OUT + '_inn.png')
verdict(e.wram()[0x6DF] == 8, 'the innkeeper answers across the counter (at %d,%d)' % (e.wram()[0x1706], e.wram()[0x1707]))
del e
e = warp(16, 8)


def wall():
    w, h, p = e.rgb()
    return np.frombuffer(bytes(p), np.uint8).reshape(h, w, 3)[84:112, 146:174].copy()


e.press('up', 6)
e.run(30)
a = wall()
e.press('a', 4)
e.run(70)
e.frame_png(OUT + '_wall.png')
verdict((wall() != a).any(-1).mean() > 0.3, 'the wall by the crossed swords opens')
print('->', '%d BAD' % bad if bad else 'ok')
sys.exit(bool(bad))
