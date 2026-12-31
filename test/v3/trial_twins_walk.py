"""R5: Palom and Porom's trial walked from the door to the boss (GBA 398-412,
399), with the walker (test/walk.py), the L swap and the panels.

  python3 test/v3/trial_twins_walk.py          # from the start
  python3 test/v3/trial_twins_walk.py 7        # from leg 7's saved state

The party: Cecil (11), Palom (8), Porom (9); warped to the trial's first
room (GBA 398, 22,43) as the hub's door does (special $BC first). Each leg
ends with a check; a state is saved after each (build/test/v3/pool/tw_N.st).
"""
import subprocess
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'test/v3')
sys.path.insert(0, 'tools')
from retro import Retro, CORES  # noqa: E402
from walk import max_party  # noqa: E402
from trial_lib import TrapWalker  # noqa: E402
import gba_field as gf  # noqa: E402

SNES = {k: gf.FIRST_ID + i for i, (k, _) in enumerate(gf.NEW_MAPS)}
POOL = 'build/test/v3/pool/'

# (what, args, expected GBA map after, expected cell or None, note)
LEGS = [
    ("go", (8, 38), 400, (11, 11), "talk to Palom: the scene, into Palom's room"),
    ('go', (4, 5), 400, (4, 5), "Palom's statue: the swap on"),
    ('swap', (), 406, (5, 10), 'L: Porom'),
    ('go', (13, 5), 406, (13, 5), "Porom's statue: Palom's door opens"),
    ('swap', (), 400, (4, 5), 'L: Palom'),
    ('go', (12, 3), 401, None, "through Palom's door"),
    ('go', (2, 18), 401, (2, 18), 'the toad panel'),
    ('go', (24, 16), 401, (24, 11), 'the gap, as a toad'),
    ('go', (24, 4), 401, (24, 4), "Palom's statue in 401: Porom's 407 opens"),
    ('swap', (), 406, (13, 5), 'L: Porom'),
    ('go', (5, 3), 407, None, "through Porom's door"),
    ('go', (27, 6), 407, (27, 6), 'the float panel'),
    ('go', (24, 20), 407, (24, 20), "past the gap, floating: Porom's statue"),
    ('go', (3, 6), 407, (3, 6), 'the mini panel (408 needs it)'),
    ('go', (23, 6), 408, None, "through Porom's 407 door"),
    ('go', (8, 17), 408, (8, 13), 'the gap, mini'),
    ('go', (20, 4), 408, (20, 4), "Porom's statue in 408: Palom's 402 opens"),
    ('go', (10, 5), 408, (10, 5), 'the pig panel'),
    ('go', (8, 4), 409, None, 'past the pig gate (8,5), out'),
    ('go', (3, 17), 409, (3, 17), "Porom's statue in 409: Palom's 403 opens"),
    ('swap', (), 401, (24, 4), 'L: Palom'),
    ('go', (7, 8), 402, None, "back through the gap, out of 401 (7,8)"),
    ('go', (8, 28), 402, (8, 28), 'the pig panel (403 has a gate for pigs)'),
    ('go', (19, 5), 403, None, "out of 402 (19,5)"),
    ('go', (18, 18), 403, (18, 18), 'the mini panel'),
    ('go', (27, 16), 403, (27, 11), 'the gap, mini'),
    ('go', (25, 7), 403, (25, 7), "Palom's statue in 403: Porom's 409 exit opens"),
    ('go', (4, 3), 404, None, 'out of 403 (4,3)'),
    ('go', (12, 27), 404, (12, 27), 'the float panel'),
    ('go', (38, 24), 404, (38, 19), 'floating across, the gap as a toad'),
    ('go', (38, 13), 404, (38, 8), 'the gap, mini'),
    ('go', (25, 15), 404, (25, 15), 'the floor gives: a way opens in 412'),
    ('go', (28, 5), 404, (28, 5), "Palom's end: waits for Porom"),
    ('swap', (), 409, (3, 17), 'L: Porom'),
    ('go', (14, 14), 409, (14, 10), 'the gap, mini'),
    ('go', (8, 2), 410, None, 'out of 409 (8,2)'),
    ('go', (2, 2), 411, None, 'out of 410 (2,2)'),
    ('go', (11, 16), 411, (11, 16), 'the float panel'),
    ('go', (17, 11), 411, (17, 11), 'floating past the gate (14,13)'),
    ('go', (28, 33), 412, None, 'past the gate (19,21), out to 412 (28,33)'),
    ('go', (8, 8), 412, (8, 8), "412's statue: Palom's 404 side door opens"),
    ('go', (13, 3), 411, None, 'back into 411 by the other door'),
    ('go', (38, 31), 411, (38, 31), 'the toad panel'),
    ('go', (38, 29), 411, (38, 24), 'the gap, as a toad'),
    ('go', (38, 17), 411, (38, 12), 'the next gap'),
    ('go', (26, 4), 399, (22, 26), "Porom's end: the twins meet, all back, 399"),
    ('go', (22, 9), 399, None, 'the boss (battle 730, Lunar Leviathan)'),
    ('go', (22, 8), 399, None, "the twins' last words: the trial done"),
    ('go', (22, 3), 397, None, 'out (22,3): back at the hub'),
]
SW_DONE_PALOM = 0x6E


def panels():
    """(GBA map, x, y) of every panel that changes who steps on it: never on the way."""
    import gba_script as gs
    g = open('vanilla_gba/ff4a.gba', 'rb').read()
    out = {}
    for k in range(400, 413):
        ops = gs.Script(g, gs.map_script_id(g, k)).ops
        for op, a, _ in ops.values():
            if op == 0x67:
                q = a[4] | a[5] << 8
                for _ in range(8):
                    if q in ops and ops[q][0] == 0x95:
                        out[k, a[0], a[1]] = 'R'
                    q = ops[q][2] if q in ops else -1
    return out


def main():
    start = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    rom = POOL + 'twins_walk.sfc'
    script = 'e70be801e708e709fdbc' + 'fe%02x162b80ff' % (SNES[398] & 0xFF)
    subprocess.run(['python3', '-I', 'test/patch_event.py', 'rom/ff4u.sfc', rom, script],
                   check=True)
    e = Retro(CORES['.sfc'], rom, 'build/test/v3')
    if start:
        e.load_state(POOL + 'tw_%d.st' % start)
        e.run(150)
    else:
        seq = {900: 'start', 1100: 'start', 1300: 'a'}
        for f in range(2000):
            if f in seq:
                e.press(seq[f])
            e.run()
    w = TrapWalker(e, panels())
    max_party(e)                                 # (level 99, stats, gear)
    w.idle()
    return 0 if legs(e, w, start) else 1


def legs(e, w, start=0, keep='tw_'):
    """the way through (doors_play.py too)"""
    from battle import BLACK, THUNDAGA           # the guide (Lunar Leviathan):
    w.battler.plan['mage'] = (BLACK, THUNDAGA)   # Palom Thundaga, Porom heals
    w.battler.heal_all = True                    # (after Maelstrom one each was not enough: the fight was lost)
    fell, tick = [], w.battler.tick

    def watched():                               # a fight lost: the three at 0 of their HP
        W = e.wram()
        if all((W[0x2009 + 128 * s] or W[0x200A + 128 * s]) and not W[0x2007 + 128 * s] | W[0x2008 + 128 * s]
               for s in range(3)):
            fell.append(i)
        return tick()
    w.battler.tick = watched
    i, tries = start - 1, 0
    while i + 1 < len(LEGS):
        i += 1
        what, args, want, cell, note = LEGS[i]
        if what == 'go':
            w.go(*args)
            if w.pos()[1:] == args and w.there(args[0], args[1] - 1):
                w.go(args[0], args[1] - 1)           # (the statue: A before it)
        elif what == 'swap':
            e.press('l', 12)
            e.run(120)
        w.idle()
        e.run(150)                               # (a new map: fully in)
        w.idle()
        max_party(e, status=False)               # (a twin rejoins as he was)
        W = e.wram()
        m, x, y = w.pos()
        ids = sorted(W[0x1000 + 0x40 * k] & 0x1F for k in range(5) if W[0x1000 + 0x40 * k])
        ok = m == SNES[want] and (cell is None or abs(x - cell[0]) + abs(y - cell[1]) <= 1)
        if 'twins meet' in note:                 # GBA op 8B at 404: both twins
            sts = [W[0x1003 + 0x40 * k] | W[0x1004 + 0x40 * k]   # fully restored
                   for k in range(5) if W[0x1000 + 0x40 * k] & 0x1F in (8, 9)]
            ok = ok and sts == [0, 0]
        print('%2d %-48s map $%03x pos %d,%d party %s status %02x -> %s' % (
            i, note, m, x, y, ids, W[0x1003], 'ok' if ok else 'FAIL'), flush=True)
        e.frame_png(POOL + keep + '%02d.png' % i)
        e.save_state(POOL + keep + '%d.st' % (i + 1))
        if not ok and fell and fell[-1] == i and tries < 3:      # (one fight in seven: Maelstrom, then a hit on
            tries += 1                           # everybody before the cure. Once more, a little later)
            print('   they fell: try %d' % (tries + 1), flush=True)
            e.load_state(POOL + keep + '%d.st' % i)
            e.run(150 + 23 * tries)
            i -= 1
            continue
        if not ok:
            return False
    W = e.wram()
    done = W[0x1280 + SW_DONE_PALOM // 8] >> (SW_DONE_PALOM % 8) & 1
    print('trial done switch: %d' % done)
    if not done:
        return False
    print('-> ok (%d legs)' % len(LEGS))
    return True


if __name__ == '__main__':
    sys.exit(main())
