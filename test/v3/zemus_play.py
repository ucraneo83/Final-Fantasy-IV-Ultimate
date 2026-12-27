"""The last dungeon: the moon's caves to the Crystal Palace, the Lunar
Subterrane floor by floor, Zemus, Zeromus (his shade, then the Crystal, his
sinking), the whole ending, the cleared game's save and that save loaded;
every frame checked
(test/v3/play_lib.py), and that each fight is the one its event names. Until
2026-12-24 his feet came back at the top of the screen as he sank, and after
"THE END" the screen stayed black (ending_scenes.py). Goes on from
giant_play.py's last state (same ROM), or from a later stage's.
Run from the repo root: python3 -I test/v3/zemus_play.py [rom [stage [last]]]
"""
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'test/v3')
import numpy as np  # noqa: E402
from play_lib import Player  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
FROM = sys.argv[2] if len(sys.argv) > 2 else 'zemus'
LAST = sys.argv[3] if len(sys.argv) > 3 else None
p = Player('zemus' if FROM == 'zemus' else 'zemus_' + FROM, ROM)
if not p.load(FROM):
    sys.exit('run test/v3/giant_play.py first')
e = p.e
CRYSTAL = 0xC8


def people():
    W = e.wram()
    w = W[0x1CBA2] or 32
    return [(i % w, i // w) for i in range(64 * w) if 0x80 <= W[0x14C00 + i] < 0xFF]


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


def palace():
    p.world(18, 20)
    p.idle(3000)
    down((0x163, 19, 4))
    p.world(41, 24)
    p.idle(3000)
    down((0x164, 9, 26))
    p.world(28, 25)
    p.idle(3000)
    down((0x160, 16, 5), (0x161, 16, 16))


def crystal():
    """Cecil's turn: Items, the Crystal, on Zeromus"""
    W = e.wram()
    if not any(W[0x1440 + 2 * k] == CRYSTAL for k in range(48)):
        p.note('route', 'crystal', 'no Crystal in the bag')
        return
    i = [W[0x1440 + 2 * k] for k in range(48)].index(CRYSTAL)
    p.checks = False                                         # (the item list is not the battle's screen)
    for k in range(5):                                       # (the cursor may be anywhere)
        if e.wram()[0x60] == 3:
            break
        e.press('down', 3)
        e.run(30)
    e.press('a', 3)
    e.run(30)
    for k in range(60):                                      # ($63: the list's cursor; a press as the
        W = e.wram()                                         # list still opens is lost)
        if W[0x1823] != 5 or W[0x63] == i:
            break
        e.press(('down' if W[0x63] // 2 < i // 2 else 'up') if W[0x63] // 2 != i // 2 else
                'right' if W[0x63] < i else 'left', 3)
        e.run(30)
    for k in range(3):
        e.press('a', 3)
        e.run(30)
    p.checks, p.calm = True, 0


def zeromus():
    """the three fights; the Crystal once Zeromus's shade is there"""
    seen, used, true, wrap, check, tick = [], [], [], [], p.check, p.w.battler.tick
    p.w.assist = False

    def late():
        check()
        if p.n % 8:
            return
        W = e.wram()
        f = W[0x1800] | W[0x1801] << 8
        if not p.fighting(W):
            if true:                                         # (over: help_battle would write
                p.w.assist = False                           # into the ending's own ram)
            return
        if f not in seen:
            seen.append(f)
            print('fight $%03x' % f, 'frame', p.n, flush=True)
            late.since = p.n
        if f == 0x1B7 and used and not true and any(W[0x2307:0x2309]):   # the second monster
            true.append(p.n)
            print('the true form', 'frame', p.n, flush=True)
        p.w.assist = f != 0x1B7 and p.n > late.since + 2400 or bool(true) and p.n > true[0] + 1500
        if used and p.w.battler and W[0xF409] == 0xFF and p.n % 64 == 0:   # he sinks: red at the top?
            w, h, d = e.rgb()
            a = np.frombuffer(bytes(d), np.uint8).reshape(h, w, 3)[:5, :190].astype(int)
            wrap.append(int(((a[..., 0] > 110) & (a[..., 1:].max(-1) < 70)).sum()))

    def turn():
        W = e.wram()
        slot = W[0x1822]
        if (W[0x1800] | W[0x1801] << 8) == 0x1B7 and not true and len(used) < 6 and p.w.battler.active(W) and \
                W[0x1823] == 1 and W[0x1000 + 64 * slot] & 0x3F == CECIL:
            crystal()
            used.append(p.n)
            print('the Crystal', 'frame', p.n, flush=True)
            return True
        if W[0x1823] == 5:                                   # (still in the item list: out of it)
            e.press('b', 3)
            e.run(30)
            return True
        return tick()
    CECIL = next(c for c in (W0 & 0x3F for W0 in e.wram()[0x1000:0x1140:64]) if c in (1, 9, 11))
    p.check, p.w.battler.tick = late, turn
    p.go(0x172, [(15, 15)])
    for _ in range(600):                                     # all the way to the cleared game, loaded
        p.idle(300)
        if e.wram()[0x128C] & 1 and e.wram()[0x1700] == 2:
            break
    p.check, p.w.battler.tick, p.w.assist = check, tick, True
    print('fights', ['$%03x' % f for f in seen], 'crystal', used, 'sinking looks', len(wrap), max(wrap or [0]))
    if seen != [0x1B3, 0x1B4, 0x1B7]:
        p.note('route', 'fights', 'the fights were %s' % ['$%03x' % f for f in seen])
    if not true:
        p.note('route', 'crystal', 'the Crystal did not bring out his true form')
    if len(wrap) < 30 or sum(8 < x < 200 for x in wrap) > 3:   # (a red flash fills more, and is short)
        p.note('picture', 'sinking', 'his feet at the top: %s' % wrap)


def after():
    W = e.wram()
    if not W[0x1280 + 0x60 // 8] & 1 or W[0x128A] & 0x40 or W[0x06D3]:
        p.note('route', 'cleared', 'the cleared game: switches %02x %02x, hidden %d' %
               (W[0x128C], W[0x128A], W[0x06D3]))
    # the presses went on: the doors, YES, the first save (empty), the title, Load
    # Game (clear_save.py has all that in detail): that save, loaded
    s = e.sram()
    if s[0x7FE:0x800] != b'\xe4\x1b' or not s[0x28C] & 1 or (s[0x700], s[0x706], s[0x707]) != (2, 28, 26):
        p.note('route', 'clear save', 'the cleared game was not saved')
    if (s[0x724], s[0x727]) != (1, 2):
        p.note('route', 'whale', 'the Lunar Whale is not on the moon: %s' % s[0x724:0x728].hex())
    if (W[0x1700], W[0x1706], W[0x1707]) != (2, 28, 26):
        p.note('route', 'loaded', 'the cleared game is at %s' % p.where())
    p.world(28, 28)                                          # about, and into the palace
    p.world(28, 25)
    p.idle(3000)


# stage: what to do from there, then (world, map or None) it must end in
STAGES = [
    ('zemus', palace, (3, 0x167)),
    ('zemus1', lambda: down((0x167, 16, 24), (0x168, 15, 4), (0x169, 16, 15), (0x16A, 25, 24), (0x174, 6, 13),
                            (0x16A, 16, 31)), (3, 0x16B)),
    ('zemus2', lambda: down((0x16B, 11, 13), (0x175, 22, 7), (0x16B, 14, 20), (0x176, 6, 3), (0x16B, 20, 31),
                            (0x16C, 22, 21), (0x179, 10, 4)), (3, 0x16D)),
    ('zemus3', lambda: down((0x16D, 17, 7), (0x16E, 17, 19), (0x16F, 22, 23), (0x170, 23, 24), (0x171, 6, 20)),
     (3, 0x172)),
    ('zemus4', zeromus, (2, None)),
    ('zemus5', after, (3, 0x160)),
]
names = [s[0] for s in STAGES] + ['cleared']
p.idle()
try:
    for k in range(names.index(FROM), len(STAGES)):
        tag, act, (world, m) = STAGES[k]
        act()
        W = e.wram()
        print('%s done: %s, frame %d' % (tag, p.where(), p.n), flush=True)
        if W[0x1700] != world or (m is not None and p.w.pos()[0] != m):
            p.note('route', tag, 'stage %s ended elsewhere' % tag)
            break
        p.save(names[k + 1])
        if tag == LAST:
            break
finally:
    p.flush()
p.done()
