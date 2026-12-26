"""The Hall of Prayers once Rosa and Edge have joined on the moon (ex/field9.asm
Reroute9, GBA 110, script 471): those left behind wait there; spoken to, "Replace
who?" (menu/roster9.asm) puts one in for another, and the one who left waits.

  python3 test/v3/hall.py [--film FILE]
"""
import os
import subprocess
import sys
sys.path[:0] = ['test', 'test/v3', 'tools']
import trial_story as ts
import walk
from retro import Retro, CORES
ROM = 'build/test/v3/pool/hall.sfc'
EV = 'e70be801fdbde714e710e711f248fe17050b00ff'      # all on the moon ($48), warp to $17
bad, film = [], []


def check(ok, what):
    print('ok  ' if ok else 'FAIL', what, flush=True)
    if not ok:
        bad.append(what)


subprocess.run([sys.executable, '-I', 'test/patch_event.py', 'rom/ff4u.sfc', ROM, EV], check=True, stdout=subprocess.DEVNULL)
e = Retro(CORES['.sfc'], ROM, 'build/test/v3')
for f in range(1500):
    if f in (700, 800, 900):
        e.press('start' if f < 900 else 'a', 3)
    e.run()
    if f > 880 and f % 10 == 0:
        ts.fix(e)
        walk.max_party(e)
    if f > 1000 and e.wram()[0x6D5] and (e.wram()[0x1702] | e.wram()[0x1701] << 8) == 0x1DB:
        break


def party():
    W = e.wram()
    return [W[0x1001 + 64 * i] & 31 for i in range(5) if W[0x1000 + 64 * i] & 63]


def shot():
    w, h, d = e.rgb()
    film.append((w, h, bytes(d)))
    return len({film[-1][2][i:i + 3] for i in range(0, w * h * 3, 33)})


def press(b, n=1, wait=20):
    for _ in range(n):
        e.press(b, 4)
        e.run(wait)


def talk():
    """to who stands above -> whether a message came"""
    press('a')
    for _ in range(40):
        e.run(2)
        if e.wram()[0x6DF] == 8:
            shot()
            e.run(20)
            press('a')
            e.run(200)
            return True
    return False


W = e.wram()
check((W[0x1701] << 8 | W[0x1702]) == 0x1DB, 'the Hall as Advance has it, not $17')
e.run(60)
for _ in range(6):
    e.press('up', 8)
    e.run(12)
before = party()
check(talk(), 'Porom speaks')
check(shot() > 20, 'the screen "Replace who?"')
press('down')
press('a', wait=60)
shot()
after = party()
out = [c for c in before if c not in after]
check(8 in after and 9 in after and len(out) == 1 and len(after) == len(before), 'Porom in, %s out (%s -> %s)' % (out, before, after))
press('b')
e.run(240)
check(shot() > 20 and e.wram()[0x6D5] and not e.wram()[0x6B1], 'back in the Hall')
check(party() == after, 'the party stays')
check(talk(), 'the next one stands in front')
press('down')
press('a', wait=60)
check(len(set(party())) == len(before) and 9 in party() and 8 not in party(), 'he comes for her: %s' % party())
press('b')
e.run(240)
y = e.wram()[0x1707]
e.press('down', 8)
e.run(14)
check(e.wram()[0x1707] == y + 1, 'he walks on')
os.remove(ROM)
if '--film' in sys.argv:
    from PIL import Image
    o = Image.new('RGB', (258 * len(film), 240))
    for i, (w, h, d) in enumerate(film):
        o.paste(Image.frombytes('RGB', (w, h), d), (258 * i, 0))
    o.save(sys.argv[sys.argv.index('--film') + 1])
print('hall:', 'FAILED %s' % bad if bad else '-> ok')
