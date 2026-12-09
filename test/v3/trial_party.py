"""R5: the trials' party changes (GBA ops 74/72; special $C0+n, $BA + $E7).

  python3 test/v3/trial_party.py in    # Kain's hub door: the others leave
  python3 test/v3/trial_party.py back  # his return: those who left come back

The party: Cecil (id 11), Kain (2: a fresh one, job class 1 opens his door),
Yang (7), Edward (5). "in": Zeromus beaten with Kain, warp below the door of
hub 351 (SNES $189, 12,35), step up: Kain must arrive alone at GBA 352 with
Cecil, Yang and Edward kept (EXT9 records) and marked (TRIAL_OUT). "back":
the three leave (special $C0+n) and the return switch (GBA 0xA08) is set
before the warp to the hub; its entry event must bring them back, HP kept,
the marks and records cleared.
"""
import re
import subprocess
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'tools')
from retro import Retro, CORES  # noqa: E402
import gba_events as ge  # noqa: E402

EXT9, TRIAL_OUT = 0x4000, 0x46E4
asm = open('build/u/field9.asm').read()
m = re.search(r'^F9Trg_ruin_hub351_back:\n\s+\.byte\s+([^\n]+)', asm, re.M)
back_sw = int(re.findall(r'\$([0-9a-f]{2})', m.group(1))[1], 16)   # FE sw
beat = ge.SW_BEAT['kain']
case = sys.argv[1] if len(sys.argv) > 1 else 'in'
party = 'e70be801e702e707e705'
if case == 'in':
    script = party + 'f2%02x' % beat + 'fe890c2480ff'
else:
    script = party + 'fdcbfdc7fdc5' + 'f2%02x' % back_sw + 'fe890c2380ff'
rom = 'build/test/v3/pool/party_%s.sfc' % case
subprocess.run(['python3', '-I', 'test/patch_event.py', 'rom/ff4u.sfc', rom, script], check=True)
e = Retro(CORES['.sfc'], rom, 'build/test/v3')
seq = {900: 'start', 1100: 'start', 1300: 'a'}
for f in range(2000):
    if f in seq:
        e.press(seq[f])
    e.run()


def ids(W):
    return [W[0x1000 + 0x40 * k] & 0x1F for k in range(5)]


def hp(W, cid):
    for k in range(5):
        if W[0x1000 + 0x40 * k] & 0x1F == cid:
            return W[0x1007 + 0x40 * k] | W[0x1008 + 0x40 * k] << 8
    return None


W = e.wram()
print('start: map %d:%02x pos %d,%d party %s' % (W[0x1701], W[0x1702], W[0x1706], W[0x1707], ids(W)))
if case == 'back':
    S = e.sram()
    print('before the hub: kept', [c for c in range(24) if S[EXT9 + 0x40 * c]],
          'marked %s' % S[TRIAL_OUT:TRIAL_OUT + 3].hex())
for k in range(12):
    if case == 'in' and k < 2:
        e.press('up', 16)
    else:
        e.press('a', 4)
    e.run(40)
W, S = e.wram(), e.sram()
kept = [c for c in range(24) if S[EXT9 + 0x40 * c]]
marks = S[TRIAL_OUT:TRIAL_OUT + 3].hex()
p = sorted(c for c in ids(W) if c)
print('end: map %d:%02x pos %d,%d party %s kept %s marked %s' % (
    W[0x1701], W[0x1702], W[0x1706], W[0x1707], ids(W), kept, marks))
e.frame_png('build/test/v3/pool/party_%s.png' % case)
if case == 'in':
    ok = p == [2] and kept == [5, 7, 11] and marks == 'a00800' and W[0x1701] == 1 and W[0x1702] != 0x89
else:
    ok = p == [2, 5, 7, 11] and kept == [] and marks == '000000' and (W[0x1701], W[0x1702]) == (1, 0x89)
print('->', 'ok' if ok else 'FAIL')
