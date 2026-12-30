"""The Demon Wall's turns: a step, then a blow, sixteen times, then it crushes the party
each a turn of its own (Advance; the SNES's does both in one turn: 18 ticks of the battle's
clock until he crushes, here 66).
Nothing is done in the fight; the party's HP are kept.
  python3 -I test/v3/wall_steps.py [rom]"""
import os
import subprocess
import sys
sys.path[:0] = ['test', 'test/v3', 'tools']
import trial_story as ts  # noqa: E402
from retro import Retro, CORES  # noqa: E402
ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
p = 'build/test/v3/pool/wall_%d.sfc' % os.getpid()
subprocess.run([sys.executable, '-I', 'test/patch_event.py', ROM, p, 'e70be801fdbde714e710e711fec08c0b00ecafff'],
               check=True, stdout=subprocess.DEVNULL)
e = Retro(CORES['.sfc'], p, 'build/test/v3')
for f in range(1700):
    if f in (700, 800, 900):
        e.press('start' if f < 900 else 'a', 3)
    e.run()
    if f > 880:
        e.poke(0x1701, b'\1')                       # (underground: battle $1AF, not $0AF)
        if f % 4 == 0:
            ts.fix(e)
        if e.wram()[0x1800:0x1802] == b'\xaf\1' and e.wram()[0x2287]:
            break
else:
    sys.exit('the Demon Wall did not come')
seen, last, chain = [], None, 0
for f in range(16000):
    e.run()
    W = e.wram()
    if f % 8 == 0:
        for k in range(5):
            m = 0x2000 + 0x80 * k
            if W[m + 9] | W[m + 10]:
                e.poke(m + 7, (9999).to_bytes(2, 'little') * 2)
                e.poke(m + 3, bytes(4))
    now = (W[0x2280 + 0x51], W[0x2280 + 0x52]) if W[0x2280 + 0x51] == 0xC2 else (W[0x2280 + 0x51], 0)
    if now != last and now[0] in (0xC0, 0xC2):
        seen.append('step' if now == (0xC2, 0xAF) else 'crush' if now == (0xC2, 0x8B) else 'blow' if now[0] == 0xC0 else '%02x' % now[1])
    last = now
    chain += W[0x3877] != 0                        # (two acts in one turn)
    if 'crush' in seen:
        break
os.remove(p)
want = ['step', 'blow'] * 16 + ['crush']
print('turns:', ' '.join(seen), '(%d frames)' % f)
good = seen == want and not chain
print('-> ok' if good else '-> BAD' + (' (two acts in one turn)' if chain else ''))
sys.exit(not good)
