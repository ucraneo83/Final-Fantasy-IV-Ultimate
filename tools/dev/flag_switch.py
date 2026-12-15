"""SNES switch -> GBA flag (the translator's allocation), and where the GBA
scripts of the given maps set / clear / test each flag.
python3 build/r5_flags.py kain 177 170 ..."""
import sys
sys.path.insert(0, 'tools')
import gba_events as ev
import gba_script as gs
g = open('vanilla_gba/ff4a.gba', 'rb').read()
made = []
_T = gs.Translator


class Rec(_T):                                   # (records each trial's one)
    def __init__(self, *a, **k):
        _T.__init__(self, *a, **k)
        made.append(self)


gs.Translator = Rec
ev.add_translated(g)
who = sys.argv[1]
t = made[list(ev.TRIALS).index(who)]
flags = {sw: f for f, sw in t.flags.items()}
for a in sys.argv[2:]:
    sw = int(a)
    f = flags.get(sw)
    print('switch', sw, '-> GBA flag', hex(f) if f is not None else None)
    if f is None:
        continue
    lo = bytes((f & 0xFF, f >> 8))
    for k in ev.TRIALS[who]:
        s = gs.Script(g, gs.map_script_id(g, k))
        for p in sorted(s.ops):
            op, b, n = s.ops[p]
            if (op in (0x2F, 0x30) and b[:2] == lo) or (op == 0x31 and b[1:3] == lo):
                print('   map %d %04x op %02x %s' % (k, p, op, b.hex()))
