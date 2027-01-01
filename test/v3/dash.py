"""Dash test (ex/dash9.asm): a new game to the first player control in
Baron Castle (state build/test/v3/dash_start.state, made again unless --reuse), then a walk in
each mode: tiles moved in 16 frames and the speed ($06ac).

Auto-Dash (as FF5 / FF6 Ultimate, user 2026-12-19):
  OFF (default)      walk: 1 tile, speed 0
  OFF + B            dash: 2 tiles, speed 1
  ON                 dash: 2 tiles
  ON + B             walk: 1 tile (holding B walks)
and the party's step frames (the leader's top-left tile, OAM $0472): a new
step every 8 frames walking, every 4 dashing (half a tile each, as
Advance: its dash changes step every 3-4 frames; ex/dash9.asm DashStep9;
play-test 2026-12-18: the dash kept the walk's steps).
python3 -I test/v3/dash.py [--reuse] [direction]"""
import ctypes as C
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from retro import Retro, CORES, BUTTONS  # noqa: E402

OUT = 'build/test/v3/'
STATE = OUT + 'dash_start.state'
CFG = 0x470E                    # DASH9_CFG: SRAM $70:470E (EXT9 + $70E), bit 0 Auto-Dash
MEM_SAVE_RAM = 0
os.makedirs(OUT, exist_ok=True)
ROM = next((a for a in sys.argv[1:] if a.endswith('.sfc')), '')
if ROM:
    sys.argv.remove(ROM)
e = Retro(CORES['.sfc'], ROM or 'rom/ff4u.sfc', OUT)


def control(W):
    return W[0x1700] == 3 and W[0x6d5] == 1 and W[0x6b1] == 0 and W[0x6ab] == 0


REUSE = "--reuse" in sys.argv
if REUSE:
    sys.argv.remove("--reuse")
if not (REUSE and os.path.exists(STATE)):
    for f in range(30000):
        if f in (900, 1100):
            e.press('start')
        elif f > 1300 and f % 24 == 0:
            e.press('a', 4)
        e.run()
        W = e.wram()
        if f > 1300 and f % 24 == 12 and (W[0x1701] << 8 | W[0x1702]) == 0x02b and control(W):
            # still in control 60 frames later (not between two event lines)
            e.run(60)
            if control(e.wram()):
                break
    e.save_state(STATE)
    e.frame_png(OUT + 'dash_start.png')
    print('start state at frame', f)


def sram_set(off, val):
    p = e.lib.retro_get_memory_data(MEM_SAVE_RAM)
    C.memmove(p + off, bytes([val]), 1)


def walk(d, cfg, b, n=16):
    e.load_state(STATE)
    e.run(1)
    sram_set(CFG, cfg)
    e.run(2)
    W = e.wram()
    x0, y0 = W[0x1706], W[0x1707]
    e.held = {BUTTONS[d]} | ({BUTTONS['b']} if b else set())
    sp, tiles = set(), []
    for _ in range(n):
        e.run(1)
        W = e.wram()
        sp.add(W[0x6ac])
        tiles.append(W[0x472])
    e.held = set()
    e.run(20)
    W = e.wram()
    changes = sum(1 for a, b2 in zip(tiles[4:], tiles[5:]) if a != b2)   # (after the start)
    return abs(W[0x1706] - x0) + abs(W[0x1707] - y0), sorted(sp), changes


d = sys.argv[1] if len(sys.argv) > 1 else 'left'
want = {('OFF', False): 1, ('OFF', True): 2, ('ON', False): 2, ('ON', True): 1}
ok = True
for (mode, b), tiles in want.items():
    got, sp, changes = walk(d, 1 if mode == 'ON' else 0, b, 36)
    steps = (7, 8) if tiles == 2 else (3, 4)     # step changes in 32 frames
    good = changes in steps
    ok &= good
    print(f"{mode:3s} {'+ B' if b else '   '}: {got} tiles in 36 frames, speed {sp}, "
          f"{changes} step changes in 32 frames (want {steps}) {'ok' if good else 'FAIL'}")
# OFF, B pressed and released mid-walk, both ways: the party still stops on
# a tile (scroll $065a / $065c a multiple of 16) and can walk again
for d2 in ('left', 'right'):
    for pattern in ((0, 13), (5, 30), (9, 21)):
        e.load_state(STATE)
        e.run(1)
        sram_set(CFG, 0)
        e.run(2)
        for f in range(40):
            e.held = {BUTTONS[d2]} | ({BUTTONS['b']} if pattern[0] <= f < pattern[1] else set())
            e.run(1)
        e.held = set()
        e.run(30)
        W = e.wram()
        aligned = W[0x65a] & 15 == 0 and W[0x65c] & 15 == 0 and W[0x6ab] == 0 and W[0x6d5] == 1
        ok &= aligned
        print(f"OFF, {d2}, B frames {pattern}: scroll {W[0x65a]:02x},{W[0x65c]:02x} stopped {W[0x6ab] == 0} "
              f"control {W[0x6d5]} {'ok' if aligned else 'FAIL'}")
e.frame_png(OUT + 'dash_end.png')
# out of Baron town at a run, onto the world map: there he walks, 16 frames a step (until w76
# the town's speed stayed on for as long as B was held: seen by the user, 2026-12-31)
OPENING = bytes.fromhex('fa2ce91cfd00fec08c0b00')
r = bytearray(open('rom/ff4u.sfc' if not ROM else ROM, 'rb').read())
i = r.find(OPENING)
r[i:i + 6] = bytes([0xFE, 0, 16, 28, 0, 0xFF])
open(OUT + 'pool/dash_out.sfc', 'wb').write(r)
e = Retro(CORES['.sfc'], OUT + 'pool/dash_out.sfc', OUT)
for f in range(1800):
    if f in (900, 1100, 1300):
        e.press('start' if f < 1300 else 'a')
    e.run()
e.held, at, fast = {BUTTONS['b'], BUTTONS['down']}, [], False
for f in range(330):
    e.run()
    W = e.wram()
    fast |= W[0x1700] == 3 and W[0x6ac] == 1
    if W[0x1700] == 0 and (not at or at[-1][1] != W[0x1707]):
        at.append((f, W[0x1707]))
e.held = set()
steps = [b[0] - a[0] for a, b in zip(at[1:], at[2:])]
good = fast and len(steps) >= 4 and set(steps) == {16} and e.wram()[0x6ac] == 0
ok &= good
print('out of the town at a run: frames a step on the world map', steps, 'ok' if good else 'FAIL')
print('->', 'ok' if ok else 'FAIL')
sys.exit(0 if ok else 1)
