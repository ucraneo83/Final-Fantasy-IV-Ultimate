"""R5: Kain's trial boss room (GBA 360, SNES $192), translated from its map
script: the entry event plays the scene and battle 744; once won, special
$BB runs the entry script again, which now takes the way back to the hub
(GBA 351 = SNES $189, 12,35) with Kain's trial done (switch $6E).

  python3 test/v3/trial_kain.py        # the whole room: scene, battle, back
  python3 test/v3/trial_kain.py after  # beaten switch set first: straight back
"""
import re
import subprocess
import sys
sys.path.insert(0, 'test')
from retro import Retro, CORES  # noqa: E402

SW_DONE_KAIN = 0x70
asm = open('build/u/field9.asm').read()
m = re.search(r'^F9Trg_gs360_entry:\n\s+\.byte\s+([^\n]+)', asm, re.M)
trg = [int(x, 16) for x in re.findall(r'\$([0-9a-f]{2})', m.group(1))]
beaten = trg[1]                          # first block: $FE sw (set) -> the way back
after = len(sys.argv) > 1 and sys.argv[1] == 'after'
script = (('f2%02x' % beaten) if after else '') + 'fe92050a80ff'
rom = 'build/test/v3/pool/kain.sfc'
subprocess.run(['python3', '-I', 'test/patch_event.py', 'rom/ff4u.sfc', rom, script], check=True)
e = Retro(CORES['.sfc'], rom, 'build/test/v3')
seq = {900: 'start', 1100: 'start', 1300: 'a'}
for f in range(1400):
    if f in seq:
        e.press(seq[f])
    if f == 1350:
        e.poke(0x1007, (9999).to_bytes(2, 'little') * 2)
    e.run()


def sw(W, n):
    return W[0x1280 + n // 8] >> (n % 8) & 1


def hp(W, k):
    b = 0x2000 + k * 0x80
    return W[b + 7] | W[b + 8] << 8


battle = 0
for step in range(300):
    W = e.wram()
    bid = W[0x1800] | W[0x1801] << 8
    if bid and any(hp(W, k) > 1 for k in range(5, 13)):
        for k in range(5, 13):
            if hp(W, k) > 1:
                e.poke(0x2000 + k * 0x80 + 7, b'\x01\x00')
    if bid:
        battle = max(battle, bid)
    # "Fight Cecil?": no (the trial passes by refusing): B, which also
    # turns the pages before it (A there would answer yes)
    e.press('a' if battle else 'b', 4)
    e.run(26)
    W = e.wram()
    mid = W[0x1702] | W[0x1701] << 8
    if step % 20 == 0:
        print('step', step, 'map %03x' % mid, 'pos', W[0x1706], W[0x1707],
              'battle %x' % bid, 'beaten', sw(W, beaten), 'done', sw(W, SW_DONE_KAIN), flush=True)
    if W[0x1701] and W[0x1702] == 0x89:              # hub 351
        break
W = e.wram()
e.frame_png('build/test/v3/pool/kain_end.png')
ok = W[0x1701] and W[0x1702] == 0x89 and (W[0x1706], W[0x1707]) == (12, 35)
print('end map %d:%02x pos %d,%d battle seen %x beaten %d done %d -> %s' % (
    W[0x1701], W[0x1702], W[0x1706], W[0x1707], battle, sw(W, beaten), sw(W, SW_DONE_KAIN),
    'ok' if ok and (after or (battle and sw(W, SW_DONE_KAIN))) else 'FAIL'))
