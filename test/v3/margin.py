"""The masked margin (x 240-255) stays black (2026-12-23): the flash
($d1: the palettes inverted, the backdrop too) and the tints ($f9) lit it up
as a grey strip beside the picture in the Dwarf Castle's crystal room. Four
maps, one of them with the SNES's colour addition, one the mist's: flashes, a
tint, a portrait's box over it. The picture must change (else nothing was
tested) and the box keep its left border.
The prophecy (blue) and the telescope (the room round its circle) have all
256 columns: there the margin must be lit.
  python3 -I test/v3/margin.py [rom]"""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, 'test')
from retro import Retro, CORES  # noqa: E402

A = sys.argv[1:]
ROM = A[0] if A else 'rom/ff4u.sfc'
OUT = 'build/test/v3/pool/'
MAPS = {'castle': '240f1400', 'deck': 'c6080a00', 'addition': 'ADD', 'mist': '6c0f0f00'}
WIDE = {'prophecy': 'fe160e0900fd32ff', 'telescope': 'fe160e0900fd34ff'}
if len(A) > 1:                                               # one map, one emulator
    e = Retro(CORES['.sfc'], A[1], 'build/test/v3')
    lit, tones, first, box = 0, set(), '', ''
    for f in range(2000):
        if f in (900, 1100, 1300):
            e.press('start' if f < 1300 else 'a')
        e.run()
        if f < 1440:
            continue
        w, h, d = e.rgb()
        m = max(max(d[3 * (y * w + 240):3 * (y * w + 256)]) for y in range(4, 220, 6))
        tones.add(d[3 * (150 * w + 60):3 * (150 * w + 60) + 3].hex())
        if m > 8:
            lit += 1
            first = first or 'frame %d: %d' % (f, m)
        W = e.wram()
        if W[0x6DF] >= 6 and f > 1600 and not box:                       # the box is open
            box = ' '.join(d[3 * (34 * w + x):3 * (34 * w + x) + 3].hex() for x in range(4))
            if len(A) > 2:
                open(A[2], 'wb').write(d[:w * 224 * 3])
    print('RESULT', lit, len(tones), first or '-', '|', box)
    sys.exit()


def one(k):
    s = MAPS.get(k)
    if s == 'ADD':
        s = '%02x0f0f00' % addition()
    rom = OUT + 'margin_%s.sfc' % k
    subprocess.run(['python3', '-I', 'test/patch_event.py', ROM, rom, WIDE.get(k) or 'fe' + s + 'e902d1e901d1d1f96ff9e4f075e902ff'], check=True, stdout=subprocess.DEVNULL)
    r = subprocess.run(['python3', '-I', __file__, ROM, rom, rom + '.rgb'], capture_output=True, text=True)
    os.remove(rom)
    return k, next((x for x in r.stdout.split('\n') if x.startswith('RESULT')), 'RESULT 999 0 ' + r.stderr[-300:])


def addition():
    """the first map below $100 with colour addition, not the mist's"""
    import re
    s = open('field/data/map_prop_jp.asm').read() if os.path.exists('field/data/map_prop_jp.asm') else ''
    v = [int(x, 16) for x in re.findall(r'\$([0-9a-f]{2})\b', s)]
    c = [m for m in range(len(v) // 13) if v[13 * m + 9] & 1 and m != 0x6C and m < 0x100]
    assert c, 'no such map found'
    return c[0]


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    bad = 0
    with ThreadPoolExecutor(4) as ex:
        for k, r in ex.map(one, list(MAPS) + list(WIDE)):
            q = r.split()
            if k in WIDE:
                ok = int(q[1]) > 300
                bad += not ok
                print('%-4s %-9s %s frames with a lit margin (all but the fades should be)' % ('ok' if ok else 'BAD', k, q[1]))
                continue
            ok = q[1] == "0" and int(q[2]) > 3 and r.split('|')[1].split()[:2] == ['737173', 'ffffff']
            bad += not ok
            print('%-4s %-9s %s frames with a lit margin, %s tones seen, first %s' % ('ok' if ok else 'BAD', k, q[1], q[2], ' '.join(q[3:])))
    print('margin: %s' % ('all ok' if not bad else '%d BAD' % bad))
    sys.exit(bad > 0)
