# P4: new content (plan)

Goal: FF4 Advance's new areas in the SNES game, as the GBA has them:

- the Cave of Trials (B1-B8) on Mt. Ordeals, reached in the late game,
  where the party changes (the GBA lets characters who left the party
  rejoin) and each floor has the GBA's monsters, chests and events;
- the Lunar Ruins (bonus dungeon under the Lunar Subterrane, after the
  game is cleared in the GBA): its areas, each character's trial (Yang,
  Edward, Rydia, Cecil, Rosa, Edge, Kain, Cid, Palom and Porom, then the
  final trial), their bosses, rewards and the shops of shop ids 36-42.

Everything P3 built is used here: 9-bit items (chests, `$FC` events,
shops), the new monsters and formations 512-750 (`FD F0, EC n` events),
the new monsters' AI and sprites.

## Sources

- The GBA ROM (maps, tilesets, events, chests, encounters, dialogue).
- docs/notes/gba_data.md (GBA tables), docs/notes/monster_*.md.
- A GameFAQs walkthrough of the PSP Complete Collection (page 1 only so
  far; uploaded by the user, 2026-12-08), used as a reference to check
  layouts and treasure; nothing is copied from it.

## Steps (suggested model · effort)

| Step | Work | Test | Model |
|---|---|---|---|
| A1 ✓ | Survey: GBA map, tileset, tilemap, trigger, NPC and event formats; ids of the new maps; SNES field formats and free ids (maps, tilesets, events, triggers) | renders of GBA floors; a list of formats and free ids in docs/notes | Opus · high |
| A2 | Map converter: GBA tilesets and tilemaps to SNES tilesets (8x8 tiles, metatiles, properties, palettes) and sub-maps in the ex banks; map properties (music, title, battle background, encounters) | each new map entered by a test event and walked | Opus · high |
| A3 | Triggers: entrances and exits linking the new maps to Mt. Ordeals / the Lunar Subterrane, chests (9-bit items, gil, monster chests), encounter groups with formations 512+ | every exit, chest and encounter on each floor | Opus · high |
| A4 | Events: the GBA event scripts of these areas translated to SNES events (dialogue from the GBA script, party changes, trials, bosses, rewards, flags) | each event played; the trials and boss fights to the end | Opus · high |
| A5 | Shops 36-42 and the late-game changes outside the dungeons (who opens the Cave of Trials, the Lunar Ruins' entrance) | the shops and the entrances in a play-through | Sonnet · high |

## Progress

- A1 ✓ (2026-12-08): docs/notes/field_formats.md (SNES field engine, free
  ids and space; GBA map, tileset, exit, object, treasure, encounter and
  script formats; ids of the Cave of Trials and Lunar Ruins maps).
  Research scripts in tools/p4_research/.
- A2 (in progress, 2026-12-08): tools/gba_field.py converts 75 of the 81
  Cave of Trials / Lunar Ruins maps (one SNES tile set per map, GBA layers
  merged, GBA attribute planes to z-level properties) into banks $C1-$CD;
  ex/field9.asm (bank $C0) loads them as maps $17F-$1CF: properties, tile
  set, graphics, palettes, layouts up to 64x64 (map edges by SUB_W/SUB_H,
  npc map rows from a table). Tested: Cave of Trials B1 ($180) loads,
  scrolls over 36x30 and collides like the GBA; a vanilla map still walks.
  Left: the 6 maps over 125 metatiles (352, 378, 381, 382, 385, 415),
  level crossings (bridge bit), sprite priority, animations; then A3.
- A3 (in progress, 2026-12-08): trigger lists are copied to TRIG_RAM
  ($7F:D400 since R5, $400 bytes) on every map load, so new maps have chests (9-bit items, gil;
  treasure flags $AA-$C8) and exits (to other new maps, or to the other
  half via MapExt9 +21); random battles use SubBattleRate9/Grp9/
  SubBattles9/SubBattlesHi9 (formations 512+ through FLD_B10) and the
  encounter bit on walkable cells. Tested on Cave of Trials B1: chest
  (X-Potion, "It's empty" after), stairs to the entrance room and back,
  a random battle (formation 353). Also fixed: the chest message's item
  name (VWF code $180) was missing in every chest.
  Left: exits into the 6 skipped maps, the door on SNES $84 and the Lunar
  Ruins entrance (A5), map events and NPCs (A4).

## A4 design (2026-12-08)

The GBA scripts use a VM that is only partly decoded (sub-calls, tile
changes, object moves), so the new areas' events are written as a list in
tools/gba_events.py, one entry per event: its trigger (map entry, tile,
NPC), switch conditions, and commands (GBA string n, battle n, give item,
set/clear switch, warp, music, party checks). The GBA script stays the
reference for what each event does (docs/notes/p4_reference.md for the
order and rewards). The tool compiles them to SNES event bytes.

Engine (ex/field9.asm + hooks):
- extended events: scripts anywhere in the ex banks. The loader's reads of
  `f:EventScript,x` go through EvtByte, which reads `a:$0000,x` with the
  script's bank as DB when EVT9_BANK is set (X = the address in that bank).
- entry points on new maps: a map entry event (MapExt9), tile triggers
  (trigger records with dest $FF: +3 = an extended trigger script), NPCs.
- extended trigger scripts: [conditions] FF event, as the SNES ones, so
  events branch on switches (free event switches: $58-$E0).
- text: new maps get their own dialogue tables (DlgPtrMap9, GBA strings by
  id), shown with the map dialogue command `EF n`.
- A4 (in progress, 2026-12-08): the extended event engine works (EvtByte,
  ExecEventExt, extended trigger scripts with switch and party-class
  conditions, map entry events, DlgPtrMap9 per new map). Cave of Trials:
  the entrance scene (GBA script 1119) plays once; the five B8 gates
  (script 1127) refuse without the role's character and otherwise show the
  challenge and start the boss (formation 719 tested); the save and warp
  pads. Left: the rewards after the boss (tested only up to the battle),
  the yes/no of the warp pad, the gates' sprites (G5), the Mt. Ordeals door
  and the Mysidia party change (A5), the Lunar Ruins events.

- A5 (2026-12-09): the Mt. Ordeals door. SNES $84 is drawn from GBA 423
  (Mt. Ordeals' foot with the Cave of Trials door, G2); vanilla maps drawn
  from the GBA can carry extra triggers (gba_events.SNES_TILES, RepExt9
  +16/+19, appended to the trigger list by F9Refresh; a trigger with
  +4 = $80 runs an extended trigger script). The door (13,10) leads to the
  entrance ($17F, 7,18) once switch $48 is set (the Giant of Babil, event
  $E6). Tested both ways. The GBA's unlock through Mysidia's Hall of
  Prayers (party change) is still to do.

## Hall of Prayers party change: design (2026-12-09)

GBA: after the Giant of Babil, Mysidia's Hall of Prayers (GBA map 110 =
SNES $17/$DA, drawn from the GBA since G2) lets the player choose the
party; characters keep what they had (level, stats, equipment).

- Storage: the save ram extension (docs/notes/sram9.md): EXT9 +$000, a
  $40-byte party record per character id. A character leaving the party
  through the Hall is copied there and its party slot cleared; joining
  copies it back. A character never stored yet comes from the vanilla
  reserve records ($1140, CharAddTbl) if it has one, otherwise from its
  initial data (LoadCharProp), as the SNES's own rejoins do.
- Engine ✓ (2026-12-09): special `FD $C0+n` stores character n (its party
  record to EXT9 + n * $40, the slot freed); event `$E7 n` (add character)
  restores a record the Hall keeps and otherwise does the vanilla add
  (PartyStore9 / PartyAdd9, ex/sram9.asm). The event loader copies one
  command at a time, so a special takes no extra byte: the id is in the
  special's number. Tested: store, then add back with the stored record
  (a poked HP came back).
- UI ✓ (2026-12-09): the roster menu (menu/roster9.asm, opened by special
  FD $BE): nine rows, Kain ... Porom, "In party" / "Waiting", A moves a
  character in or out, B leaves. On opening, the roster characters never
  kept (Cid, Yang, Edward, Palom, Porom when not in the party) get a record
  built as vanilla $E7 builds them (CharProp, CharInitEquip); joining
  recomputes the stats (UpdateEquip_ext). Opened by stepping into the
  Hall's altar room (5,5 on $17 and $DA) once switch $48 is set. Tested:
  Yang in, Cid out, the menu and the map after.
- Roster: Kain (id 20), Rosa (16), Rydia (17), Edge (18), Cid (14), Yang
  (7), Edward (5), Palom (8), Porom (9). Left: the GBA's returning levels
  (here the vanilla build's: Cid 20, Yang 10, Edward 5, the twins 10).


## Lunar Ruins on the SNES: design (2026-12-09)

Access (the user's choice, "cleared save"): as on the GBA, after the
ending's last screen the game offers to save a cleared game; loading it
puts the party on the moon by the entrance (40,7), with switches for
"Zeromus beaten with X" (GBA flags 0x989-0x991) from the party that fought.

Maps (docs/notes/lunar_ruins.md): the hubs, trials, entrance 422 and the
Zeromus EG rooms 420/421 are already new maps ($17F-$1CF). The 47 pool
floors (433-495) and their 11 side rooms are added: the side rooms as new
ids $1D0-$1DA, the pool floors behind one virtual id $1DB whose record
(MapExt9/MapProp9/dialogue index F9_IDX = 92 + floor) is picked by the
floor list, so 58 maps take 12 ids. Only one pool floor is loaded at a
time. Encounters of new maps come from their MapExt9 record (+26 rate,
+27 group), not from the id-indexed tables. 7 more map banks (ex_map50-56
moved to the empty dialogue reserve banks $AA-$B0; the link fails if
either outgrows them).

Floors: the entrance's entry event builds the 41-entry floor list and the
12-entry Cecil list (the GBA plan and pools, shuffled) in the save ram
extension, so a save at a hub keeps the run; exit 0 of every ruins map is
an extended trigger running special "next floor": index + 1, warp to the
next entry at its arrival point (the destination's own GBA exit 0).

| Step | Work | Test | Model · effort |
|---|---|---|---|
| R1 | Pool floors and side rooms imported (virtual id), encounters from MapExt9 | each pool floor loaded by a test warp and walked | Opus · high |
| R2 | Floor list (shuffle at the entrance, in EXT9), exit-0 "next floor" special, Cecil's list | walk floors 1-41 by their exits; a save and reload mid-run | Opus · high |
| R3 | Cleared save after the ending; moon entrance; "beaten with X" switches | the ending to the save, the load, the entrance | Opus · high |
| R4 | Hubs: save point, warp-out pad, sealed/open trial doors | each hub's door with and without its character | Opus · high |
| R5 | The nine trials (events, bosses, rewards, return) | each trial to its reward | Opus · high |
| R6 | Pool floor events (healer, quizzes, moon village and shops 36-42, monster chests, Platinum Toad), Zeromus EG | each event; the bottom floor's boss | Opus · high |

- R1 ✓ (2026-12-09): the 47 pool floors behind the virtual id $1DB and 11
  side rooms ($1D0-$1DA); encounters from MapExt9; per-run chests (89) in
  EXT9. All 47 floors loaded at their arrival point and walked.
- R2 ✓ (2026-12-09): special $BD (the entrance's entry event) shuffles the
  pools into the 41-floor list and Cecil's 12-floor list (GBA plans
  0x0EBE44 / 0x0EC054); RuinPatch9 points exit 0 at the next entry when a
  ruins map loads, RuinExit9 commits the pool floor when it is taken.
  Tested: a whole run, floors 1-41 in list order through the nine hubs to
  the Zeromus EG room.
- R3 ✓ (2026-12-09): after the credits, "The End" ends on a button
  (cutscene.asm) and special $39 goes on with ClearedGame9: switch $60
  (cleared, GBA 0x988) and $61-$69 ("Zeromus beaten with" Kain, Rosa,
  Rydia, Edward, Yang, Palom, Porom, Cid, Edge: GBA 0x989-0x991) from the
  party, then the extended event "ending_clear": the party in the Lunar
  Whale on the moon by the Lunar Ruins (46,61), where the world map lets
  it save the cleared game. The entrance: GBA moon (40,7) = SNES (46,59)
  (cell properties of a moon entrance, gba_world.PROP_FROM; a world
  trigger to $188 (14,15), closed until switch $60: RuinGate9). (Since
  w59 the save page follows the credits, as on Advance: ex/clear9.asm.) Tested:
  the credits to the moon with the switches; the entrance closed, then
  open once cleared.
- R4 ✓ (2026-12-09): the nine hubs (GBA scripts 1199-1207) get the save
  point (8,39), the warp pad (16,39: "Warp?", to the moon by the entrance,
  GBA 39,7 = SNES 45,59) and the trial door (12,34): open for the character
  who beat Zeromus (switches $61-$69; Cecil: $60) when its job class is in
  the party and its trial is not done (switches $6A-$72, GBA 0x9BC-0x9C4);
  otherwise the door's portrait and "It won't open...". The hub's own exit
  into the trial is dropped (gba_events.SKIP_EXITS); the door warps
  (op "gbawarp", resolved by tools/gba_field.py). The bottom floor (420):
  save point (7,26) and warp pad (7,38). Tested on Edward's hub: sealed,
  open (into his trial), done. Left: Cid's trial entry (GBA world 350, not
  imported) and Kain's entry scene (R5).
  Fixed with it: map dialogue on a new map scanned the vanilla dialogue
  table (no entry for ids $17F+) for the string, which took seconds, so
  the text of new maps' events (COT gates too) seemed to wait for a key.
  GetDlgPtr0 now starts a new map's table at once (DlgPtrNew9).
- R5 (in progress, 2026-12-09): tools/gba_script.py translates the trial
  maps' GBA scripts (tile and leave triggers, flag and party tests followed
  symbolically, local guards, conditions merged) into events; per-trial
  flags share switches $A0-$DF, cleared by the door (special $BC). Yang's
  trial: the battle trigger at (17,49) starts formation 512. Extended
  trigger script and event indexes are 16-bit (2026-12-09): a record's +3
  low byte and +4 bits 0-6 high byte (bit 7 marks the record on vanilla
  maps), the entry script + 1 in MapExt9 +22 (low) and +14 (high), the
  event after a block's $FF in two bytes ($FFFF: none); field/trigger.asm
  calls EntryTrig9 / RecTrig9 (ex/field9.asm: bank 0 was full). Tested:
  hub doors, saveload, a whole ruins run, Yang's Titan text now shows.
  Each trial to its last battle and done switch (2026-12-09,
  tools/gba_script.py, check with test/v3/trial_audit.py):
  - auto: the setup's own effects (boss rooms, epilogues) become the map's
    entry event; a battle that ends the GBA script is followed by special
    $BB (the map's entry script runs again once the event is over: the
    GBA restarts the script after a battle, the flags just set pick the
    next part);
  - objects (ops 65/66) with a handler become triggers on their tile and
    the one below; objects placed by a handler (Cecil's last statue) too;
  - flag tests are no branch when what they skip has no effect (handlers)
    or registers nothing (setup); an if/else of registrations is two
    guards. No path budget is spent now.
  All nine translate to their last battle and done switch: Kain 744,
  Cecil 731, Cid 735, Edge 734, Edward 514, Palom/Porom 730, Rosa 732,
  Rydia 733 (+738-741), Yang 513. Events and trigger scripts moved to
  segments ex_evt9e ($B5) and ex_trg9 ($A3), the new maps' strings to
  ex_txt9 ($A9); equal events are shared (1144 events, 500 scripts).
  Fixed with it: switch commands in extended events set nothing
  (GetEventSwitchOffset's tay took the accumulator's high byte, left set
  by extended code): EvtStart9 and the trigger helpers return b = 0 and
  the two switch offset routines clear b.
  Tested: test/v3/trial_kain.py (scene, battle 744, back at hub 351
  (12,35) with the done switch; "after": straight back).
- R5 party changes ✓ (2026-12-09): GBA op 74 c (leaves) -> special
  `FD $C0+n` (the Hall's store, and marked in TRIAL_OUT if it was in the
  party); op 72 c (comes back) -> `FD $BA, E7 n` (PartyAdd9: only a marked
  one, record restored, mark cleared; not one waiting in the Hall, never
  twice). The GBA's "if in the party: leave, set flag" / "if flag: come
  back" tests are no branch (the marks decide). A warp (ops 03/04) ends a
  handler. Kain's hub (351, script 1199) is translated by hand with his
  trial's flags: the door's event is the GBA's (everyone but Kain leaves),
  the hub's entry brings them back once 0xA08 is set. GBA ids -> SNES:
  Cecil 11, Kain 20, Rosa 16, Rydia 17 (3 and 0x0D), Cid 14, Edward 5,
  Yang 7, Palom 8, Porom 9, Edge 18.
  Tested: test/v3/trial_party.py in/back (Kain alone at GBA 352, Cecil,
  Yang, Edward kept and marked; back: all four, marks and records clear);
  trial_kain (both), trial_yang, hub_door, saveload.
- R5 boss rooms ✓ (2026-12-09): fixed the objects' cells (ops 65/66: u8
  kind, sprite, x, y, facing | flags; the translator read x from y's byte):
  a talk trigger is now on the object's cell and the one it faces.
  test/v3/trial_boss.py: for each trial, the block that sets its done
  switch (switches from the translation), its trigger (the faced cell, a
  step in, or the map's entry), its battle won: all nine pass (Kain, Cecil
  and Rydia also warp back to their hub). By default the boss is swapped
  for an easy formation in the test ROM (the events' flow; `-hard` keeps
  it: the level-1 test party cannot beat the Lunar bosses). Commands after
  a battle run (Yang's and Edge's done switch is set after theirs).
- R5 twins' swap ✓ (2026-12-09): GBA script 1031 (L or R while flag
  0x95E is set) calls native 0xF7 (0x03EC00): the other twin's map, cell
  and facing (game state +0x7900/+0x7902/+0x7904) become the warp, the
  current ones are stored instead, the leader twin leaves and the other
  joins. Native 0xFB sets the first destination: Porom's 406 (5,10) if
  flag 0x9D8 is set, else Palom's 400 (11,10). SNES (ex/sram9.asm):
  TwinCheck9, from EntryTrig9 when nothing is pending (the trigger check,
  player control on), reads L/R from $4218 (the field's $02 has no L),
  and with the swap switch (TWIN_SW, GBA 0x95E) set builds an event in
  save ram (TWIN_EVT: FD $C0+n, FD $BA, E7 other, FE destination) and
  returns its index (EV9_TWIN_SWAP: EvtPtr9 points at $70:46F0; events
  run from any bank through EVT9_BANK). Specials $B7/$B8 = native 0xFB
  (TwinPreset9, from tools/gba_field.py); the translator resolves 0x9D8
  when the path sets it, else branches. TWIN_DEST in the extension: kept
  by saves. Tested: test/v3/trial_twins.py (L: Porom at 406 (5,10), R:
  Palom back, a step, again: back on the new cell).
- R5 map patches ✓ (2026-12-09): GBA op 6E (8 bytes: x, y, layer 1/2,
  w, h, u16 source) replaces tiles of one GBA layer (0x033BA0 ->
  0x053AB0, then the BG is drawn again); source 0x0D2DB4 + v, or three
  fixed blocks for v = 0x2DC-0x2DE. Translated to special $72 + k (patch k
  of the map, tools/gba_events.py PATCHES; at most 69 a map). The
  converter gives each patched cell its own metatile (same properties);
  a patch that takes the upper layer's tile off an exit cell opens a
  door: the cell is impassable until then (the twins' rooms: each statue
  opens the other twin's door). ex/field9.asm Patch9 writes the layout
  ($7f5c71 + y * $100 + x) and, near the camera, VRAM (the chest/door
  transfer, a cell a frame); PATCH_MASK (EXT9 + $6FC) keeps the map's
  applied patches: cleared by LoadMapProp9 for a new map, applied again by
  DecodeSub9 after a reload (battles decode the layout again).
  Visually nothing changes for the twins' doors (the converter draws
  layer 1 over layer 2 and both tiles are opaque); the collision does.
  Tested: test/v3/trial_patch.py shut / open (open: kept after a battle).
- R5 the twins' panels and gates ✓ (2026-12-09): GBA ops 95 / 8D (u8
  character, u16 status: set / clear) and 9A (+ u16 target: jump if the
  character has it); the status word is SNES status 1 | status 2 << 8
  (0x20 toad, 0x10 mini, 0x08 pig, 0x4000 float). Translated: 9A as a
  branch on new trigger conditions $fc m / $fb m (a party member has /
  none has status 1 bits m) and $fa / $f9 (status 2; ex/field9.asm
  ExtTrigger9 Status); 95 / 8D as $e4 m / $e3 ~m, float as specials $a6
  / $a7 (Float9; patches now $72-$a5). In the twins' rooms (GBA 400-412)
  the leader's scripted steps (op 41 on 0x8000 or the twin: a move script
  of op 3B u8 speed, direction 0/2/4/6, count) become $c8, $c0-$c3 each,
  $c9 (through walls): a gate takes a toad through the gap, or pushes the
  twin back with "can't pass". Elsewhere the leader's steps stay dropped
  (cutscenes). Tested: test/v3/trial_panel.py panel / shut / toad (GBA
  401: the panel makes Palom a toad; the gap (24,16) refuses her, takes
  the toad 5 steps up).
  Found: the field sprite for toad, pig and mini (graphics $0f, $0e, $10)
  is wrong with the G5 sprites: noise on a new map, the normal sprite on a
  vanilla one (status set by event $e4). Not R5's: left for G5.
  Done 2026-12-19 (W3): the GBA draws each class's own toad and mini (its
  sprite table 0x0D6CB8: entries 0-13 minis, 14-27 toads, in its class
  order k; normal sprites at 28 + k) and one pig (1287). tools/gba_sprites.py
  status_sprites: virtual graphics $6b + class (mini) and $79 + class
  (toad), frames in the normal sprites' order, the class's palette entry
  fitted with them; ex/sprite9.asm LoadPlayer9 asks for them for $0e / $0f.
  The old toad / mini kept the SNES art in the GBA party colours (the blue
  blob). Test test/v3/status_sprites.py. Also fixed: sram9 / dash9 /
  bestiary9 code had landed in segment ex_spr9 (no .segment after the
  sprite data's include in ex/ex.asm), now ex_field again.
- R5 the twins' trial walked ✓ (2026-12-09): test/v3/trial_twins_walk.py
  plays it from a new game (Cecil, Palom, Porom at GBA 398) to the done
  switch and back at the hub, 47 legs, about 30 s: the scene, each twin's
  statue opening the other's door (400/406, 401 -> 407, 407 -> 401, 408
  -> 402, 409 -> 403, 403 -> 409, 412 -> 404's side door), the L swap,
  the toad / mini / pig / float panels and gaps, Palom waiting at 404
  (28,5), Porom's end at 411 (26,4) (her toad panel is reached through
  412), the twins meeting, the boss (here formation 1, statuses cleared
  first: they stay on after the panels), the last words, the exit. The
  walker: test/walk.py (a path by breadth-first search over the live
  layout and properties, a step at a time; random battles off; assist:
  battles won).
  Fixed with it: on a new map a trigger tile right after another one now
  fires (as on the GBA; the field waits for a tile without one, $d6):
  ex/field9.asm TrigAgain9, from EntryTrig9 (408's pig gate (8,5) is the
  only way onto its exit (8,4)).
  Open: Cid's trial needs his world map (GBA 350; his towns' entries are
  off: NO_AUTO); the other trials walked through the same way; Rydia's
  child form (GBA id 3, summons lost and won back) is not emulated: she
  stays adult; yes/no (op 15, Kain); Edge's traps (op 96); each trial
  played through in the emulator.

- R5 (2026-12-09): GBA op 8B (full restore: `FD $A8, E7 n`; the twins'
  reunion clears their statuses), 91ebf27. Edge's cracked floors: GBA
  script variables (ops 20 / 25 / 27 / 96) as per-run switches; specials
  $A9 (random warp), $AA / $AB (bytes run if a switch is set / clear);
  TRIG_RAM moved to $7FD400 ($400; 386 has 113 records).
  test/v3/trial_cracks.py.
- R5 (2026-12-09): Edge's locks: GBA ops 18 / 19 (an item asked for)
  as `$F7` with 9-bit ids and a fail branch (specials $AC / $AD) and a
  step back ($AE); op 3E ffff (an object gone until the room loads); the
  field item window lists, names and counts 9-bit items. Ops 6C / 6F
  (cutscene / door animation frames) and 70 (inside move scripts) need
  nothing. test/v3/trial_keys.py (key, wrong).

## 2026-12-24: the new maps have no people (found while starting Cecil's trial)

Every new map ($17F and up: the Cave of Trials, the hubs, the nine trials, the
pool floors) uses the empty NPC list (tools/gba_field.py empty_npc_list, "A4 adds
the NPCs": never done). tools/gba_script.py keeps triggers, battles, flags, texts
and warps; the objects (ops 65 / 66), their walks (41, 3B, 49, 4B, 44), waits (37),
sounds (78) and the camera are dropped. So the six trials that "pass" (Kain, Edge,
Edward, the twins, Rydia, Yang) play without their actors. Seen side by side:
maps 352, 355, 391, 404, $08FE = 0 on all.

Plan: run Advance's own scripts instead of translating them (R7). 141 scripts,
75,590 bytes (three banks), 113 commands, 27 natives; the handlers are at
0x0F3B98 + 8 n + 4 (Thumb pointers).
- A script engine on the SNES (ex/vm9.asm): a main context and one per object
  (op 41 starts an object's own script, op 44 waits for it), a step a frame, run
  from the field's main loop; messages, battles and warps by the SNES's routines.
  Op 37 n waits n * 0.8 frames (its counter: + 10 a frame up to n * 8).
- Actors in the SNES's 12 NPC slots ($08FF + 15 n), with Advance's sprites. Most
  maps place fewer than 12 objects; 415 (27), 480 (18), 352 (17), 374 (16) reuse
  slots by what is near.
- Flags stay the SNES switches of tools/gba_switches.json; variables in EXT9.
Order: Cecil (361-376) (done), Rosa (413-415) (done), Cid (350, 377-383) (done), then the six others on
the same engine, the pool floors' events and shops, Zeromus EG (420 / 421), and
Mysidia's Hall (script 471).

### R7, first part: the engine, and Cecil's trial (2026-12-25)

ex/vm9.asm runs a map's own GBA script; tools/gba_actors.py compiles it (only
what the script can reach, the common scripts it calls included). VM_MAPS lists
the maps that have it; the others keep tools/gba_script.py's translation.

- Contexts: the leader's own script, each person's (up to 29), the map's, a
  talk's: 64-byte records at $705100 (globals at $705000; save ram, as the live
  extension: the menu wipes one half of what is free in $7F, big battles the other). A round a frame, from the field's main loop (Vm9Main); the
  map's script comes last, so it sees at once whose script just ended.
- What the SNES does better stays its own: messages, questions, gifts, battles,
  warps and map patches are ordinary events (EvtPtr9, "vm<map>_<n>"). A script that
  comes to one stops the round and the main loop runs it. Not from inside the
  engine: the stack (256 bytes) does not take it.
- A warp or a battle waits until its script stops for the frame (the flags set
  after op 03 / 7F count). After a scripted battle the map's script starts over.
- Op 00 (the player is held) ends with op 01 or with the script that gave it.
- A script (op 41) gives the person back the way it looked before; op 4B says
  another, op 49 turns it now.
- Op 70: the screen follows someone. The SNES scrolls with its leader, so he
  becomes the camera (hidden) and is drawn as a person where he stood.
- Op 64: the leader looks like someone (Cecil the paladin, whoever leads); it
  stays from map to map until one without a script.
- Time: a walk of speed 4 is 1 pixel a frame and "wait n" n frames, as in the
  SNES's scenes (Advance runs all of it 1.25 times as fast).
- People: 16 x 16, up to 12 on the screen; their tiles go in the npc slots of
  vram, one per kind of person (up to 8 pictures); a map's four object palettes
  hold its people's own GBA colours (merged by palette15 if there are more).
- Songs: GBA number - $97 is the Music Player's order (one more off from $B4, two
  from $BA); sound effects have the same numbers in both games.

Left out on purpose: the fade ops 5D / 58 (the SNES's warp has its own).

### R7, second part: Rosa's and Cid's trials (2026-12-25)

- Tints (ops 4E, 4F, 50, 59): a map's own colours are kept (V_PALS, Vm9Colors) and
  multiplied, colour * factor / 31 per channel, as Advance does; op 50 is 16 steps
  of n frames. The background only: people keep their colours.
- Poses (op 38): a picture past the walking ones (table 0x0E5696). For the leader a
  sheet of his own (his pictures from the seventh on) is drawn as a person's.
- Op 43: what a person says from now on. Op 4D: turns there, a quarter at a time.
  Ops 9E / 9F: MP; twenty "is it n?" in a row are one "has he less". Flag 0x100: he
  is upstairs (before the front layer). Ids 0-$0D with no person: the leader.
- Native 0xF4: three lights around the leader, 128 frames a turn, variable $2E / 375
  pixels away. The variable is the time: it runs four frames in five here (walks take
  1.25 times as long). It outlives a fight, as on Advance (tried there).
- More kinds of people than the 12 slots of vram: those near the screen have them.
  Once Rosa leads, the other three leaders' palettes serve her people (7 in all).
- Cid's world is the overworld itself (ex/cid9.asm): GBA map 350 is a copy of it with
  five ways in and script 66. From special $B6 to the return to the ruins the
  vehicles and the way out ($172C ..) are kept aside; it can be saved on the way.
- A sky behind a new map (tools/gba_field.py NEW_SKY, SkyAt9): Cid's deck (383).

Left: the nine hubs' own scripts (351, 361, 377, 384, 390, 397, 413, 416, 418): a
dark tint 0x06EE and no flames until the hero is there, the light that takes the
party out, Cid's words after his fall (377: 0x248); then the six other trials.

### R7, third part: all the rest (2026-12-26)

- The six other trials, the hubs, the Cave of Trials and every floor with something on
  it run Advance's scripts (tools/gba_actors.py: MAPS from HUBS and FLOORS). The
  translation of 2026-12-09 to 12-24 (tools/gba_script.py into SNES events) is used by
  nothing any more but the switches' table; its tests are gone (trial_kain, trial_*_walk
  of four heroes, trial_keys, panel, cracks, patch, twins, party, boss, switches, roster).
- Levels: plane 1 = 2 is a stair up, plane 2 = 3 a stair down; else one keeps his.
  tools/gba_field.py walk_levels gives a cell bits 0-1 (free on), 2 (bridge), 4 / 5 (up,
  down); ex/field9.asm StairLevel9.
- Hall of Prayers (471, GBA 110), the foot of Mt. Ordeals (480, GBA 111 and 423): maps of
  their own; Reroute9 takes the party there once switch $48 (all five on the moon) is
  set. $84's two chests keep their flags (EXT9 +28 = 2).
- Shops: op 71 n opens list n - 2; 33-43 are new; shop 41 has nine things.
- Who is in the party: text code $7F3 n, then n records (place, class twice, distance),
  $7F4 distance (ex/cast9.asm, tools/gba_cast.py).
- The bottom: 420 (Zeromus EG, battle 728), then 421 after him. 422's script asks for
  the voice once; after THE END the scene uses the same map and V_CLR keeps it quiet.
- Script banks: tools/gba_actors.py CODE_ROOM (ex_vmd0-6), 31 KB left.
