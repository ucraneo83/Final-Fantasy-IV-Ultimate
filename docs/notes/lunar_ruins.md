# Lunar Ruins: how the GBA dungeon is put together (P4 research)

Surveyed 2026-12-09 from the USA GBA ROM (file offsets). Everything below
was read from the ROM's scripts, tables and Thumb code; text is described,
not quoted. Formats used: `field_formats.md`. Facts from the walkthrough:
`p4_reference.md`.

**Script ids.** A script id S (the u32 reference in an object record,
`S << 16 | offset`) is entry S − 1 of the script table (0x392A60, offsets
from 0x393DC4). `tools/p4_research/evparse.py` takes the table index, so
the texts in its old map survey are one script off. Map → script: the
type-0 object of the map's object set (one per map here).

## 1. Script opcodes used for linking

Operands are little-endian. Branch targets are offsets from the start of
the same script. "?" = not decoded.

| Op | Size | Layout | Meaning |
|---|---|---|---|
| 03 | 6 | u16 map, u8 x, u8 y, u8 facing | warp (sets field state bit 3, like a map exit) |
| 04 | 6 | same as 03 | warp, other transition (sets bit 4; difference unknown) |
| 1E / 1F | 5 | u16 target, u16 ? (FFFF) | goto (1F is also the "wait and loop" at the end of map setup) |
| 20 | 4 | u16 var, u8 value | var = value (0x0811C0) |
| 25 | 9 | u8 kind (0: ==), u8 jump, u16 var, u16 value, u16 target | compare: jump 0 jumps if equal, 1 if not equal (0x07F2B8) |
| 27 | 3 | u16 var | var += 1 (0x0810F4) |
| 18 | 1 | | opens the item window (for op 19) |
| 19 | 12 | u16 item, u32 fail target, u32 success target, u8 count | the item chosen: success if it is `item` (one taken); Edge's locks (0x141 Key) |
| 3E | 3 | u16 object (FFFF: this one) | the object goes away until the map loads again |
| 2F / 30 | 3 | u16 flag | set / clear flag |
| 31 | 8 | u8 mode, u16 flag, u16 target, u16 ? | mode 1 jump if flag set, mode 0 jump if clear |
| 67 | 9 | u8 x, y, w, h, u16 target, u16 ? (FFFF) | tile trigger: stepping into the w×h area runs target |
| 69 | 7 | u8 x, y, w, h, u16 target | runs target when the party leaves the area |
| 6A | 5 | u8 x, y, w, h | removes a tile trigger |
| 72 / 74 | 2 | u8 character | add / remove a party member (SNES: `FD $BA, E7 n` / `FD $C0+n`, tools/gba_script.py) |
| 95 / 8D | 4 | u8 character, u16 status | set / clear a status (status 1 \| status 2 << 8) |
| 8B | 2 | u8 character | full restore: HP and MP to the maximum, status 0 (0x0335AC); SNES `FD $A8, E7 n` |
| 9A | 6 | u8 character, u16 status, u16 target | jump if the character has the status |
| 41 | 7 | u16 object, u16 move script, u16 ? | an object runs a move script (op 3B: u8 speed, direction, count); 0x8000 the leader |
| 6E | 8 | u8 x, y, layer (1/2), w, h, u16 source | replace a layer's tiles (source 0x0D2DB4 + v; v 0x2DC-0x2DE fixed blocks); SNES: special $72 + k |
| 7F | 3 | u16 formation | battle |
| 96 | 5 | u16 n, u16 var | var = random (0x0804A4; Edge's 386 tests 0-4 and rolls again on 5; map 473's teleport tiles) |
| 97 / 98 | 4 | u8 character, u16 target | jump if the character is / is not in the party |
| 1C | 5 | u32 n | native function n (table 0x0D30B8, 8 bytes: s16, pad, u32 code) |
| A5 | 1 | | end |

Character ids for 72/74/97/98 follow the name order: 0 Cecil, 1 Kain,
2 Rosa, 3 Rydia, 4 Cid, 5 Tellah, 6 Edward, 7 Yang, 8 Palom, 9 Porom,
10 Edge, 11 FuSoYa; 0x0D also stands for Rydia (the ending uses it for
her flag; likely her adult form).
Facing: 0 up, 2 right, 4 down, 6 left (from exit records: 0 going in, 4
coming out).
Native functions seen: 0xF8 builds the floor order (below), 0xA1/0xA2 when
stepping on/off a save tile, 0x100 before the yes/no result test (op 15),
0x0A and 0xC5 in the warp-out cutscene.

## 2. The entrance and the unlock

- The moon is GBA world map 2 (maps 0/1/2 and 350 have empty map records:
  world maps). World-map script 67 has one block per world (`25` on var
  0x23; the moon is the block at 0x2C7).
- Moon block: if flag **0x988** is clear, nothing. If 0x988 is set and
  **0x987** is clear: a one-time cutscene, then a warp to map 433 at (0,0),
  whose script (1128) shows the "a new dungeon has appeared" message, sets
  0x987 and returns (native 0xFC). Afterwards a tile trigger at moon
  **(40,7)** warps to **map 422 (14,15)** facing down.
- Flag 0x988 is set by the post-Zeromus ending script 539, which also sets
  "Zeromus beaten with X" flags for the members present (op 98 tests):

  | Flag | Character | Flag | Character |
  |---|---|---|---|
  | 0x989 | Kain (1) | 0x98E | Palom (8) |
  | 0x98A | Rosa (2) | 0x98F | Porom (9) |
  | 0x98B | Rydia (0x0D) | 0x990 | Cid (4) |
  | 0x98C | Edward (6) | 0x991 | Edge (10) |
  | 0x98D | Yang (7) | | (Cecil always present) |

- Entrance hall 422, script 1208: sets 0x987, clears 278 per-run flags
  (0x871-0x87F, 0x881, 0x885-0x890, 0x89D-0x8A6, 0x8AD-0x8E8, 0x8F1,
  0x8F9-0x8FA, 0x906-0x910, 0x912-0x92C, 0x92E-0x92F, 0x932-0x933,
  0x93D-0x944, 0x947-0x94A, 0x94C-0x95D, 0x961-0x96B, 0x96D, 0x974-0x977,
  0x9C5-0x9DF, 0x9E1-0xA08, 0xA0B, 0xA0D, 0xA29-0xA3C), calls native 0xF8
  (new random floor order), music, and a first-visit narration (flag 0x934).
  So every entry re-rolls the floors and resets per-run state (Zeromus EG
  flag 0x910 included). 422 has no tile triggers; its only exit (index 0
  at (14,31)) leads down.

## 3. Random floor order (engine, not script)

There are no scripted warps between floors. The engine overrides **exit
index 0** (attribute $40) on every Lunar Ruins map:

- Exit hook 0x056BE0 (called from the field exit code at 0x0535A4): if the
  current map is a main-ruins map (0x0569A8: maps 351, 361, 377, 384, 390,
  397, 413, 416, 418, 420, 422 or any map in pools 0-9 and 11) or a Cecil
  trial map (0x056AE4: 362, 363, 364 or pool 10), and the exit is index 0,
  the next map is `list[index + 1]`, the index is incremented, and the
  arrival point is taken from **the destination map's own exit 0 record**
  (x, y, facing, title). That is why every floor's exit 0 points to itself:
  its coordinates are where the party arrives on that floor. Other exit
  indexes are normal map exits.
- RAM (game state block, base from 0x08068FE9): +0xE50 u8 floor index,
  +0xE52 u16 floor list (FFFF-terminated); +0xEAC / +0xEAE the same for
  Cecil's trial. Current map u16 at +0x7668; warp target +0x766A, x
  +0x766F, y +0x7670, facing +0x7671. 0x056B6C finds the current map in
  the list (resync).
- Builder 0x056D7C (native 0xF8 → 0x03EFB0) runs 0x056860 twice: mode 0
  plan at **0x0EBE44**, mode 1 plan at **0x0EC054**; both indexes reset to 0.
  Plan records are 24 bytes: `00 00, u16 map, u16 floor` (fixed floor) or
  `01 00, u16 pool, u16 floor…, FFFF` (random floors); end record
  `00 ?? FFFF FFFF`. Floors are 1-based (list[floor − 1]).
- Shuffle 0x056778: copies the pool, swaps two random entries 100 times,
  then gives the first k entries to the k floors, so a pool floor never
  repeats within a run.
- Pools: pointer table **0x0EBE14** (12 × u32), lists of u16 maps ending
  in FFFF (from 0x0EC12C).

**Main order: 41 floors.**

| Floor | Map(s) | Floor | Map(s) |
|---|---|---|---|
| 1 | 422 entrance | 21 | 413 hub (Rosa) |
| 2-4 | pool 0: 433 434 435 436 437 | 22-24 | pool 3: 451 441 452 438 453 |
| 5 | 418 hub (Yang) | 25 | 384 hub (Edge) |
| 6-8 | pool 1: 439 440 443 444 445 | 26-28 | pool 7: 461 464 463 474 495 |
| 9 | 390 hub (Edward) | 29 | 351 hub (Kain) |
| 10-12 | pool 5: 477 476 466 480 465 | 30-32 | pool 8: 490 462 483 467 |
| 13 | 416 hub (Rydia) | 33 | 377 hub (Cid) |
| 14-16 | pool 6: 473 460 468 481 | 34-36 | pool 4: 459 458 442 457 456 |
| 17 | 361 hub (Cecil) | 37 | 397 hub (Palom, Porom) |
| 18-20 | pool 2: 446 447 448 449 450 | 38-40 | pool 9: 489 479 482 478 |
| | | 41 | 420 Zeromus EG |

Each pool gives 3 of its 4-5 maps. The hub order matches the walkthrough's
trial order. Pool 11 (475) is not in a plan: 475 is a variant room of 474
reached by its script.

**Cecil's trial (12 floors):** 1 = 362, 2/4/6/8/10 = 5 of pool 10 (365-376,
12 maps), 3/5/7/9/11 = 363 (interlude), 12 = 364 (boss, then warp to 361).

**Floor kinds.**
- Plain ruins floors (tileset 24): 433-437 (no script but music), 460, 461,
  467, 489.
- Floors of remembrance (same layout as an older GBA map, ≥ 90% of cells
  equal): 438←63, 439←80, 440←40, 441←198, 442←219, 443←222, 444←61,
  445←299, 446←217, 447←163, 448←83, 449←279, 450←173, 452←117, 453←257,
  456←324, 457←284, 458←114, 459←46 (SNES layouts in `map_gba_snes.csv`).
  451 has no match. They fill pools 1-4.
- Event floors: 462 (chests and a symbol), 463/482 (soldiers or mages in
  trouble), 465/495 (healer), 466 (buzzer quiz, 30 triggers), 468/490
  (moon village with houses 469-472 / 491-494 by normal exits: probably the
  ruins shops), 473 (random teleport tiles, op 96), 474 (job-like
  fortune room, warps to itself or 475), 476 (maze: exits 1-9 return to the
  start), 477 (lost old man), 478 (old man and battle 727), 479 (chests that
  can be monsters, 742/743), 480 (quiz), 481 (Platinum Toad, 748), 483 (?).
  453 has side rooms 454/455.

## 4. Hubs and trials

All hubs (25×48, tileset 20) share one layout: exit 0 at (12,10) = next
floor (arrival (12,37)); exit 1 at (12,34) = into the trial; save point at
(8,39) (tile trigger + leave trigger, natives 0xA1/0xA2); warp-out pad at
(16,39) (yes/no, sets 0x904, cutscene, op 03 to moon map 2 (39,7) facing
down, clears 0x961).

The door is **sealed** (a door object placed on (12,34), door text: if
done "it won't open", else a hint naming the job) when any test fails:

| Hub | Script | Needs flag | Done flag (permanent) | In party (op 98) | Per-run flag | Trial maps | Entry |
|---|---|---|---|---|---|---|---|
| 351 | 1199 | 0x989 | 0x9C2 | Kain | 0xA08, 0x95D | 352-360 | tile (12,35): scene, others leave (op 74, flags 0x9CF-0x9D4, 0x945, 0x946), warp 352 (17,28) |
| 361 | 1200 | 0x988 | 0x9C3 | Cecil | 0x8AF | 362-376 | exit → 362 (7,24) |
| 377 | 1201 | 0x990 | 0x9BC | Cid | 0x96B | 350, 378-383 | exit → world 350 (226,84); sets 0x961 |
| 384 | 1202 | 0x991 | 0x9BD | Edge | 0x8A6 | 385-389 | exit → 385 (13,41) |
| 390 | 1203 | 0x98C | 0x9BE | Edward | 0x87F | 391-396 | exit → 391 (16,30) |
| 397 | 1204 | 0x98E or 0x98F | 0x9C0 | Palom and Porom | 0x9C7 | 398-412 | exit → 398 (22,43) |
| 413 | 1205 | 0x98A | 0x9C1 | Rosa | 0x8F9 | 414-415 | exit → 414 (20,43) |
| 416 | 1206 | 0x98B | 0x9C4 | Rydia (3) | 0x92B | 417 | exit → 417 (29,57) |
| 418 | 1207 | 0x98D | 0x9BF | Yang | 0x890 | 419 | exit → 419 (17,58) |

The done flags are set by the trial's last script together with the
per-run flag and are cleared by no script, so by the scripts each trial is
done once per save.

**Inside the trials (warps by op 03 unless noted; battles by op 7F):**
- Kain 352 (Baron town, 43 triggers) with houses 353-358 by exits; 358 →
  360 by tile (6,6); 360 (script 1065): battle 744, sets 0x9C2 and 0xA08,
  warp 351 (12,35). Back in 351, 0xA08 → return scene, members restored
  (op 72 from the stored flags), 0x95D set, 0xA08 cleared.
- Cecil: order from the Cecil list (section 3); 365 (9,13) and 375 (4 tiles)
  warp within their map; 364: battle 731, sets 0x8AF and 0x9C3, warp
  361 (12,37). Battles in the tests: 366 746, 368 745, 374 747.
- Cid: world map 350 (empty record; its script is 66, which on timeout
  warps to 383 (5,10), op 03 and 04). Towns 378-382 return to 350 by exits
  and by op 03: 378 → (41,70), 379 → (219,46), 380 → (129,91), 381 →
  (109,203), 382 → (159,187). 383: battle 735, sets 0x96B and 0x9BC,
  warp 377 (12,37). (382 also carries exit records into 384-389, probably
  unused.)
- Edge 385-389: linked by many exits; 386 has 33 trap tiles warping to
  385/389 and battle 691; 387 four tiles → 386 (2,20); 388: battle 734,
  sets 0x9BD and 0x8A6, warp 385 (13,37); 385 then warps to 384 (12,35).
- Edward 391-396 by exits (392 also op 03 → 395 (3,4)); battles 725 in
  392-395; 396: battle 514, sets 0x9BE; exit 396 (22,2) → 390 (12,37).
- Palom/Porom 398-412 by exits; 398 → 399 (22,31), 399 → 399 (22,26),
  404 (28,5) → 404 (28,6), 404 → 411 (26,4), 411 (26,4) → 404 (28,6),
  411 → 398 (18,31); 399: battle 730, sets 0x9C0; exit (22,3) of 398/399
  → 397 (12,37).
- Rosa 414 (tile (20,39) → 415 (20,39)) and 415: battles 724 (×5) and
  732, sets 0x9C1, warp 413 (12,37).
- Rydia 417: battles 733 and 738-741 (the four summons), sets 0x9C4,
  tiles (29,55)/(29,14) → 416 (12,38); exit (29,3) → 416 (12,41).
- Yang 419: battles 512 (×2), 736 (×2), 737 (×2), 513; sets 0x9BF; exit
  (17,2) → 418 (12,37).

## 5. Bottom floor, saves

- Floor 41 = map 420 (15×46, script 1216): save point (7,26), warp-out
  pad (7,38), Zeromus EG at tile (7,9): sets 0x910, dialogue, battle
  **728**. With 0x910 set the map script plays the farewell and warps
  (op 04) to **421 (7,6)**, a copy of the room (script 1217) whose tile
  (7,4) runs the warp-out cutscene to moon (39,7).
- Save points in the ruins: each hub (8,39) and 420 (7,26). No pool floor
  has one.
- Leaving: hub pads and 420/421 only; 422 has no way back up.

## For the SNES rebuild

- 41-entry floor list plus a 12-entry Cecil list in RAM/SRAM, filled at
  the entrance (shuffle each pool, take 3 or 5), and a hook on exit 0 of
  the listed maps that warps to the next entry at that map's arrival
  point. SNES map exits only hold the low id byte and one half
  (`field_formats.md`), so this has to be an event/engine hook, not a
  trigger record.
- Flags: about 300 GBA flags (0x871-0xA3C) need SNES switches; the
  per-run ones can share a range cleared at the entrance.

## Still uncertain

- Op 03 vs 04 (which transition), the trailing u16 of ops 1F/31/67, op
  15 / native 0x100 (yes/no result), op 65 (object placement) layout.
- Character 0x0D (assumed adult Rydia).
- The walkthrough's "repeat a trial for another reward": the scripts
  seal a done trial permanently; native code may clear the done flags.
- Walkthrough: "about 50 floors" (41 main floors + trial and side maps),
  Cecil "5 of 11 tests" (pool 10 has 12 maps).
- Which maps belong to which world script (67 for 0-2, 66 for 350) is
  inferred from their contents, not from a table.
- Brachioraidos' random floor was not located (encounter data?).
- Maps 484-488 have no link from the ruins found so far.
- Boss ↔ formation assignment follows the walkthrough's trial list; the
  formations themselves were not decoded.

## Script variables (Edge's cracked floors, GBA 385-389)

Room 386's cracked floors each have a counter (variables 0x2F-0x3E): the
first step (op 27, then op 25 "jump if 1") cracks the floor (a layer 1
patch), the second breaks it (layer 2) and the party falls (handler
0x3B1: flag 0x89F, op 96 5 into var 0x2F, then one of five warps: 389
(23,18) / (41,18) / (32,2), 385 (40,34) / (6,30)). 386's entry cracks the
floors whose counter is 1 again; 385's entry sets all 16 to 0 (the floor
"regenerates" when the party goes back through 385).

The translator (tools/gba_script.py) keeps a variable that its script only
compares with 0 or 1 as a per-run switch (set: not 0; flag VAR + v):
op 20 sets / clears it, op 27 sets it, op 25 tests it like op 31, and a
counter's step (op 27 then "== 1") branches on the switch before the
step. A test that only skips patches becomes `ifsw` (special $AA / $AB),
so 386's 16 entry tests are one event, not 2^16 paths. Op 96 with its
chain of tests becomes `randwarp` (special $A9). Variables compared with
larger values (Cecil's trial: tests passed 0-12; Rosa's: villagers healed
0-13) are counters for the reward and are not translated yet.

SNES specials (ex/field9.asm):

| Special | Event bytes | Effect |
|---|---|---|
| $A9 | `FD A9 n L` + n alternatives of L bytes | the event goes on with a random one (RNGTbl at $78, as Rand); each is `FE ... FF` |
| $AA / $AB | `FD AA s L` + L bytes | those bytes run only if switch s is set ($AB: clear) |

Both move the script pointer $09d3 (the loader copies one command at a
time), so they work in extended events only (EVT9_BANK != 0), outside
`EB` repeat blocks.

The trigger list (TRIG_RAM) moved to $7FD400 ($400 bytes, 204 records):
386 has 113 (102 tiles, 11 exits) and the old $7F9E80 held 76; the scan
(field/trigger.asm) has no end bound, so a cut list read garbage records
(a warp to map $100). tools/gba_field.py asserts each map fits.

## Edge's locks (GBA 387)

Eight lock objects (kind 04, invisible) sit on 387's door cells; on the
GBA the object blocks the door. Talking to one: "It is locked.", a line
about the keyhole, then ops 18/19 ask for the Key (GBA item 0x141, SNES
$151); with it the door opens (op 6E), "It has been unlocked!" and the
object goes (op 3E ffff); else "Nothing happened.". No flag: the locks
are back when the room loads again. Keys drop from the trial's Palace
Guard (GBA monster 279: the Key in all four drop slots, rate 3; ported
with the other drop tables).

Translation: `("useitem", id, ok, fail)` -> `[FD AC] FD AD F7 n L`, the L
bytes of the success path (ending `FF`), then the fail path and a step
back (special $AE). An op 3E ffff handler sets a per-run switch (flag
GONE + script << 16 + handler): its trigger needs it clear and the room's
entry clears them all (an entry block for every entry). A tile trigger
with no effect (387's door cells: a handler that only re-registers)
leaves its cells to the lock's trigger.

| Special | Event bytes | Effect |
|---|---|---|
| $AC | `FD AC` | the next `F7 n` asks for item $100 + n |
| $AD | `FD AD`, `F7 n L` + L bytes | with the item the event goes on past L (the L bytes), else it skips them (the rest: the fail path) |
| $AE | `FD AE`, `C8 C2 C9 FF`, `C8 C3 C9 FF`, `C8 C0 C9 FF`, `C8 C1 C9` | the step opposite the party's facing ($1705), walking through |

Event command $F7 under ULTIMATE calls F7Check9 (ex/items.asm): the
chosen item must match the low byte and bit 8 (F7_ID8 bit 0, EXT9
+$70E), one is taken with the quantity's bit 7 kept apart (F7Take9;
the vanilla key items $EC-$FD stay). The field item window lists by kind
(FldListOk9: ItemProxy, then the vanilla ranges $CE-$E6, $EB-$FD; the
Key's kind is $EF), shows ItemName9 names (FldItemName9) and 7-bit
quantities. Bank $00 is full: these replace vanilla code under
`.if ULTIMATE` instead of adding to it.
