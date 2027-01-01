"""Random fights met on foot, and nobody helped in them: the three worlds, caves, towers, maps with two layers, the
Cave of Trials, the Lunar Ruins. The party (level 99, healed between fights as at an inn) walks about until it has met
some; each is fought through the menus with the monsters as they are, and the map is there again after it: every frame
is looked at by play_lib.py, as in the played story.
`every` goes to each map that has random fights (109 of the SNES's, 57 of Advance's) and walks there, with the map's own
rate, between cells without doors until one comes; it must be that map's, and won.
Run from the repo root: python3 -I test/v3/foot_fights.py [map ..] [-n fights]
                        python3 -I test/v3/foot_fights.py every [i/n] [-j N] [map ..]
"""
import os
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
PLACES = {'world': 'fefb66a000', 'underworld': 'fefc645200', 'moon': 'fefd2e3c00'}
MAPS = [0x073, 0x085, 0x0B6, 0x121, 0x16B]
NEW = [426, 428, 440, 462, 480]                       # (Advance's: the Cave of Trials, the Ruins' floors)


GBA = gf.Rom(open('vanilla_gba/ff4a.gba', 'rb').read())


def ways(k):
    """where one comes to stand on Advance's map k: where the maps near it lead to, and beside its own doors"""
    near = [q for q, _ in gf.NEW_MAPS if abs(q - k) < 4]
    at = [r[1:3] for q in near for r in gf.map_exits(GBA, q)[0] if r[0] == k] + list(gf.map_exits(GBA, k)[1])
    return [(x + dx, y + dy) for dx, dy in ((0, 0), (0, 1), (0, -1), (1, 0), (-1, 0)) for x, y in dict.fromkeys(at) if x + dx >= 0 and y + dy >= 0]


def event(p, door=0):
    if p in PLACES:
        return PLACES[p]
    k = int(p, 16) if p[0] != 'g' else None
    if k is not None:
        x, y = (sorted(ENT[k]) * (door + 1))[door][:2]
        return 'fe%02x%02x%02x%02x' % (k & 255, x, y, 0x80 if k > 255 else 0)
    k = int(p[1:])
    i = [a for a, _ in gf.NEW_MAPS].index(k)
    m = gf.FIRST_ID + min(i, gf.N_REAL)
    x0, y0 = gf.bbox(gf.load_map(GBA, k))[:2]
    w = ways(k)
    x, y = w[door % len(w)]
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
    while met < WANT and steps < 500:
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


# maps with a rate that nobody can stand on, or whose fights come another way: why
NOT_HERE = {}


def with_fights():
    """every map that has random fights"""
    rate = gf.rip_table('./field/data/sub_battle_rate.asm')[:384]
    new = [k for k, _ in gf.NEW_MAPS]
    grp = gf.encounter_groups(GBA, new)
    return ['%03x' % m for m in range(384) if rate[m] and m in ENT] + ['g%d' % k for k in new if k in grp and grp[k][0]]


def room(w):
    """the cells to be reached from here without stepping on a door or an event"""
    W = w.e.wram()
    _, x, y = w.pos()
    lev = lambda p: (2 if p & 0x10 else 1 if p & 0x20 else p & 3) if W[0x1CBA0] == 1 else p & 3
    p = w.props(W, x, y)[0]
    out, todo = {}, [(x, y, W[0x6D2] & 3 if p & 4 else lev(p))]
    while todo and len(out) < 400:
        x, y, z = todo.pop(0)
        if (x, y) in out:
            continue
        out[x, y] = z
        for dx, dy in walk.DIRS:
            n = x + dx, y + dy
            if not (0 <= n[0] < W[walk.EXT] and 0 <= n[1] < W[walk.EXT + 1]):
                continue
            p0, p1 = w.props(W, *n)
            if p0 & 7 and (p0 & 4 or p0 & z) and not p1 & 0x90:
                todo.append((*n, z if p0 & 4 else lev(p0)))
    return out


def met_on(a):
    """walks on map p until a fight of its own comes, and fights it -> (p, right?, what)"""
    p, doors = a, 15
    from play_lib import Player
    import contextlib
    import io
    last = ''
    for door in range(doors):
        rom = 'build/test/v3/pool/foot_%s.sfc' % p
        try:
            ev = event(p, door)
        except (IndexError, KeyError):
            return p, False, 'no way in'
        subprocess.run([sys.executable, '-I', 'test/patch_event.py', 'rom/ff4u.sfc', rom, 'e70be801fdbde714e710e711e712' + ev + 'ff'],
                       check=True, stdout=subprocess.DEVNULL)
        with contextlib.redirect_stdout(io.StringIO()):
            pl = Player('foot_' + p, rom, assist=False, battles=True)
            os.remove(rom)
            e, rnd = pl.e, random.Random(door)
            pl.checks = False
            for f in range(1700):
                if f in (900, 1100, 1300):
                    e.press('start' if f < 1300 else 'a', 3)
                e.run()
            pl.w.battler.heal_all = True
            walk.max_party(e)
            pl.w.battler.reset()
            W = e.wram()
            home, steps = (W[0x1700], W[0x1701], W[0x1702]), 0
            want = (3, int(ev[8:10], 16) >> 7, int(ev[2:4], 16))
            goal = None                                      # (every frame is looked at from the fight on)
            while steps < 260 and home == want:
                W = e.wram()
                if (W[0x1700], W[0x1701], W[0x1702]) != home:
                    last = 'left the map'
                    break
                if pl.fighting(W):
                    n, at = W[0x1800] | W[0x1801] << 8, (W[0x1706], W[0x1707])
                    e.poke(0x1803, bytes(1))
                    t, pl.checks = 0, True
                    while t < 9000 and (pl.fighting(W) or not W[0x6D5] or W[0x6B1]):
                        if not pl.w.battler.tick():
                            if t % 12 == 0:
                                e.press('a' if t % 120 else 'b', 2)
                            e.run(4)
                        t += 1
                        W = e.wram()
                    e.run(60)
                    W = e.wram()
                    good = W[0x1803] & 0x20 and (W[0x1706], W[0x1707]) == at and (W[0x1700], W[0x1701], W[0x1702]) == home and not pl.found
                    return p, bool(good), 'battle $%03x after %d steps, %s%s' % (
                        n, steps, 'won' if W[0x1803] & 0x20 else 'NOT WON ($%02x, %d)' % (W[0x1803], t), ' ' + str(list(pl.found.values())[:3]) if pl.found else '')
                if not W[0x6D5] or W[0x6B1]:
                    e.press('a', 2)
                    e.run(4)
                    steps += 0.1
                    continue
                here = pl.w.pos()[1:]
                if goal is None or here == goal:
                    cells = [c for c in room(pl.w) if c != here]
                    if not cells:
                        last = 'no room to walk at %d,%d' % here
                        break
                    goal = rnd.choice(cells)
                way = pl.w.bfs(*goal, (), True)
                if not way:
                    goal = None
                    steps += 1
                    continue
                d = walk.DIRS.get((way[0][0] - here[0], way[0][1] - here[1]))
                if not pl.w.step(d):
                    goal = None
                steps += 1
            else:
                last = 'no fight in %d steps' % steps if home == want else 'landed on %s' % (home,)
    return p, False, last


def every(part, jobs, only=()):
    from retro import pool
    i, n = (int(v) for v in part.split('/'))
    todo, bad = [p for p in with_fights() if not only or p in only][i - 1::n], []
    with pool(jobs) as ex:
        for p, good, what in ex.imap(met_on, todo):
            good = good or p in NOT_HERE
            print('%s %s: %s %s' % ('ok  ' if good else 'BAD ', p, what, NOT_HERE.get(p, '')), flush=True)
            bad += [] if good else [p]
    print('%d maps with random fights, wrong: %s -> %s' % (len(todo), bad, 'FAIL' if bad else 'ok'))
    return bool(bad)


if __name__ == '__main__':
    if A[:1] == ['every']:
        sys.exit(every(next((a for a in A if '/' in a), '1/1'), int(A[A.index('-j') + 1]) if '-j' in A else 1,
                       [a for a in A[1:] if len(a) > 2 and '/' not in a]))
    todo = A or list(PLACES) + ['%03x' % m for m in MAPS] + ['g%d' % k for k in NEW]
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
