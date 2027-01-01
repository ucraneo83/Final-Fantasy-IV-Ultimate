"""The battle's nmi never runs inside itself. Zeromus EG hits everybody while four of the five are nearly down (their
signs, five numbers at once, her own two layers): in w50 to w78 the time gauges were drawn after the marks that the
nmi is at work were cleared; in such a row of pictures that take too long each nmi began within the last one, the
stack ran over $0200 and the game was gone (found by fair_fights.py, 2027-01-01). The party is kept at that point;
the lowest byte of the stack ever used is looked at.
Run from the repo root: python3 -I test/v3/nmi_stack.py [rom] [frames]
"""
import subprocess
import sys
sys.path[:0] = ['test', 'test/v3', 'tools']
import walk  # noqa: E402
from retro import Retro, CORES  # noqa: E402

A = sys.argv[1:]
ROM, FRAMES = (A + ['rom/ff4u.sfc'])[0], int(A[1]) if len(A) > 1 else 14000
P = 'build/test/v3/pool/nmi_stack.sfc'
subprocess.run([sys.executable, '-I', 'test/patch_event.py', ROM, P, 'e70be801fdbde714e710e711e712fec08c0b00fdf0ecd8ff'],
               check=True, stdout=subprocess.DEVNULL)
e = Retro(CORES['.sfc'], P, 'build/test/v3')
for f in range(2400):
    if f in (700, 800, 900):
        e.press('start' if f < 900 else 'a', 3)
    e.run()
    W = e.wram()
    if f > 880 and f % 4 == 0:
        walk.max_party(e)
    if f > 950 and W[0x1800] | W[0x1801] << 8 == 728 and any(W[0x2007 + 128 * s] for s in range(5)):
        break
for f in range(400):                                         # (the battle sets itself up)
    e.run()
W = e.wram()
floor, jump, blows, deep, was = bytes(W[0x210:0x2C0]), bytes(W[0x200:0x204]), 0, 0x2C0, 0
for f in range(FRAMES):
    e.run()
    W = e.wram()
    if f % 8 == 0:
        for s in range(5):
            b = 0x2000 + 128 * s
            if W[b + 9] | W[b + 10]:
                e.poke(b + 7, (9999 if s == 0 else 495 if f % 2400 > 600 else 9999).to_bytes(2, 'little'))
                e.poke(b + 3, bytes((0, 0, 0, 0x40 | (s > 0 and f % 2400 > 600))))      # (Big Bang's sap, and nearly down)
    hit = sum(any(W[0x34D4 + 2 * s:0x34D6 + 2 * s]) for s in range(5)) == 5
    blows += hit and not was
    was = hit
    if f % 4 == 0:
        deep = min(deep, next((0x210 + i for i, (a, c) in enumerate(zip(floor, bytes(W[0x210:0x2C0]))) if a != c), 0x2C0))
        if bytes(W[0x200:0x204]) != jump:
            deep = 0
            break
ok = deep >= 0x24C and blows >= 3                            # (one nmi within another is the SNES game's own way)
print('%d blows on all five in %d frames; the stack %s' % (blows, f + 1, 'ran over the nmi\'s jump: the game is gone' if not deep else 'down to $%03x' % deep))
print('->', 'ok' if ok else 'FAIL')
sys.exit(not ok)
