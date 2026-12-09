"""R5: GBA op 6E map patches (special $72+k, ex/field9.asm Patch9).

  python3 test/v3/trial_patch.py shut   # Palom's room 400: the door (12,3)
  python3 test/v3/trial_patch.py open   # ... opened by Porom's statue
                                        # (and kept after a battle: the map
                                        # decoded again, the patch again)

Palom alone in GBA 400 (as test/v3/trial_twins.py), warped below the door
(12,4) facing up. "shut": a step up is refused. "open": the switch of GBA
flag 0x9C7 (Porom's statue) set first: the room's entry event applies the
patch (the layout byte at $7f5c71 + 3 * $100 + 12 becomes the patched
metatile) and the step up goes through the door (the exit: another map).
"""
import re
import subprocess
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'tools')
from retro import Retro, CORES  # noqa: E402
import gba_events as ge  # noqa: E402
import gba_field as gf  # noqa: E402

g = open('vanilla_gba/ff4a.gba', 'rb').read()
ge.add_translated(g)
SNES = {k: gf.FIRST_ID + i for i, (k, _) in enumerate(gf.NEW_MAPS)}
asm = open('build/u/field9.asm').read()
patched = int(re.search(r'^F9Patch_400:\n\s+\.byte\s+1,12,3,\$([0-9a-f]+)', asm, re.M).group(1), 16)
case = sys.argv[1] if len(sys.argv) > 1 else 'shut'
entry = ge.TRIGGERS['gs400_entry']
palom = next(c for c, ev in entry if ev and ('add', 8) in ge.EVENTS[ev]
             and not any(x[0] == 'patch' for x in ge.EVENTS[ev]))
opened = next(c for c, ev in entry if ev and any(x[0] == 'patch' for x in ge.EVENTS[ev]))
script = 'e70be801e708e709fdc8fdc9'
sets = [c[1] for c in palom if isinstance(c, tuple) and c[0] == 'set']
if case == 'open':
    sets += [c[1] for c in opened if isinstance(c, tuple) and c[0] == 'set']
script += ''.join('f2%02x' % s for s in sorted(set(sets)))
script += 'fe%02x0c0480ff' % (SNES[400] & 0xFF)
rom = 'build/test/v3/pool/patch_%s.sfc' % case
subprocess.run(['python3', '-I', 'test/patch_event.py', 'rom/ff4u.sfc', rom, script], check=True)
e = Retro(CORES['.sfc'], rom, 'build/test/v3')
seq = {900: 'start', 1100: 'start', 1300: 'a'}
for f in range(2000):
    if f in seq:
        e.press(seq[f])
    e.run()
for k in range(6):
    e.press('a', 4)
    e.run(30)
W = e.wram()
cell = W[0x15C71 + 3 * 0x100 + 12]
m0 = W[0x1701] << 8 | W[0x1702]
print('before: map $%03x pos %d,%d cell (12,3) = $%02x (patched $%02x)' % (
    m0, W[0x1706], W[0x1707], cell, patched), flush=True)
e.frame_png('build/test/v3/pool/patch_%s_0.png' % case)
if case == 'open':                      # a battle: the map reloads (decoded
    e.poke(0x15C71 + 3 * 0x100 + 12, b'\x0e')   # again: the patch again)
    e.poke(0x1CBCA, b'\xff')                      # the map's encounter rate
    e.poke(0xC0, b'\x01')                         # and the next step's battle
    e.press('down', 16)
    seen = 0
    for i in range(120):
        W = e.wram()
        if i == 10:
            e.frame_png('build/test/v3/pool/patch_battle.png')
        if W[0x1800] or W[0x1801]:
            seen = 1
            for m in range(5, 13):
                if W[0x2000 + m * 0x80 + 7] | W[0x2000 + m * 0x80 + 8] << 8 > 1:
                    e.poke(0x2000 + m * 0x80 + 7, b'\x01\x00')
            for m in range(5):
                if W[0x2000 + m * 0x80 + 9]:
                    e.poke(0x2007 + m * 0x80, (9999).to_bytes(2, 'little'))
        e.press('a', 4)
        e.run(26)
    W = e.wram()
    print('battle seen', seen)
    print('after a battle: map $%03x cell (12,3) = $%02x' % (
        W[0x1701] << 8 | W[0x1702], W[0x15C71 + 3 * 0x100 + 12]), flush=True)
    cell = W[0x15C71 + 3 * 0x100 + 12]
    if W[0x1707] > 4:
        e.press('up', 16)                         # back below the door
        e.run(20)
e.press('up', 20)
e.run(120)
W = e.wram()
m1 = W[0x1701] << 8 | W[0x1702]
print('after up: map $%03x pos %d,%d' % (m1, W[0x1706], W[0x1707]), flush=True)
e.frame_png('build/test/v3/pool/patch_%s_1.png' % case)
if case == 'shut':
    ok = m0 == SNES[400] and cell != patched and m1 == m0 and (W[0x1706], W[0x1707]) == (12, 4)
else:
    ok = m0 == SNES[400] and cell == patched and (m1 != m0 or W[0x1707] < 4)
print('->', 'ok' if ok else 'FAIL')
