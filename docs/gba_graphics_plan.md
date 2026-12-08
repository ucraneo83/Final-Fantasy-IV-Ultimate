# P4G: all graphics from the GBA (plan)

Decision (user, 2026-12-08): import all graphic assets from FF4 Advance,
not only the new areas: its map tiles and battle backgrounds are higher
quality than the SNES ones. The SNES engine, events and data stay; only
what is drawn changes.

## What the survey so far shows

- Monster sprites: same art and size on both, the GBA ones in 16 colours
  instead of 8. Already imported for the new monsters (P3); the old ones
  get the same treatment.
- Field maps: the GBA keeps the SNES layouts but every tile is redrawn
  (no metatile id matches); some maps gain a one-tile border (34x34) or are
  cropped, and the GBA metatile ids are 8-bit. docs/notes/field_formats.md.
- The new-map path built in P4 A2 (ex/field9.asm, tools/gba_field.py) already
  loads GBA maps: one SNES tile set per map, layouts up to 64x64. It is the
  base for all maps.
- The GBA graphics are said to come from the WonderSwan Color version:
  character and field sprites may differ from the SNES ones (to check).

## Steps (suggested model · effort)

| Step | Work | Test | Model |
|---|---|---|---|
| G0 | Survey: every GBA asset and its SNES counterpart (map ids GBA ↔ SNES and the coordinate offset of each map; world maps; battle backgrounds; character, NPC and vehicle sprites; portraits; window and menu graphics); metatiles per map | a table of assets with formats and sizes in docs/notes | Opus · high |
| G1 | Engine: 256 metatiles per map (tile formation and properties twice as large) so no GBA map needs merging; the 6 skipped Lunar Ruins maps | the 6 maps and a 250-metatile map load and walk | Opus · high |
| G2 | All sub-maps from the GBA: each SNES map drawn with its GBA map, SNES coordinates (triggers, chests, NPCs, event map loads) moved by the map's offset; door and chest tiles, tile animations, palette animations | every map entered by a sweep; doors, chests, events of a play-through | Opus · high |
| G3 | World maps (overworld, underground, moon) from the GBA (mode 7 tiles and maps) | flight over each world map, every entrance | Opus · high |
| G4 | Battle backgrounds from the GBA | each background in a test battle | Opus · high |
| G5 | Character battle sprites, field sprites, NPCs, vehicles from the GBA | each character in battle and field poses; NPC sweep | Opus · high |
| G6 | Portraits and menu graphics (GBA menu look; overlaps P5) | each menu screen | Opus · high |
| G7 | Regression of the graphics on every map and screen | screenshot sweeps against the GBA | Sonnet · high |

P4 A4/A5 (events, NPCs, shops and entrances of the new areas) continue
after G1, or in parallel with G2.

## Progress

- G1 ✓ (2026-12-08): 256 metatiles per map for every sub-map. The tile
  formation moved to FORM9 ($7F:4400, 4 planes of 256 words, $200 apart)
  and the tile properties to PROP9 ($7F:9C80, 256 x 2; the world maps use it
  too); both are copied again by F9Refresh on every map load or reload (after
  battles and menus). The vanilla layout decoder's temp moved to $7F:0000
  (the world map's mode 7 tables). Metatiles $70/$71 (doors) and $77/$78
  (chests) are reserved. All 81 Cave of Trials / Lunar Ruins maps now
  convert without merging (map 352, 204 metatiles, tested; vanilla maps
  walk as before).
