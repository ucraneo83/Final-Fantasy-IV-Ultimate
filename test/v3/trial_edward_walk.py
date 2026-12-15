"""R5: Edward's trial walked (GBA 391-396): Edward joins at 391 (16,25)
with its fight (726), five fights (725) in 392-394 open 392's center, which
takes the party to 395; five fights there, then the last room (396) and its
boss (514), the reward, out to the hub.

  python3 test/v3/trial_edward_walk.py          # from the start
  python3 test/v3/trial_edward_walk.py 3        # from leg 3's saved state

The party: Cecil (11), Edward (5), Kain (20), Rosa (16), Edge (18), level 99
with every stat maxed (test/walk.py max_party); warped to 391 (16,30), as
the hub's door does (the maps are not cropped: GBA cells). Battles through
the menus (test/battle.py): Kain jumps, Rosa casts Holy or heals, the others
fight.
"""
import subprocess
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'tools')
sys.path.insert(0, 'build')
from retro import Retro, CORES  # noqa: E402
from walk import Walker, max_party  # noqa: E402
from battle import WHITE, HOLY  # noqa: E402
import gba_field as gf  # noqa: E402
import gba_switches  # noqa: E402
REWARD = gba_switches.load()[0][0x880]          # (GBA 0x880: first reward)

SNES = {k: gf.FIRST_ID + i for i, (k, _) in enumerate(gf.NEW_MAPS)}
POOL = 'build/test/v3/pool/'
LEGS = [                                         # (cell, map after, switch, note)
    ((16, 25), 391, 161, 'Edward joins: his fight (726)'),
    ((16, 12), 392, None, 'the door north: 392'),
    ((7, 11), 392, 164, "392's west fight (725)"),
    ((13, 11), 392, 165, "392's east fight (725)"),
    ((9, 8), 393, None, 'the door north: 393'),
    ((9, 12), 393, 166, "393's fight (725)"),
    ((9, 14), 394, None, 'the door south: 394'),
    ((16, 7), 394, 168, "394's north fight (725)"),
    ((10, 9), 394, 167, "394's west fight (725)"),
    ((14, 15), 393, None, 'back to 393'),
    ((9, 9), 392, None, 'back to 392'),
    ((9, 5), 395, 162, 'the center: all five won, on to 395'),
    ((13, 13), 395, 173, "395's Specters (725), north"),
    ((39, 17), 395, 171, "395's Specters, east"),
    ((30, 21), 395, 170, "395's Specters, middle"),
    ((39, 31), 395, 169, "395's Specters, south-east"),
    ((4, 35), 395, 172, "395's Specters, west"),
    ((21, 46), 396, None, 'the gate (21,44) open: 396'),
    ((22, 18), 396, 108, 'Edward: Lunar Shiva (514), the trial done'),
    ((22, 2), 390, REWARD, 'the reward, out north: the hub (390)'),
]


def sw(W, s):
    return W[0x1280 + s // 8] >> (s & 7) & 1


def main():
    start = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    stop = int(sys.argv[2]) if len(sys.argv) > 2 else len(LEGS)
    rom = POOL + 'edward_walk.sfc'
    script = 'e70be801e705e714e710e712fdbc' + 'fe%02x%02x1e80ff' % (SNES[391] & 0xFF, 0x80 | 16)
    subprocess.run(['python3', '-I', 'test/patch_event.py', 'rom/ff4u.sfc', rom, script],
                   check=True)
    e = Retro(CORES['.sfc'], rom, 'build/test/v3')
    if start:
        e.load_state(POOL + 'dw_%d.st' % start)
        e.run(150)
    else:
        seq = {900: 'start', 1100: 'start', 1300: 'a'}
        for f in range(2000):
            if f in seq:
                e.press(seq[f])
            e.run()
    w = Walker(e)
    max_party(e)
    b = w.battler
    b.plan['healer'] = (WHITE, HOLY)
    acts = []
    b.log = acts.append
    w.idle()
    e.run(150)
    w.idle()
    for i in range(start, min(stop, len(LEGS))):
        cell, want_map, want_sw, note = LEGS[i]
        n = len(acts)
        w.go(*cell)
        w.idle()
        e.run(150)
        w.idle()
        max_party(e, status=False)               # (Edward joins as he was)
        m, x, y = w.pos()
        W = e.wram()
        ok = m == SNES[want_map] and (want_sw is None or sw(W, want_sw))
        alive = sum(1 for k in range(5) if W[0x1000 + 0x40 * k] & 0x1F
                    and not W[0x1003 + 0x40 * k] & 0x80)
        ids = sorted(W[0x1000 + 0x40 * k] & 0x1F for k in range(5) if W[0x1000 + 0x40 * k])
        print('%2d %-40s map $%03x pos %d,%d party %s alive %d menus %d -> %s' % (
            i, note[:40], m, x, y, ids, alive, len(acts) - n, 'ok' if ok else 'FAIL'),
            flush=True)
        e.frame_png(POOL + 'dw_%02d.png' % i)
        e.save_state(POOL + 'dw_%d.st' % (i + 1))
        if not ok:
            from r5_mapdump import dump
            dump(e)
            print('-> FAIL at leg %d' % i)
            return 1
    print('actions:', sorted(set(a.split('slot ')[1] for a in acts)))
    print('-> ok (%d legs)' % len(LEGS))
    return 0


if __name__ == '__main__':
    sys.exit(main())
