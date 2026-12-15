"""Blocks (any map of the trial) that would act with the given switches set
and every other trial switch clear. python3 build/r5_stage.py kain 172 173 ..."""
import sys
sys.path.insert(0, 'tools')
import gba_events as ev
g = open('vanilla_gba/ff4a.gba', 'rb').read()
ev.add_translated(g)
who = sys.argv[1]
on = {int(a) for a in sys.argv[2:]}
for k in ev.TRIALS[who]:
    names = {}
    for x, y, n in ev.MAP_TILES.get(k, []):
        names.setdefault(n, []).append((x, y))
    if k in ev.MAP_ENTRY:
        names[ev.MAP_ENTRY[k]] = 'entry'
    for n, cells in sorted(names.items()):
        for conds, e in ev.TRIGGERS[n]:
            ok = all((c[1] in on if c[0] == 'set' else True) if isinstance(c, tuple)
                     else c not in on for c in conds)
            if ok:
                cmds = [c for c in ev.EVENTS[e] if c[0] != 'text'] if e else None
                if cmds:
                    print(k, n, cells if cells == 'entry' else cells[:2], cmds)
                break
