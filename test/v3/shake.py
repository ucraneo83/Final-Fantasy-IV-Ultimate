"""The shake and the item window (2026-12-23):
- a shake moves the map a pixel to the left or the right: the column it shows
  at the left edge is the map's (in the tower's cannon room it was what the
  last room had there: a pixel of a chest);
- the window to choose an item is whole within Advance's 240 pixels (its
  right border was past them);
- the underworld seen from the ship's deck stays put sideways, its first
  column at the left edge: its two sides do not meet, and the seam ran down
  the right of the screen.
  python3 -I test/v3/shake.py [rom]"""
import subprocess
import sys
sys.path.insert(0, 'test')
import numpy as np  # noqa: E402
from retro import Retro, CORES  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
OUT = 'build/test/v3/pool/shake'
bad = 0


def start(name, script):
    r = '%s_%s.sfc' % (OUT, name)
    subprocess.run(['python3', '-I', 'test/patch_event.py', ROM, r, script], check=True, stdout=subprocess.DEVNULL)
    e = Retro(CORES['.sfc'], r, 'build/test/v3')
    for f in range(1330):
        if f in (900, 1100):
            e.press('start')
        if f == 1300:
            e.press('a')
        e.run()
    return e


def pic(e):
    w, h, d = e.rgb()
    return np.frombuffer(bytes(d), np.uint8).reshape(h, w, 3).astype(int)


# the ground floor of the tower, then the cannon room, black around: the left column stays black
for name, script in (('cannon', 'fe21140f80' 'fe2d050b80' 'd0' 'e920' 'd0' 'ff'), ('cannon2', 'fe250b1680' 'fe2d050b80' 'd0' 'e920' 'd0' 'ff')):
    e, seen, shaken = start(name, script), 0, set()
    for f in range(900):
        e.run()
        W = e.wram()
        if W[0x1702] == 0x2D and W[0x6E3]:
            a = pic(e)
            if a.max() > 200:
                shaken.add(int(np.nonzero(a[150:180, 1:].sum((0, 2)))[0].min()) + 1)
                seen = max(seen, int((a[:, 0].sum(-1) > 40).sum()))
    ok = not seen and len(shaken) > 1
    bad += not ok
    print('%s %s: the room\'s left edge at %s, %d pixels lit in the first column' % ('ok  ' if ok else 'BAD ', name, sorted(shaken), seen))
e = start('window', 'fe2d050b80' 'f7d8' '00' '00' 'ff')
best = 0
for f in range(700):
    e.run()
    if e.wram()[0x6DA] == 8:
        a = pic(e)
        r = a[160:190]                                       # its rows: white borders left and right
        cols = [x for x in range(256) if (r[:, x].min(-1) > 200).all()]
        best = max(best, len(cols))
        if len(cols) >= 2 and max(cols) < 240:
            break
ok = best >= 2 and max(cols) < 240
bad += not ok
print('%s window: its borders at %s' % ('ok  ' if ok else 'BAD ', cols if best else None))
for m, x, y in ((0xC6, 12, 12), (0xD8, 12, 12)):
    e, got = start('deck%02x' % m, 'fe%02x%02x%02x00ff' % (m, x, y)), set()
    drift = []
    for f in range(420):
        e.run()
        W = e.wram()
        a = pic(e)
        if f > 180 and f % 20 == 0 and W[0x1702] == m and a.max() > 200:
            got.add((W[0x65E] | W[0x65F] << 8) & 255)
            drift.append((f, W[0x668] | W[0x669] << 8))
    e.frame_png('%s_deck%02x.png' % (OUT, m))
    speed = sorted({round((q - p & 0xFFFF) / (g - f), 3) for (f, p), (g, q) in zip(drift, drift[1:])})
    ok = got and max(got) <= 16 and speed and max(abs((v + 1) % 1 - 1 if v > 1 else v) for v in speed) <= 0.5                             # (16 columns, 15 of them on the screen)
    bad += not ok
    print('%s deck $%02x: scrolled %s, drifts by %s pixels a frame' % ('ok  ' if ok else 'BAD ', m, sorted(got), speed))
print('shake:', '%d BAD' % bad if bad else 'all ok')
sys.exit(bool(bad))
