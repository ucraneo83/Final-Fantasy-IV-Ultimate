"""A step on hot ground and a poisoned one, as on Advance (ex/field9.asm Mosaic9): the map in blocks by
the pixels of the step done, 50 HP and 1 HP; until 2026-12-28 the SNES's, the map's colours turned around
at each step over the lava of the way to the land of the summons (seen playing it). Then the eleven maps
with such ground (0x804dc40's lists): their hot cells are Advance's, and a step off one hurts; the four new
ones' did not (three are floors of the Lunar Ruins' pool: looked at in the converter).

  python3 -I test/v3/hot_floor.py [rom] [--shots]
"""
import os
import subprocess
import sys
sys.path[:0] = ['test', 'tools']
import gba_field as gf  # noqa: E402
import levels as L  # noqa: E402
import numpy as np  # noqa: E402
from retro import Retro, CORES  # noqa: E402
from walk import EXT, LAYOUT, PROP  # noqa: E402

ROM = next((a for a in sys.argv[1:] if a.endswith('.sfc')), 'rom/ff4u.sfc')
POOL = 'build/test/v3/pool/hot_'
HP = [0x1007 + 64 * k for k in range(5)]


def start(mid, x, y):
    subprocess.run([sys.executable, '-I', 'test/patch_event.py', ROM, POOL + 't.sfc', 'fe%02x%02x%02x80ff' % (
        mid & 0xFF, 0x40 | x, y)], check=True, stdout=subprocess.DEVNULL)
    e = Retro(CORES['.sfc'], POOL + 't.sfc', 'build/test/v3')
    os.remove(POOL + 't.sfc')
    for f in range(1500):
        if f in (700, 800, 900):
            e.press('start' if f < 900 else 'a', 3)
        e.run()
    W = e.wram()
    assert (W[0x1702], W[0x1706], W[0x1707]) == (mid & 0xFF, x, y), 'at $%02x %d,%d' % (W[0x1702], W[0x1706], W[0x1707])
    return e


def picture(e):
    w, h, b = e.rgb()
    return np.frombuffer(bytes(b), np.uint8).reshape(h, w, -1)[:, :, :3].astype(int)


def size(a):
    """the side of the map's blocks (the party stands in the middle: rows away from it)"""
    rows = a[[8, 24, 40, 56, 160, 176, 192]][:, 8:232]      # (off the masked margin)
    for s in (5, 4, 3, 2):
        x0 = -8 % s
        c = rows[:, x0:x0 + (224 - x0) // s * s].reshape(len(rows), -1, s, 3)
        if (c == c[:, :, :1]).all():
            return s
    return 1


def fold(px):
    v = px & 7
    return (8 - v if v > 4 else v) + 1


def hps(e):
    W = e.wram()
    return [W[a] | W[a + 1] << 8 for a in HP if W[a - 7]]


def ground(mid):
    """the map's cells (properties), its hot ones, one to start on and the way to step off it"""
    W = start(mid, 8, 8).wram()
    w, h = W[EXT], W[EXT + 1]
    cell = {(x, y): (W[PROP + 2 * W[LAYOUT + y * 256 + x]], W[PROP + 2 * W[LAYOUT + y * 256 + x] + 1])
            for y in range(h) for x in range(w)}
    hot = {c for c, (p, q) in cell.items() if p & 3 and q & 1}
    way = {'right': (1, 0), 'left': (-1, 0), 'down': (0, 1), 'up': (0, -1)}
    free = [(c, d) for c in sorted(hot) for d, (dx, dy) in way.items()
            for q in [cell.get((c[0] + dx, c[1] + dy), (0, 0))]
            if q[0] & 3 & cell[c][0] and not q[0] & 4 and not q[1] & 0x90]
    pair = next((a for a in free if a[1] == 'right' and (a[0][0] + 1, a[0][1]) in hot), free[0])
    return hot, pair


def advance():
    """SNES map: how many hot cells Advance has"""
    rom = gf.Rom(open('vanilla_gba/ff4a.gba', 'rb').read())
    new = {k: gf.FIRST_ID + i for i, (k, _) in enumerate(gf.NEW_MAPS)}
    old = {283: 0x136, 284: 0x137, 285: 0x138, 277: 0x145, 278: 0x146, 279: 0x147, 280: 0x148}
    out = {}
    for k, layer in gf.HOT.items():
        m = gf.load_map(rom, k)
        out[old.get(k) or new[k]] = sum(v == gf.HOT_TILE and m['planes'][0][y][x] != 1
                                        for y, r in enumerate(m['layers'][layer]) for x, v in enumerate(r))
    return out


def main():
    bad = []
    for mid, n in sorted(advance().items()):
        if mid >= gf.VIRT_ID:
            c = L.conv.convert(gf.NEW_MAPS[mid - gf.FIRST_ID][0])
            prop, lay = bytes(c['tset'][2048:2560]), bytes(c['layout'])
            hot = sum(prop[2 * t + 1] & 1 and prop[2 * t] & 3 > 0 for t in lay)
            print('$%03x (a floor of the pool): %d hot cells, %d on Advance' % (mid, hot, n))
            if hot != n:
                bad.append(('$%03x' % mid, hot, n))
            continue
        hot, pair = ground(mid)
        (x, y), d = pair
        e = start(mid, x, y)
        for a in HP:
            e.poke(a, (400).to_bytes(2, 'little') * 2)
        e.poke(EXT + 26, bytes((0,)))
        e.press(d, 3)
        e.run(30)
        lost = 400 - hps(e)[0]
        print('$%03x: %d hot cells, %d on Advance; a step %s from %d,%d: HP -%d' % (mid, len(hot), n, d, x, y, lost))
        if len(hot) != n or lost != 50:
            bad.append(('$%03x' % mid, len(hot), n, lost))
    hot, pair = ground(0x137)                               # (the cave's second floor)
    for name, poison in (('hot', 0), ('poison', 1)):
        e = start(0x137, *pair[0]) if name == 'hot' else e
        for d, dx in (('right', 1), ('left', -1)) * 2:
            for a in HP:
                e.poke(a, (400).to_bytes(2, 'little') * 2)
                e.poke(a - 4, bytes((poison,)))
            e.poke(EXT + 26, bytes((0,)))                   # (no fights)
            W = e.wram()
            x, y = W[0x1706], W[0x1707]
            on, before = (x, y) in hot, picture(e).mean((0, 1))
            seen, last = [], None
            for f in range(40):
                if f < 3:
                    e.press(d, 1)
                else:
                    e.run()
                W = e.wram()
                a = picture(e)
                px = (W[0x65A] if dx > 0 else -W[0x65A]) & 15
                if '--shots' in sys.argv and 0 < px < 14:
                    e.frame_png('build/test/v3/pool/hot_%s_%s_%02d.png' % (name, d, px))
                seen.append((px, size(a), abs(a.mean((0, 1)) - before).max()))
            lost = 400 - hps(e)[0]
            want = (50 if on else 0) + poison
            steps = [(a[0], b[1]) for a, b in zip([(0, 1, 0)] + seen, seen)]      # (the picture is a frame behind)
            wrong = [(p, s) for p, s in steps if s != (fold(p) if poison or on and p < 12 else 1)]
            off = max(s[2] for s in seen)
            moved = (W[0x1706], W[0x1707]) != (x, y)
            print(name, d, 'from %d,%d%s' % (x, y, ' (hot)' if on else ''), 'HP -%d,' % lost, 'blocks',
                  ' '.join('%d:%d' % s for s in steps if s[0]))
            if lost != want or wrong or off > 40 or not moved:
                bad.append((name, d, lost, want, wrong, off, moved))
    for b in bad:
        print('BAD ', b)
    print('-> ok' if not bad else '-> %d BAD' % len(bad))
    return 1 if bad else 0


sys.exit(main())
