"""Maps with a floor far below (GBA map flags bit 5: Mt. Hobs, Mt. Ordeals, the
Giant, the way to the Land of Summons, its town, the Waterway's last cave, the
Moon's core) and the towers' and caves' colours (2026-12-22):
  - the party is seen on the ground (layer B was drawn over everybody);
  - the far layer is the GBA's, and BG2 scrolls at half BG1's speed from where
    Advance has it (ex/par9.asm); near a map's top edge, 40 lines above Advance's
    screen, the mountains' sky goes on (its last rows, ground, were there until
    2026-12-31: gba_field.py far_keys);
  - the BG palettes stay the tile set's (UpdateAnimPal put the SNES's lights
    over the GBA's colours), but for the lights Advance has in the towers, the
    Giant and the Whale (anims.py checks those).
  python3 -I test/v3/far_floor.py [rom]"""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, 'test')
sys.path.insert(0, 'tools')
import numpy as np  # noqa: E402
from retro import Retro, CORES  # noqa: E402

ARGS = [a for a in sys.argv[1:] if a != '-one']
OUT = 'build/test/v3/pool/far_'
# map, x, y (a walkable cell), GBA (dx, dy), 'seen': the party only, or None: colours only
MAPS = [(0x073, 10, 22, (3, 0)), (0x07F, 17, 14, (-1, -1)), (0x080, 20, 28, (0, -1)), (0x086, 18, 17, (0, 0)),
        (0x087, 16, 17, (3, -3)), (0x0B5, 16, 16, (1, 0)), (0x0B6, 7, 8, (1, 0)), (0x0BC, 15, 22, (-8, 0)),
        (0x136, 10, 7, (0, -1)), (0x137, 10, 11, (-1, -1)), (0x138, 18, 9, (1, 0)), (0x13A, 16, 18, (-1, 4)),
        (0x13C, 20, 16, (-2, 0)), (0x16E, 11, 15, (-6, -2)), (0x16F, 15, 16, (-6, -2)), (0x170, 16, 16, (-6, -4)),
        (0x171, 14, 16, (-5, -6)), (0x172, 15, 13, (-8, -4)),
        (0x0C1, 11, 17, 'seen'), (0x0C2, 12, 20, 'seen'),         # the ship: its deck under the party
        *((m, x, y, 'sky') for m, x, y in ((0x07F, 22, 7), (0x080, 22, 8), (0x085, 21, 7), (0x086, 19, 7), (0x087, 17, 8),
                                           (0x0F3, 28, 7))),      # (the last: Kain in the ending)
        (0x071, 17, 7, 'on 0 240'), (0x076, 16, 10, 'on 0 240'), (0x07E, 22, 7, 'on 0 240'), (0x08D, 8, 9, 'on 0 240'),
        (0x092, 5, 7, 'on 48 240'), (0x0C3, 14, 8, 'on 32 180'), (0x157, 15, 7, 'on 0 240'),
        (0x098, 16, 14, None), (0x114, 7, 7, None), (0x146, 16, 13, None), (0x0F0, 16, 16, None)]


LIT = {0x098, 0x114, 0x0B5, 0x0B6, 0x0BC}                           # Advance's tile sets 15 and 16
LIGHTS = [2 * c + b for c in [*range(0x18, 0x20), 0x2B, 0x3B, 0x4B] for b in (0, 1)]


def one(rom, m, x, y, par):
    r = '%s%03x.sfc' % (OUT, m)
    subprocess.run(['python3', '-I', 'test/patch_event.py', rom, r, 'fe%02x%02x%02x%02xff' % (
        m & 255, x, y, 128 if m > 255 else 0)], check=True, stdout=subprocess.DEVNULL)
    e, bad, pals = Retro(CORES['.sfc'], r, 'build/test/v3'), [], set()
    for f in range(1720):
        if f in (900, 1100):
            e.press('start')
        if f == 1300:
            e.press('a')
        e.run()
        if f > 1600:
            pal = bytearray(e.wram()[0xCDB:0xDDB])
            for k in LIGHTS if m in LIT else ():
                pal[k] = 0
            pals.add(bytes(pal[0x20:]))
    W = e.wram()
    if (W[0x1702], W[0x1706], W[0x1707]) != (m & 255, x, y):
        bad.append('not there')
    if len(pals) > 1:
        bad.append('its colours change')
    if par is not None:
        w, h, px = e.rgb()
        a = np.frombuffer(bytes(px), np.uint8).reshape(h, w, 3).copy()
        spr = [(W[0x300 + 4 * k], W[0x301 + 4 * k]) for k in range(128)]
        seen = any(108 <= sx <= 124 and 100 <= sy <= 118 for sx, sy in spr)
        cell = a[106:122, 112:128].reshape(-1, 3)
        vm = np.frombuffer(bytes(e.vram()), '<u2')
        # its sprite's colours are on the screen there: OBJ palette of the lead's entry
        objs = [k for k in range(128) if 108 <= spr[k][0] <= 124 and 100 <= spr[k][1] <= 118]
        cols = set()
        for k in objs:
            p = W[0x303 + 4 * k] >> 1 & 7
            for i in range(1, 16):
                c = W[0xDDB + 32 * p + 2 * i] | W[0xDDC + 32 * p + 2 * i] << 8
                cols.add(tuple(v * 255 // 31 >> 3 for v in (c & 31, c >> 5 & 31, c >> 10 & 31)))
        n = sum(tuple(int(v) >> 3 for v in q) in cols for q in cell)
        if not seen or n < 90:
            bad.append('the party is not seen (%d pixels)' % n)
    if par == 'sky':
        q = a[:36, :240].astype(int)                         # (x 240-255: dark, Advance has 15 cells)
        n = int(((q[..., 1] > q[..., 0] + 30) & (q[..., 1] > q[..., 2] + 30) | (q.max(-1) < 9)).sum())
        if n > 60:
            bad.append('no sky at the top: %d dots' % n)
    if isinstance(par, str) and par.startswith('on '):       # the picture goes on up there (gba_field.py GOES_ON)
        x0, x1 = map(int, par.split()[1:])
        n = float((a[:40, x0:x1].max(-1) < 9).mean())
        if n > 0.25:
            bad.append('black at the top: %d %%' % (100 * n))
    if isinstance(par, tuple):
        bg1 = [W[0x65A] | W[0x65B] << 8, W[0x65C] | W[0x65D] << 8]
        bg2 = [W[0x65E] | W[0x65F] << 8, W[0x660] | W[0x661] << 8]
        want = [((bg1[0] + 16 * par[0]) & 0x7FF) >> 1, ((bg1[1] + 16 * par[1]) & 0x7FF) // 2 - 20]
        if any((p - q) & 0x1FF for p, q in zip(bg2, want)):
            bad.append('BG2 at %s, not %s' % (bg2, want))
        t = np.frombuffer(bytes(W[0x14400:0x14C00]), '<u2').reshape(4, 256)
        lay = np.frombuffer(bytes(W[0x15C71:0x19C71]), np.uint8).reshape(64, 256)
        off = sum(vm[0x3000 + ((2 * cy) & 31) * 32 + ((2 * cx) & 31) + (0x400 if cx & 16 else 0) + (0x800 if cy & 16 else 0)]
                  != t[0, lay[cy, 0x80 + cx]] for cy in range(28) for cx in range(32))
        if off > 30:                                         # (moving tiles: a few)
            bad.append('%d cells of the far layer are not its own' % off)
    print('%s $%03x %s' % ('BAD ' if bad else 'ok  ', m, '; '.join(bad)), flush=True)


if '-one' in sys.argv:
    one(ARGS[0], *next(t for t in MAPS if '%03x' % t[0] == ARGS[1]))
    sys.exit()
ROM = ARGS[0] if ARGS else 'rom/ff4u.sfc'
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with ThreadPoolExecutor(4) as ex:
    R = list(ex.map(lambda t: subprocess.run(['python3', '-I', __file__, ROM, '%03x' % t[0], '-one'], capture_output=True, text=True), MAPS))
bad = 0
for t, r in zip(MAPS, R):
    l = [q for q in r.stdout.split('\n') if q[:4] in ('BAD ', 'ok  ')]
    bad += not l or l[0][:3] == 'BAD'
    print(l[0] if l else 'BAD  $%03x: %s' % (t[0], r.stderr[-200:]))
print('->', '%d BAD' % bad if bad else 'ok')
sys.exit(bool(bad))
