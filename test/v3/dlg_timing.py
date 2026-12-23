"""Dialogue as Advance draws it, frame by frame (measured on the GBA,
2026-12-22): a box opens empty; its first page comes when it is fully open;
the speaker's portrait and the page's text change in the same frame; as the
box closes the portrait is gone from its first step on. The opening, from
the airship to Baron Castle, A pressed all the way.
  python3 -I test/v3/dlg_timing.py [rom]"""
import sys
sys.path.insert(0, 'test')
import numpy as np  # noqa: E402
from retro import Retro, CORES  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
e = Retro(CORES['.sfc'], ROM, 'build/test/v3')
OUT = 'build/test/v3/pool/dlg_timing_%s.png'
bad, seen, shots = [], dict(boxes=0, pages=0, first=0, none_to_one=0, one_to_other=0, one_to_none=0), 0
prev = None
SHOWN = 0x1AF55


def fail(what, f):
    if len(bad) < 12:
        e.frame_png(OUT % len(bad))
    bad.append((f, what))


for f in range(12000):
    if f in (900, 1100):
        e.press('start')
    elif f == 1300:
        e.press('a')
    elif f > 1500 and f % 70 == 0:
        e.press('a', 3)
    e.run()
    if f < 2500:
        continue
    W = e.wram()
    df = W[0x6DF]
    if not df and not (prev and prev[0]):
        prev = None
        continue
    w, h, px = e.rgb()
    a = np.frombuffer(bytes(px), np.uint8).reshape(h, w, 3)
    if a.max() < 200:                                        # (a fade)
        prev = None
        continue
    lines = 21 + 8 * df - 2                                  # the box on the screen (the frame before's height)
    port, text = a[21:52, 9:39].copy(), a[21:86, 46:232].copy()
    ground = a[60, 236] if df == 8 else None
    now = (df, port, text, W[SHOWN], ground)
    if prev and prev[0] == 8 and df == 8:
        dp, dt = (port != prev[1]).any(-1).mean() > 0.05, (text != prev[2]).any()
        if dp or dt:
            seen['pages'] += 1
            old, new = ((q != ground).any(-1).mean() > 0.1 for q in (prev[1], port))
            if dp:
                seen['first' if (prev[2] == ground).all() else 'one_to_other' if old and new else 'none_to_one' if new else
                     'one_to_none'] += 1
            if dp and not dt:
                fail('the portrait changes alone', f)
            before = f
    if prev and prev[0] == 8 and df == 7:
        shut = f
    if prev and prev[0] == 7 and df == 6 and (port[:20] != a[24, 236]).any(-1).mean() > 0.1:
        fail('the box closes with its portrait', f)
    if df in (3, 4, 5) and prev and prev[0] < df:            # it opens
        seen['boxes'] += df == 4
        z = a[22:22 + 8 * (df - 2), 46:232]
        if (z != z[0, -1]).any():
            fail('text in a box that opens', f)
    prev = now
print(seen)
for f, t in bad[:12]:
    print('BAD  frame %d: %s' % (f, t))
good = not bad and seen['boxes'] >= 5 and seen['none_to_one'] + seen['first'] >= 2
print('->', 'ok' if good else '%d BAD' % max(1, len(bad)))
sys.exit(not good)
