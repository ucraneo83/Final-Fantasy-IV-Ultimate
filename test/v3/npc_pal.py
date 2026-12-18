"""NPC sprites (G5, ex/sprite9.asm NpcRec9 / LoadNPCPal9 / LoadNPC9 /
FindVar9, tools/gba_sprites.py npc_sets): each map with NPCs has its own OBJ
palettes 4-7, made from the graphics in each slot on that map, and each
NPC's graphic is loaded as the variant drawn for its slot. For each map
below, on a new game warped there (the opening's first command replaced by
a map load, as in test/g2_sweep.py), the test checks
  - OBJ palettes 4-7 in RAM ($0E5B) are the map's record;
  - every NPC graphic of the map is in OBJ vram as the variant of its slot
    (before 2026-12-18 FindVar9 only ever found a graphic's first variant).
Shots in build/test/v3/pool/npc_<map>.png.

  python3 -I test/v3/npc_pal.py [map id (hex) ...]"""
import os
import struct
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'tools')
from retro import Retro, CORES  # noqa: E402
import gba_field as gf  # noqa: E402
import gba_sprites as gs  # noqa: E402

OUT = 'build/test/v3/pool'
os.makedirs(OUT, exist_ok=True)
OPENING = bytes.fromhex("fa2ce91cfd00fec08c0b00")
ROM = open('rom/ff4u.sfc', 'rb').read()
I0 = ROM.find(OPENING)
assert I0 > 0
g = open('vanilla_gba/ff4a.gba', 'rb').read()
records, variants = gs.npc_sets(g, '.')
S = gf.SnesMaps('.')
d = 'field/data/'
prop = gf.asm_blocks(d + 'map_prop_jp.asm', 'MapProp')
npcs = gf.asm_blocks(d + 'npc_prop_jp.asm', 'NPCProp')
gid = gf.asm_blocks(d + 'npc_gfx_id_jp.asm', 'NPCGfxID')
# Dwarf Castle (the guards), Baron, map $006, Baron Castle's throne room
MAPS = [int(a, 16) for a in sys.argv[1:]] or [0x107, 0x108, 0x000, 0x006, 0x02c]


def start_cell(mid):
    best = None
    for (x, y), (b0, b1, kind) in S.cells(mid).items():
        if b0 & 3 and not kind and not b1 & 0x90 and 2 < x < 29 and 2 < y < 29:
            dd = abs(x - 16) + abs(y - 16)
            if best is None or dd < best[0]:
                best = (dd, x, y)
    return best[1], best[2]


ok = True
for mid in MAPS:
    x, y = start_cell(mid)
    scr = bytes([0xFE, mid & 0xFF, x, y, 0x80 if mid >= 256 else 0, 0xFF])
    r = bytearray(ROM)
    r[I0:I0 + len(scr)] = scr
    path = OUT + '/npc_t.sfc'
    open(path, 'wb').write(r)
    e = Retro(CORES['.sfc'], path, 'build/test/v3')
    for f in range(1700):
        if f in (900, 1100, 1300):
            e.press('start' if f < 1300 else 'a')
        e.run()
    e.run(30)
    e.frame_png('%s/npc_%03x.png' % (OUT, mid))
    W, V = e.wram(), e.vram()
    keys, pals = records[mid]
    want = b"".join(struct.pack("<16H", *c) for c in pals)
    pal_ok = bytes(W[0x0E5B:0x0E5B + 128]) == want
    p = prop[mid]
    half = 1 if mid >= 256 or p[10] & 0x80 else 0
    rec = npcs.get(p[3] + 256 * half, b"")
    obj = bytes(V[0x4200 * 2:0x6000 * 2])
    missing = []
    for j in range(0, len(rec) - 3, 4):
        if rec[j] == 0:
            break
        gr = gid.get(rec[j] + 256 * half, b"\0")[0]
        if gr < 0x0E or gr not in variants:
            continue
        key = keys[(rec[j + 3] & 0x0C) >> 2]
        data = dict(variants[gr]).get(key)
        if data and obj.find(data[:256]) < 0:
            missing.append('%02x/%02x' % (gr, key))
    good = pal_ok and not missing
    ok &= good
    print('%03x: palettes %s, NPC variants missing %s %s' % (
        mid, 'ok' if pal_ok else 'WRONG', sorted(set(missing)) or 'none', 'ok' if good else 'FAIL'),
        flush=True)
    del e
print('->', 'ok' if ok else 'FAIL')
sys.exit(0 if ok else 1)
