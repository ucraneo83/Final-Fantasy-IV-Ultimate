"""The last dungeon's side rooms: every chest of it, those with a guard, and the
four weapons that somebody watches over; every frame checked
(test/v3/play_lib.py). Goes on from zemus_play.py's state in the first room.
Run from the repo root: python3 -I test/v3/depths_play.py [rom [stage [last]]]
"""
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'test/v3')
from play_lib import Player  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
FROM = sys.argv[2] if len(sys.argv) > 2 else 'zemus1'
LAST = sys.argv[3] if len(sys.argv) > 3 else None
p = Player('depths' if FROM == 'zemus1' else 'depths_' + FROM, ROM)
if not p.load(FROM):
    sys.exit('run test/v3/zemus_play.py first')
CAVE = (0x167, 0x168, 0x169, 0x16A, 0x173, 0x174, 0x17E, 0x16B, 0x175, 0x176, 0x177, 0x178,
        0x16C, 0x179, 0x16D, 0x17A, 0x17B, 0x17C)            # (a stair of $16C leads up to $16B's far side)
CORE = (0x16E, 0x16F, 0x170, 0x171)


def altar(m):
    def act():
        old = p.bag()
        there = []
        fights = p.duel(lambda: there.append(p.meet(m, (0,), 4)), 1200)
        for _ in range(3):                                   # (a fight on the way to it is not the guard's)
            if not there[-1] and not fights or {k for k, v in p.bag().items() if v > old.get(k, 0)}:
                break
            fights += p.duel(lambda: there.append(p.meet(m, (0,), 8)), 1200)
        if not there[0] and not fights:                      # (no way to it from this side)
            return False
        now = p.bag()
        got = {k: v for k, v in now.items() if v > old.get(k, 0)}
        print('the altar of $%03x: fights %s, got %s' % (m, fights, ['%02x' % k for k in got]), flush=True)
        p.need('the weapon of $%03x' % m, fights and got)
        return True
    return act


def up_again(m, before, door):
    """back up to the floor before and down again (a wall until 2026-12-28)"""
    p.leave(m)
    ok = p.w.pos()[0] == before
    p.need('the way back up from $%03x' % m, ok)
    if ok:
        p.go(before, [(door[0], door[1] + 1), (door[0], door[1] - 1)] if p.w.pos()[1:] == door else [door])
        if p.w.pos()[0] == before:
            p.go(before, [door])
        p.need('down to $%03x again' % m, p.w.pos()[0] == m)
    return True


def floors(only, end):
    visit = {m: altar(m) for m in (0x169, 0x16B, 0x16E, 0x17A) if m in only}
    if 0x16F in only:
        visit[0x16F] = lambda: up_again(0x16F, 0x16E, (17, 19))

    def act():
        p.tried = {0}                                        # (kept from the first walk to the second)
        if end == 0x16E:                                     # first without the way on
            p.explore(only, None, off=((0x16C, 22, 21), (0x16C, 20, 0)), visit=visit)
        for c in p.explore(only, end, visit=visit):
            if c != (0x16E, 23, 19):                         # (behind a wall, on the SNES's own map too)
                p.note('chest', c, 'no way to the chest %03x %d,%d' % c)
        if end == 0x16E and p.w.pos()[0] == end:
            up_again(0x16E, 0x16D, (17, 7))
        for m in visit:
            p.note('quest', m, 'never at the altar of $%03x' % m)
    return act


STAGES = [
    ('zemus1', floors(CAVE, 0x16E), (3, 0x16E)),
    ('depths1', floors(CORE, 0x172), (3, 0x172)),
]
p.idle()
sys.exit(p.stages(STAGES, 'depths2', FROM, LAST))
