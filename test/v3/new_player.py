"""A player's first start: the save memory holds whatever the emulator or the cartridge has there ($60 all
over in snes9x), not zeros. The title, its menu, New Game and the first minutes must look the same, frame
by frame, as with an empty one. (Until 2026-12-26 the title was 96 pixels too far left with $60: Wave9 took
it for a scene's ripple. The tests had always begun with a save memory that was clear.)

  python3 test/v3/new_player.py [--shots]
"""
import os
import random
import sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, 'test')
import numpy as np  # noqa: E402
from retro import Retro, CORES  # noqa: E402

ROM, OUT = os.environ.get('FF4_ROM', 'rom/ff4u.sfc'), 'build/test/v3'
FRAMES = 3600
FILLS = {'0': 0, '$60': 0x60, '$FF': 0xFF, 'any': random.Random(4).randbytes(0x8000), '1': 1}


def play(name):
    e, out = Retro(CORES['.sfc'], ROM, OUT), []
    e.new_save(FILLS[name])
    for f in range(FRAMES):
        if f in (900, 1100, 1300):      # the title's menu, New Game
            e.press('start' if f == 900 else 'a', 4)
        elif f > 1500 and f % 60 == 0:
            e.press('a', 3)
        else:
            e.run()
        if f % 10 == 0:
            w, h, p = e.rgb()
            out.append(np.frombuffer(bytes(p), np.uint8).reshape(h, w, 3).copy())
    return name, out


if __name__ == '__main__':
    with ProcessPoolExecutor(len(FILLS)) as ex:
        got = dict(ex.map(play, FILLS))
    bad, want = 0, got['0']
    for name, pics in got.items():
        if name == '0':
            continue
        off = [i for i, (a, b) in enumerate(zip(want, pics)) if (a != b).any()]
        bad += bool(off)
        print('BAD ' if off else 'ok  ', 'a save memory of %s: %s' % (name, 'another picture from frame %d on, %d of %d'
              % (10 * off[0], len(off), len(want)) if off else 'the same %d pictures' % len(want)))
    title = want[85]
    side = title.any(-1).any(0)
    ok = side[:128].any() and side[128:].any() and len({p.tobytes() for p in want}) > 60
    ok = ok and title[84:108].any(-1).any(0)[40:216].all() and not title[84:108, :40].any() and not title[84:108, 216:].any() and not title[108:200, :104].any() and not title[108:200, 152:].any()   # ribbon, crystal
    bad += not ok
    print('ok  ' if ok else 'BAD ', 'the title is whole, the game goes on')
    if '--shots' in sys.argv:
        from PIL import Image
        rows = [np.concatenate([got[n][i] for n in FILLS], 1) for i in (85, 105, 200, 280, 359)]
        Image.fromarray(np.concatenate(rows)).save(OUT + '/new_player.png')
    print('-> ' + ('%d BAD' % bad if bad else 'ok'))
