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

- G2 step 1 (2026-12-09): 293 of the 383 vanilla sub-maps are drawn from
  the GBA, chosen from map_gba_snes.csv (high and medium matches) by
  `rep_plan` in tools/gba_field.py: per SNES layout, GBA copies (maps 327+,
  the Lunar Ruins and the new areas) are dropped when an original exists,
  identical GBA maps are merged, non-overlapping GBA maps are combined into
  one picture (`Converter.compose`, first tile set only), overlapping ones
  are story variants. Passability comes from the GBA attribute values
  (plane 2: $10-$12 upper floor, 3 stair top, 4 opening; 0 no upper level);
  from the SNES tile it keeps save points, damage floors, exits to the
  previous map and encounters; SNES trigger cells and chests are set from
  the trigger list. A GBA border of one flat colour (never shown by the GBA
  camera) becomes empty; outside the map is metatile 0; BG2 is empty.
  Map graphics, tile sets and layouts are LZSS-packed (tools/lzss9.py,
  `Unpack9` to $7F:0000, 63% of the raw size): with the 81 new maps they
  fill 45 of the 63 map banks. MapRep9 (words) and RepExt9 are in segment
  ex_rep (bank $B5). Sweep: test/g2_sweep.py loads every map (all 293 load,
  walk, keep the GBA picture).
  Later the same day: hidden treasures (pots, barrels) keep their GBA
  picture (only SNES chest metatiles become chests); story variants of a
  shared layout use the version most GBA maps share; a reverse match (per
  SNES map, the GBA map whose metatiles map consistently onto its layout,
  checked by walkable cells and against vanilla screenshots) adds $84,
  $7E and $13A (EXTRA_REP). 306 maps. Tested: a Baron pot gives its item,
  the inn door leads in.
  Left for G2: about 70 unmatched or low-confidence maps (mountains: GBA
  layer B is SNES BG1, layer A BG2; the airship/ship tile set 0; the Lunar
  Subterrane), the GBA parts dropped for another tile set, doors ($70/$71
  and the SNES open-door tile), tile and palette animations (GBA tileset
  +8: lists of frames, each a tile transfer: count, graphics resource,
  source tile, destination $3E0+, then duration and a loop flag; +12:
  palette animation; to finish decoding), event tile changes ($D5, secret
  doors), and the Mt. Ordeals door (GBA 423 = 111 plus the door at GBA
  13,11; with the A5 unlock: extra trigger lists for vanilla maps).

- G2 layers (2026-12-16, play-test: the Baron throne room lost its pillar
  tops and its door wall): Advance draws layer B **over** layer A and over
  the sprites; G2 had merged A over B. tools/gba_field.py `make_quads`
  (new maps and G2 alike): where B has pixels it wins, with the SNES
  priority bit (characters walk behind it); a B tile with transparent
  pixels over an A tile is composited into one tile (same palette row, or
  A's colours found in B's row or B's in A's, else A's colours to the
  nearest of B's row: 1535 such tiles). An animated B tile (torch flames)
  over an A tile gets a tile of its own per pair, refreshed by a companion
  animation (same frames and durations, B's frame composited over A); at
  most 8 animations per map (ANIM9_T), all maps fit. A map with one layer only keeps its
  tiles without priority. Maps that then pass the metatile limit keep A
  over B (map 385). The bigger pictures need 61 map banks: one reason for
  the 8 MB layout (docs/sequel_readiness.md rule 2). Checked: the throne
  room matches the GBA screen (tools/dev/gba_map_png.py renders a GBA map
  in both orders).
  Levels (2026-12-16, play-test: Cecil vanished in the Baron courtyard
  $24): on the GBA, layer B is BG2 (priority 2) and layer A BG3 (3),
  sprites priority 3, so B covers them except where it is transparent.
  The courtyard's B is the central gatehouse and the raised path through
  it; the SNES has that path on the upper level (the player's sprite over
  BG1's priority tiles), the GBA attributes gave the lower one. `compose`
  now takes the SNES level and bridge bits on every cell walkable in both
  (SNES events and the level switch rely on them). Void (play-test: cells
  outside the rooms walkable): the GBA's lower plane value 0 is floor, and
  the black around a room has it too (18839 such cells in the G2 maps);
  the GBA's walls and exits fence it in, but its exits lose their trigger
  in G2 (the SNES ones are used), so the player walked out through them. A
  cell with no picture is now impassable unless an SNES trigger or exit
  to the previous map is there. Left: a merged tile
  (B partly transparent over A) carries the priority bit as a whole, so a
  character on the lower level is hidden in the transparent part too (one
  SNES layer for two GBA ones); putting A on BG2 would need BG2 streaming
  for maps over 32 x 32.

- G2 ship backgrounds (2026-12-16, play-test: the opening's sky was
  black): the GBA's flags-$10 maps (airship decks, layer B only) get a
  background on BG3 from engine code: resource 0x10A8 (blue sky, 16 x 16
  metatiles), 0x1265 (the underworld seen from above, 16 x 32; until w51 0x1277), both in
  tile set 0 (its tiles $30D-$3FF and palette row 7 are the sky's);
  0x1286 is a darker sky in tile set 27, which no map uses. No table links
  maps to them (event code picks one), so tools/gba_field.py `BG2_REP`
  names one per SNES map from what vanilla's BG2 shows there: the sky on
  $A3-$A5, $C0, $C4, $D0, $D7, the underworld on $C6, $D8, black kept on
  $C3 (docked), $D6, $D9. The background's metatiles join the map's tile
  set (152 of 256, 248 of 384 tiles on the deck maps) and RepExt9 +26
  points at it (width, height, metatiles); ex/field9.asm `Bg2Sky9` repeats
  it over the 32 x 32 BG2 layout; vanilla's BG2 scroll ($0FE4) moves it
  (0.5 px a frame on $C0; the GBA's sky moves 0.375). `REP_OVERRIDE`: the
  flying Enterprise maps take GBA 28 (deck in flight) instead of 27
  (docked at the stone pier, only $C3).
  Sky speed (2026-12-17): on a map with such a background the continuous
  BG2 scroll moves on 3 frames of 8 (0.375 px a frame, as Advance):
  ex/field9.asm `SkyStep9`, called by `UpdateBG2Scroll`; test/v3/sky.py.

- G2 doors (2026-12-17, play-test: doors stayed shut): a GBA exit record's
  u16 at +8 is the door: 0 none, else layer << 8 | the open door's
  metatile (219 of the 221 SNES door cells have one, 2 of the 708 other
  exits). The GBA puts that metatile on the exit's cell in the frame the
  party steps in (one frame, no animation: measured in Baron Castle, GBA
  map 7: 73 -> 74 on layer A), as vanilla `OpenDoor` puts metatile $6F on a
  $70/$71 cell. G2 had given door cells ordinary ids. Now `compose` gives
  every SNES door cell with a GBA door the id $70 + i and the GBA's open
  picture $6F - i, one pair per (closed, open) picture (map $006 has four:
  $70-$73; RepExt9 +29 holds the count); `convert` does the same on the new
  maps, where $70-$73 are always kept for doors, except door cells that run
  a translated script (the Lunar Ruins hubs' sealed doors, Kain's trial:
  the SNES would open them before the script decides; they stay shut).
  `IsDoor9` (ex/field9.asm) replaces vanilla's $70/$71 compare in
  `MovePlayer` and leaves the open id in `DOOR9_OPEN` for `GetDoorTiles`;
  vanilla maps keep $70/$71 -> $6F. A layer-0 door value (Edge's trial
  locks, op 6E) is not a door. test/v3/door.py: Baron Castle, Baron, map
  $006 (ids $70-$73), Cecil's trial: layout id, open id, the BG1 tilemap
  words, the door's pixels on screen, leaving through it.

- G2 layers apart (2026-12-18): a merged tile (layer B partly see-through
  over A) carried the priority bit as a whole, so a character behind bars
  or a counter's edge vanished for the whole 8x8 tile. Now `compose(split=
  True)` puts layer A on SNES BG2 (no priority, below the sprites) and
  layer B on BG1 (priority where it has pixels) with its properties, the
  same metatile ids for both; doors, chests and secret blocks stay merged
  on BG1 (the engine redraws those there). RepExt9 +13: the BG2 layout,
  unpacked by `DecodeSub9`; `Bg2Split9` keeps BG2's scroll on BG1's. A
  map up to 32 x 32 fits BG2's vram whole. A bigger one (Baron $000 33 x
  33, the courtyard $024 34 x 34, ...) streams: BG2's vram is a ring of 32
  x 32 metatiles; layer A is kept in the BG1 layout's unused columns
  ($7f5c71 + y * $100 + $80 + x, `Bg2Big`, which also draws the 32 rows
  around the party with the screen off); each step of the party
  (`UpdateScrollSub` -> `Bg2Stream9`) builds layer A's new column or row of
  16 metatiles, cut into runs at the ring's screen edges (`B2Row`,
  `B2Col`, `B2Runs`, RAM $7F:9E80-$9FB2), and the field nmi sends them
  (`TfrBg2Stream9`). 266 of 316 maps have their layers apart (the others
  have one layer, a ship's sky on BG2, or pass 256 metatiles apart).
  Advance's new maps too (2026-12-18): `Converter.convert(split=True)`,
  the cells op 6E patches kept merged (Patch9 redraws BG1 only); their
  BG2 layout is in NewBg2_9 (per F9_IDX, beside MapExt9, which has no free
  byte). `DecodeSub9` copies the map's pointer (NewBg2_9 or RepExt9 +13)
  to B2PTR ($7fcbd0, F9_EXT + 32), which `Bg2Split9`, `Bg2Stream9` and
  `Bg2Big` read: 125 new maps apart, 391 in all. A
  map that passes 256 metatiles is merged again. `FF4U_G2_MERGED=1` builds
  all merged (debug). test/v3/layers.py: a character on six such cells
  (a Lunar Ruins hub and Kain's trial among them) shows 56-172 pixels
  (merged: 0-14); test/v3/bg2_stream.py: after a walk
  on $000 and $024, BG2's vram on screen equals a ring drawn at once.

- The menu's return (2026-12-18, play-test: a hall split by a black band
  after the menu): the main menu draws over BG2's map in vram
  ($3000-$3fff) and `FadeInMenu` does not draw the map again. Harmless
  while BG2 was empty; with layer A (and a ship's sky) on BG2 the map came
  back broken. Every map with layer A keeps its copy beside BG1's layout
  (`Bg2Big`, now for all sizes), a ship's sky too (`Bg2Sky9` with B2SKY
  writes a 64 x 64 copy at x $80); `Bg2Restore9` (from `FadeInMenu`, the
  screen off) draws BG2's ring again (`B2Ring`). test/v3/menu_return.py.

- Portraits and the party (2026-12-18, play-test: Cecil clipped on the
  airship deck): the portrait's 16 sprites took OAM 112-127, where the
  party's lower half is (124-125). Now 80-87 and 116-123 (ex/face9.asm
  WriteOam; the high table's bytes 28 and 31 are rewritten from the
  field's buffer). test/v3/face_party.py.

- G2 cave water (2026-12-18, play-test: a grid of squares on the Eblan
  cave's floor and the Underground Waterway's ground): vanilla
  `TfrCaveWaterGfx` copies its animated cave water into BG tiles $43-$4A
  every frame on the SNES cave tile set ($0E); on the 27 G2 maps with
  that tile set ($03A-$03E Mt. Hobs, $054, $06C-$07B the Underground
  Waterway, $083, $0A0, $0C7-$0CD the Eblan cave) those tiles are the GBA
  picture's. It now returns at once when F9_GFX is set (the GBA tile set's
  own animations, ANIM9, are the ones that run). tools/dev/g2_render.py
  draws a G2 map from the converter's output as the SNES does, next to
  the GBA picture, and lists the cells that differ: the Eblan cave
  converted exactly, so the fault had to be at run time.
  test/v3/cave_water.py (tiles $43-$4A on three cave maps).

- G5 NPC palettes (2026-12-18, play-test: the Dwarf Castle guards
  garbled): two faults. (1) `FindVar9` stepped to a graphic's next variant
  with tya/adc/tay in a8 i16, and tay also took the accumulator's hidden
  high byte: only a graphic's first variant was ever found, so most NPCs
  were drawn with another palette entry's indices. (2) The SNES NPC
  palette entries 13-30 are shared by up to 48 GBA sprites, each with its
  own GBA palette; one k-means over all of them gave poor colours. Now
  each map has its own OBJ palettes 4-7 (tools/gba_sprites.py `npc_sets`,
  MapNpc9 / NpcSet9 in segment ex_npcpal): per slot the graphics in it on
  that map: one GBA sprite keeps its own palette and pixels, one SNES-art
  graphic the vanilla entry's colours, several a k-means over them only
  (228 maps, 161 records, 530 variants in ex_spr0-7). `NpcRec9`,
  `LoadNPCPal9`, `LoadNPC9`. test/v3/npc_pal.py (palettes and each NPC's
  variant in vram on five maps).

- G2 rooms Advance leaves out (2026-12-17, play-test: map $8A, 3 of its 4
  rooms black and impassable): an SNES map can hold several small rooms
  that Advance draws as maps of their own (reached by event warps, so no
  exit leads to them), or not at all. `compose` now finds the SNES rooms
  with no picture (reachable from a trigger, 8+ cells, 2+ wide and high:
  a 1-cell strip is a path or wall top Advance took out and stays shut)
  and draws every empty cell within `SYNTH_R` (7) of them with the GBA
  picture its SNES metatile has most often elsewhere on the same map, with
  the SNES properties; a door keeps its open picture. 15 maps: $002, $00C,
  $00F, $018, $01D, $049, $05A, $061, $074, $078, $08A, $0F7, $100, $101,
  $146 (`make` report: "cells drawn from the SNES layout"). Not on the
  ship decks (their sky shows there). A threshold on the mapping's
  consistency was tried and dropped: it punched holes in walls and doors.
  test/v3/rooms.py: eight cells in $08A, $074, $100, $101 (a picture, not
  black on screen, the party walks).

- G3 world rows (2026-12-18, play-test: a band of sea across the opening's
  flight): `ModOverworld9`'s scratch (WMOD_TMP) was at $7f9c40, inside the
  decoded row buffer's slot 63 (x 207-238 of rows 63, 127, 191, 255);
  moved to $7f9fc0. test/v3/world_rows.py.

- G3 ✓ (2026-12-09): the overworld, underground and moon are drawn from
  the GBA (tools/gba_world.py, ex/world9.asm). GBA world records (0x0F2560,
  0x54 bytes): +0/+4 layer A/B graphics (LZ77, an 8-byte header, 8bpp
  tiles), +8 palette (128 colours), +12/+16 metatiles (4 tile bytes, A $FF
  none), +20/+24 tilemaps (n x n, n = +$34 / 16: 256, 144, 64); a world
  with one layer has it as A; record 3 is the overworld after the Mist
  path opens, 4 a 45x45 piece. Offsets GBA = SNES + (5,-13), (10,6),
  (-6,12) (consistency 97.5%, 96.6%, 82.7%). Each world tilemap is rebuilt
  from the GBA cells: a metatile per (GBA picture, SNES properties), 205 /
  105 / 113 of them (8-bit ids, rows run-length coded); tile properties,
  triggers, encounters and events are the SNES ones; the event changes of
  the overworld take record 3's picture by position (WorldMod9) or by id
  (WorldXlat9). 256 8bpp mode 7 tiles per world (the overworld's 284 by
  merging the most alike), 128 colours, the water and lava animation
  tiles at their vanilla indexes. Tested: the three worlds, walking, a
  random battle and back, entering Baron, the Mist path and Damcyan
  changes. Left: the GBA world sprites (Babil, the crystal palace: +$1C),
  the airship flight view check, record 4.
  Palette effects (2026-12-16, play-test: the desert near Baron garbled,
  green edge bars, a broken landing zoom): vanilla writes fixed palette
  entries that are the GBA worlds' own colours. `UpdateZoomPal` (the sea
  made flat from the airship) wrote entries 37/39, the GBA desert, and on
  the underground and moon 8 more in use; `UpdateLavaPal` wrote 18-25 of
  the underground every frame: both return at once (the GBA sea keeps its
  texture in flight). `UpdateBabilPal` clears entry 15 / 63 when the tower
  does not flash: `BabilPal9` puts the GBA colour back. The overworld uses
  no pixel of colour 0: it becomes black (the backdrop in mode 7's masked
  edge columns, green before). The landing zoom's HDMA tables at $7F:0000
  are overwritten by every sub-map load (UNPACK9): `InitWorld` builds them
  again (`InitZoomHDMA`).

- G4 ✓ reduced import (2026-12-09, the user's choice): the 22 GBA battle
  backgrounds (512 tiles, 96 colours) are reduced to the SNES budget left
  by monsters, menus and effects (docs/notes/battle_gfx.md): 160 BG2 tiles
  ($201-$228, $253-$27F, $290-$2DA), BG palettes 1-2 (15 colours each),
  18 rows (the GBA's 16, rows 14-15 repeated). tools/gba_battle_bg.py:
  two palettes by k-means, each tile to the better one, tiles clustered to
  160. Matched to the SNES palette ids (17 backgrounds, alternates 17-22)
  by eye; GBA 21 (a house) is unused. ex/battle_bg9.asm replaces the
  tile and map loading and LoadBattleBGPal; the final boss's front rows
  and mirrored scroll are kept. Data in banks $FB-$FF. Tested on 10
  backgrounds. Left: the final boss scroll and spell effects (darkening,
  teleport, Odin) with the new palettes; a full import would need the
  battle VRAM/palette redesign.
- G4b ✓ (2026-12-09, the user's choice "A then B" against banding): the
  encoder matches each tile in its best h/v flip with brightness-weighted
  k-means; and the background borrows the monster tiles the formation
  leaves free. Monster types sit at fixed bases ($000/$080/$100/$180, the
  formation's mold) and nothing rewrites tiles $000-$1FF later in battle
  (survey: summons are sprites, boss frames only redraw the map), so
  LoadMonsterGfx now runs first and notes the highest tile it fills
  (BBG_HI $7F:CB96); LoadBattleBG9 then uses 416 tiles ($100-$1FF free),
  288 ($180-$1FF) or the own 160. Each background: one 416-tile set whose
  first 160/288 are the smaller tiers, and 3 maps (17 KB; banks fb-ff,
  f3-f7, b3-b4). Error on the worst background 32.9 -> 11.3. Tested: lone
  bosses and the enemy character (416), 3-type mold 2 and mold 5 (288),
  molds 1/3/4 (160), Magus sisters, CPU, Calcabrina, Zeromus.

- G5 so far (2026-12-09): battle character palettes from the GBA (the art
  is the SNES one). G6: menu portraits from the GBA (4bpp, 16 colours).
- G5 walking frames (2026-12-18, play-test): a GBA sprite has 6 frames
  (front, front step, back, back step, side, side step); an SNES NPC
  graphic 4 (front, back, side, side), the walk's second step facing up or
  down being the first frame with its legs (bottom tiles) mirrored
  (NPCSpriteTbl poses 1 and 5). The NPC graphics ($0E up) with GBA art keep
  GBA frames 1 and 3 in tiles $10-$17 of their slot (gba_sprites.py
  walk_frames); LoadNPC9 marks those slots (NPC6_MASK) and NpcPose9 draws
  poses 1 and 5 from NpcPoseTbl9 (bank $15). Baigan's walk in the opening
  now shows GBA frames 2 and 3 as Advance does (test/v3/npc_walk.py).
- G5 field sprites, survey: GBA sprite table 0x0D6CB8 (271 entries: palette
  resource, tiles per frame); the palette resource (16 colours) is followed
  by the frames (one resource each, 10 frames of 4 tiles for people), 243
  distinct sprites, colour variants as separate sprites. SNES: 107 3bpp
  graphics (MapSpriteGfx, sizes by id range), 36 eight-colour palettes
  (MapSpritePal); OBJ palettes 0-3 player/common (LoadPlayerPal), 4-5 and
  6-7 the map's two NPC pairs (map +6, LoadNPCPal from entry 13 on); the
  OBJ tiles are already 4bpp in VRAM (Tfr3bppGfx leaves plane 3 empty).
  Silhouette match SNES graphic -> GBA sprite: most at IoU 0.95-1.00, colour
  variants tie (the SNES palette picks the variant).

- G5 field sprites ✓ (2026-12-09, full 4bpp import, the user's choice):
  each (SNES graphic, palette entry) used by the party or by a map's NPCs
  (static analysis of every map's NPC list, its +6 pair nibbles and
  PlayerPalTbl: 174 pairs) gets a 4bpp variant: the matched GBA sprite's
  frames in SNES order (of its colour variants, the one nearest to the
  SNES colours of that entry), or the SNES art below a 0.8 fit, re-indexed
  to the entry's 15 colours (weighted k-means over the distinct colours
  of its sprites, farthest-point seeds). MapSpritePal9 (37 x 32 bytes);
  LoadPlayerPal9 / LoadNPCPal9 copy 16 colours; LoadNPC9 / LoadPlayer9
  pick the variant and dma it (vram and OAM unchanged); a graphic without
  a variant takes the vanilla path. Data in banks $F8-$FA. Tested: Baron
  town, inn and castle against vanilla. Known: the 3bpp effect tiles
  (tent, HP restore, explosions) borrow palettes 0-4, whose colours 1-7
  are now the GBA ones; the menu's fat chocobo and Namingway, the ending
  crowd and the world map's yellow chocobo keep the SNES art and palettes
  (the other vehicles are the GBA's since w54: tools/gba_vehicle.py).

## G2 design (2026-12-08)

Every vanilla sub-map keeps its SNES data (MapProp record, triggers,
chests, NPCs, events) and takes only its picture and passability from its
GBA map:

- The GBA layout is placed in the SNES coordinate frame: GBA cell (gx, gy)
  goes to (gx - dx, gy - dy), (dx, dy) being the map's offset found in G0
  (a 1-tile GBA border gives dx = dy = 1). SNES coordinates in triggers,
  NPC lists and event scripts stay valid unchanged. Cells outside the frame
  are dropped; GBA areas beyond 32 rows or columns widen SUB_W / SUB_H.
- A per-map replacement record (MapRep9, indexed by the 9-bit SNES id) gives
  the GBA graphics, tile set and layout as for the new maps; F9Refresh uses
  it for vanilla maps and keeps the vanilla record and trigger list.
- Tile properties come from the GBA attributes, plus the SNES needs: the
  trigger bit on every SNES trigger cell, chest tiles $77/$78 at SNES chest
  cells, doors: cells whose SNES metatile is $70/$71 keep those ids (GBA
  picture of the cell) and $6F is the GBA open door, so OpenDoor works.
- Tile and palette animations: the GBA tileset animations (descriptor +8 /
  +12) replace BGAnimTbl / UpdateAnimPal for these maps (to survey in G0).
- Event tile changes (event command $D5 and the secret doors) refer to
  SNES metatile ids: each such map gets those ids mapped to GBA metatiles.
  A secret block's open ids ($64-$67) take the cell's picture again (the
  wall the secret passage shows) unless Advance opens the same spot with a
  map patch: tools/gba_field.py SECRET_PATCH (GBA op 6E's source, layer and
  block) gives those the patch's metatiles. The Baron courtyard's inner and
  outer gates (GBA scripts 144, 145; SNES $D5 in the story): before
  2026-12-18 they stayed shut in the picture (test/v3/secret_gate.py).
  Since then the GBA map's own script's patches of up to 2 x 2 starting at
  the block's corner are taken too (Converter.secret_patches): 17 blocks on
  15 maps, the Baron Castle hall's stone door ($02A) among them; story
  scenes' patches (their map is not recorded) stay in SECRET_PATCH.
- G2 prototype (2026-12-08): MapRep9 / RepExt9 and F9_GFX: a vanilla map
  keeps its record, triggers, NPCs and events and is drawn with its GBA map
  shifted into the SNES frame. Tested on Baron (SNES 0 <- GBA 30, offset
  +1,+1 from a passability match): GBA picture, SNES townspeople in place.
  To check: the entry position (the player started on the south wall: the
  offset or the levels), doors, chests, animations; the full id/offset table
  comes from G0.
- G7 (formations, 2026-12-09): test/form_sweep.py renders formations 512-750
  in a test battle (one png each, waiting for the party window and the
  mosaic to end; contact sheets by hand). All 239 checked: no overlapping
  monsters except the 11 the GBA itself stacks (shown in turn), none
  outside the field. Found on the way: the Soldier Monk groups clipped
  (positions squeezed by 0.8), and 76 formations had kept an unrelated
  vanilla formation's positions (no free position set): MonsterPosHi9.
