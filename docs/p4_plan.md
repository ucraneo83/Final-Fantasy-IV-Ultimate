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
