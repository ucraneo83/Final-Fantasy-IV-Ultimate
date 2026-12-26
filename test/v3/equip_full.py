"""The Equipment screen with a full bag, as on Advance: Best Equip. says "Please equip manually.",
Remove "Inventory is full."; a button goes on, nothing changed; in a bag with room neither comes.

  python3 test/v3/equip_full.py [--shots]
"""
import subprocess
import sys
sys.path.insert(0, 'test')
from retro import Retro, CORES  # noqa: E402

ROM = 'build/test/v3/pool/equip_full.sfc'
subprocess.run([sys.executable, '-I', 'test/patch_event.py', 'rom/ff4u.sfc', ROM, 'fe2a080a00ff'], check=True)
e = Retro(CORES['.sfc'], ROM, 'build/test/v3')
for f in range(1760):
    if f in (900, 1100, 1300):
        e.press('start' if f < 1300 else 'a')
    e.run()
bad = 0


def ok(c, t):
    global bad
    bad += not c
    print('ok  ' if c else 'BAD ', t, flush=True)


def keys(s, w=40):
    for k in s.split():
        e.press(k, 3)
        e.run(w)


def worn():
    return bytes(e.wram()[0x1030:0x1037])


def window():
    """the list's window, letters only"""
    w, h, p = e.rgb()
    return bytes(p[3 * (w * y + x)] > 200 for y in range(136, 166) for x in range(20, 200))


e.poke(0x1440, bytes(b for v in range(0x60, 0x90) for b in (v, 1)))         # (nothing Cecil can wear)
keys('x', 150)
keys('down down')
keys('a a', 150)
w0, empty = worn(), window()
bag = bytes(e.wram()[0x1440:0x14A0])
keys('right a')
said = window()
ok(any(said) and said != empty and worn() == w0, 'Best Equip., the bag full: a message')
if '--shots' in sys.argv:
    e.frame_png('build/test/v3/equip_full1.png')
keys('left left')
ok(window() == said, '.. until a button')
keys('a')
ok(window() == empty and worn() == w0 and bytes(e.wram()[0x1440:0x14A0]) == bag, '.. nothing changed')
keys('left a a')
listed = window()
keys('a')
said2 = window()
ok(said2 not in (listed, said, empty) and worn() == w0, 'Remove, the bag full: another one')
if '--shots' in sys.argv:
    e.frame_png('build/test/v3/equip_full2.png')
keys('b')
ok(window() == listed and worn() == w0, '.. and the list again')
e.poke(0x149E, bytes(2))                                                    # a free place
keys('a')
ok(worn() != w0, 'with room: removed')
print('-> ' + ('%d BAD' % bad if bad else 'ok'))
