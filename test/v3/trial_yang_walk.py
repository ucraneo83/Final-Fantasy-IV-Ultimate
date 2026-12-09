"""R5: Yang's trial walked (GBA 419): up the hall through the monks' fights
(battles 512 Soldier Monks x2, 736 Super Monks x2), the Drillmasters (737
twice) and Lunar Titan (513), the rewards, out at the top.

  python3 test/v3/trial_yang_walk.py          # from the start
  python3 test/v3/trial_yang_walk.py 3        # from leg 3's saved state

The party: Cecil (11), Yang (7), Kain (20), Rosa (16), Edge (18), level 99
with every stat maxed (test/walk.py max_party); warped to 419 (17,58). The
battles are fought through the menus (test/battle.py) with the boss guide's
plan: Rosa opens with Float on everyone (Lunar Titan's Earthquake), Kain
jumps, the others fight; Rosa heals when someone is hurt.
"""
import subprocess
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'tools')
sys.path.insert(0, 'build')
from retro import Retro, CORES  # noqa: E402
from walk import Walker, max_party  # noqa: E402
from battle import WHITE, FLOAT, HOLY, ALL  # noqa: E402
import gba_field as gf  # noqa: E402

SNES = {k: gf.FIRST_ID + i for i, (k, _) in enumerate(gf.NEW_MAPS)}
POOL = 'build/test/v3/pool/'
LEGS = [
    ((17, 53), 'Yang speaks'),
    ((17, 49), 'the first Soldier Monks (battle 512)'),
    ((17, 41), 'the next Soldier Monks (512)'),
    ((17, 33), 'Super Monks (736)'),
    ((17, 18), 'Super Monks (736), Drillmasters x2, Lunar Titan'),
    ((16, 9), 'the reward at the top'),
    ((17, 2), 'out at the top: back at the hub (418)'),
]
SW_DONE_YANG = 109                               # (GBA flag of the trial)


def inv(W):
    return {W[0x1440 + j] | (W[0x1441 + j] & 0x80) << 1: W[0x1441 + j] & 0x7F
            for j in range(0, 0x60, 2) if W[0x1441 + j] & 0x7F}


def main():
    start = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    rom = POOL + 'yang_walk.sfc'
    script = 'e70be801e707e714e710e712fdbc' + 'fe%02x%02x3a80ff' % (SNES[419] & 0xFF, 0x80 | 17)
    subprocess.run(['python3', '-I', 'test/patch_event.py', 'rom/ff4u.sfc', rom, script],
                   check=True)
    e = Retro(CORES['.sfc'], rom, 'build/test/v3')
    if start:
        e.load_state(POOL + 'yw_%d.st' % start)
        e.run(150)
    else:
        seq = {900: 'start', 1100: 'start', 1300: 'a'}
        for f in range(2000):
            if f in seq:
                e.press(seq[f])
            e.run()
    w = Walker(e)
    max_party(e)                                 # (level 99, every stat maxed)
    w.battler.plan['healer'] = (WHITE, HOLY)
    w.battler.opener['healer'] = (WHITE, FLOAT, ALL)
    acts = []
    w.battler.log = acts.append
    w.idle()
    e.run(150)
    w.idle()
    before = inv(e.wram())
    for i in range(start, len(LEGS)):
        cell, note = LEGS[i]
        n = len(acts)
        w.go(*cell)
        w.idle()
        e.run(150)
        w.idle()
        m, x, y = w.pos()
        W = e.wram()
        done = W[0x1280 + SW_DONE_YANG // 8] >> (SW_DONE_YANG & 7) & 1
        ok = (m == SNES[418] if 'hub' in note else m == SNES[419] and (x, y) == cell)
        if 'Titan' in note:
            ok = ok and bool(done)
        alive = sum(1 for k in range(5) if W[0x1000 + 0x40 * k] & 0x1F
                    and not W[0x1003 + 0x40 * k] & 0x80)
        print('%2d %-48s map $%03x pos %d,%d done %d alive %d menus %d -> %s' % (
            i, note[:48], m, x, y, done, alive, len(acts) - n, 'ok' if ok else 'FAIL'),
            flush=True)
        e.frame_png(POOL + 'yw_%02d.png' % i)
        e.save_state(POOL + 'yw_%d.st' % (i + 1))
        if not ok:
            print('-> FAIL at leg %d' % i)
            return 1
    got = {k: v - before.get(k, 0) for k, v in inv(e.wram()).items() if v > before.get(k, 0)}
    print('items gained:', {hex(k): v for k, v in got.items()})
    print('actions:', sorted(set(a.split('slot ')[1] for a in acts)))
    print('-> ok (%d legs)' % len(LEGS))
    return 0


if __name__ == '__main__':
    sys.exit(main())
