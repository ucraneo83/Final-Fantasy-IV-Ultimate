"""R5: the twins' status panels and gates (GBA ops 95 / 8D / 9A, the player's
moves of op 41; trigger conditions $fc/$fb, events $e4/$e3, $c8 $c0-$c3 $c9).

  python3 test/v3/trial_panel.py panel   # Palom steps on the panel (19,10)
                                         # from (20,10)
                                         # of GBA 401: she becomes a toad
  python3 test/v3/trial_panel.py shut    # the gap (24,16) as herself: one
                                         # step back, "can't pass"
  python3 test/v3/trial_panel.py toad    # as a toad: through, 5 steps up
"""
import subprocess
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'tools')
from retro import Retro, CORES  # noqa: E402
import gba_field as gf  # noqa: E402

SNES = {k: gf.FIRST_ID + i for i, (k, _) in enumerate(gf.NEW_MAPS)}
case = sys.argv[1] if len(sys.argv) > 1 else 'panel'
script = 'e70be801e708fdcb'                      # Palom alone (Cecil kept)
if case == 'toad':
    script += 'e420'
x, y = (20, 10) if case == 'panel' else (24, 17)
script += 'fe%02x%02x%02x80ff' % (SNES[401] & 0xFF, x, y)
rom = 'build/test/v3/pool/panel_%s.sfc' % case
subprocess.run(['python3', '-I', 'test/patch_event.py', 'rom/ff4u.sfc', rom, script], check=True)
e = Retro(CORES['.sfc'], rom, 'build/test/v3')
seq = {900: 'start', 1100: 'start', 1300: 'a'}
for f in range(2000):
    if f in seq:
        e.press(seq[f])
    e.run()


def state(tag):
    W = e.wram()
    st = [W[0x1003 + 0x40 * k] for k in range(5) if W[0x1000 + 0x40 * k]]
    print('%-6s map $%03x pos %d,%d status %s' % (tag, W[0x1701] << 8 | W[0x1702],
                                                  W[0x1706], W[0x1707], st), flush=True)
    e.frame_png('build/test/v3/pool/panel_%s_%s.png' % (case, tag))
    return W


W0 = state('start')
e.press('left' if case == 'panel' else 'up', 16)
for k in range(8):
    e.run(30)
    if k == 1:
        state('mid')
    e.press('a', 4)
W = state('end')
pos = (W[0x1706], W[0x1707])
toad = bool(W[0x1003] & 0x20)
ok = {'panel': toad and pos == (19, 10),
      'shut': not toad and pos == (24, 17),
      'toad': toad and pos == (24, 11)}[case] and (W[0x1701] << 8 | W[0x1702]) == SNES[401]
print('->', 'ok' if ok else 'FAIL')
