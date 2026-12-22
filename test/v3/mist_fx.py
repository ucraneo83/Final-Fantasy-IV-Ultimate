"""Colours around Mist (2026-12-22): the village right after the cave is the
village entered from elsewhere (the cave's mist stayed on: washed out, then
nearly black in the fire), and the SNES-drawn effects (healing sparkles $06,
the dragon's mist $07, the bombs $02) have their SNES colours, on a palette
no other sprite uses.
  python3 -I test/v3/mist_fx.py [rom]"""
import os
import re
import subprocess
import sys
sys.path.insert(0, 'test')
from retro import Retro, CORES  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('-') else 'rom/ff4u.sfc'
OUT = 'build/test/v3/pool/'
if len(sys.argv) > 3 and sys.argv[2] == '-one':              # one script, one emulator
    e = Retro(CORES['.sfc'], sys.argv[3], 'build/test/v3')
    n, found = int(sys.argv[4]), set()
    for f in range(n):
        if f in (900, 1100):
            e.press('start')
        if f == 1300:
            e.press('a')
        e.run()
        if f > 1500 and len(sys.argv) > 5:
            W = e.wram()
            for k in range(0x300, 0x500, 4):
                if W[k + 1] < 0xE0 and W[k + 3] & 1 and 0xC0 <= W[k + 2] < 0xF0 and W[k + 3] & 0x30 == 0x30:
                    s = W[k + 3] >> 1 & 7
                    found.add(bytes(W[0xDDB + 32 * s + 2:0xDDB + 32 * s + 16]).hex())
    if len(sys.argv) > 5:
        print('PAL', *sorted(found))
    else:
        w, h, px = e.rgb()
        open(sys.argv[3] + '.rgb', 'wb').write(px[:w * 224 * 3])
    sys.exit()

os.makedirs(OUT, exist_ok=True)
bad = 0


def one(tag, script, n, *more):
    rom = OUT + 'mist_fx_%s.sfc' % tag
    subprocess.run(['python3', '-I', 'test/patch_event.py', ROM, rom, script + 'ff'], check=True, stdout=subprocess.DEVNULL)
    r = subprocess.run(['python3', '-I', __file__, ROM, '-one', rom, str(n), *more], capture_output=True, text=True)
    return rom, r.stdout


def ok(good, text):
    global bad
    bad += not good
    print('ok  ' if good else 'BAD ', text, flush=True)


a, b = (open(one(t, s, 2300)[0] + '.rgb', 'rb').read() for t, s in (
    ('inn', 'fe10140e00' + 'e908' + 'fe01081000'), ('cave', 'fe6c021b00' + 'e908' + 'fe01081000')))
d = sum(abs(x - y) > 24 for x, y in zip(a, b)) / len(a)
ok(d < 0.03, "Mist after the cave as after the inn (%.1f%% of it differs)" % (100 * d))
src = open('field/gfx/map_sprite_pal.asm').read()
pal = bytes(int(x, 16) for x in re.findall(r'\$([0-9a-fA-F]{2})', src[src.index('MapSpritePal_0000:'):]))
for tag, script, entries in (('heal', 'fe021a1200' + 'e908' + 'fd06', range(13, 31)),
                             ('bombs', 'fe01081000' + 'e908' + 'fd02', range(13, 31)),
                             ('dragon', 'fe10140e00' + 'e908' + 'fd07', (2,))):
    got = set(re.findall(r'\b[0-9a-f]{28}\b', one(tag, script, 1850, 'pal')[1]))
    want = {pal[16 * k + 2:16 * k + 16].hex() for k in entries}
    ok(len(got) == 1 and got <= want, 'effect %s: SNES colours %s' % (tag, sorted(got)))
print('->', '%d BAD' % bad if bad else 'ok')
sys.exit(bool(bad))
