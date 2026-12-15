"""Audit: the SNES switch each trial's translator gave to each GBA flag.
Permanent switches ($73-$9F, not cleared by a run or a trial door) shared by
different GBA flags of different trials are collisions: one trial's flag
reads as set in another."""
import sys
sys.path.insert(0, 'tools')
import gba_events as ev
import gba_script as gs
made = []
_T = gs.Translator


class Rec(_T):
    def __init__(self, *a, **k):
        _T.__init__(self, *a, **k)
        made.append(self)


gs.Translator = Rec
g = open('vanilla_gba/ff4a.gba', 'rb').read()
ev.add_translated(g)
fixed = set(ev.FIXED_FLAGS.values())
by_sw = {}
for who, t in zip(ev.TRIALS, made):
    for f, sw in t.flags.items():
        if sw in gs.PERMANENT and sw not in fixed:
            by_sw.setdefault(sw, []).append((who, hex(f)))
print('permanent pool: $%02x-$%02x (%d switches); fixed: %s' % (
    gs.PERMANENT[0], gs.PERMANENT[-1], len(gs.PERMANENT), sorted(fixed)))
for sw in sorted(by_sw):
    users = by_sw[sw]
    flags = {f for _, f in users}
    print('switch %d: %s%s' % (sw, users, '   <== COLLISION' if len(flags) > 1 else ''))
print('run flags that are permanent on the GBA but in no clear list: see RUN_FLAGS in tools/gba_script.py')
