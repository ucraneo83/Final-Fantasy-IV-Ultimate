"""Opening, Baron throne room ($02C): Baigan (NPC slot 3) walks as on the
SNES. Regression for the event dispatcher bug (b != 0 after a dialogue drawn
by the ex code made command $33 move no npc): after dialogue $2A he must
step left from 8,10 to 7,10 and stand beside the king at 7,3, never on the
king (8,3) or the throne (8,2).
python3 -I test/v3/opening_npc.py"""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from retro import Retro, CORES  # noqa: E402

e = Retro(CORES['.sfc'], 'rom/ff4u.sfc', 'build/test/v3')
path = []
for f in range(13000):
    if f in (900, 1100):
        e.press('start')
    elif f > 1300 and f % 24 == 0:
        e.press('a', 4)
    e.run()
    W = e.wram()
    if (W[0x1701] << 8 | W[0x1702]) == 0x02C and W[0x1700] == 3 and W[0x8fe] > 3:
        p = (W[0x904 + 45], W[0x906 + 45])
        if not path or path[-1] != p:
            path.append(p)
print('Baigan:', ' '.join('%d,%d' % p for p in path))
bad = [p for p in path if p in ((8, 3), (8, 2))]
seq = path.index((8, 10)) if (8, 10) in path else -1
ok = not bad and seq >= 0 and (7, 10) in path[seq:] and (7, 3) in path[seq:]
print('->', 'ok' if ok else 'FAIL (on the king or the throne: %s)' % bad)
sys.exit(0 if ok else 1)
