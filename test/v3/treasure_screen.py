"""Advance's treasure screen (menu/treas9.asm): a chest of the old waterway opened with a full bag.
"Found treasure." goes on with A; an item of the bag and the one found change places; Take all takes
what has room and nothing else, the hand goes to End; End asks (NO first, B is NO), YES leaves with
the bag as it is; a key item cannot be left; an item from $100 up keeps its ninth bit.

  python3 test/v3/treasure_screen.py [--shots]
"""
import subprocess
import sys
sys.path.insert(0, 'test')
from retro import Retro, CORES  # noqa: E402

BAG, GOT, MODE, SEL, SLOT = 0x1440, 0xFF28, 0x1B7C, 0x1B7D, 0x1B7E
ROM = 'build/test/v3/pool/treas9.sfc'
subprocess.run([sys.executable, '-I', 'test/patch_event.py', 'rom/ff4u.sfc', ROM, 'fe0f170800ff'], check=True)
bad = 0


def ok(c, t):
    global bad
    bad += not c
    print('ok  ' if c else 'BAD ', t, flush=True)


def play():
    """to the screen, the bag full"""
    global e
    e = Retro(CORES['.sfc'], ROM, 'build/test/v3')
    for f in range(1760):
        if f in (900, 1100, 1300):
            e.press('start' if f < 1300 else 'a')
        e.run()
    e.poke(BAG, bytes(b for v in range(1, 49) for b in (v, 1)))
    keys('up a a')
    e.run(60)


def keys(s):
    for k in s.split():
        e.press(k, 3)
        e.run(40)


def pairs(a, n):
    w = e.wram()
    return [tuple(w[a + 2 * i:a + 2 * i + 2]) for i in range(n)]


def shot(n):
    if '--shots' in sys.argv:
        e.frame_png('build/test/v3/treas9_%s.png' % n)


play()
found = pairs(GOT, 8)
ring = found[0]
ok(ring[0] and not any(any(p) for p in found[1:]) and e.wram()[MODE] == 0, 'found: item $%02x, a message' % ring[0])
shot('found')
keys('a')
ok(e.wram()[MODE] == 1, 'A: Take all / End')
keys('a')
ok(pairs(GOT, 8) == found and e.wram()[SEL] == 1, 'Take all without room: nothing, the hand at End')
keys('a')
ok(e.wram()[MODE] == 4, 'End: it asks')
shot('ask')
keys('a')
ok(e.wram()[MODE] == 1, 'NO')
keys('a b')
ok(e.wram()[MODE] == 1, 'B: NO')
keys('left down a right down a')
bag = pairs(BAG, 48)
ok(bag[3] == ring and pairs(GOT, 8)[0] == (4, 1) and e.wram()[MODE] == 2, 'found <-> the bag\'s fourth')
keys('right a down')
keys('a')                                       # an item to an empty place
ok(pairs(BAG, 48)[5] == (0, 0) and pairs(GOT, 8)[1] == (6, 1), 'an item of the bag to an empty place')
shot('trade')
keys('b a')
ok(pairs(BAG, 48)[5] == (4, 1) and pairs(GOT, 8)[:2] == [(0, 0), (6, 1)], 'Take all: one place, the first one')
bag = pairs(BAG, 48)
keys('a up a')
e.run(120)
ok(pairs(BAG, 48) == bag and e.wram()[0x1700] == 3, 'End, YES: the field, the bag as it was')
e.press('down', 20)
e.run(20)
ok(e.lib and e.rgb()[0] == 256, '.. it goes on')

play()
keys('a')
e.poke(GOT, bytes([0xEE, 1, 0x11, 0x81]))
keys('right a')
ok(e.wram()[MODE] == 5, 'a key item left: a message')
shot('key')
keys('a down a')
ok(e.wram()[MODE] == 3, '.. and back')
keys('a')
ok(pairs(BAG, 2)[0] == (0xEE, 1) and pairs(GOT, 1)[0] == (1, 1), 'the key item to the bag')
keys('a a')
ok(pairs(BAG, 2)[0] == (0xEE, 1) and e.wram()[MODE] == 3, 'it stays in the bag')
keys('b right a right a')
ok((0x11, 0x81) in pairs(BAG, 48), 'item $111 to the bag, whole')
print('-> ' + ('%d BAD' % bad if bad else 'ok'))
