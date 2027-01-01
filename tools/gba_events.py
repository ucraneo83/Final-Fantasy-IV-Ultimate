"""FF4 Ultimate P4 A4: the new areas' events, written by hand from the GBA
scripts (the GBA script VM is only partly decoded; each event names the GBA
script it follows). Compiled by tools/gba_field.py into field9.asm:

  EvtPtr9       24-bit pointers to the extended event scripts
  ExtTrig9Ptrs  24-bit pointers to the extended trigger scripts
  DlgPtrMap9    per new map: its dialogue table (GBA strings, `EF n`)

and into each new map: its entry trigger script (MapExt9 +22) and tile
triggers (trigger records x, y, $FF, trigger script, 0).

Event commands (SNES event bytes, field/event.asm):
  ("text", gba_string)        EF n: n = the string's index in the map's table
  ("set", sw) / ("clear", sw) F2 sw / F3 sw
  ("battle", formation)       EC n, with FD F0 first for 512+
  ("give", snes_item)         E0 n (< $100) or FC n ($100+)
  ("gbawarp", gba_map, x, y, dir)   the same, to a new map's GBA cell
  ("warp", snes_map, x, y, dir, half[, vehicle])   FE map x|dir<<6 y flags
                              (world maps: map $FB + world; vehicle 6 = whale)
  ("wait", frames8)           E9 n (n x 8 frames)
  ("special", n)              FD n
  ("fade",)                   DA (the screen's light, on or off)
  ("add", id)                 E7 id: add character (after FD $BA: only one
                              that left for a trial, FD $C0+id)
  ("song", n)                 FA n
  ("yesno", gba_string, yes_cmds, no_cmds)   F8 n, yes, FF, no (new maps:
                              the question is a map string; ends the event)
Trigger script: list of (conditions, event): conditions are switch ids
(switch clear), ("set", sw) or ("party", job class); the first block whose
conditions hold runs.
docs/p4_plan.md "A4 design".
"""

# event switches (free: $58-$E0); GBA flag in the comment
SW_COT_SEEN = 0x58              # 0x8F8: the entrance scene was seen
SW_COT_GATE = {                 # 0x8F2-0x8F6: a gate's trial is done
    "bard": 0x59, "black": 0x5A, "white": 0x5B, "engineer": 0x5C, "monk": 0x5D}

NEW_ITEM_SHIFT = 0x10           # GBA items $FC+ are SNES $10C+ (tools/gba_data.py)

# Cave of Trials B8 (GBA map 432, script 1127): the five gates. GBA string
# 0x13B7 is the second line of every gate ("To approach me, ...").
JOB = {"bard": 4, "monk": 6, "black": 7, "white": 8, "engineer": 10}   # SNES classes
COT_GATES = [
    # role, (x, y), GBA string, formation, GBA reward item, reward string
    ("bard", (12, 22), 0x13B2, 720, 0xFD, 0x13BA),
    ("black", (10, 15), 0x13B3, 721, 0xFE, 0x13BB),
    ("white", (19, 9), 0x13B4, 722, 0xFF, 0x13BC),
    ("engineer", (28, 15), 0x13B5, 723, 0x100, 0x13BD),
    ("monk", (26, 22), 0x13B1, 719, 0xFC, 0x13B9),
]

ASKED = set()     # the yes / no questions' strings: their box opens at once
EVENTS = {}       # name -> command list
TRIGGERS = {}     # name -> [(conditions, event name or None)]
MAP_ENTRY = {}    # GBA map -> trigger name
MAP_TILES = {}    # GBA map -> [(x, y, trigger name)]
MAP_PROPS = {}    # GBA map -> {(x, y): (byte0, byte1)} property overrides

# (its entrance 424 and its last floor 432 keep Advance's own scripts: ex/vm9.asm)
MAP_PROPS[432] = {(18, 16): (0x0B, 0x00)}       # save point (SNES event $76)


def compile_events(strings_of_map):
    """strings_of_map(gba_map) -> (string index function). Returns
    (event bytes by name, trigger bytes by name). An event's strings are put
    in the table of the map it runs on (EVENT_MAP)."""
    out = {}
    for name, cmds in EVENTS.items():
        gmap = EVENT_MAP[name]
        b = bytearray(cmd_bytes(cmds, gmap, strings_of_map))
        b.append(0xFF)
        out[name] = bytes(b)
    return out


def cmd_bytes(cmds, gmap, strings_of_map):
    b = bytearray()
    if True:
        for c in cmds:
            op = c[0]
            if op == "text":
                b += bytes((0xEF, strings_of_map(gmap, c[1])))
            elif op == "set":
                b += bytes((0xF2, c[1]))
            elif op == "clear":
                b += bytes((0xF3, c[1]))
            elif op == "battle":
                f = c[1]
                if f >= 512:
                    b += bytes((0xFD, 0xF0))
                b += bytes((0xEC, f & 0xFF))
            elif op == "give":
                it = c[1]
                b += bytes((0xFC, it - 0x100) if it >= 0x100 else (0xE0, it))
            elif op == "gbawarp":                       # a GBA map and cell
                _, gm, gx, gy, d = c
                m, x, y, half = WARP_RESOLVE(gm, gx, gy)
                b += bytes((0xFE, m, (d << 6) | x, y, 0x80 if half else 0))
            elif op == "gbawarp_any":                   # a GBA warp (op 03/04)
                _, gm, gx, gy, d = c
                if gm == 2:                             # the moon (GBA = SNES + (-6, 12))
                    b += bytes((0xFE, 0xFD, (gx + 6) % 64, (gy - 12) % 64, 0))
                else:
                    try:
                        m, x, y, half = WARP_RESOLVE(gm, gx, gy)
                    except KeyError:                    # not a new map (Cid's world)
                        continue
                    b += bytes((0xFE, m, (d << 6) | x, y, 0x80 if half else 0))
            elif op == "warp":
                _, m, x, y, d, half = c[:6]
                veh = c[6] if len(c) > 6 else 0        # 6: in the Lunar Whale
                b += bytes((0xFE, m, (d << 6) | x, y, (0x80 if half else 0) | veh))
            elif op == "wait":
                b += bytes((0xE9, c[1]))
            elif op == "shop":
                b += bytes((0xED, c[1]))
            elif op == "raw":
                b += c[1]
            elif op == "special":
                b += bytes((0xFD, c[1]))
            elif op == "fade":
                b += b"\xda"
            elif op == "add":                           # $E7: add character
                b += bytes((0xE7, c[1]))
            elif op == "pmove":                         # the player's steps,
                if c[1]:                                # through walls
                    b += b"\xc8" + bytes(0xC0 + d for d in c[1]) + b"\xc9"   # ($c8 ...)
            elif op in ("status_on", "status_off"):    # GBA ops 95 / 8D: the
                st = c[1]                               # party's status (one
                if st >> 8:                             # twin in it): float
                    assert st == 0x4000, hex(st)        # FD $a6 / $a7, else
                    b += bytes((0xFD, 0xA6 if op == "status_on" else 0xA7))
                else:                                   # E4 m / E3 ~m
                    b += bytes((0xE4, st) if op == "status_on" else (0xE3, ~st & 0xFF))
            elif op == "patch":                         # GBA op 6E: FD $72 + k,
                b += bytes((0xFD, PATCH_SPECIAL + PATCHES[gmap].index(c[1:])))
            elif op == "randwarp":                      # GBA op 96: FD $A9 n L,
                alts = [cmd_bytes([w], gmap, strings_of_map) + b"\xff" for w in c[1]]
                n = len(alts[0])                        # then n warps (each
                assert all(len(x) == n for x in alts) and n * len(alts) < 250  # ends)
                b += bytes((0xFD, 0xA9, len(alts), n)) + b"".join(alts)
            elif op == "useitem":                       # GBA ops 18/19: $F7 n
                _, it, ok, no = c                       # (FD $AC first for
                if it >= 0x100:                         # $100 + n); with both
                    b += bytes((0xFD, 0xAC))            # paths: FD $AD, $F7 n L,
                if ok is None:                          # the L bytes with the
                    b += bytes((0xF7, it & 0xFF))       # item, then the rest
                else:                                   # and a step back
                    yes = cmd_bytes(ok, gmap, strings_of_map) + b"\xff"
                    assert len(yes) < 256
                    b += bytes((0xFD, 0xAD, 0xF7, it & 0xFF, len(yes))) + yes
                    b += cmd_bytes(tuple(no) + (("back",),), gmap, strings_of_map)
            elif op == "ifsw":                          # GBA op 25: FD $AA s L
                body = cmd_bytes(c[2], gmap, strings_of_map)   # (s set) / $AB
                on = isinstance(c[1], tuple)                    # (clear), then
                sw = c[1][1] if on else c[1]                    # L bytes
                b += bytes((0xFD, 0xAA if on else 0xAB, sw, len(body))) + body
            elif op == "back":                          # a step back: FD $AE
                b += b"\xfd\xae\xc8\xc2\xc9\xff\xc8\xc3\xc9\xff\xc8\xc0\xc9\xff\xc8\xc1\xc9"
            elif op == "song":
                b += bytes((0xFA, c[1]))
            elif op == "yesno":
                _, q, yes, no = c
                ASKED.add(q)
                b += bytes((0xF8, strings_of_map(gmap, q)))
                b += cmd_bytes(yes, gmap, strings_of_map) + b"\xff"
                b += cmd_bytes(no, gmap, strings_of_map)
            else:
                raise ValueError(op)
    return bytes(b)


def trigger_bytes(name, event_index):
    b = bytearray()
    for conds, ev in TRIGGERS[name]:
        for c in conds:
            if isinstance(c, tuple) and c[0] in ("status", "nostatus"):
                hi = c[1] >> 8                  # $fc/$fb m: status 1 bits m,
                code = (0xFC if c[0] == "status" else 0xFB) - (2 if hi else 0)
                b += bytes((code, hi or c[1]))  # $fa/$f9: status 2 (has / not)
            elif isinstance(c, tuple):
                b += bytes(({"set": 0xFE, "party": 0xFD}[c[0]], c[1]))
            else:
                b += bytes((c,))
        e = 0xFFFF if ev is None else event_index[ev]
        assert ev is None or e < 0xFFFF
        b += bytes((0xFF, e & 0xFF, e >> 8))       # the event: 16-bit
    return bytes(b)


# Once the Giant of Babil has fallen (switch $48, set by event $E6) the Hall of
# Prayers and the foot of Mt. Ordeals are Advance's own maps with their scripts
# (gba_field.py HALL): who is not in the party waits there and joins; then the path
# to the Cave of Trials opens. Their ways out, and the Cave's door:
SW_GIANT = 0x48
SNES_TILES = {}                                 # vanilla maps' extra triggers
SKIP_EXITS = set()                              # (GBA map, exit index) not converted
EVENT_MAP = {}
for _n, _k, _exits, _cells, _to in (
        ("hall_out", 110, (0,), [(6, 13)], ("warp", 0x88, 11, 5, 2, 0)),
        ("foot_up", 111, (0,), [(19, 10)], ("warp", 0x85, 10, 24, 0, 0)),
        ("foot_out", 111, (1,), [(20, 32), (21, 32), (20, 33), (21, 33)], ("warp", 0xFB, 218, 200, 0, 0)),
        ("path_up", 423, (0,), [(19, 10)], ("warp", 0x85, 10, 24, 0, 0)),
        ("path_out", 423, (1,), [(20, 32), (21, 32), (20, 33), (21, 33)], ("warp", 0xFB, 218, 200, 0, 0)),
        ("cot_door", 423, (2,), [(13, 11)], ("gbawarp", 424, 7, 18, 0))):
    EVENTS[_n] = [_to]
    EVENT_MAP[_n] = _k
    TRIGGERS[_n] = [([], _n)]
    MAP_TILES.setdefault(_k, []).extend(c + (_n,) for c in _cells)
    SKIP_EXITS |= {(_k, x) for x in _exits}

# Lunar Ruins entrance (GBA 422, script 1208): every entry starts a new run
# (special $BD: the floor lists shuffled, per-run state cleared). The
# first-visit narration and music: R6.
EVENTS["ruin_entry"] = [("special", 0xBD)]
TRIGGERS["ruin_entry"] = [([], "ruin_entry")]
MAP_ENTRY[422] = "ruin_entry"

# The cleared game (docs/p4_plan.md R3): GBA flags 0x988 (cleared) and
# 0x989-0x991 (Zeromus beaten with Kain, Rosa, Rydia, Edward, Yang, Palom,
# Porom, Cid, Edge), set after the credits by ClearedGame9 (ex/field9.asm).
SW_CLEARED = 0x60
SW_BEAT = {"kain": 0x61, "rosa": 0x62, "rydia": 0x63, "edward": 0x64, "yang": 0x65,
           "palom": 0x66, "porom": 0x67, "cid": 0x68, "edge": 0x69}
# The event goes on after the credits, as on Advance (its scripts 67 and 1128,
# then its save mode; ex/clear9.asm has the specials): the first time the moon by
# the Lunar Ruins' entrance (GBA moon 40,7 = SNES 46,59; the world trigger is in
# field/trigger.asm) with its colours and the dust; then, on black (Advance shows
# no map either), what has come out, a message per member whose door opens, the
# question; NO or no save: a second question; then the title.
CLEAR_MAP = 422
EVENTS["ending_clear"] = [("warp", 0xFD, 46, 60, 0, 0), ("special", 0xAF),
                          ("gbawarp", CLEAR_MAP, 14, 15, 2), ("special", 0xB5), ("fade",),
                          ("text", 4323), ("special", 0xB0)]
EVENTS["clear_text"] = [("gbawarp", CLEAR_MAP, 14, 15, 2), ("special", 0xB5), ("fade",), ("special", 0xB0)]
# doors: Cecil, Kain, Rosa, Rydia, Edge, Cid, Yang, the twins, Edward
for _k in range(9):
    EVENTS["clear_seal%d" % _k] = [("text", 4324 + _k), ("special", 0xB0)]
EVENTS["clear_ask"] = [("yesno", 4333, [("special", 0xB1)], [("special", 0xB2)])]
EVENTS["clear_ask2"] = [("yesno", 4334, [("special", 0xB3)], [("special", 0xB4)])]

# Lunar Ruins hubs (GBA scripts 1199-1207; docs/notes/lunar_ruins.md section
# 4): the save point (8,39), the warp pad (16,39: "Warp?", to the moon by
# the entrance, GBA 39,7 = SNES 45,59) and the trial door (12,34). The door
# opens for the character who beat Zeromus (switch) when its job class is
# in the party and its trial is not done; otherwise the door's portrait
# and "It won't open...". The hub's own exit 1 (into the trial) is dropped:
# the door's event warps instead. Trial done switches: GBA 0x9BC-0x9C4.
SW_DONE = {"cid": 0x6A, "edge": 0x6B, "edward": 0x6C, "yang": 0x6D, "palom": 0x6E,
           "rosa": 0x6F, "kain": 0x70, "cecil": 0x71, "rydia": 0x72}
CLASS = {"kain": 1, "edward": 4, "rosa": 5, "yang": 6, "palom": 7, "porom": 8,
         "cecil": 9, "cid": 10, "rydia": 11, "edge": 12}
HUBS = [
    # GBA hub, who, portrait string, trial entry (GBA map, x, y) or None
    (351, "kain", 0x15A4, (352, 17, 28)),
    (361, "cecil", 0x15A7, (362, 7, 24)),
    (377, "cid", 0x15A9, None),             # Cid's trial: GBA world 350
    (384, "edge", 0x15A3, (385, 13, 41)),
    (390, "edward", 0x15A5, (391, 16, 30)),
    (397, "palom", 0x15A8, (398, 22, 43)),  # Palom and Porom
    (413, "rosa", 0x15AA, (414, 20, 43)),
    (416, "rydia", 0x15A6, (417, 29, 57)),
    (418, "yang", 0x15A2, (419, 17, 58)),
]
OPEN_DOORS = set()                          # (map, x, y): an event's door that always opens (the
                                            # portrait stands in the way of a shut one): it has its
                                            # open picture as he steps in, as any door
for hub, who, portrait, entry in HUBS:
    # (since 2026-12-25 Advance's own script runs there, ex/vm9.asm: its pads, its
    # portrait in the way of the door while that is shut; only the way in is here)
    n = "ruin_hub%d" % hub
    blocks = []
    if entry or who == "cid":                 # (Cid's: the overworld, ex/cid9.asm)
        EVENTS[n + "_open"] = [("special", 0xBC)] + (
            [("gbawarp", entry[0], entry[1], entry[2], 0)] if entry else [("special", 0xB6), ("warp", 0xFB, 221, 97, 0, 0)])
        EVENT_MAP[n + "_open"] = hub
        if who != "kain":                       # (his script does it: he goes alone)
            TRIGGERS[n + "_door"] = [([], n + "_open")]
            MAP_TILES.setdefault(hub, []).append((12, 34, n + "_door"))
            OPEN_DOORS.add((hub, 12, 34))
    MAP_PROPS[hub] = {(8, 39): (0x0B, 0x00)}             # save point
    SKIP_EXITS.add((hub, 1))
# the bottom floor (GBA 420, script 1216): save point (7,26), warp pad (7,38)
# (and the pad, 7,38, by its script)
MAP_PROPS[420] = {(7, 26): (0x0B, 0x00)}
WARP_RESOLVE = None                         # set by tools/gba_field.py

# R5: the trials' map scripts, translated (tools/gba_script.py). Fixed
# flags: cleared, beaten with X, trial done.
# per trial (its maps): a trial's per-run flags share switches $A0-$DF with
# the other trials' (a trial is played through once entered: the door's
# event clears them, special $BC)
TRIALS = {"kain": range(351, 361), "cecil": range(361, 377), "cid": range(377, 384),
          "edge": range(384, 390), "edward": range(390, 397), "palom": range(397, 413),
          "rosa": (413, 414, 415), "rydia": (416, 417), "yang": (418, 419)}
import gba_actors  # noqa: E402
TRIALS.update({"floor%d" % ks[0]: ks for ks in gba_actors.FLOORS})      # (and the ruins' floors, the same way)
FIXED_FLAGS = {0x988: SW_CLEARED}
FIXED_FLAGS.update({0x989 + i: SW_BEAT[w] for i, w in enumerate(
    ("kain", "rosa", "rydia", "edward", "yang", "palom", "porom", "cid", "edge"))})
FIXED_FLAGS.update({0x8F8: SW_COT_SEEN, 0x8F2: SW_COT_GATE["bard"], 0x8F3: SW_COT_GATE["black"],
                    0x8F4: SW_COT_GATE["white"], 0x8F5: SW_COT_GATE["engineer"], 0x8F6: SW_COT_GATE["monk"]})
FIXED_FLAGS.update({0x9BC + i: SW_DONE[w] for i, w in enumerate(
    ("cid", "edge", "edward", "yang", "palom", "rosa", "kain", "cecil", "rydia"))})
TRANSLATE_WARN = []
# GBA op 6E (map tiles: x, y, layer, w, h, source) -> special $72 + k: the
# map's patch k (ex/field9.asm Patch9; cells from tools/gba_field.py)
PATCH_SPECIAL, PATCH_MAX = 0x72, 0xA6 - 0x72
PATCHES = {}                                # GBA map -> [patch args]
# Palom and Porom: L/R swaps the twins (ex/sram9.asm TwinCheck9). Its event
# is built in save ram (RAM_EVENTS: no bytes in the ROM); the first
# destinations (GBA native 0xFB): Palom's 400 (11,10), Porom's 406 (5,10).
TWIN_SW = None
TWIN_PRESETS = [(400, 11, 10), (406, 5, 10)]
RAM_EVENTS = {"twin_swap": 0x7046F0}
EVENTS["twin_swap"] = []
EVENT_MAP["twin_swap"] = 398
# no auto (entry) events: Cid's towns warp to his world map (GBA 350, not
# imported) when the trial's time runs out
NO_AUTO = set(range(378, 383))
# his world's ways into the towns (GBA world exits, 0x0F2258), and the deck
for _k, _x, _y, _d in ((378, 16, 29, 0), (379, 15, 30, 0), (380, 16, 26, 0), (381, 17, 31, 0), (382, 17, 32, 0), (383, 5, 10, 2)):
    EVENTS["cid_%d" % _k] = [("gbawarp", _k, _x, _y, _d)]
    EVENT_MAP["cid_%d" % _k] = _k


def flat(cmds):
    """Commands with the ones nested in ifsw / useitem / yesno."""
    for c in cmds:
        yield c
        if c[0] == "ifsw":
            yield from flat(c[2])
        elif c[0] == "useitem":
            for sub in c[2:]:
                yield from flat(sub or ())
        elif c[0] == "yesno":
            for sub in c[2:]:
                yield from flat(sub)


def warp_dests():
    """GBA map -> {(x, y)}: the cells the translated events warp to."""
    out = {}
    for cmds in EVENTS.values():
        for c in flat(cmds):
            ws = c[1] if c[0] == "randwarp" else (c,) if c[0] in ("gbawarp", "gbawarp_any") else ()
            for w in ws:
                out.setdefault(w[1], set()).add((w[2], w[3]))
    return out


def add_translated(g):
    """Translate the trial maps' GBA scripts into EVENTS / TRIGGERS /
    MAP_TILES / MAP_ENTRY (once; tools/gba_field.py calls it first)."""
    import sys
    import gba_actors
    import gba_script as gs
    if TRANSLATE_WARN:
        return
    for who, maps in TRIALS.items():
        t = gs.Translator(g, FIXED_FLAGS)
        for k in maps:                          # with their people (ex/vm9.asm)
            if k in gba_actors.VM_MAPS and gs.map_script_id(g, k):
                gba_actors.compile_map(g, t, sys.modules[__name__], k)
        add_maps(gs, g, t, [k for k in maps if k not in gba_actors.VM_MAPS])
        if who == "palom":                      # the L/R swap is on (ex/sram9.asm)
            global TWIN_SW
            TWIN_SW = t.switch(0x95E)
        TRANSLATE_WARN.extend("%s: %s" % (who, w) for w in sorted(set(t.warn)))
    for name, cmds in EVENTS.items():           # each map's patches, numbered
        for c in flat(cmds):
            if c[0] == "patch":
                lst = PATCHES.setdefault(EVENT_MAP[name], [])
                if c[1:] not in lst:
                    lst.append(c[1:])
    for k, lst in PATCHES.items():
        assert len(lst) <= PATCH_MAX, "map %d: %d patches" % (k, len(lst))
    TRANSLATE_WARN.append("done")


def add_maps(gs, g, t, maps):
    for k in maps:
        sid = gs.map_script_id(g, k)
        if not sid:
            continue
        t.k = k                                     # (op 41: who the player is)
        entry, auto = [], []
        regs = sorted(t.map_script(sid), key=lambda r: r[0] == "object")   # objects last
        for i, (kind, x, y, w, h, blocks) in enumerate(regs):
            name = "gs%d_%d" % (k, i)
            trig = []
            for j, (conds, cmds) in enumerate(blocks):
                if not cmds:
                    trig.append((conds, None))
                    continue
                ev = "%s_%d" % (name, j)
                EVENTS[ev] = cmds
                EVENT_MAP[ev] = k
                trig.append((conds, ev))
            if kind == "leave":
                entry += trig
                continue
            if kind == "auto":                      # before the leave blocks
                if k not in NO_AUTO:
                    auto += [b for b in trig if b[1] is not None]
                continue
            if kind == "object":                    # not over a tile trigger
                taken = {(tx, ty) for tx, ty, _ in MAP_TILES.get(k, [])}
                cells = [(x + dx, y + dy) for dx in range(w) for dy in range(h)
                         if (x + dx, y + dy) not in taken]
                if not any(e for _, e in trig):
                    continue
                TRIGGERS[name] = trig + [([], None)]
                MAP_TILES.setdefault(k, []).extend((cx, cy, name) for cx, cy in cells)
                continue
            if not any(e for _, e in trig):         # (no effect: its cells
                continue                            # free for an object's)
            TRIGGERS[name] = trig + [([], None)]
            MAP_TILES.setdefault(k, []).extend(
                (x + dx, y + dy, name) for dx in range(w) for dy in range(h))
        entry = auto + entry
        if entry:
            TRIGGERS["gs%d_entry" % k] = entry + [([], None)]
            MAP_ENTRY[k] = "gs%d_entry" % k

# the map each event runs on (its dialogue table)
EVENT_MAP.update({"ruin_entry": 422})
EVENT_MAP.update({n: CLEAR_MAP for n in EVENTS if n == "ending_clear" or n.startswith("clear_")})
