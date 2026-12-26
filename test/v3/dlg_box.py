"""The dialogue box in Advance's 15-cell view (28997a5 moved it 8 pixels
left): its top border is drawn above the 1st dialogue irq, at BG3's base
scroll, which InitDlgIRQ reset to 0 every frame, so in ff4u_w13 the top
border stayed at x 10-245 while the box was at x 1-238 (play-test). The
opening's first line ("Crewman: Captain, we will arrive at Baron
shortly.", no portrait): the top and bottom border lines must span the
same columns, inside x 0-239. Shot in build/test/v3/pool/dlg_box.png.

  python3 -I test/v3/dlg_box.py [rom]"""
import os
import sys
sys.path.insert(0, 'test')
from retro import Retro, CORES  # noqa: E402
from PIL import Image  # noqa: E402

OUT = 'build/test/v3/pool'
os.makedirs(OUT, exist_ok=True)
ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
e = Retro(CORES['.sfc'], ROM, 'build/test/v3')
for f in range(2976):
    if f in (900, 1100, 1300) or (f > 1400 and f % 200 == 0):
        e.press('start' if f < 1300 else 'a')
    e.run()
e.frame_png(OUT + '/dlg_box.png', flat=True)
im = Image.open(OUT + '/dlg_box.png').convert('RGB')


def navy(p):
    return p[2] > 80 and p[0] < 40 and p[1] < 40


rows = [y for y in range(224) if sum(1 for x in range(0, 256, 4) if navy(im.getpixel((x, y)))) > 40]


def span(y):                                # the white border line's columns
    xs = [x for x in range(256) if sum(im.getpixel((x, y))) > 500]
    return (xs[0], xs[-1]) if len(xs) > 150 else None


top = next((span(y) for y in range(rows[0] - 1, rows[0] - 5, -1) if span(y)), None) if rows else None
bot = next((span(y) for y in range(rows[-1] + 1, rows[-1] + 5) if span(y)), None) if rows else None
good = bool(rows) and top is not None and top == bot and top[1] < 240
print('box lines %s: top border x %s, bottom border x %s %s' % (
    '%d-%d' % (rows[0], rows[-1]) if rows else 'none', top, bot, 'ok' if good else 'FAIL'))
print('->', 'ok' if good else 'FAIL')
sys.exit(0 if good else 1)
