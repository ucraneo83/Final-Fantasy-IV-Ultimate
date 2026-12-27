"""The extension's hooks give the SNES code back a clean high byte of A
(tools/dev/bhigh_lint.py; 2026-12-22: a direction held as a box closed threw
the party off the map):
  - the save point of the Underground Waterway's camp ($054), up held while
    its first message closes: the party walks on, a row at a time;
  - random play in four places on a ROM that counts dirty returns
    (tools/dev/bhigh_rom.py; the ROM of rom/ff4u.map only): none.
  python3 -I test/v3/b_clean.py [rom]"""
import os
import random
import subprocess
import sys
sys.path.insert(0, 'test')
from retro import Retro, CORES  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] != '-one' else 'rom/ff4u.sfc'
OUT = 'build/test/v3/pool/b_clean_'


def patched(name, script):
    subprocess.run(['python3', '-I', 'test/patch_event.py', ROM, OUT + name + '.sfc', script + 'ff'],
                   check=True, stdout=subprocess.DEVNULL)
    return OUT + name + '.sfc'


def start(rom):
    e = Retro(CORES['.sfc'], rom, 'build/test/v3')
    s = bytearray(e.sram())                       # (the counters of bhigh_rom.py: a new save memory is $60 all over)
    s[0x6200:0x6800] = bytes(0x600)
    e.new_save(s)
    for f in range(1500):
        if f in (900, 1100):
            e.press('start')
        if f == 1300:
            e.press('a')
        e.run()
    return e


def walk(k, script):
    random.seed(k)
    rom, sites = patched('w%d' % k, script), OUT + 'w%d.txt' % k
    subprocess.run(['python3', '-I', 'tools/dev/bhigh_rom.py', rom, rom, sites], check=True, stdout=subprocess.DEVNULL)
    e, f = start(rom), 0
    while f < 9000:
        q = random.random()
        if q < 0.75:
            e.press(random.choice(['up', 'down', 'left', 'right']), random.randint(6, 50))
            n = random.randint(6, 50)
        elif q < 0.95:
            e.press('a', 3)
            n = 10
        elif q < 0.98:
            e.press('b', 3)
            n = 12
        else:
            e.press('x', 3)
            n = 60
        for _ in range(n):
            e.run()
        f += n
        W = e.wram()
        for m in range(5):                       # (a battle: the party lasts, the enemies do not)
            if W[0x2000 + 128 * m + 9] | W[0x2000 + 128 * m + 10]:
                e.poke(0x2007 + 128 * m, b'\x0f\x27')
        for m in range(5, 13):
            if W[0x2007 + 128 * m] | W[0x2008 + 128 * m]:
                e.poke(0x2007 + 128 * m, b'\1\0')
    s = e.sram()
    for i, l in enumerate(open(sites).read().split('\n')):
        c = s[0x6200 + 2 * i] | s[0x6201 + 2 * i] << 8
        if c:
            print('DIRTY', l, c, 'times', flush=True)


if sys.argv[1:2] == ['-one']:
    walk(int(sys.argv[2]), sys.argv[3])
    sys.exit()
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bad = 0
from concurrent.futures import ThreadPoolExecutor  # noqa: E402
JOBS = int(os.environ.get('FF4_JOBS', 6))                    # (1: these first, then the save point)
X = ThreadPoolExecutor(JOBS)
P = [X.submit(subprocess.run, ['python3', '-I', __file__, '-one', str(k), s], stdout=subprocess.PIPE, text=True)
     for k, s in enumerate(('fe54040a00', 'fe02101a00', 'fe240f1a00', 'fe6c0a1000',
                       # the worlds, back from a battle (2026-12-26: the walk was 162 pixels a frame then)
                       'e70be801fdbde714fefb669b00ec01', 'fefc5b5400ec60'))] if ROM == 'rom/ff4u.sfc' else []
if JOBS == 1:
    X.shutdown()
e, rows = start(patched('save', 'fe54040a00')), []
for f in range(700):
    if f > 150:
        e.press('up', 2)
    if f % 60 == 0:
        e.press('a', 3)
    e.run()
    W = e.wram()
    if W[0x1700] == 3 and W[0x1702] == 0x54 and (not rows or rows[-1] != W[0x1707]):
        rows.append(W[0x1707])
good = rows == list(range(10, 1, -1))
bad += not good
print('ok  ' if good else 'BAD ', 'up through the save point: rows', rows, flush=True)
for p in [q.result() for q in P]:
    o = [l for l in p.stdout.split('\n') if 'DIRTY' in l]
    bad += len(o) + (p.returncode != 0)
    print('BAD  ' + '\nBAD  '.join(o) if o else 'ok   a walk: no dirty return' if not p.returncode else 'BAD  crashed', flush=True)
print('->', '%d BAD' % bad if bad else 'ok')
sys.exit(bool(bad))
