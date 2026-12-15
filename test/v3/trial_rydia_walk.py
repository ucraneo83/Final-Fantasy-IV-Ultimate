"""R5: Rydia's trial walked (GBA 417): Rydia rejoins at (29,55), the four
summons fought where they stand (GBA cells) (Ifrit 738, Shiva 739, Ramuh 740, Titan
741), the stone at (29,14) lets the party on once all four are beaten
(switch 166), Lunar Dragon (733) at (29,10); then the map's script, run
again, gives the reward (GBA flag 0x930) and warps to the hub, as the GBA's does.

  python3 test/v3/trial_rydia_walk.py          # from the start
  python3 test/v3/trial_rydia_walk.py 3        # from leg 3's saved state

The party: Cecil (11), Rydia (17), Kain (20), Rosa (16), Edge (18), level 99
with every stat maxed (test/walk.py max_party); warped to 417 (29,57) as the
hub's door does. Battles through the menus (test/battle.py): Rydia casts each
summon's weakness (Blizzaga on Ifrit, Firaga on Shiva, Flare otherwise),
Kain jumps, Rosa casts Holy or heals, the others fight; Rosa opens Titan's
fight with Float on everyone (Earthquake).
"""
import subprocess
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'tools')
sys.path.insert(0, 'build')
from retro import Retro, CORES  # noqa: E402
from walk import Walker, max_party  # noqa: E402
from battle import WHITE, BLACK, FLOAT, HOLY, ALL, BLIZZAGA, FIRAGA, FLARE  # noqa: E402
import gba_field as gf  # noqa: E402
import gba_switches  # noqa: E402
REWARD = gba_switches.load()[0][0x930]          # (GBA 0x930: first reward)

SNES = {k: gf.FIRST_ID + i for i, (k, _) in enumerate(gf.NEW_MAPS)}
POOL = 'build/test/v3/pool/'
CROP = (5, 1)                                    # GBA cell - CROP = SNES cell
LEGS = [
    ((29, 55), None, 'Rydia rejoins'),
    ((14, 35), 162, 'Ifrit (battle 738)'),
    ((42, 53), 163, 'Shiva (739)'),
    ((50, 17), 164, 'Ramuh (740)'),
    ((15, 8), 165, 'Titan (741)'),
    ((29, 14), 166, 'the stone: all four beaten, on'),
    ((29, 10), 114, 'Lunar Dragon (733), the reward, the hub (416)'),
]


def sw(W, s):
    return W[0x1280 + s // 8] >> (s & 7) & 1


def main():
    start = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    rom = POOL + 'rydia_walk.sfc'
    script = 'e70be801e711e714e710e712fdbc' + 'fe%02x%02x%02x80ff' % (SNES[417] & 0xFF, 0x80 | 29 - CROP[0], 57 - CROP[1])
    subprocess.run(['python3', '-I', 'test/patch_event.py', 'rom/ff4u.sfc', rom, script],
                   check=True)
    e = Retro(CORES['.sfc'], rom, 'build/test/v3')
    if start:
        e.load_state(POOL + 'rw_%d.st' % start)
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
    b.plan['mage'] = (BLACK, FLARE)
    b.by_battle = {738: {'mage': (BLACK, BLIZZAGA)}, 739: {'mage': (BLACK, FIRAGA)}}
    acts = []
    b.log = acts.append
    w.idle()
    e.run(150)
    w.idle()
    for i in range(start, len(LEGS)):
        cell, want, note = LEGS[i]
        n = len(acts)
        b.opener = {'healer': (WHITE, FLOAT, ALL)} if 'Titan' in note else {}
        w.go(cell[0] - CROP[0], cell[1] - CROP[1])
        w.idle()
        e.run(150)
        w.idle()
        max_party(e, status=False)               # (Rydia rejoins as she was)
        m, x, y = w.pos()
        W = e.wram()
        if 'hub' in note:
            ok = m == SNES[416] and sw(W, want) and sw(W, REWARD)   # (+ reward)
        else:
            ok = m == SNES[417] and (want is None or sw(W, want))
        alive = sum(1 for k in range(5) if W[0x1000 + 0x40 * k] & 0x1F
                    and not W[0x1003 + 0x40 * k] & 0x80)
        ids = sorted(W[0x1000 + 0x40 * k] & 0x1F for k in range(5) if W[0x1000 + 0x40 * k])
        print('%2d %-40s map $%03x pos %d,%d party %s alive %d menus %d -> %s' % (
            i, note[:40], m, x, y, ids, alive, len(acts) - n, 'ok' if ok else 'FAIL'),
            flush=True)
        e.frame_png(POOL + 'rw_%02d.png' % i)
        e.save_state(POOL + 'rw_%d.st' % (i + 1))
        if not ok:
            print('-> FAIL at leg %d' % i)
            return 1
    print('actions:', sorted(set(a.split('slot ')[1] for a in acts)))
    print('-> ok (%d legs)' % len(LEGS))
    return 0


if __name__ == '__main__':
    sys.exit(main())
