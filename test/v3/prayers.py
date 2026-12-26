"""The prayer against Zeromus with another party (ex/cast9.asm CastLine9): the monster of
battle 717 says the five lines; those who fight do not pray, Rosa, Kain, Rydia and Edge
do in their place, with Advance's lines (AI script 948). The lines are read from the
battle's text as typeset: each must be the one of the party's case, and no two alike.

  python3 test/v3/prayers.py
"""
import os
import re
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
sys.path[:0] = ['test', 'test/v3', 'tools']
import effects
import trial_story as ts
from retro import Retro, CORES
SAY = (0x9D, 0x9E, 0x9A, 0xA0, 0xA1)            # Palom, Porom, Edward, Yang, Cid
PALOM, POROM, YANG, EDWARD, CID, ROSA, KAIN, RYDIA, EDGE, CECIL = 7, 8, 6, 4, 10, 5, 1, 11, 12, 9
OWN = {0x9D: (PALOM, 200), 0x9E: (POROM, 204), 0xA0: (YANG, 208), 0x9A: (EDWARD, 212), 0xA1: (CID, 216)}
PARTIES = [(CECIL, ROSA, KAIN, RYDIA, EDGE), (CECIL, PALOM, POROM, YANG, CID), (CECIL, EDWARD, KAIN, PALOM, EDGE),
           (CECIL, CID, YANG, RYDIA, ROSA)]


def want(party):
    """who prays, place after place: himself if he does not fight, else the next one left out"""
    out, spare = {}, [c for c in (ROSA, KAIN, RYDIA, EDGE) if c not in party]
    for m in (0x9D, 0x9E, 0xA0, 0x9A, 0xA1):
        who, first = OWN[m]
        out[m] = m if who not in party else first + (ROSA, KAIN, RYDIA, EDGE).index(spare.pop(0))
    return out


def one(party):
    p = 'build/test/v3/pool/pray_%d.sfc' % os.getpid()
    rom = effects.rom_with(0xE1, False)
    open(p + '0', 'wb').write(rom)
    subprocess.run([sys.executable, '-I', 'test/patch_event.py', p + '0', p, 'e70be801fdbde714e710e711fec08c0b00fdf0eccdff'],
                   check=True, stdout=subprocess.DEVNULL)
    e = Retro(CORES['.sfc'], p, 'build/test/v3')
    for f in range(1700):
        if f in (700, 800, 900):
            e.press('start' if f < 900 else 'a', 3)
        e.run()
        if f > 880 and f % 4 == 0:
            ts.fix(e)
        W = e.wram()
        if f > 950 and (W[0x1800] | W[0x1801] << 8) == 717 and W[0x2007] | W[0x2008]:
            break
    got, say = [], b''.join(bytes((0xF2, m)) for m in SAY)
    for f in range(5000):
        for k, c in enumerate(party):
            e.poke(0x1000 + 0x40 * k, bytes((k + 1, c)))
        e.run()
        if f % 8 == 0:
            for b in range(0x2000, 0x2280, 0x80):
                if e.wram()[b + 9] | e.wram()[b + 10]:
                    e.poke(b + 7, (9999).to_bytes(2, 'little') * 2)
        for row in range(1):                        # (his turn: the five lines)
            e.poke(0x3659 + 0x3C * row, say + b'\xe1\xff')
        W = e.wram()
        script = bytes(W[0x33C2:0x33E2]).split(b'\xff')[0]
        n = W[TMP]
        if b'\xf2\x9d\xf2' in script and W[TMP + 1] == 0 and n in LINES:
            if n not in got[-1:]:                   # (others use this place for a moment)
                got.append(n)
        if got[-1:] == [want(party)[0xA1]] and len(got) >= 5:
            break
    os.remove(p)
    os.remove(p + '0')
    w = want(party)
    due = [w[m] for m in SAY]
    rest = iter(got)
    return party, all(m in rest for m in due) and set(got) <= set(due), got, due


LINES = set(SAY) | set(range(200, 220))
TMP = 0x10000 + int(re.search(r'^bv_tmp\s*=\s*\$(\w+)', open('ex/btl_vwf.asm').read(), re.M)[1], 16) + 2
if __name__ == '__main__':
    bad = 0
    with ProcessPoolExecutor(4) as ex:
        for party, ok, got, due in ex.map(one, PARTIES):
            print('%s party %s: lines %s, Advance %s' % ('ok  ' if ok else 'FAIL', party, got, due), flush=True)
            bad += not ok
    print('-> ' + ('%d BAD' % bad if bad else 'ok'))
