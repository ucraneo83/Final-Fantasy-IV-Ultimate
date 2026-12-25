"""R5: each trial's last battle, from its translated trigger (boss room).

  python3 test/v3/trial_boss.py            # all but those run by their own
                                           # scripts (Cecil's: trial_cecil.py)
  python3 test/v3/trial_boss.py yang rosa  # some

For a trial, the event that sets its done switch is found in
tools/gba_events.py (after the translation), with its trigger and that
block's conditions. A test ROM's new game sets the block's switches, adds
the classes it asks for, and warps into the room: on the trigger's tile's
south neighbour (then a step up) or, for the map's entry trigger, on a cell
a warp into the room uses. Battles are won by setting the monsters' HP to 1.
Pass: the battle is seen and the done switch is set; also printed: where the
party ends (the hub, for the trials that warp back by script).
"""
import subprocess
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'tools')
from retro import Retro, CORES  # noqa: E402
import gba_actors as ga  # noqa: E402
import gba_events as ge  # noqa: E402
import gba_field as gf  # noqa: E402

g = open('vanilla_gba/ff4a.gba', 'rb').read()
ge.add_translated(g)
rom9 = gf.Rom(g)
SNES = {k: gf.FIRST_ID + i for i, (k, _) in enumerate(gf.NEW_MAPS)}
# a fresh character of a job class ($E7 argument)
ADD = {1: 0x02, 2: 0x03, 4: 0x05, 5: 0x06, 6: 0x07, 7: 0x08, 8: 0x09, 10: 0x0E,
       11: 0x03, 12: 0x12}
HUB = {"kain": 351, "cecil": 361, "cid": 377, "edge": 384, "edward": 390,
       "palom": 397, "rosa": 413, "rydia": 416, "yang": 418}


def crop(k):
    return gf.bbox(gf.load_map(rom9, k))[:2]


def plan(who):
    done = ge.SW_DONE[who]
    evs = [n for n, c in ge.EVENTS.items() if ("set", done) in ge.flat(c) and n.startswith("gs")]
    for tname, blocks in ge.TRIGGERS.items():
        for conds, ev in blocks:
            if ev in evs:
                return tname, conds, ev
    raise SystemExit("%s: no event sets switch %x" % (who, done))


DEBUG = '-v' in sys.argv
KILL = 0 if '-0' in sys.argv else 1     # the monsters' HP in battle
HARD = '-hard' in sys.argv         # the real boss (else formation 1)
ARRIVAL = {383: (5, 10)}        # Cid's last room: from his world map (GBA script 66)


def arrival(k):
    """A cell a warp into map k uses (GBA coordinates)."""
    if k in ARRIVAL:
        return ARRIVAL[k]
    for cmds in ge.EVENTS.values():
        for c in cmds:
            if c[0] in ("gbawarp_any", "gbawarp") and c[1] == k:
                return c[2], c[3]
    return None


def run(who):
    tname, conds, ev = plan(who)
    k = ge.EVENT_MAP[ev]
    if tname.endswith("_entry"):
        cell, step = arrival(k), False
    else:
        cells = [(x, y) for x, y, n in ge.MAP_TILES[k] if n == tname]
        x, y = max(cells, key=lambda c: c[1])        # the lowest one
        cell, step = (x, y + 1), True
    x0, y0 = crop(k)
    sx, sy = cell[0] - x0, cell[1] - y0
    mid = SNES[k]
    script = 'e70be801'                          # Cecil (paladin)
    for c in conds:
        if isinstance(c, tuple) and c[0] == "set":
            script += 'f2%02x' % c[1]
        elif isinstance(c, tuple) and c[0] == "party":
            script += 'e7%02x' % ADD[c[1]]
    script += 'fe%02x%02x%02x%02xff' % (mid & 0xFF, sx, sy, 0x80 if mid >= 0x100 else 0)
    print('== %s: trigger %s (map %d = $%03x, cell %d,%d%s), conds %s, event %s' % (
        who, tname, k, mid, sx, sy, ' + step up' if step else '', conds, ev), flush=True)
    rom = 'build/test/v3/pool/boss_%s.sfc' % who
    subprocess.run(['python3', '-I', 'test/patch_event.py', 'rom/ff4u.sfc', rom, script], check=True)
    if not HARD:                                 # the event's flow, not the boss:
        b = bytearray(open(rom, 'rb').read())   # its battle -> vanilla formation 1
        bt = [c[1] for c in ge.flat(ge.EVENTS[ev]) if c[0] == 'battle' and c[1] >= 512]
        n = 0
        for f in bt:
            pat = bytes((0xFD, 0xF0, 0xEC, f & 0xFF))
            i = b.find(pat, 0x100000)
            while i >= 0:
                b[i:i + 4] = b'\xe9\x01\xec\x01'
                n += 1
                i = b.find(pat, i + 4)
        open(rom, 'wb').write(b)
        print('   battles %s -> formation 1 (%d places)' % (bt, n))
    e = Retro(CORES['.sfc'], rom, 'build/test/v3')
    seq = {900: 'start', 1100: 'start', 1300: 'a'}
    for f in range(1500):
        if f in seq:
            e.press(seq[f])
        if f == 1450:
            for s in range(5):
                if e.wram()[0x1000 + 0x40 * s]:
                    e.poke(0x1007 + 0x40 * s, (9999).to_bytes(2, 'little') * 2)
        e.run()
    no = any(c[0] == "yesno" and ("set", ge.SW_DONE[who]) in ge.flat(c[3])
             for c in ge.EVENTS[ev])            # (the done switch: a "no" answer)
    for i in range(100):                         # the room's entry event (a
        W = e.wram()                             # scene) first: then the step
        if W[0x6D5] and not W[0x6B1]:
            break
        e.press('b' if no else 'a', 4)
        e.run(20)
    if step:
        e.press('up', 16)
        e.run(20)

    def sw(W, n):
        return W[0x1280 + n // 8] >> (n % 8) & 1

    battle, hub = 0, SNES[HUB[who]]
    for i in range(400):
        W = e.wram()
        bid = W[0x1800] | W[0x1801] << 8
        if bid:
            battle = max(battle, bid)
            for m in range(5):                       # the party never falls
                b = 0x2000 + m * 0x80
                if W[b + 9] | W[b + 10] << 8:
                    e.poke(b + 7, (9999).to_bytes(2, 'little') * 2)
                    e.poke(b + 0x1B, bytes([16, 99]))     # attack multiplier, hit %
            for m in range(5, 13):
                b = 0x2000 + m * 0x80
                if W[b + 7] | W[b + 8] << 8:
                    e.poke(b + 0x28, b'\x00\x00')         # defense multiplier, evade
                if W[b + 7] | W[b + 8] << 8 > KILL:
                    e.poke(b + 7, KILL.to_bytes(2, 'little'))
                    if not KILL:                         # KO status
                        e.poke(b + 3, bytes([W[b + 3] | 0x80]))
        e.press('b' if no and not battle else 'a', 4)   # (B: "no"; it turns
                                                         # pages too)
        for f in range(26):
            if bid:                                  # (a boss may hit for 9999)
                for m in range(5):
                    if W[0x2000 + m * 0x80 + 9]:
                        e.poke(0x2007 + m * 0x80, (9999).to_bytes(2, 'little'))
            e.run()
        W = e.wram()
        if DEBUG and i % 10 == 0:
            hp = [W[0x2000 + m * 0x80 + 7] | W[0x2000 + m * 0x80 + 8] << 8 for m in range(13)]
            print('   step', i, 'map $%03x' % (W[0x1701] << 8 | W[0x1702]), W[0x1706], W[0x1707],
                  'battle', bid, 'hp', hp, 'done', sw(W, ge.SW_DONE[who]), flush=True)
            e.frame_png('build/test/v3/pool/boss_%s_%03d.png' % (who, i))
        if sw(W, ge.SW_DONE[who]) and (W[0x1701] << 8 | W[0x1702]) == hub:
            break
    W = e.wram()
    e.frame_png('build/test/v3/pool/boss_%s.png' % who)
    at = W[0x1701] << 8 | W[0x1702]
    fights = any(c[0] == 'battle' for c in ge.flat(ge.EVENTS[ev]))
    ok = (battle or not fights) and sw(W, ge.SW_DONE[who])
    print('   battle seen %d, done %d, end map $%03x pos %d,%d%s -> %s' % (
        battle, sw(W, ge.SW_DONE[who]), at, W[0x1706], W[0x1707],
        ' (the hub)' if at == hub else '', 'ok' if ok else 'FAIL'), flush=True)
    return ok


fails = [w for w in ([a for a in sys.argv[1:] if not a.startswith('-')] or
                  [t for t, ms in ge.TRIALS.items() if not set(ms) & ga.VM_MAPS]) if not run(w)]
print('failed:', fails or 'none')
