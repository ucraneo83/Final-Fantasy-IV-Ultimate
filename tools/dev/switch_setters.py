"""Per switch: the triggers (map, name, cells, conds) whose events set it.
python3 build/r5_setters.py kain [switch...]"""
import sys
sys.path.insert(0, 'tools')
import gba_events as ev
g = open('vanilla_gba/ff4a.gba', 'rb').read()
ev.add_translated(g)
who = sys.argv[1]
want = {int(a) for a in sys.argv[2:]}
for k in ev.TRIALS[who]:
    names = {}
    for x, y, n in ev.MAP_TILES.get(k, []):
        names.setdefault(n, []).append((x, y))
    if k in ev.MAP_ENTRY:
        names[ev.MAP_ENTRY[k]] = 'entry'
    for n, cells in sorted(names.items()):
        for conds, e in ev.TRIGGERS[n]:
            if not e:
                continue
            sets = [c[1] for c in ev.flat(ev.EVENTS[e]) if c[0] == 'set']
            other = [c for c in ev.EVENTS[e] if c[0] not in ('text', 'set')]
            if not want or want & set(sets):
                print(k, n, cells if cells == 'entry' else cells[:2], 'conds', conds,
                      'sets', sets, 'other', other[:4])
