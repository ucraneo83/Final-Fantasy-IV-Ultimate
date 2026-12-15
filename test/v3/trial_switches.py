"""W0: one trial's permanent flags leave every other trial's alone.

Yang's trial is played to the hub (test/v3/trial_yang_walk.py); then its
first-reward flag (GBA 0x891) must be set and every other permanent switch
of tools/gba_switches.json clear. (Before the table, each trial's
translator gave its first permanent flag switch 115: Yang's reward set the
"first reward taken" of eight trials at once.)

  python3 test/v3/trial_switches.py
"""
import subprocess
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'tools')
from retro import Retro, CORES  # noqa: E402
import gba_switches  # noqa: E402

POOL = 'build/test/v3/pool/'
OWN = {0x891}                                    # Yang's permanent flags
if '--reuse' not in sys.argv:                    # (test/run_all.py: the Yang walk ran)
    r = subprocess.run(['python3', 'test/v3/trial_yang_walk.py'], capture_output=True, text=True)
    if '-> ok' not in r.stdout:
        print(r.stdout[-600:])
        print('-> FAIL (the Yang walk)')
        sys.exit(1)
table = gba_switches.load()[0]
e = Retro(CORES['.sfc'], POOL + 'yang_walk.sfc', 'build/test/v3')
e.load_state(POOL + 'yw_7.st')
e.run(2)
W = e.wram()


def sw(s):
    return W[0x1280 + s // 8] >> (s & 7) & 1


own = {f: sw(table[f]) for f in OWN}
others = {f: sw(s) for f, s in table.items() if f not in OWN and sw(s)}
print('Yang\'s first reward (GBA 0x891, switch %d): %d' % (table[0x891], own[0x891]))
print('other trials\' permanent switches set: %s' % (
    ', '.join('0x%03X (%d)' % (f, table[f]) for f in others) or 'none'))
ok = all(own.values()) and not others
print('->', 'ok' if ok else 'FAIL')
sys.exit(0 if ok else 1)
