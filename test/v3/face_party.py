"""The party sprite while a portrait is shown (ex/face9.asm WriteOam): the
portrait's 16 sprites took OAM entries 112-127, where the party's lower
half (124-125) is, so Cecil lost his lower half in every dialogue with a
portrait (play-test 2026-12-18, the airship deck). In the opening, on the
airship deck, Cecil stands still while the crew speak (no portrait) and he
answers (his portrait): his 16 x 16 pixels (screen 112-127, 109-124) must
be the same on both kinds of page.

  python3 -I test/v3/face_party.py [rom]"""
import sys
sys.path.insert(0, 'test')
from retro import Retro, CORES  # noqa: E402

FACE_SHOWN = 0x1AF55
rp = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
e = Retro(CORES['.sfc'], rp, 'build/test/v3')


def party():
    w, h, px = e.rgb()
    return bytes(b for y in range(109, 125) for b in px[(y * w + 112) * 3:(y * w + 128) * 3])


plain = face = None
for f in range(9000):
    if f in (900, 1100):
        e.press('start')
    elif f == 1300 or (f > 2950 and f % 60 == 0):
        e.press('a', 4)
    e.run()
    if f > 2950 and f % 60 == 40:
        W = e.wram()
        if W[0x1702] != 0xC0 or W[0x6df] != 8 or W[0x6ed]:
            continue
        if W[FACE_SHOWN] and face is None:
            face = party()
            e.frame_png('build/test/v3/pool/face_party_on.png')
        elif not W[FACE_SHOWN] and plain is None:
            plain = party()
            e.frame_png('build/test/v3/pool/face_party_off.png')
        if face and plain:
            break
diff = None if face is None or plain is None else sum(a != b for a, b in zip(face, plain))
good = diff is not None and diff < 16
print('page with portrait seen %s, without %s; party pixels differing %s %s' % (
    face is not None, plain is not None, diff, 'ok' if good else 'FAIL'))
print('->', 'ok' if good else 'FAIL')
sys.exit(0 if good else 1)
