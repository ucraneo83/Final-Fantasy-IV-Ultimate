"""The world map's vehicles are Advance's (tools/gba_vehicle.py): the
Enterprise, the Falcon, the hovercraft, the Lunar Whale, the chocobos
standing around the party, the ship, the dwarves' tanks, and the story's
scenes with them. In video memory their tiles are the GBA's, every sprite
that shows one has the palette it belongs to, and that palette is the GBA's
(until 2026-12-23 they were the SNES's in 7 colours; the Red Wings' ship was
the Enterprise in red). Pictures: build/test/v3/pool/vehicles_*.png.
  python3 -I test/v3/vehicles.py [rom]"""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, 'test')
sys.path.insert(0, 'tools')
from retro import Retro, CORES  # noqa: E402
import gba_vehicle as gv  # noqa: E402

ARGS = [a for a in sys.argv[1:] if a != '-one']
OUT = 'build/test/v3/pool/vehicles_'
HOOKS = [q.split('#')[0].split()[0] for q in open('tools/movie_hooks.txt') if q.split('#')[0].split()]


def h(name):
    return 'fd%02x' % (0x60 + HOOKS.index(name))


# scene: (event script, pokes once the map is there, tiles that must be seen)
SCENES = {
    'parked': ('fefb669e00ff', {0x170F: [1, 102, 155], 0x1712: [1, 100, 157], 0x1718: [1, 104, 157, 0], 0x171C: [1, 100, 160, 0], 0x1720: [1, 104, 160, 0],
                                0x1724: [1, 102, 161, 0]}, {0x88, 0x58, 0xE8, 0xA0, 0x10C, 0x28}),
    'ship': ('fec28c1a00e902' + h('131:442') + 'ff', {}, {0x70}),
    'crash': ('fefc643e20e902' + h('139:54') + 'ff', {}, {0x78, 0x70, 0xB8, 0x38}),
    'zot': ('fefb245364e902' + h('102:70') + 'ff', {}, {0x88, 0xE8}),
    'giant': ('fefb22e320e902' + h('157:298') + 'ff', {}, {0x88, 0xB0}),
    'intro': ('fd00ff', {}, {0x68}),
}


def one(rom, name):
    script, pokes, want = SCENES[name]
    r = OUT + name + '.sfc'
    subprocess.run(['python3', '-I', 'test/patch_event.py', rom, r, script], check=True, stdout=subprocess.DEVNULL)
    g = open('vanilla_gba/ff4a.gba', 'rb').read()
    tiles, red, col, ship, tank, choco, _ = gv.convert(g, '.')
    four = [gv.bytes4(t) for t in tiles]
    birds, gold = gv.yellow(g)
    birds = [gv.bytes4(t) for t in birds]
    reds = [gv.bytes4(t) for t in red]
    e, bad, seen, shot = Retro(CORES['.sfc'], r, 'build/test/v3'), set(), set(), 0
    for f in range(2300):
        if f in (900, 1100):
            e.press('start')
        elif f == 1300:
            e.press('a')
        else:
            e.run()
        W = e.wram()
        if pokes and f > 1420 and W[0x1700] == 0:
            for a, v in pokes.items():
                e.poke(a, bytes(v))
        if f < 1440 or f % 5 or W[0x1700] > 2 or max(e.rgb()[2][::97]) < 60:
            continue
        v, pal = bytes(e.vram()), {}
        for p in (4, 5, 7):
            pal[p] = [W[0xDDB + 32 * p + 2 * i] | W[0xDDC + 32 * p + 2 * i] << 8 for i in range(16)]
        new = False
        for k in range(128):
            y, a = W[0x301 + 4 * k], W[0x303 + 4 * k]
            t, p = W[0x302 + 4 * k] | (a & 1) << 8, a >> 1 & 7
            if y >= 0xE0 or not 0x20 <= t < 0x130 or t < 0x30 and p in (0, 1, 2, 3):
                continue
            new |= t & ~3 not in seen
            seen.add(t & ~3)
            n = t - 0x30
            should = 4 if t < 0x30 else 5 if 0x90 <= t < 0xC0 or 0x60 <= t < 0x78 and W[0x1728] else 7
            if p != should:
                bad.add('tile $%02x in palette %d, not %d' % (t & ~3, p, should))
                continue
            look = v[0x8000 + 32 * t:0x8020 + 32 * t]
            if look != (birds[t - 0x20] if t < 0x30 else reds[n - 48] if 48 <= n < 72 and not W[0x1728] else four[n]):
                bad.add('tile $%02x is not Advance\'s' % t)
            have = gold if p == 4 else col if p == 7 else tank if t >= 0xA8 else ship if t < 0x78 else choco
            if pal[p][1:] != have[1:]:
                bad.add('palette %d is not Advance\'s' % p)
        if new:
            e.frame_png('%s%s_%d.png' % (OUT, name, shot % 4))
            shot += 1
    if want - seen:
        bad.add('not seen: %s; seen %s' % ([hex(t) for t in want - seen], [hex(t) for t in sorted(seen)]))
    print('%s %s: %d pictures of vehicles %s' % ('BAD ' if bad else 'ok  ', name, len(seen), '; '.join(sorted(bad))), flush=True)
    os.remove(r)


if '-one' in sys.argv:
    one(ARGS[0], ARGS[1])
    sys.exit()
ROM = ARGS[0] if ARGS else 'rom/ff4u.sfc'
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with ThreadPoolExecutor(4) as ex:
    R = list(ex.map(lambda n: subprocess.run(['python3', '-I', __file__, ROM, n, '-one'], capture_output=True, text=True), SCENES))
bad = 0
for n, r in zip(SCENES, R):
    q = [x for x in r.stdout.split('\n') if x[:4] in ('BAD ', 'ok  ')]
    bad += not q or q[0][:3] == 'BAD'
    print(q[0] if q else 'BAD  %s: %s' % (n, r.stderr.strip()[-250:]))
print('vehicles:', '%d BAD' % bad if bad else 'all ok')
sys.exit(bool(bad))
