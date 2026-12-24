"""Every cell of every vanilla map drawn from the GBA (tools/gba_field.py
compose) against Advance's own layers, drawn here from its raw data (layer B
over layer A), so that a mistake of the conversion shows:
  - each cell looks like Advance's: mean difference at most LIMIT of 255
    (two layers merged in one tile may miss a colour);
  - a cell with no Advance picture (rooms it leaves out) is counted;
  - KNOWN: the chests of a map have one picture here (Advance has pots and
    chests side by side), or are the SNES's own; rooms Advance leaves out.
  python3 -I test/v3/field_cells.py [-t tools] [map ...]"""
import os
import subprocess
import sys
from collections import Counter
A = sys.argv[1:]
TOOLS = A.pop(A.index('-t') + 1) if '-t' in A else 'tools'
A = [a for a in A if a != '-t']
sys.path.insert(0, TOOLS)
import numpy as np  # noqa: E402
import gba_field as gf  # noqa: E402

LIMIT, JOBS = 12, 4
KNOWN = {0x037: 3, 0x049: 13, 0x062: 2, 0x064: 4, 0x06F: 1, 0x075: 2, 0x0F7: 10, 0x106: 4, 0x14C: 1}


def rgb(p):
    p = np.asarray(p, np.int32)
    return np.stack([p & 31, p >> 5 & 31, p >> 10 & 31], -1)


def advance(rom, conv, k):
    """GBA map k: cell (gx, gy) -> 16 x 16 x 3, 0-31"""
    m = gf.load_map(rom, k)
    for x0, y0, x1, y1 in gf.STRIPS.get(k, ()):     # moved on purpose: Advance's, a column on
        for grid in m['layers'] + m['planes']:
            for row in grid[y0:y1 + 1]:
                row[x0 - 1:x1] = row[x0:x1 + 1]
    pal, gfx, meta = conv.tileset(m['ts'])
    b = np.frombuffer(gfx[:len(gfx) // 32 * 32], np.uint8).reshape(-1, 8, 4)
    t = np.stack([b & 15, b >> 4], -1).reshape(-1, 8, 8)
    P = rgb(np.array([[c & 0x7FFF for c in r] for r in pal[:16]]))
    made = {}

    def layer(n, v):
        px, c = np.zeros((16, 16), bool), np.zeros((16, 16, 3), np.int32)
        if m['flags'] >> n & 1:
            for q in range(4):
                e = meta[v][q]
                i = (e & 0x3FF) - 0x200
                if not 0 <= i < len(t):
                    continue
                a = t[i][:, ::-1] if e >> 10 & 1 else t[i]
                a = a[::-1] if e >> 11 & 1 else a
                s = np.s_[8 * (q >> 1):8 * (q >> 1) + 8, 8 * (q & 1):8 * (q & 1) + 8]
                px[s], c[s] = a > 0, P[min(e >> 12, len(P) - 1)][a] * (a > 0)[..., None]
        return px, c

    def cell(x, y):
        a, b = m['layers'][0][y][x], m['layers'][1][y][x]
        if (a, b) not in made:
            (_, ca), (pb, cb) = layer(0, a), layer(1, b)
            if m['flags'] & 0x20:                        # a far floor: far_floor.py
                ca = ca * 0
            made[(a, b)] = np.where(pb[..., None], cb, ca)
        return made[(a, b)]
    cell.key = lambda x, y: (m['layers'][0][y][x], m['layers'][1][y][x])
    return m, cell


def ours(c, far):
    """compose()'s result: (H * W) cells"""
    t = np.frombuffer(c['gfx'], np.uint8).reshape(-1, 32)
    bits = [np.unpackbits(t[:, o:o + 16:2], axis=1).reshape(-1, 8, 8) for o in (0, 1, 16, 17)]
    t = bits[0] | bits[1] << 1 | bits[2] << 2 | bits[3] << 3
    w = np.frombuffer(c['tset'][:2048], '<u2').reshape(4, 256)
    p = np.concatenate([np.zeros(16, np.int32), np.frombuffer(c['tset'][2560:2784], '<u2').astype(np.int32)]).reshape(8, 16)
    P = rgb(p)
    px, col = np.zeros((256, 16, 16), bool), np.zeros((256, 16, 16, 3), np.int32)
    for i in range(256):
        for q in range(4):
            e = int(w[q, i])
            a = t[e & 0x3FF] if (e & 0x3FF) < len(t) else t[0]
            a = a[:, ::-1] if e >> 14 & 1 else a
            a = a[::-1] if e >> 15 & 1 else a
            s = np.s_[8 * (q >> 1):8 * (q >> 1) + 8, 8 * (q & 1):8 * (q & 1) + 8]
            px[i][s], col[i][s] = a > 0, P[e >> 10 & 7][a] * (a > 0)[..., None]
    lay = np.frombuffer(bytes(c['layout']), np.uint8)
    out = col[lay]
    if c['bg2lay'] and not far:
        b = np.frombuffer(bytes(c['bg2lay']), np.uint8)
        out = np.where(px[lay][..., None], out, col[b])
    return out.reshape(c['H'], c['W'], 16, 16, 3)


def run(part, only):
    root = '.'
    rom = gf.Rom(open('vanilla_gba/ff4a.gba', 'rb').read())
    snes, conv = gf.SnesMaps(root), gf.Converter(rom)
    import gba_events as ev
    G, plan = {}, gf.rep_plan(root, rom, snes, [])
    for n, (mid, parts) in enumerate(plan):
        if n % JOBS != part or only and mid not in only:
            continue
        extra, c = [(x, y) for x, y, _ in ev.SNES_TILES.get(mid, [])], None
        for bg, split, legacy in ((gf.BG2_REP.get(mid), True, False), (gf.BG2_REP.get(mid), False, False), (None, True, False),
                                  (None, False, False), (None, False, True)):
            conv.legacy = legacy
            try:
                c = conv.compose(mid, parts, snes, extra, bg, split=split)
                break
            except ValueError:
                pass
            finally:
                conv.legacy = False
        if c is None:
            print('BAD  $%03x: not made' % mid, flush=True)
            continue
        src = []
        for k, dx, dy in parts:
            if k not in G:
                G[k] = advance(rom, conv, k)
            if G[k][0]['ts'] == G[parts[0][0]][0]['ts']:
                src.append((G[k][0], G[k][1], dx, dy))
        far = src[0][0]['flags'] & 0x20
        o, bad, none, worst, memo = ours(c, far), [], 0, 0, {}
        lay, b2 = bytes(c['layout']), None if far else c['bg2lay']
        for y in range(c['H']):
            for x in range(c['W']):
                at = [(n, f.key(x + dx, y + dy)) for n, (m, f, dx, dy) in enumerate(src)
                      if 0 <= x + dx < m['w'] and 0 <= y + dy < m['h']]
                if not at:
                    none += 1
                    continue
                i = y * c['W'] + x
                k = (lay[i], b2[i] if b2 else 0, tuple(at))
                if k not in memo:
                    memo[k] = min(np.abs(o[y, x] - src[n][1](x + src[n][2], y + src[n][3])).mean() for n, _ in at) * 255 / 31
                d = memo[k]
                worst = max(worst, d)
                if d > LIMIT:
                    bad.append((round(d, 1), x, y))
        kinds = 'far' if far else 'split' if c['bg2lay'] else 'legacy' if legacy else 'one'
        if bad or worst > 3:
            print('%s $%03x GBA %s %s: %d cells unlike Advance\'s, worst %.1f %s' % (
                'BAD ' if len(bad) > KNOWN.get(mid, 0) else 'note', mid, ' '.join(str(p[0]) for p in parts), kinds, len(bad), worst,
                [(x, y) for _, x, y in sorted(bad, reverse=True)[:5]]), flush=True)
        print('map $%03x' % mid, c['W'] * c['H'] - none, none, flush=True)


if __name__ == '__main__':
    if os.environ.get('FC_PART'):
        run(int(os.environ['FC_PART']), {int(a, 16) for a in A})
        sys.exit()
    J = [subprocess.Popen(['python3', '-I', __file__, '-t', TOOLS] + A, env=dict(os.environ, FC_PART=str(j)),
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for j in range(JOBS)]
    L = [q for p in J for q in p.communicate()[0].splitlines()]
    M = [q.split() for q in L if q.startswith('map ')]
    N = Counter(q[:4] for q in L)
    for q in sorted(q for q in L if not q.startswith('map ')):
        print(q)
    fail = N['BAD '] + any(p.returncode for p in J)
    print('%d maps, %d cells compared, %d without an Advance picture -> %s' % (
        len(M), sum(int(m[2]) for m in M), sum(int(m[3]) for m in M), '%d BAD' % fail if fail else 'ok'))
    sys.exit(bool(fail))
