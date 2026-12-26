"""Battle timing is the SNES game's (Advance's American release had a timing
fault: turns skipped or doubled). The same battles on this ROM and on the
original; on both, for every fighter:
  - the wait between turns is 5 x the first character's agility / its own (at
    least 1), whatever agility the battle gave it;
  - its waits come one after each action: never two waits or two actions in a
    row (a turn skipped or doubled);
and a step of the wait takes as many frames as on the original.
  python3 -I test/v3/turn_time.py [rom]"""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, 'test')
from retro import Retro, CORES  # noqa: E402

ARGS = [a for a in sys.argv[1:] if a != '-one']
OUT = 'build/test/v3/pool/turn_'
FIGHTS = (0x00, 0x05, 0x21, 0xDC)
SIZE, ACTION = 21, 3                        # 7 timers of 3 bytes a fighter; the 2nd


def one(rom, n, tag):
    r = '%s%s_%02x.sfc' % (OUT, tag, n)
    subprocess.run(['python3', '-I', 'test/patch_event.py', rom, r, 'ec%02xff' % n], check=True, stdout=subprocess.DEVNULL)
    e = Retro(CORES['.sfc'], r, 'build/test/v3')
    old, sets, start, base, last, gaps = None, {}, None, {}, {}, []
    for f in range(4400):
        if f in (900, 1100):
            e.press('start')
        if f == 1300:
            e.press('a')
        if start and f > start + 700 and f % 40 == 0:
            e.press('a', 3)                 # (the party attacks when asked)
        e.run()
        if f < 1420:
            continue
        W = e.wram()
        t = [W[0x2A04 + SIZE * k + ACTION] | W[0x2A05 + SIZE * k + ACTION] << 8 for k in range(13)]
        if start is None:
            if any(0 < v < 2000 for v in t[5:]):
                start = f
                for k in range(13):
                    if W[0x2000 + 128 * k + 0x15]:
                        base[k] = (W[0x2015 + 128 * k], W[0x2060 + 128 * k] | W[0x2061 + 128 * k] << 8)
        else:
            for k in base:
                if t[k] > old[k]:
                    sets.setdefault(k, []).append(t[k])
                elif old[k] - t[k] == 1 and f < start + 700:
                    if k in last:
                        gaps.append(f - last[k])
                    last[k] = f
        old = t
    print('GOT', repr((start, base, sets, sorted(gaps))), flush=True)


if '-one' in sys.argv:
    one(ARGS[0], int(ARGS[1], 16), ARGS[2])
    sys.exit()
ROM = ARGS[0] if ARGS else 'rom/ff4u.sfc'
os.makedirs(os.path.dirname(OUT), exist_ok=True)
J = [(r, n, t) for n in FIGHTS for r, t in ((ROM, 'u'), ('rom/ff4-jp1.sfc', 'j'))]
with ThreadPoolExecutor(int(os.environ.get('FF4_JOBS', 4))) as ex:
    R = list(ex.map(lambda j: subprocess.run(['python3', '-I', __file__, j[0], '%x' % j[1], j[2], '-one'],
                                             capture_output=True, text=True), J))
G = []
for j, r in zip(J, R):
    L = [q for q in r.stdout.splitlines() if q.startswith('GOT ')]
    G.append(eval(L[0][4:]) if L else None)
    if not L:
        print(r.stderr[-300:])
bad = 0
for k, n in enumerate(FIGHTS):
    W, step = [], []
    for g, who in zip(G[2 * k:2 * k + 2], ('ours', 'the original')):
        if not g or g[0] is None:
            W.append('%s: no battle' % who)
            continue
        start, base, sets, gaps = g
        for c, (agi, wait) in base.items():
            if wait != max(1, 5 * base[0][0] // agi):
                W.append('%s: fighter %d, agility %d, waits %d' % (who, c, agi, wait))
            q = sets.get(c, [])
            if c == 0 and any(v != wait for v in q) or c and wait > 1 and any(a == b == wait for a, b in zip(q, q[1:])):
                W.append('%s: fighter %d, turns %s' % (who, c, q))
        q = [v for v in gaps if v < 40]
        step.append(sum(q) / len(q) if len(q) > 20 else 0)
    if n != 0xDC and (len(step) < 2 or not all(step)):       # (a battle that stands still)
        W.append('no turns to measure: %s' % step)
    if len(step) == 2 and all(step) and abs(step[0] / step[1] - 1) > 0.04:
        W.append('a step of the wait: %.2f frames, the original %.2f' % tuple(step))
    bad += bool(W)
    print('%s battle $%02x: %s' % ('BAD ' if W else 'ok  ', n, '; '.join(W) or 'same rule, turns in order' + (
        ', a step %.2f frames (the original %.2f)' % tuple(step) if len(step) == 2 and all(step) else '')))
print('->', '%d BAD' % bad if bad else 'ok')
sys.exit(bool(bad))
