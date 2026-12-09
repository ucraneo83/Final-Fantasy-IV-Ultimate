"""R5: Kain's trial walked (GBA 351-360): through the hub's door (Kain goes
in alone), the story of the trial's town (352 and its houses 353-359:
each stage's scene, the questions answered "yes", the walks between them),
358's (6,6) to the last room (360), "Fight Cecil?" answered "no" (B): Dark
Kain fought through the menus (Kain jumps), the trial done, the hub.

  python3 test/v3/trial_kain_walk.py          # from the start
  python3 test/v3/trial_kain_walk.py 20       # from leg 20's saved state

The route was found by build/r5_auto.py (the translated triggers whose
conditions hold, then the doors). The party: Cecil, Kain, Rosa, Rydia,
Edge (test/walk.py max_party: level 99, every stat maxed); the door's
party change leaves Kain alone. A leg onto the cell the party stands on
steps off first (a trigger fires on a step onto it).
"""
import subprocess
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'tools')
sys.path.insert(0, 'build')
from retro import Retro, CORES  # noqa: E402
from walk import Walker, max_party  # noqa: E402
import gba_field as gf  # noqa: E402

SNES = {k: gf.FIRST_ID + i for i, (k, _) in enumerate(gf.NEW_MAPS)}
GBA = {v: k for k, v in SNES.items()}
POOL = 'build/test/v3/pool/'
HUB, DOOR, OPEN_SW, DONE = 351, (12, 34), 97, 112
ROUTE = [                                       # cells (GBA = SNES: no crop)
    (16, 19), (11, 22), (15, 21), (20, 27), (15, 14), (2, 16), (15, 22), (18, 20),
    (17, 21), (16, 20), (16, 18), (15, 22), (21, 21), (3, 5), (10, 11), (13, 21),
    (8, 11), (6, 5), (5, 9), (6, 15), (20, 27), (15, 14), (15, 22), (16, 26),
    (23, 22), (21, 21), (6, 6), (10, 11), (20, 27), (15, 14), (15, 22), (21, 21),
    (10, 11), (25, 4), (20, 27), (15, 18), (15, 22), (6, 5), (13, 22), (20, 27),
    (2, 16), (15, 22), (13, 21), (6, 6),
]


def sw(W, s):
    return W[0x1280 + s // 8] >> (s & 7) & 1


def main():
    start = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    rom = POOL + 'kain_walk.sfc'
    script = ('e70be801e714e710e711e712' + 'f2%02x' % OPEN_SW +
              'fe%02x%02x%02x80ff' % (SNES[HUB] & 0xFF, 0x80 | DOOR[0], DOOR[1] + 3))
    subprocess.run(['python3', '-I', 'test/patch_event.py', 'rom/ff4u.sfc', rom, script],
                   check=True)
    e = Retro(CORES['.sfc'], rom, 'build/test/v3')
    w = Walker(e, log=lambda s: None)
    if start:
        e.load_state(POOL + 'kw_%d.st' % start)
        e.run(60)
    else:
        for f in range(2000):
            if f in (900, 1100):
                e.press('start')
            if f == 1300:
                e.press('a')
            e.run()
        max_party(e)
        w.idle()
        e.run(150)
        w.idle()
        w.go(*DOOR)                              # the hub's door: in alone
        for t in range(4):
            if GBA.get(w.pos()[0]) != HUB:
                break
            w.step('up')
            e.press('a', 4)
            e.run(60)
            w.idle()
        W = e.wram()
        ids = [W[0x1000 + 0x40 * k] & 0x1F for k in range(5) if W[0x1000 + 0x40 * k]]
        print('in: map %s %s party %s' % (GBA.get(w.pos()[0]), w.pos()[1:], ids), flush=True)
        if GBA.get(w.pos()[0]) != 352 or ids != [20]:
            print('-> FAIL (the door)')
            return 1
    acts = []
    w.battler.log = acts.append
    for i in range(start, len(ROUTE)):
        c = ROUTE[i]
        last = i == len(ROUTE) - 1
        w.answer = 'b' if last else 'a'          # "Fight Cecil?": no
        if w.pos()[1:] == c:                     # (on it: off and back)
            for d in ('down', 'up', 'left', 'right'):
                if w.step(d):
                    break
        m0 = GBA.get(w.pos()[0])
        w.go(*c)
        w.idle()
        e.run(150)
        w.idle()
        max_party(e, status=False)
        W = e.wram()
        m = GBA.get(w.pos()[0])
        print('%2d map %s cell %s -> map %s pos %s' % (i, m0, c, m, w.pos()[1:]), flush=True)
        e.save_state(POOL + 'kw_%d.st' % (i + 1))
    W = e.wram()
    ok = sw(W, DONE) and GBA.get(w.pos()[0]) == HUB
    print('done %d, map %s, Kain alive %d, battle menus %d -> %s' % (
        sw(W, DONE), GBA.get(w.pos()[0]), not W[0x1003] & 0x80, len(acts),
        'ok' if ok else 'FAIL'))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
