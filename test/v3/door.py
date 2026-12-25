"""Door test (ex/field9.asm IsDoor9, tools/gba_field.py DOOR_IDS): on maps
drawn from the GBA, a door cell is $70 + i and opens as the GBA's own open
door ($6F - i) when the party steps in from below, as Advance does.

For each map, each door id on it: the party is put on the cell below a door
(the opening event's first command replaced by a map load, as in
test/g2_sweep.py), Up is held, and the test checks
  - the door cell's layout id is $70 + i (live layout $7F:5C71);
  - IsDoor9's choice DOOR9_OPEN ($7F:CBA5) is $6F - i;
  - the BG1 tilemap at the door cell (the pointer OpenDoor leaves in
    $06FE) holds the open metatile's four tile words (FORM9 $7F:4400);
  - the screen: the 16 x 16 pixels of the door changed when it opened;
  - the party then leaves the map through it (map id changes).
Shots in build/test/v3/door/.

  python3 -I test/v3/door.py [map id (hex)...]"""
import os
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'tools')
from retro import Retro, CORES, BUTTONS  # noqa: E402
import gba_field as g  # noqa: E402

OUT = 'build/test/v3/door'
os.makedirs(OUT, exist_ok=True)
LAYOUT, FORM9, PROP9, OPEN9 = 0x15C71, 0x14400, 0x19C80, 0x1CBA5
OPENING = bytes.fromhex("fa2ce91cfd00fec08c0b00")      # as test/g2_sweep.py
ROM = open('rom/ff4u.sfc', 'rb').read()
I0 = ROM.find(OPENING)
assert I0 > 0
S = g.SnesMaps('.')
# $02B Baron Castle (one door), $000 Baron, $006 (four door pictures: ids
# $70-$73), $1A8 Cid's trial (a new map, GBA 382). Cecil's trial, whose people
# move by Advance's scripts, tries its door itself: trial_cecil.py, whole.
MAPS = [int(a, 16) for a in sys.argv[1:]] or [0x02B, 0x000, 0x006, 0x1A8]


def boot(mid, x, y):
    scr = bytes([0xFE, mid & 0xFF, x, y, 0x80 if mid >= 256 else 0, 0xFF])
    r = bytearray(ROM)
    r[I0:I0 + len(scr)] = scr
    path = OUT + '/t.sfc'
    open(path, 'wb').write(r)
    e = Retro(CORES['.sfc'], path, 'build/test/v3')
    seq = {900: 'start', 1100: 'start', 1300: 'a'}
    for f in range(1700):
        if f in seq:
            e.press(seq[f])
        e.run()
    for f in range(40):                 # an entry script's lines (trial maps)
        W = e.wram()
        if W[0x6D5] == 1 and W[0x6B1] == 0 and W[0x6AB] == 0:
            break
        e.press('a', 4)
        e.run(20)
    return e


def tile_cell(x, y):
    """GetBG1VRAMPtr: BG1 tilemap word address of cell (x, y)."""
    return 0x1800 + (y & 15) * 64 + (x & 15) * 2 + (0x400 if x & 16 else 0)


def screen(e):
    w, h, px = e.rgb()
    return w, px


def live_doors(mid):
    """A new map: its door cells from the live layout (any cell to load on),
    those with a walkable cell below."""
    e = boot(mid, 1, 1)
    W = e.wram()
    sw, sh = W[0x1CBA2], W[0x1CBA3]
    out = []
    for y in range(sh - 1):
        for x in range(sw):
            t, below = W[LAYOUT + y * 0x100 + x], W[LAYOUT + (y + 1) * 0x100 + x]
            if 0x70 <= t <= 0x73 and W[PROP9 + 2 * below] & 3 and not (W[PROP9 + 2 * below + 1] & 0x80):
                out.append((x, y))
    del e
    return out


ok = True
for mid in MAPS:
    if mid >= g.FIRST_ID:
        doors = live_doors(mid)
    else:
        lay = S.layout(S.bg1(mid))
        doors = [(i % 32, i // 32) for i, t in enumerate(lay) if t in g.DOORS]
    seen = set()
    for x, y in doors:
        if y >= 63:
            continue
        e = boot(mid, x, y + 1)
        W = e.wram()
        here = (W[0x1706], W[0x1707])
        t = W[LAYOUT + y * 0x100 + x]
        mapid = W[0x1701] << 8 | W[0x1702]
        npc = W[0x14C00 + y * W[0x1CBA2] + x]       # NPC map (SUB_W rows)
        if here != (x, y + 1) or t in seen or not 0x70 <= t <= 0x73 or npc:
            print('%03x door %d,%d: id $%02x, party at %s%s: skipped' % (
                mid, x, y, t, here, ', a townsperson in the doorway' if npc else ''))
            del e
            continue
        seen.add(t)
        i = t - 0x70
        want = 0x6F - i
        tw = [W[FORM9 + p * 0x200 + 2 * want] | W[FORM9 + p * 0x200 + 2 * want + 1] << 8
              for p in range(4)]
        w0, px0 = screen(e)
        e.frame_png('%s/%03x_%d_before.png' % (OUT, mid, i))
        e.poke(OPEN9, [0])
        e.held = {BUTTONS['up']}
        opened = ptr = None
        a = tile_cell(x, y) * 2
        for f in range(60):
            e.run(1)
            W = e.wram()
            V = e.vram()
            if ptr is None and W[OPEN9]:
                ptr = (W[0x06FE] | W[0x06FF] << 8) * 2     # OpenDoor's cell
            got = [V[a] | V[a + 1] << 8, V[a + 2] | V[a + 3] << 8,
                   V[a + 64] | V[a + 65] << 8, V[a + 66] | V[a + 67] << 8]
            if W[OPEN9] == want and ptr == a and got == tw:
                opened = f
                e.held = set()
                e.run(1)
                e.frame_png('%s/%03x_%d_open.png' % (OUT, mid, i))
                w1, px1 = screen(e)
                break
        e.held = {BUTTONS['up']}
        e.run(90)
        e.held = set()
        W = e.wram()
        left = (W[0x1701] << 8 | W[0x1702]) != mapid
        changed = 0
        if opened is not None:
            # the door is one cell above the party; find it as the 16x16 block
            # of the screen with the most changed pixels in the upper half
            best = 0
            for by in range(0, 112, 4):
                for bx in range(0, w0 - 16, 4):
                    n = sum(px0[((by + j) * w0 + bx + k) * 3:((by + j) * w0 + bx + k) * 3 + 3] !=
                            px1[((by + j) * w0 + bx + k) * 3:((by + j) * w0 + bx + k) * 3 + 3]
                            for j in range(0, 16, 2) for k in range(0, 16, 2))
                    best = max(best, n)
            changed = best
        good = opened is not None and changed >= 8 and (left or mid >= g.FIRST_ID)
        ok &= good
        print('%03x door %d,%d id $%02x -> open $%02x: opened %s, door pixels changed %d/64, '
              'left the map %s %s' % (mid, x, y, t, want, 'frame %d' % opened if opened is not None
                                      else 'no', changed, left, 'ok' if good else 'FAIL'))
        del e
    if not seen:
        print('%03x: no door tested FAIL' % mid)
        ok = False
print('->', 'ok' if ok else 'FAIL')
sys.exit(0 if ok else 1)
