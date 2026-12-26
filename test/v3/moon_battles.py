"""Every battle Advance added (formations 704-751), started by an event and won:
the monsters' HP is held at 1 after a while and A is pressed. Pass: the battle
shows (its monsters named, not one flat colour), the party acts, it ends and the
field is back. Pictures of any that fail in build/test/v3/moon/.

  python3 test/v3/moon_battles.py [battle ..]
"""
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
sys.path[:0] = ['test', 'test/v3', 'tools']
import trial_story as ts
import walk
from retro import Retro, CORES
OUT = 'build/test/v3/moon'
EDWARD = (725, 726)                             # his song's (trial_story.py edward wins them)


def one(b):
    rom = 'build/test/v3/pool/mb_%d.sfc' % os.getpid()
    ev = 'e70be801fdbde714e710e711fec08c0b00fdf0ec%02xff' % (b & 255)
    subprocess.run([sys.executable, '-I', 'test/patch_event.py', 'rom/ff4u.sfc', rom, ev], check=True, stdout=subprocess.DEVNULL)
    e = Retro(CORES['.sfc'], rom, 'build/test/v3')
    f = 0
    while f < 1700:
        if f in (700, 800, 900):
            e.press('start' if f < 900 else 'a', 3)
        e.run()
        f += 1
        if f > 880 and f % 4 == 0:
            ts.fix(e)
        if f > 880 and f % 10 == 0:
            walk.max_party(e)
        W = e.wram()
        if f > 950 and (W[0x1800] | W[0x1801] << 8) == b and W[0x2007] | W[0x2008]:
            break
    else:
        return b, 'never started'
    n, seen, colours = 0, 0, 0
    while n < 16000:
        e.run()
        n += 1
        W = e.wram()
        if n == 200:
            w, h, d = e.rgb()
            d = bytes(d)
            colours = len({d[i:i + 3] for i in range(0, w * 130 * 3, 3)})
            seen = sum(bool(W[a + 7] | W[a + 8] | W[a + 0x71]) for a in range(0x2280, 0x2680, 0x80))
        if n > 300 and W[0x6D5] and not W[0x6B1]:      # (the event is over)
            break
        if n % 8 == 0:
            for a in range(0x2000, 0x2280, 0x80):
                if W[a + 9] | W[a + 10]:
                    e.poke(a + 7, (9999).to_bytes(2, 'little') * 2)
                    e.poke(a + 3, bytes(4))
            if n > 400:
                for a in range(0x2280, 0x2680, 0x80):
                    if W[a + 7] | W[a + 8] | W[a + 0x71]:
                        e.poke(a + 7, b'\1\0')
                        e.poke(a + 0x71, b'\0')
                        e.poke(a + 0x28, b'\0\0')
        if n > 260 and n % 24 == 0:
            e.press('a', 3)
    os.remove(rom)
    ok = n < 16000 and seen and colours > 12
    if not ok:
        os.makedirs(OUT, exist_ok=True)
        e.frame_png('%s/%d.png' % (OUT, b))
    return b, ('ok' if ok else 'FAIL') + ' ended after %d, %d monsters, %d colours' % (n, seen, colours)


if __name__ == '__main__':
    todo = [int(a) for a in sys.argv[1:]] or [b for b in range(704, 754) if b not in EDWARD]
    bad = []
    with ProcessPoolExecutor(3) as ex:
        for b, r in ex.map(one, todo):
            print(b, r, flush=True)
            bad += [] if r.startswith('ok') else [b]
    # the last battles' monsters (Zemus, Zeromus twice, his other body) take the moon's
    # actions: marked as the earth's, his first form never let anybody pray
    from gba_ai import moon_table
    with open('vanilla_gba/ff4a.gba', 'rb') as f:
        table = bytes(moon_table(f.read()))
    with open('rom/ff4u.sfc', 'rb') as f:
        there = table in f.read()
    if not there or 0 in (table[199], table[200], table[201], table[216]):
        print('whose actions: the table %s, %s' % ('is there' if there else 'is not in the ROM',
                                                 [table[m] for m in (199, 200, 201, 216)]))
        bad.append('actions')
    print('moon battles: %d, wrong: %s -> %s' % (len(todo), bad, 'FAILED' if bad else 'ok'))
