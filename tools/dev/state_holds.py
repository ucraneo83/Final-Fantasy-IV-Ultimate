"""At a saved state: the trial switches set, and every trigger / entry block
of the given GBA map whose conditions hold (with its commands).
python3 build/r5_holds.py kain STATE.st ROM.sfc map"""
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'tools')
from retro import Retro, CORES  # noqa: E402
import gba_events as ev  # noqa: E402

who, st, rom, k = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
g = open('vanilla_gba/ff4a.gba', 'rb').read()
ev.add_translated(g)
e = Retro(CORES['.sfc'], rom, 'build/test/v3')
e.load_state(st)
e.run(5)
W = e.wram()


def sw(s):
    return W[0x1280 + s // 8] >> (s & 7) & 1


print('set:', [s for s in range(150, 230) if sw(s)])
names = {}
for x, y, n in ev.MAP_TILES.get(k, []):
    names.setdefault(n, []).append((x, y))
if k in ev.MAP_ENTRY:
    names[ev.MAP_ENTRY[k]] = 'entry'
for n, cells in sorted(names.items()):
    for conds, evn in ev.TRIGGERS[n]:
        if all((sw(c[1]) if c[0] == 'set' else True) if isinstance(c, tuple) else not sw(c)
               for c in conds):
            cmds = ev.EVENTS[evn] if evn else None
            print(n, cells if cells == 'entry' else cells[:2], '->',
                  [c if c[0] != 'text' else 't' for c in cmds] if cmds else None)
            break
