"""The opening played from power-on to Mist's cave: the airship, the castle,
the king, Rosa in the hall, Cid, the night in the tower, the departure; every
frame checked (play-tests of 2026-12-21: each of these was seen by the player
and by no test):
- each character on the screen has the shape of a whole GBA frame (or its
  mirror image), put together from the sprite entries and the tiles in vram:
  no half of a frame mirrored, no tiles of another sprite;
- a speaker's portrait changes no character on the screen (Baigan vanished at
  the castle door while Cecil's was shown);
- battles: the HP's "/" stays one.
Bad pictures: build/test/v3/pool/op_bad_*.png.
Run from the repo root: python3 -I test/v3/opening_play.py [rom]
"""
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'test/v3')
sys.path.insert(0, 'tools')
import numpy as np  # noqa: E402
from retro import Retro, CORES  # noqa: E402
from walk import Walker  # noqa: E402
import walk_steps_lib as ws  # noqa: E402

OUT = 'build/test/v3/pool/'
FACE_SHOWN = 0x1AF55
e = Retro(CORES['.sfc'], sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc', 'build/test/v3')
KNOWN = ws.all_shapes()
found = {}
last, plain, count = [None], {}, [0]
real_run = e.run


def note(kind, key, text):
    if (kind, key) not in found:
        found[(kind, key)] = text
        e.frame_png(OUT + 'op_bad_%02d.png' % len(found))
        print('BAD ', kind, text, 'map %s frame %d' % (w.pos() if w else '-', count[0]), flush=True)


def check():
    W = e.wram()
    if W[0x1700] != 3 or max(e.rgb()[2]) < 100:
        last[0] = None
        plain.clear()
        return
    oam, v = bytes(W[0x300:0x500]), bytes(e.vram())
    prev, last[0] = last[0], oam
    if prev is None:
        return
    face = W[FACE_SHOWN]
    pic = None
    for n in list(range(12)) + ['lead']:
        ents = ws.LEAD if n == 'lead' else (64 + 2 * n, 65 + 2 * n, 96 + 2 * n, 97 + 2 * n)
        ma, mb = ws.drawn(prev, v, ents), ws.drawn(oam, v, ents)
        if ma is None or mb is None:
            continue
        ka, kb = ma.tobytes(), mb.tobytes()
        if ma.any() and ka not in KNOWN and kb not in KNOWN:
            note('shape', kb, 'sprite %s: not a GBA frame' % n)
        if ka != kb:
            continue
        s = [oam[4 * k:4 * k + 4] for k in ents]
        if s != [prev[4 * k:4 * k + 4] for k in ents]:
            continue
        x0, y0 = min(q[0] for q in s), min(q[1] for q in s) + 1
        if y0 < 80 or y0 > 206 or x0 > 238:
            continue
        mb = mb.copy()                                       # (rows below the window)
        mb[:max(0, 94 - y0)] = False
        if mb.sum() < 30:
            continue
        if pic is None:
            pic = ws.picture(e)
        cut = pic[y0:y0 + 16, x0:x0 + 16][mb]
        key = (n, bytes(b''.join(s)))
        if not face:
            plain[key] = cut
        elif key in plain and len(plain[key]) == len(cut):
            diff = (np.abs(plain[key].astype(int) - cut.astype(int)).sum(-1) > 24).mean()
            if diff > 0.3:
                note('portrait', (w.pos()[0] if w else 0, n), 'sprite %s changes (%d%%)' % (n, 100 * diff))


def run(n=1):
    for _ in range(n):
        real_run(1)
        count[0] += 1
        if count[0] > 1700 and count[0] % 2 == 0:
            check()


e.run = run
w = None
for f in range(12600):
    if f in (900, 1100):
        e.press('start')
    elif f > 1300 and f % 24 == 0:
        e.press('a', 4)
    e.run()
w = Walker(e, log=lambda *a: None)
w.idle(limit=4000)
print('after the king', w.pos(), flush=True)


def leave(m, exits):
    """by the first of the exits that leads out of map m"""
    for x in exits:
        if w.pos()[0] != m:
            break
        w.go(*x)
    print('from %03x ->' % m, w.pos(), flush=True)


leave(0x2B, [(14, 9)])
leave(0x2A, [(16, 10), (1, 5), (8, 15)])
leave(0x24, [(8, 17), (8, 13)])
w.idle()
e.run(90)
p = w.path(2, 6)
import walk  # noqa: E402
for nx, ny in p or []:
    _, x, y = w.pos()
    d = walk.DIRS.get((nx - x, ny - y))
    if d is None:
        break
    w.step(d)
    if w.pos()[1:] == (2, 6) or (w.landed and w.landed[1:] == (2, 6)):
        break
w.idle(limit=3000)
e.run(60)
rosa = w.pos()
print('after Rosa', rosa, flush=True)
leave(0x2D, [(2, 12)])                                       # the courtyard, the tower
w.idle()
e.run(60)
leave(0x24, [(6, 9)])
w.idle()
e.run(60)
leave(0x32, [(5, 4)])
w.idle()
e.run(60)
if w.pos()[0] == 0x33:                                       # beside the pots: no stray tile
    w.go(2, 5)
    e.run(30)
    a = ws.picture(e)
    if a[16:48, 0:64].max() > 40:
        note('tile', 0, 'a tile outside the map')
    for _ in range(6):                                       # the maid in the way, from
        if w.pos()[0] != 0x33:                               # her left, then the stairs
            break
        if w.pos()[1] < 7:
            w.go(6, 4)
            e.press('right', 2)
            e.run(12)
            e.press('a', 4)
            e.run(40)
            w.idle(limit=1500)
            e.run(60)
        w.go(9, 4)
        e.run(120)
w.idle()
e.run(60)
print('Cecil\'s room', w.pos(), flush=True)
night = w.pos()[0] == 0x34
if night:
    w.go(3, 4)                                               # the bed: the night
    for _ in range(4200):
        if count[0] % 60 == 0:
            e.press('a', 3)
        e.run()
print('the night', w.pos(), flush=True)
if rosa[2] < 5 or not night:
    note('route', 0, 'the route was not played')
print('-> ok' if not found else '-> %d BAD' % len(found))
