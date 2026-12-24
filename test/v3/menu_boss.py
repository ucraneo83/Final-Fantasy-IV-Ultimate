"""A long item list, then a boss: the fight must be the event's. Until
2026-12-24 the menu's text tiles ($7fc000 on) went over FLD_B10 ($7fca8c), the
"battle 512 + n" flag of the new dungeons' events: after a menu with some 170
tiles of text (a full inventory, a treasure list) the next boss was another
one. The four Lords of the Giant ($0DC) were Lunar Asura.
Run from the repo root: python3 -I test/v3/menu_boss.py [rom]
"""
import os
import subprocess
import sys
sys.path.insert(0, 'test')
from retro import Retro, CORES  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
T = 'build/test/v3/menu_boss%d.sfc' % os.getpid()
VARS = {'FLD_ID8': 0x1CA88, 'FLD_T': 0x1CA8A, 'FLD_T + 1': 0x1CA8B, 'FLD_B10': 0x1CA8C}
subprocess.run(['python3', '-I', 'test/patch_event.py', ROM, T, 'febc0f1100ff'], check=True, stdout=subprocess.DEVNULL)
e = Retro(CORES['.sfc'], T, 'build/test/v3')
os.remove(T)
for f in range(1700):
    if f in (900, 1100):
        e.press('start')
    elif f == 1300:
        e.press('a')
    e.run()
bad = 0


def ok(c, what):
    global bad
    bad += not c
    print('ok  ' if c else 'BAD ', what)


items = [i for i in range(1, 0xE8) if i not in (0x3F, 0x60, 0x61, 0xB0)][::4][:48]
e.poke(0x1440, bytes(v for i in items for v in (i, 9)))
W = e.wram()
ok((W[0x1702], W[0x1706], W[0x1707]) == (0xBC, 15, 17), 'on the stair of the Giant, %d, %d' % (W[0x1706], W[0x1707]))
seen = 0
e.press('x', 4)
e.run(160)
e.press('a', 4)                                              # Items
e.run(120)
for k in range(24):                                          # down the list
    e.press('down', 4)
    e.run(12)
    seen = max(seen, sum(bytes(e.wram()[0x1C000 + 16 * t:0x1C010 + 16 * t]) != bytes(16) for t in range(512)))
for k in range(3):
    e.press('b', 4)
    e.run(90)
W = e.wram()
ok(seen > 0xA8C // 16, 'the list has %d tiles of text' % seen)
left = {n: W[a] for n, a in VARS.items() if W[a]}
ok(not left, 'after the menu the field\'s bytes are clear: %s' % left)
fight = None
for f in range(9000):
    if W[0x1707] > 15 and f < 600:
        e.press('up', 2)
    elif f % 30 == 0:
        e.press('a', 3)
    e.run()
    W = e.wram()
    if W[0x1800] == 0xDC:                                    # its bank comes with the battle
        e.run(240)
        W = e.wram()
        fight = W[0x1800] | W[0x1801] << 8
        break
ok(fight == 0x0DC, 'the fight is %s' % (None if fight is None else '$%03x' % fight))
print('menu_boss:', 'all ok' if not bad else '%d BAD' % bad)
sys.exit(bool(bad))
