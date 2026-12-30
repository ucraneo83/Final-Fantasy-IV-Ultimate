"""The Lunar Ruins' floors with something going on (gba_actors.FLOORS), each
from where the party arrives to the way down: the player of trial_story.py
speaks to everyone, steps on every trigger and fights through the menus.

  python3 test/v3/floor_story.py [map ..] [-j N] [--film N]
"""
import sys
sys.path.insert(0, 'test/v3')
from concurrent.futures import ProcessPoolExecutor  # noqa: E402
import trial_story as ts  # noqa: E402
import trial_cecil as tc  # noqa: E402
import gba_actors as ga  # noqa: E402
import gba_events as ev  # noqa: E402
import gba_field as gf  # noqa: E402
import gba_script as gs  # noqa: E402

START = {474: (11, 11, 0), 424: (7, 17, 0)}                       # (no way in of its own)
NO = {}
APART = (110, 111, 423, 420, 422)               # (hall.py, ruin_bottom.py)


def walk(r, to, shut):
    """There, not over the cells of shut -> whether he got there. Round whoever stands in the way (466's old man, beside
    the start: in two of the three orders the shortest way leads through him), if there is a way round"""
    for _ in range(160):
        full = {(int(p[1]), int(p[2])) for p in r.people()} - {to, r.w.pos()[1:]}
        way = r.w.bfs(*to, shut - {to} | full, False) or r.w.bfs(*to, shut - {to}, False)
        if not way:
            return way is not None
        here = r.w.pos()[1:]
        r.w.step({(0, 1): 'down', (0, -1): 'up', (1, 0): 'right', (-1, 0): 'left'}[way[0][0] - here[0], way[0][1] - here[1]])
        r.idle()
    return False


def numbers(r):
    """466: the ten tiles in the order the voice says (one of three)"""
    ops = gs.Script(tc.ROM.g, gs.map_script_id(tc.ROM.g, 466)).ops
    u16 = lambda b, i: b[i] | b[i + 1] << 8  # noqa: E731
    var = lambda n: u16(r.vm(), tc.V + 0x80 + 2 * n)  # noqa: E731
    starts = [u16(ops[p][1], 6) for p in sorted(ops) if ops[p][0] == 0x25 and u16(ops[p][1], 2) == 0x2F][:3]
    a = starts[var(0x2F)]
    b = min([q for q in starts if q > a] + [1 << 16])
    seen = []
    while var(0x30) != 8 and len(seen) < 12:
        n = var(0x30)                           # (each tile names the next)
        for p in sorted(ops):
            op, t, _ = ops[p]
            if a <= p < b and op == 0x67:
                q = u16(t, 4)
                while ops[q][0] != 0x25 or u16(ops[q][1], 2) != 0x30:
                    q = ops[q][2]
                if u16(ops[q][1], 4) == n:
                    walk(r, (t[0], t[1]), {tuple(ops[z][1][:2]) for z in ops if ops[z][0] == 0x67})
                    r.e.run(60)
                    r.idle()
                    seen.append(var(0x30))
                    any(r.w.step(d) for d in ('down', 'up', 'left', 'right'))
                    r.idle()
                    r.e.run(20)
                    break
    r.log('numbers', a, seen)


def toad(r):
    """481: the toad jumps off when he comes in sight; round the other way.
    It is caught (0x9EA) if beaten after its first turn and before its third"""
    ops = gs.Script(tc.ROM.g, gs.map_script_id(tc.ROM.g, 481)).ops
    sight = {0x9EB + i: {(t[0] + dx, t[1] + dy) for dx in range(t[2]) for dy in range(t[3])}
             for i, t in enumerate(ops[p][1] for p in sorted(ops) if ops[p][0] == 0x67)}
    fight = r.w.help_battle
    r.w.help_battle = lambda W: r.flag(0x9EA) and fight(W)
    for _ in range(60):
        q = r.find(0xEC)
        if q is None or r.flag(0x9EA):
            break
        stage = next(f for f in sight if r.flag(f))
        shut = sight[stage]
        for dx, dy, d in ((0, 1, 'up'), (1, 0, 'left'), (-1, 0, 'right'), (0, -1, 'down')):
            to = q[0] + dx, q[1] + dy
            if to not in shut and r.w.bfs(*to, shut, False) is not None:
                walk(r, to, shut)
                if r.find(0xEC) == q:
                    r.talk(d)
                    r.log('toad at', q, 'from', to, 'caught' if r.flag(0x9EA) else 'gone')
                break
        else:
            c = next((c for c in sorted(shut) if r.w.path(*c) is not None), None)
            r.log('toad', '%x' % stage, 'at', q, 'sent off at', c)
            if c:
                r.w.go(*c)
                r.idle()
                r.e.run(300)
                r.idle()
    r.w.help_battle = fight


def doors(r):
    """474: three times two doors, the old man's questions"""
    for n in range(12):
        if r.here() != 474:
            return
        r.meet(0x36)
        r.idle()
        x = (8, 14)[n & 1]
        r.w.go(x, 7)
        r.idle()
        r.w.step('up')
        r.e.run(200)
        r.idle()
        r.log('door', x, r.w.pos())


def touch(r, i, n=0):
    """Go for (the nth) person or thing i till a fight starts -> whether one did"""
    fights = r.fights
    for _ in range(40):
        q = r.find(i, n)
        if q is None:
            return False
        for dx, dy in ((0, 1), (1, 0), (-1, 0), (0, -1)):
            if r.fights > fights:
                return True
            to = q[0] + dx, q[1] + dy
            if r.w.path(*to) is not None:
                r.w.go(*to)
                r.idle()
                break
        r.e.run(16)
        r.idle()
    return r.fights > fights


def count(r):
    """r.fights: the battles so far"""
    r.fights, r.fighting, run = 0, False, r.e.run

    def watched(n=1):
        run(n)
        W = r.e.wram()
        now = not W[0x6D5] and bool(W[0x1800] | W[0x1801])
        r.fights += now and not r.fighting
        r.fighting = now
    r.e.run = watched


def dragon(r):
    """478: the dragon the old man warns of"""
    count(r)
    fight = r.w.help_battle

    def weak(W):                                # (its last blow, at 4060 HP, sets the flag)
        fight(W)
        if (W[0x1800] or W[0x1801]) and not r.flag(0x9DF) and (W[0x2287] or W[0x2288]):
            r.e.poke(0x2287, (4000).to_bytes(2, 'little'))
            for m in range(5):                  # (no blow of 4000: it answers one)
                r.e.poke(0x201B + 0x80 * m, b'\x01')
    r.w.help_battle = weak
    for _ in range(12):
        r.log('dragon', r.w.pos(), r.find(0xB1), r.w.go(32, 13))
        r.idle()
        if touch(r, 0xB1) and r.flag(0x9DF):
            break
    r.idle()
    r.w.help_battle = fight
    r.log('dragon', r.fights, 'beaten' if r.flag(0x9DF) else 'not beaten')
    assert r.flag(0x9DF)


def chests(r):
    """479: nine chests that bite, then a tenth; the last one keeps its word"""
    count(r)
    for n in range(60):
        if not any(p[0] == 0x80 for p in r.people()):
            break
        touch(r, 0x80)
        r.log('chest', n, r.w.pos(), [hex(f) for f in r.state() if f >= 0x9E1])
    r.log('the tenth', touch(r, 0xD7))
    r.idle()
    r.e.run(300)
    r.idle()
    assert r.flag(0x9F1)


def bombs(r):
    """483: patrols of bombs: one that touches him fights"""
    count(r)
    r.log('bomb', touch(r, 0xBB), r.fights)
    assert r.fights


DICE = (0, 17, 2)                               # (466: the throw's place in the table, for each of its orders)
SOLVE = {466: numbers, 474: doors, 478: dragon, 479: chests, 481: toad, 483: bombs}


def order(r):
    """466: which of its three orders this run has"""
    return r.vm()[tc.V + 0x80 + 2 * 0x2F]


def floor(k, every=0, dice=None):
    group = next(ks for ks in ga.FLOORS if k in ks)
    x, y, d = START.get(k) or gf.map_exits(tc.ROM, k)[0][0][1:4]
    who = 'floor%d' % k
    ts.WHO[who] = dict(sw={**ev.FIXED_FLAGS, **ga.MAPS[k].t.flags}, floor=group, beat=0x988, hub=-1, door=(0, 0),
                       at=(x, y, d >> 1 & 3), no=NO.get(k, ()), party='e70be801fdbde714e710e711e906', story=())
    notes = []
    live = '-v' in sys.argv
    ts.Story.log = lambda self, *a: (notes.append(' '.join(map(str, a))), live and print(*a, flush=True))
    ts.Story.dice = dice
    r = ts.Story(who, every, at=(k, x, y, d >> 1 & 3))
    if dice is not None:
        notes.append('order %d' % order(r))
    if k in SOLVE:
        SOLVE[k](r)
    ok = r.play(120)
    if every:
        r.film.flush()
    return k, ok, notes


def played(k, every=0, dice=None):
    try:
        return floor(k, every, dice)
    except AssertionError as e:
        return k, False, ['%s' % e.__traceback__.tb_next.tb_next.tb_frame.f_code.co_name + ' did not work out']


def main():
    args = sys.argv[1:]
    every = int(args.pop(args.index('--film') + 1)) if '--film' in args else 0
    jobs = int(args.pop(args.index('-j') + 1)) if '-j' in args else 4
    maps = [int(a) for a in args if a.isdigit()] or [ks[0] for ks in ga.FLOORS if ks[0] not in APART]
    bad, orders = 0, set()
    runs = [(k, d) for k in maps for d in (DICE if k == 466 else (None,))]
    with ProcessPoolExecutor(jobs) as p:
        for k, ok, notes in p.map(played, [k for k, _ in runs], [every] * len(runs), [d for _, d in runs]):
            orders |= {n for n in notes if n.startswith('order ')}
            print(k, 'ok' if ok else 'FAIL', len(notes), '' if ok else ' | '.join(notes[:8] + notes[-4:])[:900], flush=True)
            bad += not ok
    if 466 in maps and len(orders) != 3:
        print('BAD 466: only', sorted(orders))
        bad += 1
    print('-> ok (%d floors)' % len(maps) if not bad else '-> %d FAILED' % bad)


if __name__ == '__main__':
    main()
