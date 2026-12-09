"""R5: Edge's locked doors (GBA 387; ops 18/19 as $F7 with 9-bit ids,
special $AC; op 3E ffff: the lock gone until the map loads again).

  python3 test/v3/trial_keys.py key     # 2 Keys ($151) first in the bag: the
                                        # lock at (44,12) takes one, its
                                        # trigger is off (on again: no ask)
  python3 test/v3/trial_keys.py wrong   # a Potion first: "nothing happened",
                                        # nothing taken, a step back

The party (Cecil) warped to 387 (46,14), as from 386; the walker's A
presses pick the first item in the window.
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
KEY = 0x151
POTION = 0xCE


def bag(W):
    out = []
    for i in range(0, 0x60, 2):
        it, q = W[0x1440 + i], W[0x1441 + i]
        if it:
            out.append(((q & 0x80) << 1 | it, q & 0x7F))
    return out


def count(W, item):
    return sum(q for it, q in bag(W) if it == item)


def main():
    case = sys.argv[1] if len(sys.argv) > 1 else 'key'
    rom = POOL + 'keys_%s.sfc' % case
    script = 'e70be801fdbc' + 'fe%02x%02x0e80ff' % (SNES[387] & 0xFF, 0xC0 | 46)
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
    first = (KEY & 0xFF, 0x82) if case == 'key' else (POTION, 5)
    e.poke(0x1440, bytes(first) + bytes((KEY & 0xFF, 0x82)) if case == 'wrong' else
           bytes(first))
    W = e.wram()
    print('start', w.pos(), 'bag', [(hex(i), q) for i, q in bag(W)][:3], flush=True)
    ok = w.pos()[0] == SNES[387]
    keys0 = count(W, KEY)
    e.save_state(POOL + "keys_%s_0.st" % case)
    w.go(44, 13)
    w.idle()
    e.run(60)
    w.idle()
    W = e.wram()
    print('lock 1  ', w.pos(), 'keys', count(W, KEY), 'potions', count(W, POTION), flush=True)
    e.frame_png(POOL + 'keys_%s_1.png' % case)
    if case == 'key':
        ok = ok and count(W, KEY) == keys0 - 1
        w.go(45, 14)                             # off and on again: no ask
        w.go(44, 13)
        w.idle()
        e.run(60)
        w.idle()
        W = e.wram()
        print('lock 2  ', w.pos(), 'keys', count(W, KEY), flush=True)
        ok = ok and count(W, KEY) == keys0 - 1
    else:
        ok = (ok and count(W, KEY) == keys0 and count(W, POTION) == 5
              and w.pos()[1:] == (44, 14))           # (stepped back)
    print('->', 'ok' if ok else 'FAIL')


main()
