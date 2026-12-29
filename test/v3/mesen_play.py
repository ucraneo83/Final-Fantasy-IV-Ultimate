"""The opening on Mesen beside snes9x: a new game, A pressed through it (Baron, the
flight, its battles, the castle), a picture and the place every 600 frames; both must
come by the same maps and neither may stand still. Mesen 2 as it is has no mapping for
an 8 MB LoROM (black screen): this needs a copy of it that has one (BaseCartridge.cpp:
banks $80-$FF the first 4 MB, $00-$7D the last) and a copy of the ROM with a header at
$7FC0, map mode $32, which it looks for.
Run from the repo root: python3 -I test/v3/mesen_play.py [rom [frames]]
"""
import os
import shutil
import subprocess
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'test/v3')
from retro import Retro, CORES, BUTTONS  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
N = int(sys.argv[2]) if len(sys.argv) > 2 else 24000
MESEN = os.environ.get('FF4U_MESEN', os.path.expanduser('~/emu/harness/mesenh-exlo'))
OUT = os.path.abspath('build/test/v3/mesen')
if not os.path.exists(MESEN):
    print('mesen_play: skipped (no Mesen with the mapping) -> ok')
    sys.exit()
shutil.rmtree(OUT, ignore_errors=True)
for d in ('/home/Saves', '/home/Firmware', '/pic'):
    os.makedirs(OUT + d)
b = bytearray(open(ROM, 'rb').read())
b[0x7FB0:0x8000] = b[0x407FB0:0x408000]
b[0x7FD5] = 0x32
open(OUT + '/t.sfc', 'wb').write(b)
LUA = '''
local w, f, held = emu.memType.snesWorkRam, 0, {}
local log = io.open("%(out)s/log.txt", "w")
emu.addEventCallback(function()
  local k = {}
  if (f >= 900 and f < 904) or (f >= 1100 and f < 1104) then k.start = true
  elseif f > 1300 and f %% 24 < 4 then k.a = true end
  emu.setInput(k, 0)
end, emu.eventType.inputPolled)
local function r(a) return emu.read(a, w, false) end
emu.addEventCallback(function()
  f = f + 1
  if f %% 60 == 0 then
    log:write(string.format("%%d %%d %%d %%d %%d %%d\\n", f, r(0x1700), r(0x1701) * 256 + r(0x1702), r(0x1706), r(0x1707), r(0x67a)))
    log:flush()
  end
  if f %% 600 == 0 then
    local p = io.open(string.format("%(out)s/pic/m%%05d.png", f), "wb"); p:write(emu.takeScreenshot()); p:close()
  end
  if f >= %(n)d then log:close(); emu.stop(0) end
end, emu.eventType.endFrame)
''' % {'out': OUT, 'n': N}
open(OUT + '/t.lua', 'w').write(LUA)
subprocess.run([MESEN, OUT + '/home', OUT + '/t.sfc', OUT + '/t.lua', '500'], stdout=subprocess.DEVNULL,
               stderr=subprocess.DEVNULL, timeout=520)
mesen = [tuple(map(int, l.split())) for l in open(OUT + '/log.txt') if len(l.split()) == 6]
e, snes = Retro(CORES['.sfc'], ROM, OUT), []
for f in range(N):
    e.held.clear()
    if 900 <= f < 904 or 1100 <= f < 1104:
        e.held.add(BUTTONS['start'])
    elif f > 1300 and f % 24 < 4:
        e.held.add(BUTTONS['a'])
    e.run()
    if f % 60 == 59:
        W = e.wram()
        snes.append((f + 1, W[0x1700], W[0x1701] << 8 | W[0x1702], W[0x1706], W[0x1707], W[0x67A]))
    if f % 600 == 599:
        e.frame_png(OUT + '/pic/s%05d.png' % (f + 1))


def places(rows):
    out = []
    for r in rows:
        if r[0] > 1500 and (not out or out[-1] != r[1:3]):
            out.append(r[1:3])
    return out


a, s, bad = places(mesen), places(snes), 0
n = min(len(a), len(s))
print('Mesen: %d frames, maps %s' % (mesen[-1][0] if mesen else 0, ' '.join('%d:%03x' % p for p in a)))
print('snes9x: maps %s' % ' '.join('%d:%03x' % p for p in s))
if not mesen or mesen[-1][0] < N - 60:
    bad += 1
    print('BAD  Mesen stopped at frame %d' % (mesen[-1][0] if mesen else 0))
if a[:n - 1] != s[:n - 1] or n < 4 or abs(len(a) - len(s)) > 1:
    bad += 1
    print('BAD  not by the same maps')
print('->', '%d BAD' % bad if bad else 'ok')
sys.exit(bool(bad))
