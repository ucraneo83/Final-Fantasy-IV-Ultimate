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
  ("warp", snes_map, x, y, dir, half[, vehicle])   FE map x|dir<<6 y flags
                              (world maps: map $FB + world; vehicle 6 = whale)
  ("wait", frames8)           E9 n (n x 8 frames)
  ("special", n)              FD n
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

EVENTS = {}       # name -> command list
TRIGGERS = {}     # name -> [(conditions, event name or None)]
MAP_ENTRY = {}    # GBA map -> trigger name
MAP_TILES = {}    # GBA map -> [(x, y, trigger name)]
MAP_PROPS = {}    # GBA map -> {(x, y): (byte0, byte1)} property overrides

# Cave of Trials entrance (GBA map 424, script 1119): "!?", "Step inside
# if you wish to test yourself", once.
EVENTS["cot_entry"] = [("text", 0x13AF), ("text", 0x13B0), ("set", SW_COT_SEEN)]
TRIGGERS["cot_entry"] = [([SW_COT_SEEN], "cot_entry"), ([], None)]
MAP_ENTRY[424] = "cot_entry"

# B8 gates (script 1127): the role's character in the party (GBA op 97) ->
# "To approach me..." and the battle, then the reward; otherwise the gate's
# refusal ("I wish to test... You are forbidden to enter."). The gates are
# tiles stepped on until the GBA sprites are imported (G5).
for role, (x, y), msg, form, item, got in COT_GATES:
    name = "cot_gate_" + role
    EVENTS[name] = [("text", 0x13B7), ("battle", form), ("text", got),
                    ("give", item + NEW_ITEM_SHIFT), ("set", SW_COT_GATE[role])]
    EVENTS[name + "_no"] = [("text", msg)]
    TRIGGERS[name] = [([SW_COT_GATE[role], ("party", JOB[role])], name),
                      ([SW_COT_GATE[role]], name + "_no"), ([], None)]
    MAP_TILES.setdefault(432, []).append((x, y, name))

# B8 pads: the left one is a save point, the right one warps to the surface
# (GBA: map 423 (14, 12), the Mt. Ordeals entry; SNES $84, overworld half).
# TODO A5 / G2: the SNES position on $84.
EVENTS["cot_warp"] = [("yesno", 0x13B8, [("warp", 0x84, 13, 11, 2, 0)], [])]
TRIGGERS["cot_warp"] = [([], "cot_warp")]
MAP_TILES[432].append((20, 16, "cot_warp"))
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
            elif op == "warp":
                _, m, x, y, d, half = c[:6]
                veh = c[6] if len(c) > 6 else 0        # 6: in the Lunar Whale
                b += bytes((0xFE, m, (d << 6) | x, y, (0x80 if half else 0) | veh))
            elif op == "wait":
                b += bytes((0xE9, c[1]))
            elif op == "special":
                b += bytes((0xFD, c[1]))
            elif op == "song":
                b += bytes((0xFA, c[1]))
            elif op == "yesno":
                _, q, yes, no = c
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
            if isinstance(c, tuple):
                b += bytes(({"set": 0xFE, "party": 0xFD}[c[0]], c[1]))
            else:
                b += bytes((c,))
        b += bytes((0xFF, 0xFF if ev is None else event_index[ev]))
    return bytes(b)


# Mt. Ordeals foot (SNES $84 drawn from GBA 423): the Cave of Trials door
# (GBA 13,11 = SNES 13,10) leads to the entrance (GBA 424 = $17F, 7,18)
# once the Giant of Babil has fallen (switch $48, set by event $E6). The
# door is drawn from the start; before that it does nothing.
SW_GIANT = 0x48
EVENTS["cot_door"] = [("warp", 0x7F, 7, 18, 0, 1)]
TRIGGERS["cot_door"] = [([("set", SW_GIANT)], "cot_door"), ([], None)]
SNES_TILES = {0x84: [(13, 10, "cot_door")]}     # vanilla maps' extra triggers

# Mysidia's Hall of Prayers (SNES $17 / $DA, GBA 110): after the Giant of
# Babil, the way into the altar room (5,5; on the GBA, the Hall's entry
# script) opens the party change (special $BE: menu/roster9.asm).
EVENTS["roster"] = [("special", 0xBE)]
TRIGGERS["roster"] = [([("set", SW_GIANT)], "roster"), ([], None)]
SNES_TILES[0x17] = [(5, 5, "roster")]
SNES_TILES[0xDA] = [(5, 5, "roster")]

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
# the event goes on after the credits: in the Lunar Whale on the moon, by the
# Lunar Ruins' entrance (GBA moon 40,7 = SNES 46,59; the world trigger is in
# field/trigger.asm)
EVENTS["ending_clear"] = [("warp", 0xFD, 46, 61, 0, 0, 6)]     # (world: x only)

# the map each event runs on (its dialogue table)
EVENT_MAP = {"cot_entry": 424, "cot_warp": 432, "cot_door": 424, "roster": 424,
             "ruin_entry": 422, "ending_clear": 422}
EVENT_MAP.update({"cot_gate_" + r[0]: 432 for r in COT_GATES})
EVENT_MAP.update({"cot_gate_" + r[0] + "_no": 432 for r in COT_GATES})
