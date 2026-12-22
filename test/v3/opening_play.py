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
Bad pictures: build/test/v3/pool/op_bad_*.png; contact sheets op_sheet_*.png.
Run from the repo root: python3 -I test/v3/opening_play.py [rom]
"""
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'test/v3')
import walk  # noqa: E402
import walk_steps_lib as ws  # noqa: E402
from play_lib import Player  # noqa: E402

p = Player('op', sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc')
e, w, note = p.e, p.w, p.note
p.checks = False
for f in range(12600):
    p.checks = f > 1700
    if f in (900, 1100):
        e.press('start')
    elif f > 1300 and f % 24 == 0:
        e.press('a', 4)
    e.run()
w.idle(limit=4000)
print('after the king', w.pos(), flush=True)


def leave(m, exits):
    """by the first of the exits that leads out of map m (again: the map may
    still be opening)"""
    for _ in range(3):
        for x in exits:
            if w.pos()[0] != m:
                break
            w.go(*x)
        if w.pos()[0] != m:
            break
        e.run(60)
    print('from %03x ->' % m, w.pos(), flush=True)


leave(0x2B, [(14, 9)])
leave(0x2A, [(1, 5)])
leave(0x24, [(8, 13)])
w.idle()
e.run(90)
way = w.path(2, 6)
for nx, ny in way or []:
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
    if (a[16:48, 1:64] != a[16, 1]).any():                   # (the sky there, one colour; x 0 is masked)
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
        if p.n % 60 == 0:
            e.press('a', 3)
        e.run()
print('the night', w.pos(), flush=True)
if rosa[2] < 5 or not night:
    note('route', 0, 'the route was not played')
p.save('morning')                                           # (mist_play.py goes on)
p.done()
