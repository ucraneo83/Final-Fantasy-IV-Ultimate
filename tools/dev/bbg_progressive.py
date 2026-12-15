"""Measure the progressive encoder (tools/gba_battle_bg2.py) against the
current one (tools/gba_battle_bg.py) per GBA background: error (RMS of the
brightness-weighted difference to the GBA picture) at 160, 288, 416 and
512 tiles, and the longest parent chain the loader walks.

python3 -I tools/dev/bbg_progressive.py [first last]
"""
import sys
import time

import numpy as np

sys.path.insert(0, 'tools')
import gba_battle_bg as bb  # noqa: E402
import gba_battle_bg2 as b2  # noqa: E402

g = open('vanilla_gba/ff4a.gba', 'rb').read()
lo, hi = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (0, 22)
B = [160, 288, 416, 512]
tot_old, tot_new = np.zeros(3), np.zeros(4)
for i in range(lo, hi):
    t0 = time.time()
    src = b2.cells(bb.load(g, i))
    pals, tiles, entry = bb.convert(bb.load(g, i), bb.TIERS[-1])
    old = []
    tp = np.zeros(len(tiles), int)
    for e in entry:
        tp[e & 0xFFFF] = e >> 16 & 1
    rgb_o = np.array([pals[tp[k]][np.array(t) - 1] for k, t in enumerate(tiles)])
    for t in bb.TIERS:
        k = bb.subset(src, rgb_o, t) if t < len(rgb_o) else list(range(len(rgb_o)))
        lab, fl = bb.best_map(src, rgb_o[k])
        old.append(b2.rms(bb.flips(rgb_o[k])[lab, fl], src))
    e = b2.encode(g, i)
    new, chain = [], 0
    for c in range(len(e['order'])):
        n, t = 0, c
        while e['parent'][t] >= 0:
            t, n = e['parent'][t], n + 1
        chain = max(chain, n)
    for t in B:
        res = b2.resolve(e['order'], e['parent'], e['rel'], t)
        new.append(b2.rms(b2.shown(e['rgb'], res), e['src']))
    tot_old += old
    tot_new += new
    print('bg %2d  old %s  new %s  chain %d  (%.0fs)' % (
        i, ' '.join('%5.1f' % x for x in old), ' '.join('%5.1f' % x for x in new), chain, time.time() - t0))
n = hi - lo
print('mean   old %s  new %s' % (' '.join('%5.1f' % x for x in tot_old / n),
                                 ' '.join('%5.1f' % x for x in tot_new / n)))
print('(old: 160 288 416; new: 160 288 416 512)')
