"""The leader's sprite never flickers (field/sprite.asm DrawPlayerSub): its
palette and tile lookups use tax with 16-bit indexes, and a caller's
accumulator high byte (b) left them wrong for one frame now and then
(another palette, tile $C0: Cecil flickered on the airship deck in the
opening, 2026-12-19). A new game's opening (the airship, map $0C0) to
frame 9000, A every 40 frames: on every frame the leader is shown (OAM 92,
93, 124, 125 at y < 240, not the blank tile $FF), its tiles are Cecil's
frames ($00-$1F) and its palette Cecil's (0).
Run from the repo root: python3 -I test/v3/leader_flicker.py
"""
import sys
sys.path.insert(0, 'test')
from retro import Retro, CORES  # noqa: E402

e = Retro(CORES['.sfc'], 'rom/ff4u.sfc', 'build/test/v3')
seen = bad = 0
first = None
for f in range(9000):
    if f in (900, 1100):
        e.press('start')
    elif f > 1300 and f % 40 == 0:
        e.press('a', 2)
    e.run()
    if f < 1400:
        continue
    W = e.wram()
    if W[0x1700] != 3 or (W[0x1702] | (W[0x1701] & 1) << 8) != 0xC0:
        continue
    ents = [W[a:a + 4] for a in (0x470, 0x474, 0x4F0, 0x4F4)]
    shown = [x for x in ents if x[1] < 240 and x[2] != 0xFF]
    if not shown:
        continue
    seen += 1
    wrong = [x for x in shown if x[2] >= 0x20 or (x[3] & 0x0E) != 0]
    if wrong:
        bad += 1
        first = first or (f, [bytes(x).hex() for x in ents])
print('frames with the leader shown on the airship: %d, wrong tiles or palette: %d %s' % (
    seen, bad, first or ''))
good = seen > 1000 and bad == 0
print('->', 'ok' if good else 'FAIL')
sys.exit(0 if good else 1)
