"""The world maps against Advance's: castles and towers (sprites there, drawn
into the map here; missing until 2026-12-22) and what leads somewhere.
  1. every cell of the three maps (build/u/world9.asm) looks like Advance's:
     cells that lead somewhere or hold a castle within 6 of 255 on average,
     any other within 16 (tiles are merged to fit in 256);
  2. on the ROM's screen each castle and tower is Advance's picture.
  python3 -I test/v3/world_places.py [rom]"""
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, 'test')
sys.path.insert(0, 'tools')
import numpy as np  # noqa: E402
import gba_world as gw  # noqa: E402
from retro import Retro, CORES  # noqa: E402

ARGS = [a for a in sys.argv[1:] if a != '-one']
OUT = 'build/test/v3/pool/wplace_'
# world, the party's cell, name
PLACES = [(0, 102, 160, 'Baron'), (0, 119, 61, 'Damcyan'), (0, 215, 61, 'Fabul'), (0, 35, 85, 'Troia'),
          (0, 46, 239, 'Eblan'), (0, 34, 223, 'Tower of Babil'), (0, 34, 214, 'Tower of Babil, top'),
          (1, 100, 85, 'Dwarf Castle'), (1, 49, 18, 'Tower of Babil below'), (2, 28, 25, 'Lunar Palace')]


def advance(g, w):
    """World w as Advance shows it (y, x, rgb 0-31), the cells with sprites and
    the cells that are on its map."""
    rk, dx, dy, _ = gw.WORLDS[w]
    W = gw.gba_world(g, rk)
    n, N = W['n'], 64 if w == 2 else 256
    over = gw.objects(g, w, W['pal'], sorted(set(W['gA']) | set(W['gB'])))
    if w == 0:                                               # (Agart's hole: the map's, covered until it opens)
        over.update(gw.crater(W))
    cut = lambda b: np.frombuffer(b, np.uint8)[:len(b) // 64 * 64].reshape(-1, 8, 8)  # noqa: E731
    A, B, im, there = cut(W['gA']) if W['gA'] else None, cut(W['gB']), np.zeros((N * 16, N * 16), np.uint8), set()
    made = {}
    for y in range(N):
        for x in range(N):
            gx, gy = x + dx, y + dy
            if w == 1 and not (0 <= gx < n and 0 <= gy < n):
                continue
            there.add((x, y))
            i = gy % n * n + gx % n
            k = (W['tA'][i] if W['tA'] else 0, W['tB'][i])
            if k not in made:
                c = made[k] = np.zeros((16, 16), np.uint8)
                for q in range(4):
                    t = B[W['mB'][k[1]][q]]
                    if W['tA'] and W['mA'][k[0]][q] != 0xFF:
                        a = A[W['mA'][k[0]][q]]
                        t = np.where(a > 0, a, t)
                    c[8 * (q >> 1):8 * (q >> 1) + 8, 8 * (q & 1):8 * (q & 1) + 8] = t
            c = made[k]
            if (x, y) in over:
                o = np.frombuffer(over[(x, y)], np.uint8).reshape(16, 16)
                c = np.where(o > 0, o, c)
            im[16 * y:16 * y + 16, 16 * x:16 * x + 16] = c
    p = np.array(W['pal'])
    return np.stack([p & 31, p >> 5 & 31, p >> 10 & 31], -1).astype(np.uint8)[im], {k for k in over if k in there}, there


def ours(w):
    """World w as built (build/u/world9.asm)."""
    s = open('build/u/world9.asm').read()

    def data(name):
        m = re.search(r'^%s:\n((?:\s+\.byte[^\n]*\n)+)' % name, s, re.M)
        return bytes(int(v, 16) for v in re.findall(r'\$([0-9a-fA-F]{2})', m[1]))
    N = 64 if w == 2 else 256
    ids = np.zeros((N, N), int)
    for y in range(N):
        r, i, x = data('WorldRow9_%d_%d' % (w, y)), 0, 0
        while x < N:
            m, v = (r[i + 1] + 1, r[i + 2]) if r[i] == 0xFF else (1, r[i])
            ids[y, x:x + m] = v
            x, i = x + m, i + (3 if r[i] == 0xFF else 1)
    T = np.frombuffer(data('WorldGfx9_%d' % w), np.uint8).reshape(256, 8, 8)
    P = np.frombuffer(data('WorldTileset9_%d' % w), np.uint8).reshape(4, 256)
    p = np.frombuffer(data('WorldPal9_%d' % w), '<u2')
    im = np.zeros((N, 16, N, 16), np.uint8)
    for q in range(4):
        im[:, 8 * (q >> 1):8 * (q >> 1) + 8, :, 8 * (q & 1):8 * (q & 1) + 8] = T[P[q][ids]].transpose(0, 2, 1, 3)
    return np.stack([p & 31, p >> 5 & 31, p >> 10 & 31], -1).astype(np.uint8)[im.reshape(N * 16, N * 16)]


def maps(g):
    bad = 0
    for w in range(3):
        a, over, there = advance(g, w)
        np.save('%sw%d.npy' % (OUT, w), a)
        o, N = ours(w), a.shape[0] // 16
        e = np.abs(a.astype(int) - o).mean(-1).reshape(N, 16, N, 16).mean((1, 3)) * 255 / 31
        t = bytes(int(v, 16) for v in re.findall(
            r'\$([0-9A-Fa-f]{2})\b', open('field/data/world_triggers%d.asm' % (w + 1)).read()))
        key = over | {(t[i], t[i + 1]) for i in range(0, len(t) - 4, 5)} & there
        B = [(x, y, round(e[y, x], 1)) for x, y in there if e[y, x] > (6 if (x, y) in key else 16)]
        bad += bool(B)
        print('%s world %d: %d cells, %d of them places, mean difference %.2f, worst %.1f (places %.1f)%s' % (
            'BAD ' if B else 'ok  ', w, len(there), len(key), np.mean([e[y, x] for x, y in there]),
            max(e[y, x] for x, y in there), max(e[y, x] for x, y in key), ' too different %s' % B[:6] if B else ''), flush=True)
    return bad


def one(rom, w, x, y, name, g):
    r = '%s%d_%d_%d.sfc' % (OUT, w, x, y)
    subprocess.run(['python3', '-I', 'test/patch_event.py', rom, r, 'fe%02x%02x%02x00ff' % (0xFB + w, x, y)],
                   check=True, stdout=subprocess.DEVNULL)
    e = Retro(CORES['.sfc'], r, 'build/test/v3')
    for f in range(1720):
        if f in (900, 1100):
            e.press('start')
        if f == 1300:
            e.press('a')
        e.run()
    W, bad = e.wram(), []
    if (W[0x1700], W[0x1702]) != (w, 0) and W[0x1700] != w or (W[0x1706], W[0x1707]) != (x, y):
        bad.append('not there: %s' % [W[k] for k in (0x1700, 0x1702, 0x1706, 0x1707)])
    sw, sh, px = e.rgb()
    s = np.frombuffer(bytes(px), np.uint8).reshape(sh, sw, 3) >> 3
    a = np.load('%sw%d.npy' % (OUT, w))
    W0 = gw.gba_world(g, gw.WORLDS[w][0])
    over = gw.objects(g, w, W0['pal'], sorted(set(W0['gA']) | set(W0['gB'])))
    # the party's cell is at (112, SY) of the screen
    seen = diff = 0
    for (cx, cy), o in over.items():
        X, Y = 112 + (cx - x) * 16, SY + (cy - y) * 16
        if 16 <= X <= 208 and 16 <= Y <= 192 and (cx, cy) not in ((x, y), (x, y - 1)):
            m = np.frombuffer(o, np.uint8).reshape(16, 16) > 0
            d = np.abs(s[Y:Y + 16, X:X + 16].astype(int) - a[16 * cy:16 * cy + 16, 16 * cx:16 * cx + 16]).max(-1) > 2
            seen, diff = seen + int(m.sum()), diff + int((d & m).sum())
    if seen < 400 or diff > seen * 0.03:
        bad.append('not Advance\'s')
    print('%s %s: %d of its %d pixels differ %s' % ('BAD ' if bad else 'ok  ', name, diff, seen, '; '.join(bad)), flush=True)


SY = 111
if __name__ == '__main__':
    G = open('vanilla_gba/ff4a.gba', 'rb').read()
    if '-one' in sys.argv:
        one(ARGS[0], *PLACES[int(ARGS[1])], G)
        sys.exit()
    ROM = ARGS[0] if ARGS else 'rom/ff4u.sfc'
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    bad = maps(G)
    with ThreadPoolExecutor(4) as ex:
        R = list(ex.map(lambda k: subprocess.run(['python3', '-I', __file__, ROM, str(k), '-one'],
                                                 capture_output=True, text=True), range(len(PLACES))))
    for t, r in zip(PLACES, R):
        L = [q for q in r.stdout.split('\n') if q[:4] in ('BAD ', 'ok  ')]
        bad += not L or L[0][:3] == 'BAD'
        print(L[0] if L else 'BAD  %s: %s' % (t[3], r.stderr[-300:]))
    print('->', '%d BAD' % bad if bad else 'ok')
    sys.exit(bool(bad))
