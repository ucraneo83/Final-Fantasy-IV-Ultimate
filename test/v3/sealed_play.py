"""Giott's necklace, Cid and the Falcon, over the lava to the Sealed Cave: its
seal, trap doors, ropes, the crystal, the Demon Wall (its own moves for a while
before the test helps), all the way back out on foot, Kain; then the drill and
the surface; every frame checked (test/v3/play_lib.py). Until 2026-12-23 the
crystal room and the room before it led to each other for ever: no way out but
Teleport. Goes on from upper_play.py's last state (same ROM), or from a later
stage's.
Run from the repo root: python3 -I test/v3/sealed_play.py [rom [stage [last]]]
"""
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'test/v3')
import walk  # noqa: E402
from play_lib import Player  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
FROM = sys.argv[2] if len(sys.argv) > 2 else 'falcon'
LAST = sys.argv[3] if len(sys.argv) > 3 else None
p = Player('sealed' if FROM == 'falcon' else 'sealed_' + FROM, ROM)
if not p.load(FROM):
    sys.exit('run test/v3/upper_play.py first')
e = p.e


def party():
    W = e.wram()
    return [W[0x1000 + 64 * k] & 0x3F for k in range(5)]


def people():
    W = e.wram()
    w = W[0x1CBA2] or 32
    return [(i % w, i // w) for i in range(64 * w) if 0x80 <= W[0x14C00 + i] < 0xFF]


NECKLACE = 0xF3


def down(*way):
    """through these cells; a door that is a monster first"""
    for m, x, y in way:
        if p.w.pos()[0] != m:
            p.note('route', 'down%x' % m, 'not on $%03x' % m)
            return
        for _ in range(4):                                   # (a random battle may take one A)
            if p.w.pos()[0] == m and (x, y) in people():
                p.go(m, [(x, y + 1)])
                p.talk('up', 30000)
        p.go(m, [(x, y)])
        p.idle(9000)


def back(*way):
    """out the way one came: the cell that leads to the map before (flag $10)
    nearest to x, y; then on that map"""
    for m, x, y, to in way:
        W = e.wram()
        out = [(abs(a - x) + abs(b - y), a, b) for b in range(33) for a in range(W[0x1CBA2] or 32)
               if W[walk.LAYOUT + b * 256 + a] and
               W[walk.PROP + 2 * W[walk.LAYOUT + b * 256 + a] + 1] & 0x10 and p.w.path(a, b)]
        if p.w.pos()[0] != m or not out:
            p.note('route', 'back%x' % m, 'no way back from $%03x' % m)
            return
        p.go(m, [min(out)[1:]])
        p.idle(60000)
        if p.w.pos()[0] != to and to is not None:
            p.note('route', 'back%x' % m, '$%03x leads back to $%03x, not $%03x' % (m, p.w.pos()[0], to))
            return


def giott():
    p.fly(100, 82)
    p.world(100, 82)
    p.idle(9000)
    down((0x107, 15, 19), (0x108, 11, 1), (0x109, 10, 6))
    p.talk('up', 30000)


def cid():
    down((0x109, 10, 15), (0x108, 1, 6), (0x111, 16, 3), (0x10A, 6, 7), (0x112, 5, 5))
    p.idle(60000)
    if not e.wram()[0x1287] & 2:
        p.note('route', 'cid', 'the Falcon cannot cross the lava')


def castle_out():
    down((0x112, 9, 10), (0x10A, 1, 8), (0x111, 16, 12), (0x108, 11, 15), (0x107, 15, 31))
    p.idle(3000)
    p.aboard(5)


def seal():
    castle_out()
    p.fly(46, 109)
    p.world(46, 109)
    p.idle(9000)
    p.go(0x144, [(4, 3)])
    e.press('up', 2)
    e.run(12)
    e.press('a', 4)                                          # the writing on the door
    e.run(70)
    e.press('a', 4)                                          # the item window
    e.run(90)
    W = e.wram()
    i = [W[0x712 + 2 * k] for k in range(48)].index(NECKLACE)
    for b in ['right'] * (i % 2) + ['down'] * (i // 2):
        e.press(b, 4)
        e.run(14)
    e.press('a', 4)
    e.run(60)
    p.idle(30000)
    p.go(0x144, [(4, 2)])


def doors():
    down((0x14A, 26, 9), (0x14A, 25, 22))
    back((0x14B, 9, 14, 0x14A))
    down((0x14A, 9, 15), (0x14A, 8, 7), (0x14C, 14, 13))


def crystal():
    """the Demon Wall wins against the test's plain attacks: 2000 frames of its
    moves, then the help"""
    down((0x152, 16, 8), (0x152, 7, 21), (0x156, 6, 18), (0x155, 15, 11), (0x157, 15, 3))
    p.go(0x159, [(9, 8)])
    p.talk('up', 20000)
    back((0x159, 9, 20, 0x157))
    p.w.assist, n0, check = False, p.n, p.check

    def late():
        check()
        p.w.assist = p.w.assist or p.n > n0 + 2700
    p.check = late
    p.go(0x157, [(15, 6)])
    p.idle(60000)
    p.check, p.w.assist = check, True


def out():
    back((0x157, 15, 21, 0x155), (0x155, 15, 3, 0x156), (0x156, 6, 3, 0x152))
    p.go(0x152, [(16, 28)])
    p.idle(9000)
    back((0x152, 4, 6, 0x153), (0x153, 7, 3, 0x151), (0x151, 11, 13, 0x14D), (0x14D, 20, 20, 0x14C),
         (0x14C, 5, 14, 0x14A))
    for c in ((9, 9), (26, 15)):                             # up the ropes
        p.go(0x14A, [c])
        p.idle(9000)
    back((0x14A, 24, 0, 0x144))
    if 0 in party():
        p.note('route', 'kain', 'Kain left too early')
    back((0x144, 4, 11, None))
    if 16 in party() and 11 in party() and 0 not in party():
        p.note('route', 'kain', 'Kain has not left')


def drill():
    p.aboard(5)
    p.fly(100, 82)
    p.world(100, 82)
    p.idle(9000)
    down((0x107, 15, 19), (0x108, 11, 1), (0x109, 10, 6))
    p.talk('up', 30000)                                      # Cid, the drill, the ward
    p.idle(60000)


def surface():
    castle_out()
    p.over(113, 16)
    e.press('a', 4)
    e.run(30)
    p.idle(20000)
    e.run(400)


# stage: what to do from there, then (world, map or None) it must end in
STAGES = [
    ('falcon', giott, (3, 0x109)),
    ('sealed1', cid, (3, 0x112)),
    ('sealed2', seal, (3, 0x14A)),
    ('sealed3', doors, (3, 0x14D)),
    ('sealed4', lambda: down((0x14D, 4, 26), (0x151, 2, 14), (0x153, 6, 13)), (3, 0x152)),
    ('sealed5', crystal, (3, 0x157)),
    ('sealed6', out, (1, None)),
    ('sealed7', drill, (3, 0x112)),
    ('sealed8', surface, (0, None)),
]
names = [s[0] for s in STAGES] + ['surface']
p.idle()
try:
    for k in range(names.index(FROM), len(STAGES)):
        tag, act, (world, m) = STAGES[k]
        act()
        W = e.wram()
        print('%s done: %s, party %s, frame %d' % (tag, p.where(), party(), p.n), flush=True)
        if W[0x1700] != world or (m is not None and p.w.pos()[0] != m):
            p.note('route', tag, 'stage %s ended elsewhere' % tag)
            break
        p.save(names[k + 1])
        if tag == LAST:
            break
finally:
    p.flush()
p.done()
