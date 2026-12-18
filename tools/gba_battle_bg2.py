"""W3b: the GBA battle backgrounds as one progressive tile set.

The picture's palettes are fitted from the GBA's own palette rows (the 6
rows split between the SNES palettes 1 and 2, each fitted to 15 colours on
the SNES grid), each tile drawn in its better palette. Then the tiles are
put in order by greedy elimination: from all of them, the tile whose cells
lose least by moving to another surviving tile is removed, and that move
(the other tile, with a flip) is its parent. Removed last = kept longest.
For any budget N the loader follows each map cell's tile up its parents
until the tile's place is below N: that is exactly the elimination's state
at N tiles, so one tile set and one map serve every battle.

Used by tools/gba_battle_bg.py (data) and tools/dev/bbg_progressive.py
(measurements).
"""
import itertools
import struct

import numpy as np

from gba_battle_bg import LUMA, MAPS, flips, load
from gba_battle_bg import TILES as _T  # noqa: F401  (same GBA tables)

OWN = 160                                   # the background's own BG2 tiles


ROWS = 18                                   # SNES battle area: 18 tile rows


def picture(g, i):
    """The GBA picture (128 lines) resampled to the SNES battle area's
    144 (18 rows; the window covers the last 4): no rows repeated."""
    from PIL import Image
    img = load(g, i)
    im = Image.fromarray(img.astype(np.uint8)).resize((256, ROWS * 8), Image.BOX)
    return np.asarray(im, float)


def rows_of(g, i):
    """The GBA palette row under each cell of the resampled picture."""
    u32 = lambda a: struct.unpack_from("<I", g, a)[0]  # noqa: E731
    mp = u32(MAPS + 4 * i) - 0x08000000
    gba = [struct.unpack_from("<H", g, mp + 12 + 2 * k)[0] >> 12 for k in range(512)]
    out = []
    for r in range(ROWS):
        sr = min(15, int((r * 8 + 4) * 128 / (ROWS * 8)) // 8)
        out += gba[sr * 32:sr * 32 + 32]
    return np.array(out)


def cells(img):
    h = img.shape[0] // 8
    return img.reshape(h, 8, 32, 8, 3).transpose(0, 2, 1, 3, 4).reshape(h * 32, 64, 3)


def snap(c):
    """SNES colours: 5 bits a channel, as the GBA's (value << 3)."""
    return np.clip(np.round(np.asarray(c) / 8), 0, 31) * 8


def wkmeans(cols, w, k, restarts=4, it=40, seed=0):
    """Weighted k-means on unique colours (brightness-weighted space),
    k-means++ starts; the best of the restarts, snapped to the grid."""
    x = cols * LUMA
    if len(x) <= k:
        return snap(cols)
    rng = np.random.default_rng(seed)
    best, best_e = None, np.inf
    for _ in range(restarts):
        c = [x[rng.choice(len(x), p=w / w.sum())]]
        for _ in range(k - 1):
            d = np.min([((x - cc) ** 2).sum(1) for cc in c], 0) * w
            c.append(x[rng.choice(len(x), p=d / d.sum())] if d.sum() > 0 else x[rng.integers(len(x))])
        c = np.array(c)
        for _ in range(it):
            a = ((x[:, None] - c[None]) ** 2).sum(-1).argmin(1)
            nc = np.array([np.average(x[a == j], 0, w[a == j]) if (a == j).any() else c[j] for j in range(k)])
            if np.allclose(nc, c):
                break
            c = nc
        p = snap(c / LUMA)
        e = (((x[:, None] - (p * LUMA)[None]) ** 2).sum(-1).min(1) * w).sum()
        if e < best_e:
            best, best_e = p, e
    return best


def tile_err(t, P):
    """(n, 64, 3) tiles against a palette (m, 3): per tile, the error of
    drawing it with its nearest colours."""
    d = (((t[:, :, None] - P[None, None]) * LUMA) ** 2).sum(-1)
    return d.min(-1).sum(-1)


def fit_pal(t, restarts):
    cols, w = np.unique(t.reshape(-1, 3), axis=0, return_counts=True)
    return wkmeans(cols, w.astype(float), 15, restarts)


def palettes(src, rows, top=6, iters=12):
    """Two palettes of 15 colours and each cell's palette (0 or 1).

    Every split of the GBA palette rows between the two is tried with a
    quick fit; from the best `top` splits the fit alternates (palettes from
    their cells, cells to their better palette) until the cells stay, and
    the lowest error seen wins. (Before 2026-12-18 only the best split was
    refined, 3 times: one palette could be spent on a plain area while the
    other drew sky, rail and deck, as on the ship deck, GBA 15: its rail
    lost its shading and showed dark squares. Error 8.49 -> 8.03, mean of
    the 22, colours only; none worse.)"""
    def total(pals):
        return np.minimum(tile_err(src, pals[0]), tile_err(src, pals[1])).sum()

    def fit(grp, restarts):
        return [fit_pal(src[grp == p], restarts) if (grp == p).any() else snap(src[:1, 0]) for p in (0, 1)]

    used = sorted(set(rows))
    cands = []
    for bits in itertools.product((0, 1), repeat=len(used) - 1):
        side = dict(zip(used, (0,) + bits))
        grp = np.array([side[r] for r in rows])
        cands.append((total(fit(grp, 1)), grp))
    cands.sort(key=lambda c: c[0])
    best = None
    for _, grp in cands[:top]:
        for _ in range(iters):
            pals = fit(grp, 4)
            e = total(pals)
            if best is None or e < best[0]:
                best = (e, pals)
            ng = np.stack([tile_err(src, P) for P in pals], 1).argmin(1)
            if (ng == grp).all():
                break
            grp = ng
    pals = best[1]
    return pals, np.stack([tile_err(src, P) for P in pals], 1).argmin(1)


def quantise(src, pals, grp):
    """Each cell in its palette: colour indices 1-15 and the colours."""
    idx = np.empty((len(src), 64), int)
    for p in (0, 1):
        m = grp == p
        if m.any():
            idx[m] = (((src[m][:, :, None] - pals[p][None, None]) * LUMA) ** 2).sum(-1).argmin(-1)
    rgb = np.where(grp[:, None, None] == 0, pals[0][idx], pals[1][idx])
    return idx + 1, rgb


def progressive(src, rgb, keep=OWN):
    """Greedy elimination over the cells' own (quantised) tiles.

    Returns order (tile ids, the kept ones first), parent and relflip per
    tile id (-1 for the kept), and per cell its tile id and flip."""
    n = len(rgb)
    sf = (src * LUMA).reshape(n, -1)
    cf = (flips(rgb) * LUMA).reshape(n * 4, -1)
    D = ((sf ** 2).sum(1)[:, None] - 2 * sf @ cf.T + (cf ** 2).sum(1)[None]).reshape(n, n, 4)
    D = np.maximum(D, 0)
    tile = np.arange(n)
    flip = np.zeros(n, int)
    alive = np.ones(n, bool)
    parent = -np.ones(n, int)
    rel = np.zeros(n, int)
    XOR = np.array([[f ^ g for g in range(4)] for f in range(4)])
    FL = flips(rgb) * LUMA

    def cost(r):
        m = np.nonzero(tile == r)[0]
        if not len(m):                       # no cells: the nearest tile
            d = ((FL[r, 0][None, None] - FL) ** 2).sum((-1, -2))
            d[~alive] = np.inf
            d[r] = np.inf
            q, g = np.unravel_index(d.argmin(), d.shape)
            return 0.0, int(q), int(g)
        now = D[m, r, flip[m]].sum()
        tot = np.zeros((n, 4))
        for f in range(4):
            mf = m[flip[m] == f]
            if len(mf):
                tot += D[mf].sum(0)[:, XOR[f]]
        tot[~alive] = np.inf
        tot[r] = np.inf
        q, g = np.unravel_index(tot.argmin(), tot.shape)
        return float(tot[q, g] - now), int(q), int(g)

    best = {r: cost(r) for r in range(n)}
    removed = []
    while alive.sum() > keep:
        r = min((r for r in range(n) if alive[r]), key=lambda r: best[r][0])
        _, q, g = best[r]
        alive[r] = False
        parent[r], rel[r] = q, g
        m = tile == r
        tile[m] = q
        flip[m] ^= g
        removed.append(r)
        del best[r]
        for s in list(best):
            if s == q or best[s][1] == r:
                best[s] = cost(s)
    order = [r for r in range(n) if alive[r]] + removed[::-1]
    return order, parent, rel


def resolve(order, parent, rel, budget):
    """Cell -> (tile id, flip) at this budget (the loader's walk)."""
    pos = np.empty(len(order), int)
    pos[order] = np.arange(len(order))
    out = []
    for c in range(len(order)):
        t, f = c, 0
        while pos[t] >= budget:
            f ^= rel[t]
            t = parent[t]
        out.append((t, f))
    return out


def shown(rgb, res):
    fl = flips(rgb)
    return np.array([fl[t, f] for t, f in res])


def rms(a, b):
    return float(np.sqrt((((a - b) * LUMA) ** 2).sum(-1).mean()))


def encode(g, i):
    src = cells(picture(g, i))
    pals, grp = palettes(src, rows_of(g, i))
    idx, rgb = quantise(src, pals, grp)
    order, parent, rel = progressive(src, rgb)
    return dict(src=src, pals=pals, grp=grp, idx=idx, rgb=rgb, order=order, parent=parent, rel=rel)
