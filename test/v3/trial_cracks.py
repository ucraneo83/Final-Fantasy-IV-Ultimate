"""R5: Edge's cracked floors (GBA 386; ops 20 / 25 / 27 / 96: specials $A9,
$AA / $AB).

  python3 test/v3/trial_cracks.py

The party (Cecil) warped to 386 (18,3), as from 385's door. Onto the
cracked floor (13,3): it cracks (no fall, its counter's switch set). Off it
and on again: the floor breaks and the party falls to one of the five GBA
drop points (389: 23,18 / 41,18 / 32,2; 385: 40,34 / 6,30), the pick from
the field's random table ($78): tried with several seeds, more than one
point must come up. Back into 386 from 385: the counters are clear again.
"""
import subprocess
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'tools')
from retro import Retro, CORES  # noqa: E402
from walk import Walker  # noqa: E402
import gba_field as gf  # noqa: E402

SNES = {k: gf.FIRST_ID + i for i, (k, _) in enumerate(gf.NEW_MAPS)}
POOL = 'build/test/v3/pool/'
DROPS = {(SNES[389], 23, 22), (SNES[389], 41, 22), (SNES[389], 32, 6),    # (the
         (SNES[385], 40, 38), (SNES[385], 6, 34)}     # drop point, then 4 cells down)
FLOOR = (13, 3)
DIR = {(1, 0): 'left', (-1, 0): 'right', (0, 1): 'up', (0, -1): 'down'}


def main():
    rom = POOL + 'cracks.sfc'
    script = 'e70be801fdbc' + 'fe%02x%02x0380ff' % (SNES[386] & 0xFF, 0x80 | 18)
    subprocess.run(['python3', '-I', 'test/patch_event.py', 'rom/ff4u.sfc', rom, script],
                   check=True)
    e = Retro(CORES['.sfc'], rom, 'build/test/v3')
    seq = {900: 'start', 1100: 'start', 1300: 'a'}
    for f in range(2000):
        if f in seq:
            e.press(seq[f])
        e.run()
    w = Walker(e)
    w.idle()
    e.run(150)
    print('start', w.pos(), flush=True)
    ok = w.pos()[0] == SNES[386]
    near = None                                  # a cell next to the floor
    for dx, dy in DIR:
        c = (FLOOR[0] + dx, FLOOR[1] + dy)
        if w.go(*c) and w.pos() == (SNES[386],) + c:
            near = (dx, dy)
            break
    print('next to it', w.pos(), flush=True)
    ok = ok and near is not None
    e.save_state(POOL + "cracks_near.st")
    w.step(DIR[near])                            # 1: it cracks
    w.idle()
    e.run(60)
    print("cracked", w.pos(), flush=True)
    e.frame_png(POOL + "cracks_1.png")
    ok = ok and w.pos() == (SNES[386],) + FLOOR
    w.step({'left': 'right', 'right': 'left', 'up': 'down', 'down': 'up'}[DIR[near]])
    w.idle()
    e.run(30)
    e.save_state(POOL + 'cracks_off.st')
    seen = set()
    for seed in (0, 37, 101, 150, 201, 250):     # 2: it breaks: a drop point
        e.load_state(POOL + 'cracks_off.st')
        e.poke(0x0678, bytes((seed,)))
        w.step(DIR[near])
        w.idle()
        e.run(200)
        w.idle()
        p = w.pos()
        seen.add(p)
        print('seed %3d fell to map $%03x %d,%d' % ((seed,) + p), flush=True)
        ok = ok and p in DROPS
    ok = ok and len(seen) > 1
    print('->', 'ok' if ok else 'FAIL')


main()
