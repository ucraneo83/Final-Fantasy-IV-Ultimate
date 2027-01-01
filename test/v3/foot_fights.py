"""Random fights met on foot, and nobody helped in them: the three worlds, caves, towers, maps with two layers, the
Cave of Trials, the Lunar Ruins. The party (level 99, healed between fights as at an inn) walks about until it has met
some; each is fought through the menus with the monsters as they are, and the map is there again after it: every frame
is looked at by play_lib.py, as in the played story.
Run from the repo root: python3 -I test/v3/foot_fights.py [map ..] [-n fights]
"""
import random
import subprocess
import sys
sys.path[:0] = ['test', 'test/v3', 'tools']
import gba_field as gf  # noqa: E402
import walk  # noqa: E402

A = sys.argv[1:]
WANT = int(A[A.index('-n') + 1]) if '-n' in A else 2
A = [a for i, a in enumerate(A) if a != '-n' and (not i or A[i - 1] != '-n')]
S = gf.SnesMaps('.')
ENT = gf.snes_entrances(S.root)
#        name: the event that brings one there
PLACES = {'world': 'fefb66a000', 'moon': 'fefd2e3c00'}
MAPS = [0x06F, 0x073, 0x085, 0x0B6, 0x0F3, 0x113, 0x121, 0x138, 0x157, 0x16B, 0x170]
NEW = [426, 428, 440, 462, 470, 480]                       # (Advance's: the Cave of Trials, the Ruins' floors)


def event(p):
    if p in PLACES:
        return PLACES[p]
    k = int(p, 16) if p[0] != 'g' else None
    if k is not None:
        x, y = list(ENT[k])[0][:2]
        return 'fe%02x%02x%02x%02x' % (k & 255, x, y, 0x80 if k > 255 else 0)
    k = int(p[1:])
    i = [a for a, _ in gf.NEW_MAPS].index(k)
    m = gf.FIRST_ID + min(i, gf.N_REAL)
    x0, y0 = gf.bbox(gf.load_map(gf.Rom(open('vanilla_gba/ff4a.gba', 'rb').read()), k))[:2]
    x, y = gf.map_exits(gf.Rom(open('vanilla_gba/ff4a.gba', 'rb').read()), k)[0][0][1:3]
    return 'fe%02x%02x%02x%02x' % (m & 255, x - x0, y - y0, 0x80)


def one(p):
    from play_lib import Player
    rom = 'build/test/v3/pool/foot_%s.sfc' % p
    subprocess.run([sys.executable, '-I', 'test/patch_event.py', 'rom/ff4u.sfc', rom, 'e70be801fdbde714e710e711e712' + event(p) + 'ff'],
                   check=True, stdout=subprocess.DEVNULL)
    pl = Player('foot_' + p, rom, assist=False, battles=True)
    e, rnd = pl.e, random.Random(7)
    pl.checks = False
    for f in range(1700):
        if f in (900, 1100, 1300):
            e.press('start' if f < 1300 else 'a', 3)
        e.run()
    pl.checks = True
    pl.w.battler.heal_all = True
    walk.max_party(e)
    steps = met = 0
    log = []
    while met < WANT and steps < 1500:
        W = e.wram()
        if pl.fighting(W):
            n, g = W[0x1800] | W[0x1801] << 8, W[0x1704]
            at = (W[0x1700], W[0x1702], W[0x1706], W[0x1707])
            t = 0
            while t < 9000 and pl.fighting(W):
                if not pl.w.battler.tick():
                    if t % 12 == 0:
                        e.press('a', 2)
                    e.run(4)
                t += 1
                W = e.wram()
            for _ in range(200):
                if W[0x6D5] and not W[0x6B1]:
                    break
                e.press('b', 2)
                e.run(6)
                W = e.wram()
            met += 1
            back = (W[0x1700], W[0x1702], W[0x1706], W[0x1707])
            log.append('$%03x%s' % (n, '' if back == at else ' ELSEWHERE %s' % (back,)))
            if back != at or t >= 9000:
                pl.note('fight', n, 'after battle $%03x: %s, was %s' % (n, back, at))
            walk.max_party(e)
            continue
        e.press(rnd.choice(('left', 'right', 'up', 'down')), 10 + rnd.randrange(30))
        e.run(4)
        steps += 1
    good = met >= WANT and not pl.found
    print('%s %s: %d steps, fights %s%s' % ('ok  ' if good else 'BAD ', p, steps, ' '.join(log), '' if not pl.found else ' found ' + str(list(pl.found)[:4])), flush=True)
    return good


if __name__ == '__main__':
    todo = A or ['world', 'moon'] + ['%03x' % m for m in MAPS] + ['g%d' % k for k in NEW]
    if len(todo) == 1:
        sys.exit(not one(todo[0]))
    bad = []
    for p in todo:
        r = subprocess.run([sys.executable, '-I', __file__, p, '-n', str(WANT)], capture_output=True, text=True)
        out = [q for q in r.stdout.splitlines() if 'Map_' not in q]
        print('\n'.join(out[-3:]) or r.stderr[-400:], flush=True)
        if r.returncode:
            bad.append(p)
    print('%d places, wrong: %s -> %s' % (len(todo), bad, 'FAIL' if bad else 'ok'))
    sys.exit(bool(bad))
