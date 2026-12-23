"""The prologue's crawl (special $09, leaving Baron for Mist) as Advance rolls
it (measured there 2026-12-22, asked by the user: "the first line stays too
little time"): the scenery alone for 790 frames, each line in from below,
about 530 frames in view, centred; the end once the last one has left. And
the picture 256 wide: a grey strip stood at x 240-255.
  python3 -I test/v3/crawl.py [rom] [sheet.png]"""
import subprocess
import sys
sys.path.insert(0, 'test')
import numpy as np  # noqa: E402
from retro import Retro, CORES  # noqa: E402

rom, r = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc', 'build/test/v3/pool/crawl.sfc'
subprocess.run(['python3', '-I', 'test/patch_event.py', rom, r, 'fe24101e00fd09ff'], check=True, stdout=subprocess.DEVNULL)
e = Retro(CORES['.sfc'], r, 'build/test/v3')
F = []
for f in range(8200):
    if f in (900, 1100):
        e.press('start')
    elif f == 1300:
        e.press('a')
    e.run()
    if f > 1400 and f % 10 == 0:
        w, h, p = e.rgb()
        F.append((f, np.frombuffer(bytes(p), np.uint8).reshape(h, w, 3).copy()))
bad = 0


def check(what, ok, got):
    global bad
    bad += not ok
    print('%s %s: %s' % ('ok  ' if ok else 'BAD ', what, got))


sky = max((tuple(map(int, a[4, 120])) for _, a in F), key=sum)             # at full brightness
scene = [(f, a) for f, a in F if tuple(a[4, 120]) == sky]
f0, f1 = scene[0][0], scene[-1][0]
rows = {f: (a[:88, :200] == 255).all(2) for f, a in scene}       # the letters
text = [f for f in rows if rows[f].any()]
check('the scenery alone first', 700 <= text[0] - f0 <= 860, '%d frames (Advance 790)' % (text[0] - f0))
low = [int(np.nonzero(rows[f].any(1))[0][0]) for f in text]      # the upmost letters
top = next(k for k, y in enumerate(low) if y <= 20)              # (at the window's upper edge)
gone = next(f for f, y in zip(text[top:], low[top:]) if y > 20)
check('the first line in view', 480 <= gone - text[0] <= 700, '%d frames (Advance about 530)' % (gone - text[0]))
one = next(f for f, y in zip(text, low) if np.nonzero(rows[f].any(1))[0][-1] - y >= 7)
x = np.nonzero(rows[one].any(0))[0]
check('centred', abs((x[0] + x[-1]) / 2 - 128) <= 3, 'x %d-%d' % (x[0], x[-1]))
check('the last line leaves before the end', 0 < f1 - text[-1] < 400, '%d frames' % (f1 - text[-1]))
a = dict(scene)[text[0]]
check('no strip at the right edge', tuple(a[4, 250]) == sky and tuple(a[4, 239]) == sky, tuple(int(v) for v in a[4, 250]))
b = dict(scene)[one]
dark = (b[:88, x[0]:x[-1]] == (33, 33, 33)).all(2) | (b[:88, x[0]:x[-1]] < 45).all(2)
check('the letters have their shadow', dark.sum() > 100, '%d pixels' % dark.sum())
if len(sys.argv) > 2:
    from PIL import Image
    pick = [scene[0][1], a, b, dict(scene)[text[len(text) // 4]], dict(scene)[text[len(text) // 2]], dict(scene)[text[-1]]]
    o = Image.new('RGB', (3 * 516, 2 * 452))
    for k, i in enumerate(pick):
        o.paste(Image.fromarray(i).resize((512, 448), 0), (k % 3 * 516, k // 3 * 452))
    o.save(sys.argv[2])
print('->', '%d BAD' % bad if bad else 'ok')
sys.exit(bool(bad))
