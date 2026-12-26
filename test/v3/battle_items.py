"""The battle's item list (ex/btl_vwf.asm): all the items of the game, 46 at a time in
the bag, are scrolled through down (slowly, then fast) and up again, each bag in two
orders: the battle must go on, and every name and number look the same wherever its line
is and whatever was drawn before it. (2026-12-26: a new variable shared bv_pass's
address; a bag of more than ten lines broke the game.)

  python3 test/v3/battle_items.py [-j N]
"""
import collections
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
sys.path[:0] = ['test', 'test/v3', 'tools']
import effects
import trial_story as ts
from retro import Retro, CORES


def items():
    return [i for i in range(1, 0x155) if i not in (0x60, 0xFE, 0xFF, 0x100) and not 0xFC <= i < 0x10C]


def one(ids):
    p = 'build/test/v3/pool/bi_%d.sfc' % os.getpid()
    open(p + '0', 'wb').write(effects.rom_with(0xE1, False))
    subprocess.run([sys.executable, '-I', 'test/patch_event.py', p + '0', p, 'e70be801fdbde714e710e711fec08c0b00fdf0eccdff'],
                   check=True, stdout=subprocess.DEVNULL)
    e = Retro(CORES['.sfc'], p, 'build/test/v3')
    for f in range(1700):
        if f in (700, 800, 900):
            e.press('start' if f < 900 else 'a', 3)
        e.run()
        if f > 880 and f % 4 == 0:
            ts.fix(e)
        if f > 880 and f % 10 == 0:
            for k in range(5):
                e.poke(0x1003 + 0x40 * k, bytes(4))
        W = e.wram()
        if f > 950 and (W[0x1800] | W[0x1801] << 8) == 717 and W[0x1823] == 1:
            break
    for i in range(48):
        v = ids[i] if i < len(ids) else 0
        e.poke(0x321A + 4 * i, bytes((0, v & 255, (v >> 8) << 7 | (i % 9 + 1 if v else 0), 0)))
    seen, bad = collections.defaultdict(list), []

    def alive():
        W = e.wram()
        return (W[0x1800] | W[0x1801] << 8) == 717 and W[0x1700] != 7

    def press(k, gap):
        e.press(k, 3)
        for _ in range(gap):
            e.run()
    for _ in range(6):
        if e.wram()[0x60] == 3:
            break
        press('down', 12)
    press('a', 30)
    line = 0

    def shoot(where):
        """what the five lines show: each item's cells, as the pixels of their tiles"""
        W, V = e.wram(), bytes(e.vram())
        top = W[0x1DE9C]
        for r in range(top, top + 5):
            for c in range(2):
                i = r * 2 + c
                if i >= len(ids):
                    continue
                pic = b''
                for k in range(2):
                    a = 1 + 2 * r + k                   # (32 tile rows at $7400, the rest at $7c00)
                    at = 2 * (0x7400 + 32 * a if a < 32 else 0x7C00 + 32 * (a - 32)) + 4 + 28 * c
                    for q in range(at, at + 26, 2):
                        t = V[q] | V[q + 1] << 8
                        pic += V[0xA000 + 16 * (t & 0x3FF):0xA010 + 16 * (t & 0x3FF)] + bytes([t >> 10])
                seen[ids[i], i % 9 + 1].append((where, pic))
    shoot('start')
    lines = (len(ids) + 1) // 2
    for gap, way in ((28, 1), (5, -1), (5, 1), (28, -1)):
        while 0 <= line + way < lines:
            press('down' if way > 0 else 'up', gap)
            line += way
            if not alive():
                bad.append('the battle broke at line %d (%s, %d frames a press)' % (line, 'down' if way > 0 else 'up', gap))
                break
            if gap > 20:
                shoot('line %d %s' % (line, 'down' if way > 0 else 'up'))
        if bad:
            break
        for _ in range(40):
            e.run()
        shoot('line %d after %d a press' % (line, gap))
    os.remove(p)
    os.remove(p + '0')
    return bad, dict(seen)


if __name__ == '__main__':
    jobs = int(sys.argv[sys.argv.index('-j') + 1]) if '-j' in sys.argv else 6
    al = items()
    lots = [al[k:k + 46] for k in range(0, len(al), 46)]
    lots = [lot + al[:46 - len(lot)] for lot in lots]
    runs = [lot for lot in lots] + [lot[::-1] for lot in lots]
    looks, places, bad = collections.defaultdict(collections.Counter), collections.defaultdict(list), []
    with ProcessPoolExecutor(jobs) as ex:
        for lot, (b, seen) in zip(runs, ex.map(one, runs)):
            bad += b
            for (i, q), v in seen.items():
                for where, pic in v:
                    looks[i, q][pic] += 1
                    places[i, q, pic].append(where)
                    places[i, q, pic].append(where)
    odd = {k: c for k, c in looks.items() if len(c) > 1}
    for b in bad:
        print('BAD ', b)
    for (i, q), c in sorted(odd.items()):
        print('BAD  item %x looks %d ways: %s' % (i, len(c), '; '.join('%d x (%s)' % (n, places[i, q, pic][0]) for pic, n in c.most_common())))
    print('battle items: %d items, %d lists, %d broke, %d names differ -> %s' % (
        len(al), len(runs), len(bad), len(odd), 'FAILED' if bad or odd else 'ok'))
