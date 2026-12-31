"""The Hall of Prayers and the Cave of Trials as one comes to them, from the played
story (grotto_play.py's last state): on foot through Mysidia; four friends change
places with the party, as strong as they were when they left; the elder speaks as one
goes; the path on Mt. Ordeals, the lightning at the cave's door with its words to be
read; eight floors with every chest; the guardians step forward for their own friend
only and leave a weapon; the way out by the pad; and again with Palom. (Until
2026-12-29 the Hall's test began inside: nobody could get there in the played game.)
Run from the repo root: python3 -I test/v3/trials_play.py [rom [stage [last]]]
"""
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'test/v3')
sys.path.insert(0, 'tools')
import gba_field as gf  # noqa: E402
import walk  # noqa: E402
from play_lib import Player  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
FROM = sys.argv[2] if len(sys.argv) > 2 else 'grotto5'
LAST = sys.argv[3] if len(sys.argv) > 3 else None
p = Player('trials' if FROM == 'grotto5' else 'trials_' + FROM, ROM)
if not p.load(FROM):
    sys.exit('run test/v3/grotto_play.py first')
e = p.e
rom = gf.Rom(open('vanilla_gba/ff4a.gba', 'rb').read())
ID = {k: gf.FIRST_ID + i for i, (k, _) in enumerate(gf.NEW_MAPS)}        # Advance's map: ours, the same cells
HALL, PATH, FLOORS = ID[110], ID[423], range(424, 433)
NAMES = {5: 'Edward', 7: 'Yang', 8: 'Palom', 9: 'Porom', 14: 'Cid'}
GUARDS = {(12, 22): 5, (26, 22): 7, (10, 15): 8, (28, 15): 14, (19, 9): 9}


def party():
    return [e.wram()[0x1000 + 64 * k] & 31 for k in range(5)]


def spots():
    W = e.wram()
    w = W[0x1CBA2] or 32
    return {(i % w, i // w) for i in range(64 * w) if 0x80 <= W[0x14C00 + i] < 0xFF}


def beside(x, y):
    """(steps, direction, cell) from where x, y can be faced"""
    out = []
    for d, (dx, dy) in (('up', (0, 1)), ('down', (0, -1)), ('left', (1, 0)), ('right', (-1, 0))):
        c = (x + dx, y + dy)
        q = [] if c == p.w.pos()[1:] else p.w.path(*c)
        if q is not None:
            out.append((len(q), d, c))
    return min(out) if out else None


def face(x, y):
    b = beside(x, y)
    if b:
        for _ in range(6):
            if p.w.pos()[1:] == b[2]:
                break
            p.w.go(*b[2])
            p.idle(3000)
    return b


def swap(who, slot):
    """who waits in the Hall takes the slot's place"""
    for x, y in sorted(spots()):
        if y > 7 or (x, y) == (6, 3) or (x, y) not in spots():
            continue
        b = face(x, y)
        if not b:
            continue
        e.press(b[1], 2)
        e.run(12)
        e.press('a', 4)
        e.run(70)
        e.press('a', 4)
        e.run(170)
        W = e.wram()
        if W[0x1140] & 31 == who:
            top = W[0x1149] | W[0x114A] << 8
            p.need('%s is as strong as he was (%d HP at the most)' % (NAMES[who], top), top > 1000)
            O = W[0x480:0x4C0]
            p.need('his portrait is whole', [O[4 * k + 1] for k in range(16)] == [y for y in (0x10, 0x18, 0x20, 0x28) for _ in range(4)])
            for _ in range(slot):
                e.press('down', 4)
                e.run(20)
            e.press('a', 4)
            e.run(120)
        e.press('b', 4)
        e.run(300)
        p.idle(3000)
        if who in party():
            return
    p.note('hall', who, '%s is not to be had: %s' % (NAMES[who], party()))


def mysidia():
    if e.wram()[0x1704] != 5:
        p.aboard(5)
    p.enter(154, 199, 0x003)
    p.way((0x003, 16, 8), (0x016, 14, 0))
    p.go(0x088, [(11, 4)])
    p.idle(9000)


def away():
    """out of the Hall and the town, to Mt. Ordeals"""
    p.go(HALL, [(6, 13)])
    p.idle(20000)
    if p.w.pos()[0] == HALL:                                 # (the elder's word came first)
        p.go(HALL, [(6, 13)])
        p.idle(9000)
    p.way((0x088, 11, 19), (0x016, 14, 12), (0x003, 16, 31))
    p.aboard(5)
    p.fly(218, 199)
    p.world(218, 199)
    p.idle(20000)
    p.need('the path on Mt. Ordeals', p.w.pos()[0] == PATH)


def friends():
    for who, slot in ((14, 0), (5, 1), (7, 3), (9, 4)):
        swap(who, slot)
    walk.max_party(e)
    away()


def door():
    """up the path; the lightning goes on behind the words and leaves them to be read"""
    w = p.w.path(13, 11)
    for c in w[:-1]:
        p.w.go(*c)
    e.press('up', 30)
    seen, open_, shut = set(), 0, 0
    for f in range(900):
        W = e.wram()
        if W[0x6DF] == 8:
            open_ += 1
            if open_ == 40:                                  # (read, after its flash)
                e.press('a', 4)
        else:
            open_ = 0
        e.run()
        w_, h, px = e.rgb()
        c = tuple(px[3 * (w_ * 200 + 20):3 * (w_ * 200 + 20) + 3])
        if c[0] > 150:
            seen.add('yellow' if c[2] < 50 else 'grey')
            shut += 1
            if W[0x6DF] == 8 and open_ > 8 and tuple(px[3 * (w_ * 60 + 120):3 * (w_ * 60 + 120) + 3])[2] < 60:
                p.note('scene', 'words', 'the lightning hides the text')
        if p.w.pos()[0] == ID[424] and W[0x6D5] and not W[0x6B1] and f > 500:
            break
    p.need('the lightning, grey and yellow', seen == {'yellow', 'grey'})
    p.need('24 frames of it (%d)' % shut, 20 <= shut <= 28)
    p.idle(9000)


def chests(k):
    m, seen = gf.load_map(rom, k), set()
    for P in m['planes']:
        for y, row in enumerate(P):
            for x, v in enumerate(row):
                if not 0x20 <= v < 0x40 or v - 0x20 >= len(m['chests']):
                    continue
                t = m['chests'][v - 0x20]
                if not t['item'] and not t['gil'] or (x, y) in seen:      # (in both planes: one chest)
                    continue
                seen.add((x, y))
                b, got = beside(x, y), False
                for _ in range(4 if b else 0):               # (the place's name takes one A, a fight another)
                    p.room()
                    face(x, y)
                    a = bytes(e.wram()[0x1440:0x14A0])
                    p.talk(b[1], 9000)
                    now = bytes(e.wram()[0x1440:0x14A0])
                    new = {now[i] | (now[i + 1] & 0x80) << 1 for i in range(0, 96, 2) if now[i:i + 2] != a[i:i + 2]}
                    want = t['item'] + 0x10 if t['item'] >= 0xFC else t['item']
                    if want in new:
                        got = True
                        break
                print('floor %d, chest %d,%d: %03x %s' % (k - 424, x, y, t['item'], 'got' if got else 'NOT got: %s' % new if b else 'no way'), flush=True)
                if not got:
                    p.note('chest', (k, x, y), 'floor %d: the chest %d,%d' % (k - 424, x, y))


def down(loot):
    for k in FLOORS[:-1]:
        if p.w.pos()[0] != ID[k]:
            p.note('route', k, 'not on floor %d but at %s' % (k - 424, p.where()))
            return
        if loot:
            chests(k)
        cells = [c for c, r in gf.map_exits(rom, k)[1].items() if r[0] == k + 1]
        ways = sorted((len(w), c) for c in cells for w in [p.w.path(*c)] if w)
        if not ways:
            p.note('route', k, 'floor %d: no way down' % (k - 424))
            return
        p.go(ID[k], [ways[0][1]])
        p.idle(9000)


def guards():
    for c, who in GUARDS.items():
        if c not in spots():
            continue
        a, n = bytes(e.wram()[0x1440:0x14A0]), p.fights
        b = face(*c)
        p.talk(b[1], 60000)
        p.idle(60000)
        fought, new = p.fights - n, bytes(e.wram()[0x1440:0x14A0]) != a
        want = who in party()
        p.need('the guardian for %s %s' % (NAMES[who], 'fights and leaves a weapon' if want else 'waits for him'),
               (fought > 0, new, c not in spots()) == (want, want, want))


def out():
    b = p.w.path(20, 16)
    for c in b[:-1]:
        p.w.go(*c)
    e.press(walk.DIRS[(20 - p.w.pos()[1], 16 - p.w.pos()[2])], 10)
    e.run(70)
    e.press('up', 4)                                         # (the hand is on No)
    e.run(20)
    e.press('a', 4)
    e.run(60)
    p.idle(20000)
    p.need('out by the pad', p.w.pos()[0] == PATH)
    p.go(PATH, [(20, 32)])
    p.idle(9000)


def palom():
    mysidia()
    swap(8, 1)
    walk.max_party(e)
    away()
    p.go(PATH, [(13, 11)])
    p.idle(20000)


STAGES = [
    ('grotto5', mysidia, (3, HALL)),
    ('trials1', friends, (3, PATH)),
    ('trials2', door, (3, ID[424])),
    ('trials3', lambda: down(True), (3, ID[432])),
    ('trials4', guards, (3, ID[432])),
    ('trials5', out, (0, None)),
    ('trials6', palom, (3, ID[424])),
    ('trials7', lambda: down(False), (3, ID[432])),
    ('trials8', guards, (3, ID[432])),
    ('trials9', out, (0, None)),
]
if __name__ == '__main__':
    p.idle()
    sys.exit(p.stages(STAGES, 'trials10', FROM, LAST))
