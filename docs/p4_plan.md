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
  ($7F:9D00) on every map load, so new maps have chests (9-bit items, gil;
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

