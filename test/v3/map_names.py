"""The title on entering a map is Advance's name of that map, whole and
centred in its window ("Babel Tower - Second Floor", not the SNES's "2F",
until 2026-12-23): through real doors, the name against the GBA's text.
  python3 -I test/v3/map_names.py [rom]"""
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, 'test')
sys.path.insert(0, 'tools')
import numpy as np  # noqa: E402
from retro import Retro, CORES  # noqa: E402

ARGS = [a for a in sys.argv[1:] if a != '-one']
OUT = 'build/test/v3/pool/names_'
# from map, the cell under its door, then the map it leads to and the GBA's (None: the SNES title)
WAYS = [(0x121, 15, 5, 0x122, 196), (0x122, 16, 14, 0x123, 198), (0x127, 29, 17, 0x128, 206),
        (0x107, 15, 20, 0x108, 228), (0x108, 11, 2, 0x109, 229), (0x126, 14, 5, 0x127, 205),
        (0x10A, 11, 1, 0x10B, 239), (0x123, 20, 20, 0x124, 199)]


def one(rom, m, x, y, to, gba):
    r = '%s%03x.sfc' % (OUT, m)
    subprocess.run(['python3', '-I', 'test/patch_event.py', rom, r, 'fe%02x%02x%02x%02xff' % (
        m & 255, x, y, 128 if m > 255 else 0)], check=True, stdout=subprocess.DEVNULL)
    import gba_text as gt
    g = open('vanilla_gba/ff4a.gba', 'rb').read()
    want = gt.decode(g, gt.strings(g)[2327 + gba], gt.load_table(g))
    want = re.sub(r' {2,}', ' ', re.sub(r'\{[0-9A-F]{3}\}', ' ', want)).strip()
    back = gt.load_table(g)
    e, bad, got, seen = Retro(CORES['.sfc'], r, 'build/test/v3'), [], None, None
    for f in range(1900):
        if f in (900, 1100):
            e.press('start')
        elif f == 1300:
            e.press('a')
        elif f > 1450 and e.wram()[0x1702] == m & 255:
            e.press('up', 1)
        else:
            e.run()
        W = e.wram()
        if W[0x1702] == to & 255 and W[0x1701] == to >> 8:
            w, h, px = e.rgb()
            a = np.frombuffer(bytes(px), np.uint8).reshape(h, w, 3)
            line = a[33:47, 24:216].astype(int)              # between the window's borders
            if (a[33:47, 18].max(-1) > 200).all() or (a[20, 40:200].min(-1) > 200).all():
                seen = line
    W = e.wram()
    if W[0x1702] != to & 255:
        bad.append('it is on $%02x' % W[0x1702])
    n = W[0x10000 + MV_LEN]
    got = ''.join(chr(back.get(W[0x10000 + MV_STR + 2 * k] | W[0x10001 + MV_STR + 2 * k] << 8, 63)) for k in range(min(n, 60)))
    if got != want:
        bad.append('"%s", Advance: "%s"' % (got, want))
    if seen is None:
        bad.append('no window')
    else:
        x = np.nonzero((seen.min(-1) > 200).any(0))[0]
        if not len(x) or abs((x.min() + x.max()) / 2 - 95.5) > 5:
            bad.append('not centred: %s' % (x[[0, -1]] if len(x) else x))
    print('%s $%03x -> $%03x "%s" %s' % ('BAD ' if bad else 'ok  ', m, to, got, '; '.join(bad)), flush=True)


S = ''.join(open('ex/' + f).read() for f in ('menu_vwf.asm', 'btl_vwf.asm'))
MV_LEN, MV_STR = (int(re.search(r'^%s\s*= \$([0-9a-f]+)' % n, S, re.M)[1], 16) for n in ('mv_len', 'mv_str'))
if '-one' in sys.argv:
    one(ARGS[0], *next(t for t in WAYS if '%03x' % t[0] == ARGS[1]))
    sys.exit()
ROM = ARGS[0] if ARGS else 'rom/ff4u.sfc'
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with ThreadPoolExecutor(4) as ex:
    R = list(ex.map(lambda t: subprocess.run(['python3', '-I', __file__, ROM, '%03x' % t[0], '-one'], capture_output=True, text=True), WAYS))
bad = 0
for t, r in zip(WAYS, R):
    l = [q for q in r.stdout.split('\n') if q[:4] in ('BAD ', 'ok  ')]
    bad += not l or l[0][:3] == 'BAD'
    print(l[0] if l else 'BAD  $%03x: %s' % (t[0], r.stderr.strip()[-200:]))
print('map names:', '%d BAD' % bad if bad else 'all ok')
sys.exit(bool(bad))
