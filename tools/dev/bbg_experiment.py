"""Experiment: where the GBA battle backgrounds lose quality on the SNES and
what each option would buy (docs/notes/battle_bg_options.md).

Per GBA background (22), the error against the GBA picture (RMS over the
pixels of the brightness-weighted RGB difference, 0-255 scale) for:
  colours only (all 512 tiles kept): P palettes of 15 colours, P = 2 (now),
    3, 4, 6; and 2 palettes per horizontal band, B = 2, 3, 4 bands
    (palettes rewritten between bands by HDMA);
  tiles only (the GBA's 96 colours kept): 160, 288, 416 tiles;
  now: 2 palettes with 160 / 288 / 416 tiles (tools/gba_battle_bg.py).

python3 -I tools/dev/bbg_experiment.py [first last]
"""
import sys

import numpy as np

sys.path.insert(0, 'tools')
import gba_battle_bg as bb  # noqa: E402

g = open('vanilla_gba/ff4a.gba', 'rb').read()
LUMA = bb.LUMA


def rms(a, b):
    return float(np.sqrt((((a - b) * LUMA) ** 2).sum(-1).mean()))


def tiles_of(img):
    h = img.shape[0] // 8
    return img.reshape(h, 8, 32, 8, 3).transpose(0, 2, 1, 3, 4).reshape(h * 32, 64, 3)


def quant(tiles, npal, it=4):
    """npal palettes of 15 colours, each tile on its best one -> the tiles
    as drawn (same shape)."""
    if npal >= len(tiles):
        return tiles
    _, grp = bb.kmeans(tiles.mean(1), npal)
    for _ in range(it):
        pals = []
        for p in range(npal):
            px = tiles[grp == p].reshape(-1, 3)
            pals.append(bb.kmeans(px, 15, seed=p)[0] if len(px) else np.zeros((1, 3)))
        err = np.stack([((tiles[:, :, None, :] - P[None, None]) ** 2).sum(-1).min(-1).sum(-1)
                        for P in pals], 1)
        grp = err.argmin(1)
    out = np.empty_like(tiles)
    for p, P in enumerate(pals):
        m = grp == p
        if m.any():
            idx = ((tiles[m][:, :, None, :] - P[None, None]) ** 2).sum(-1).argmin(-1)
            out[m] = P[idx]
    return out


def bands(img, nb, npal=2):
    rows = img.shape[0] // 8
    cut = [round(rows * k / nb) for k in range(nb + 1)]
    return np.concatenate([quant(tiles_of(img[cut[k] * 8:cut[k + 1] * 8]), npal)
                           for k in range(nb)])


def cap(tiles, n):
    """n tiles (k-means with flips) -> the tiles as drawn."""
    cents, lab, flip = bb.tile_kmeans(tiles, n)
    cf = bb.flips(cents)
    return cf[lab, flip]


first = int(sys.argv[1]) if len(sys.argv) > 1 else 0
last = int(sys.argv[2]) if len(sys.argv) > 2 else 21
cols = ['P2', 'P3', 'P4', 'P6', 'B2', 'B3', 'B4', 'T160', 'T288', 'T416', 'now160', 'now288',
        'now416', 'B3+T288', 'P4+T288']
print('bg  uniq ' + ' '.join('%7s' % c for c in cols))
tot = np.zeros(len(cols))
n = 0
for i in range(first, last + 1):
    img = bb.load(g, i)
    t = tiles_of(img)
    uniq = len({x.tobytes() for x in t})
    r = []
    for P in (2, 3, 4, 6):
        r.append(rms(quant(t, P), t))
    b3 = None
    for B in (2, 3, 4):
        q = bands(img, B)
        if B == 3:
            b3 = q
        r.append(rms(q, t))
    for T in (160, 288, 416):
        r.append(rms(cap(t, T), t))
    q2 = quant(t, 2)
    for T in (160, 288, 416):
        r.append(rms(cap(q2, T), t))
    r.append(rms(cap(b3, 288), t))
    r.append(rms(cap(quant(t, 4), 288), t))
    tot += r
    n += 1
    print('%2d  %4d ' % (i, uniq) + ' '.join('%7.1f' % v for v in r), flush=True)
print('mean      ' + ' '.join('%7.1f' % v for v in tot / n))
