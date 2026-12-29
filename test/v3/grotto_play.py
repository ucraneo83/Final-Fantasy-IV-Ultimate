"""The tail collector and the sword: the hovercraft carried by the Enterprise to
the shoals of the Adamant Grotto, the Rat Tail for the Adamantite; Odin under
Baron Castle; Kokkol the smith and Excalibur; every frame checked
(test/v3/play_lib.py). Goes on from feymarch_play.py's last state (aboard the
Falcon).
Run from the repo root: python3 -I test/v3/grotto_play.py [rom [stage [last]]]
"""
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'test/v3')
from play_lib import Player  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
FROM = sys.argv[2] if len(sys.argv) > 2 else 'fey6'
LAST = sys.argv[3] if len(sys.argv) > 3 else None
p = Player('grotto' if FROM == 'fey6' else 'grotto_' + FROM, ROM)
if not p.load(FROM):
    sys.exit('run test/v3/feymarch_play.py first')
e = p.e
TAIL, ADAMANT, EXCALIBUR = 0xF6, 0xF7, 0x1B


def drop(gx, gy):
    """where the Enterprise can set the hovercraft down, to go on to gx, gy"""
    W = e.wram()
    P, mask = p.props(W[0x1700]), p.mask()
    Q = p.maps[W[0x1700], 1]
    todo, seen, out = [(gx, gy)], {(gx, gy)}, []
    foot = {(gx, gy)}
    for c in todo:                                           # on foot from there
        for dx, dy in ((0, 1), (1, 0), (0, -1), (-1, 0)):
            n = ((c[0] + dx) & mask, (c[1] + dy) & mask)
            if n not in foot and P[n[1]][n[0]] & P[c[1]][c[0]] & 0x41:
                foot.add(n)
                todo.append(n)
    todo = [c for c in foot if P[c[1]][c[0]] & 0x11 == 0x11]
    seen = set(todo)
    for c in todo:                                           # and where the hovercraft goes from there
        if P[c[1]][c[0]] & 1 and Q[c[1]][c[0]] & 0x10:
            out.append(c)
        for dx, dy in ((0, 1), (1, 0), (0, -1), (-1, 0)):
            n = ((c[0] + dx) & mask, (c[1] + dy) & mask)
            if n not in seen and P[n[1]][n[0]] & 0x10:
                seen.add(n)
                todo.append(n)
    print('set down at', out[:12], 'of', len(out), flush=True)
    return min(out, key=lambda c: abs(c[0] - gx) + abs(c[1] - gy)) if out else None


def carry():
    p.hole(False)
    W = e.wram()
    p.fly(W[0x171D], W[0x171E])
    p.aboard(4)
    W = e.wram()
    p.over(W[0x1719], W[0x171A])
    e.press('a', 4)
    e.run(300)
    p.need('the hovercraft on the hook', e.wram()[0x6D0])
    c = drop(219, 136)
    p.over(*c)
    e.press('a', 4)
    e.run(300)
    W = e.wram()
    p.need('the hovercraft set down', not W[0x6D0] and (W[0x1719], W[0x171A]) == c)
    p.fly(*c)


def grotto():
    p.aboard(3)
    p.hover(219, 136)
    p.world(219, 136)
    p.go(0xA0, [(7, 13)])
    p.hand('up', TAIL)
    p.need('the Adamantite for the Rat Tail', p.bag().get(ADAMANT) and not p.bag().get(TAIL))
    p.leave(0xA0)
    p.board()
    W = e.wram()
    p.hover(W[0x171D], W[0x171E])
    p.aboard(4)


def odin():
    p.enter(102, 157, 0x24)
    for c in ((14, 29), (14, 18)):                           # the gate's switch, then the inner door's
        p.go(0x24, [c])
        p.talk('up', 9000)
    p.way((0x24, 15, 15), (0x2A, 16, 10), (0x24, 28, 14), (0x2E, 18, 12), (0x24, 25, 9))
    p.chests()
    p.way((0x35, 1, 5))
    p.chests()
    p.way((0x38, 24, 5))
    a = p.summons()
    p.need('a fight with Odin', p.duel(lambda: p.go(0x39, [(8, 7)]), 1200))
    p.need('Rydia calls Odin', p.summons() != a)
    for m in (0x39, 0x38, 0x35):
        p.leave(m)
        p.idle(3000)
        if m == 0x38:
            p.chests(skip=((3, 3), (2, 4), (8, 4)))          # (the one over the doorway)
    p.way((0x24, 28, 18), (0x2E, 18, 2), (0x24, 19, 13), (0x2A, 8, 15))
    for c in ((15, 26), (15, 31)):                           # (the gate opens to who comes from inside)
        p.go(0x24, [c])
        p.idle(9000)
    p.aboard(4)


def smith():
    W = e.wram()
    p.fly(W[0x1721], W[0x1722])
    p.aboard(5)
    p.hole(True)
    p.enter(104, 123, 0x100)
    p.way((0x100, 6, 6))
    p.chests()
    p.way((0x102, 14, 5))
    p.chests()
    p.go(0x103, [(2, 5)])                                    # Kokkol: the ore from the item window, and he starts
    p.hand('left', ADAMANT)
    p.need('Kokkol has the Adamantite', not p.bag().get(ADAMANT))
    for m in (0x103, 0x102, 0x100):
        p.leave(m)
        p.idle(3000)


def sword():
    p.world(104, 124)
    p.world(104, 123)
    p.idle(3000)
    p.way((0x100, 6, 6))
    for k in range(5):
        p.meet(0x102, (k,))
    p.w.shops = True                                         # (his shop is open: a look, and out with B)
    p.go(0x102, [(11, 8)])
    p.talk('right', 2400)
    p.w.shops = False
    if not p.bag().get(EXCALIBUR):
        p.way((0x102, 14, 5))
        p.meet(0x103, (0,))
        p.leave(0x103)
    p.need('Excalibur', p.bag().get(EXCALIBUR))
    for m in (0x102, 0x100):
        p.leave(m)
        p.idle(3000)
    p.aboard(5)
    p.hole(False)


STAGES = [
    ('fey6', carry, (0, None)),
    ('grotto1', grotto, (0, None)),
    ('grotto2', odin, (0, None)),
    ('grotto3', smith, (1, None)),
    ('grotto4', sword, (0, None)),
]
p.idle()
sys.exit(p.stages(STAGES, 'grotto5', FROM, LAST))
