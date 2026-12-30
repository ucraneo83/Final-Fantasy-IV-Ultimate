"""Who comes back into the party stands where he stood when he left, if nobody is there, else in
the first free place: Advance's rule (op 72), measured with nine orders of leaving and coming
(2026-12-30; the party there: Kain, Rosa, Cecil, Tellah, Cid from top to bottom). Here the same
orders with the trials' and the Hall's way out and in (specials $C0+n, $E7) and with the story's
($E8, $E7). Run from the repo root: python3 -I test/rules/places.py [rom]"""
import subprocess
import sys
sys.path.insert(0, 'test')
from retro import Retro, CORES  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
ID = {'Cecil': 11, 'Kain': 20, 'Rosa': 16, 'Rydia': 17, 'Cid': 14, 'Tellah': 12, 'Palom': 8, 'Edge': 18}
ROWS = (1, 3, 0, 4, 2)                                       # (the records from the menu's top to its bottom)
START = ('Kain', 'Rosa', 'Cecil', 'Tellah', 'Cid')
# (what happens, who stands where on Advance; -: leaves, +: comes)
MEASURED = [
    ('-Kain -Rosa -Cid +Rosa +Cid +Kain', 'Kain Rosa Cecil Tellah Cid'),
    ('-Kain -Rosa', '. . Cecil Tellah Cid'),
    ('-Kain -Rosa +Rosa', '. Rosa Cecil Tellah Cid'),
    ('-Kain -Rosa -Cid +Cid +Rosa +Kain', 'Kain Rosa Cecil Tellah Cid'),
    ('-Kain -Rosa +Edge +Rosa', 'Edge Rosa Cecil Tellah Cid'),
    ('-Kain -Rosa -Cid +Rydia +Edge +Rosa', 'Rydia Rosa Cecil Tellah Edge'),
    ('-Kain -Rosa -Cid +Edge +Rydia +Palom', 'Edge Palom Cecil Tellah Rydia'),
    ('-Kain -Rosa -Cid +Edge +Rydia +Palom -Edge -Rydia -Palom +Rosa', '. Rosa Cecil Tellah .'),
    ('-Kain -Rosa -Cid +Edge +Rydia +Palom -Edge -Rydia -Palom +Rosa +Edge +Cid', 'Edge Rosa Cecil Tellah Cid'),
]
NAME = {v: k for k, v in ID.items()}
first = ''.join('e7%02x' % ID[w] for w in ('Kain', 'Cid', 'Rosa', 'Tellah'))
bad = 0
for how in ('kept', 'story'):
    for n, (steps, want) in enumerate(MEASURED):
        # the opening's own party goes, Cecil the paladin first: records 0-4 as Advance's
        ev = 'e801' + 'e802' + 'e70b' + first
        for s in steps.split():
            i = ID[s[1:]]
            ev += 'e7%02x' % i if s[0] == '+' else 'e8%02x' % i if how == 'story' else 'fd%02x' % (0xC0 + i)
        out = 'build/test/places_%s%d.sfc' % (how, n)
        subprocess.run([sys.executable, '-I', 'test/patch_event.py', ROM, out, ev + 'fe2a080a00ff'], check=True, stdout=subprocess.DEVNULL)
        e = Retro(CORES['.sfc'], out)
        for f in range(1900):
            if f in (900, 1100, 1300):
                e.press('start' if f < 1300 else 'a')
            e.run()
        W = e.wram()
        got = ' '.join(NAME.get(W[0x1000 + 64 * r] & 31, '.') if W[0x1000 + 64 * r] else '.' for r in ROWS)
        ok = got == want
        bad += not ok
        print('%s %-5s %s: %s%s' % ('ok  ' if ok else 'BAD ', how, steps, got, '' if ok else ', on Advance ' + want), flush=True)
        import os
        os.remove(out)
print('-> %s' % ('%d BAD' % bad if bad else 'ok'))
