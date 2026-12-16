"""Speaker portraits in dialogue (ex/face9.asm): a new game warps to a sub-map
(hub 351) and shows event dialogues with portraits: 14 (Cecil, then Rosa),
33 (Cecil, 7 pages: the portrait stays), 55 (Kain and Cecil by turns).
A frame per page (build/test/v3/pool/face_NN.png) and the portrait state.

  python3 test/v3/face_test.py [dialogue ...]
"""
import subprocess
import sys
sys.path.insert(0, 'test')
from retro import Retro, CORES  # noqa: E402

FACE_SHOWN, FACE_WANT = 0x1AF55, 0x1AF54        # (wram offsets of $7FAF55/4)
dlgs = [int(a) for a in sys.argv[1:]] or [14, 33, 55]
rom = 'build/test/v3/pool/face.sfc'
script = 'e70be801e714e710' + 'fe898c2580' + ''.join('f0%02x' % d for d in dlgs) + 'ff'
subprocess.run(['python3', '-I', 'test/patch_event.py', 'rom/ff4u.sfc', rom, script], check=True)
e = Retro(CORES['.sfc'], rom, 'build/test/v3')
for f in range(1400):
    if f in (900, 1100):
        e.press('start')
    if f == 1300:
        e.press('a')
    e.run()
shots, last = 0, None
for step in range(400):
    e.run(10)
    W = e.wram()
    st = (W[FACE_SHOWN], W[FACE_WANT], W[0x6df], W[0x6ed])
    if W[0x6df] == 8 and W[0x6ed] == 0 and st != last:
        e.run(20)
        W = e.wram()
        e.frame_png('build/test/v3/pool/face_%02d.png' % shots)
        print('shot %2d: shown %d want %d window %d' % (shots, W[FACE_SHOWN], W[FACE_WANT],
                                                       W[0x6df]), flush=True)
        shots += 1
        last = st
    if step % 12 == 11:                          # the next page
        e.press('a', 4)
        last = None
    if W[0x6df] == 0 and step > 40 and W[0x6b1] == 0:
        break
print('pages seen %d, shown at end %d (0: put back)' % (shots, e.wram()[FACE_SHOWN]))

# the screen after the window closed must be the screen of the same game
# without the dialogues (2026-12-15: the portrait's OAM write left the OAM
# address in the high table, and every later sprite upload was shifted)
e.run(120)
after = e.rgb()
e.frame_png('build/test/v3/pool/face_after.png')
rom2 = 'build/test/v3/pool/face_plain.sfc'
subprocess.run(['python3', '-I', 'test/patch_event.py', 'rom/ff4u.sfc', rom2,
                'e70be801e714e710' + 'fe898c2580' + 'ff'], check=True)
e2 = Retro(CORES['.sfc'], rom2, 'build/test/v3')
for f in range(1400):
    if f in (900, 1100):
        e2.press('start')
    if f == 1300:
        e2.press('a')
    e2.run()
e2.run(600)
# background animations (torches since the layer B fix) run on their own
# clock: the plain game's screen must match at one of the next 256 frames
same = False
for _ in range(256):
    e2.run(1)
    if e2.rgb() == after:
        same = True
        break
e2.frame_png('build/test/v3/pool/face_plain.png')
ok = shots > 0 and e.wram()[FACE_SHOWN] == 0 and same
print('screen after the dialogues == screen without them: %s' % same)
print('->', 'ok' if ok else 'FAIL')
sys.exit(0 if ok else 1)
