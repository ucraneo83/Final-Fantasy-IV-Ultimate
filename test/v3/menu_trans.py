"""Menu window transitions (TransformWindow, CloseWindow): text tiles
(ex/menu_vwf.asm: $100-$2ff, blocks owned by one BG each) must never show
on a BG that does not own them. The window animations hid cells by writing
only the low byte (HideWindowRow / HideWindowCol, ClearText): a text cell
became tile $100 / $1ff, another BG's text ("CeCeCe" while the Status
window opened, 2026-12-19). Status and Items are opened and closed; every
2nd frame, no text tile may be on two BGs' maps at once.
Run from the repo root: python3 -I test/v3/menu_trans.py
"""
import sys
sys.path.insert(0, 'test')
from retro import Retro, CORES  # noqa: E402

OUT = 'build/test/v3/pool'
MAPS = {1: 0x6000, 2: 0x6800, 3: 0x7000, 4: 0x7800}
OPENING = bytes.fromhex("fa2ce91cfd00fec08c0b00")
r = bytearray(open('rom/ff4u.sfc', 'rb').read())
i0 = r.find(OPENING)
scr = bytes([0xFE, 0x2A, 8, 10, 0, 0xFF])
r[i0:i0 + len(scr)] = scr
open(OUT + '/menu_trans_t.sfc', 'wb').write(r)
e = Retro(CORES['.sfc'], OUT + '/menu_trans_t.sfc', 'build/test/v3')
for f in range(1760):
    if f in (900, 1100, 1300):
        e.press('start' if f < 1300 else 'a')
    e.run()
e.press('x')
e.run(90)
e.save_state(OUT + '/menu_trans.state')


def shared(V):
    """text tiles on more than one BG's visible 32 x 28 map"""
    owners = {}
    for bg, base in MAPS.items():
        for y in range(28):
            for x in range(32):
                a = (base + y * 32 + x) * 2
                t = V[a] | (V[a + 1] & 3) << 8
                if 0x100 <= t < 0x300:
                    owners.setdefault(t, set()).add(bg)
    return sorted(t for t, o in owners.items() if len(o) > 1)


bad = 0
for name, row, keys in (('Status', 3, 'a,b,b'), ('Items', 0, 'b')):
    e.load_state(OUT + '/menu_trans.state')
    e.run(2)
    for _ in range(row):
        e.press('down')
        e.run(10)
    e.press('a')
    worst = []
    for step in keys.split(',') + ['']:
        for k in range(40):
            e.run(2)
            s = shared(e.vram())
            if s and len(s) > len(worst):
                worst = s
        if step:
            e.press(step)
    bad += bool(worst)
    print('%-6s: text tiles on two BGs at once: %s %s' % (name, worst[:8] or 'none', 'FAIL' if worst else 'ok'))
print('->', 'ok' if not bad else 'FAIL')
sys.exit(0 if not bad else 1)
