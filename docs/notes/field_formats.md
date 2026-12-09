# Field formats: SNES engine and GBA maps (P4 step A1)

Surveyed 2026-12-08. GBA offsets are file offsets in the USA ROM; SNES
addresses are from `rom/ff4u.map`. Research scripts: `tools/p4_research/`
(they still use scratch paths; A2 turns them into `tools/gba_field.py`).

## SNES field engine

### Map properties
- `MapProp` ($15:9C84, `field/data/map_prop_jp.asm`): 383 records ($000-$17E),
  13 bytes. Bank $15 is full there.
- Map id is 9 bits: `$1701` = half (0 overworld, 1 underground/moon),
  `$1702` = low byte. `LoadSubMap` (`field.asm:623`) copies the record to
  `$0FDB-$0FE7`; treasures on the map `$0711` = next record +12 − this +12.
- Record: +0 battle bg (bits 0-3), Warp/Exit (4-5), alt bg palette (6),
  magnetized (7); +1 BG1 layout; +2 tileset (0-15); +3 NPC list; +4 outside
  fill tile (0-6), outside impassable (7); +5 palette; +6 NPC palettes;
  +7 song; +8 BG2 layout; +9 colour add (0), BG2 scroll (1-7); +10 layouts
  +256 (0), NPC half +256 (7); +11 title (0-6), hide title (7); +12 running
  treasure offset (per half).
- Free ids: $F8-$FA, $15D-$15F, $166, $17D are dummies; $17F-$1FA have no
  records (every table stops at 384). Destinations ≥ $FB mean a world map.
- The map stack and map triggers only hold `$1702`: exits stay in one half.
  `$1701` changes only via world triggers or event `$FE` with flags bit 7.
- Moon AI: `ExecBattle` (`field.asm:1004`) sets `$1801` bit 7 for maps
  $15A-$15C and $167-$17E; new Lunar maps must be added.

### Layouts, tilesets, graphics, palettes
- `SubTilemapPtrs` ($17:8000): 256 + 128 pointers (bit 15 = next bank),
  index = layout + 256 if prop +10 bit 0 or `$1701`. Size from the next
  pointer (needs a sentinel). RLE: byte < $80 one metatile; ≥ $80 metatile
  (b & $7F) × (next + 1). Maps are 32×32 metatiles, decoded to
  `$7F:5C71 + y*$100 + x`. BG2 decoded first, same tileset. Metatiles 0-127;
  chests are $78 closed / $77 open (`trigger.asm:252, 605`). 76 empty slots.
- `MapTileset` ($14:9E00): 16 × $400 = 4 planes (TL, TR, BL, BR) of 128 BG
  words; copied to `$7F:4800`.
- `MapTileProp` ($14:8E00): 16 × 128 × 2 bytes, copied to `$0EDB`.
  Byte 0: passable z1/z2 (0-1), bridge (2), save point (3). Byte 1: damage
  (0), hidden / behind (2/3), exit to previous map (4), water bg (5),
  encounters (6), trigger or chest (7).
- `MapGfxPtrs` / `MapGfxBankTbl` (16 each): tilesets 1-14 are 3bpp, 384 tiles
  ($1200) to VRAM $0000; 0 and 15 are 4bpp ($2400). One bank per set.
  All 16 slots used. Tileset-id code: `BGAnimTbl`, `UpdateAnimPal` (8-11, 9
  with palette $0F), cave water (tileset $0E, `field.asm:1204`).
- `MapPal` ($14:DE00): 32 × $80; palette n uses entry n (colours 0-7) and
  n+1 (colours 8-15). Used 0-26 and 30; 28, 29 free.

### Triggers, chests, NPCs
- `MapTriggersPtrs` ($15:8200): 384 pointers. 5-byte records, no terminator
  (the tile's trigger bit must be set):
  map exit `x, y, dest, dir<<6|x, y` (dest ≥ $FB = world dest−$FB);
  event `x, y, $FF, trigger script, 0`. 141 empty slots. ff4u: an
  extended trigger is `x, y, $FF, script low, $80 | script high` (ExtTrig9,
  16-bit; on new maps bit 7 of +4 is not needed). Special `FD BB` (ff4u):
  the map's entry trigger script runs again once the event is over.
- Chests: the first `$0711` trigger records, `x, y, $FE, +3, +4`
  (`CheckTreasure`, `trigger.asm:171`). +3 bit 6 monster (battle
  $1C0 + 32×half + (+3 & $1F), +4 item after); bit 7 item (+4); else gil
  (+4 & $7F) × (bit 7 ? 1000 : 10); ff4u: +3 bit 5 = item bit 8.
  Opened flags at `$12A0` + id/8 (+$20 underground): 249/256 and 170/256 used.
- Trigger scripts: 256 pointers, 90 used; `[cond…] FF event` blocks (plain
  byte = switch clear, `FE n` = switch set), last block unconditional.
- World triggers: `WorldTriggers1-3` (58/17/7 records).
- NPCs: `NPCPropPtrs` (384, 178 empty), 4-byte records ending in $00:
  id, walks (bit 7) | x, y, facing / palette / turn / animate / speed.
  At most 12 per map. `NPCGfxID` and `NPCScriptPtrs` (512 each, indexed by
  id + 256×half). Visibility switches `$12E0` + 32×half. Free NPC ids:
  3 overworld, 27 underground.

### Events
- `EventScriptPtrs`: 256 relative pointers into bank $12 (all used, about
  $984 bytes free). Ids are 8 bits. Entry points: trigger scripts, NPC
  scripts, the menu, the save tile ($76), new game ($10), the tunnel ($C6).
  No map-load event.
- Loader: `$00-$DA` 1 byte, `$DB-$FD` 2 bytes (`$E2` 3, `$EB` repeat block,
  `$FE` 5), `$FF` end. `$00-$BF` act on NPC slot (high nibble).
  Commands D0-FE are all used (see `event.asm:489`); ff4u adds `$FC n`
  (9-bit items) and specials `FD F0` (battle 512+n) and `FD $60+` (movies).
- Free specials: about $41-$5F and $70-$EF. This is where a 16-bit event
  entry goes.
- Event switches (256 at `$1280`): free $29, $35, $58-$E0, $E2-$FF
  (field and scripts only; menu and battle not searched).
- Dialogue in ff4u: `DlgPtrE1/E2/Map` (bank $A4, `tools/gba_dlg.py`);
  `DlgPtrMap` is indexed by the 9-bit map id. Map titles: 121 of 128.

### Random encounters
- `SubBattleRate[512]`, `SubBattleGrp[512]` (9-bit map id), read with a
  hard-coded `lda $0EC596,x` (`rand_battle.asm:231`). `SubBattles`: 80 groups
  × 8 low bytes; slot odds 43,43,43,43,32,32,16,4 /256. Random battles use
  `$1801` = `$1701`, so formations 512+ need a new per-group flag.

### Space
Full: bank $00 field code, `field_code2`, `map_prop`, `map_sprite_gfx`,
`map_gfx1-4`, `field_data` ($14). Free: `ex_mgfx3-7` ($BB-$BF), $AA-$B4,
parts of $A9/$BA, $C0-$FF. Route: move the map tables to ex banks with
larger counts and put new maps at $17F-$1FA (underground half).

## GBA maps

- Map table 0x0E10B4, 28 bytes, maps 0-498 (getter 0x1D600; current map
  RAM +0x766A). +0 tileset (0x0E4748, 34 descriptors), +2 tilemap resource,
  +4 attribute resource (FFFF none), +6 ?, +8 exit list, +12 treasure set,
  +14 ?, +16 object set, +20 flags (bit 0/1 layer A/B), +24 encounters.
- Resources (loader 0x0596C8): ids 0-0x3FF → 0x0D2168, 0x400-0xFFF →
  0x0D5858, 0x1000-0x1FFF → 0x0D95A4. TOSE compression (decoder Thumb code at
  0x08000E7C; `tools/p4_research/temu.py` emulates it).
- Tilemap: u16 w, u16 h, layer A (w×h), layer B (w×h); 8-bit metatiles
  (up to 254), 16×16 px. Maps up to 60×60.
- Attributes: two planes; 0 passable, 1 wall, 2-7 / $10-$13 levels and
  bridges (undecoded), $20+i chest i, $40+i exit i.
- Tileset descriptor (16 bytes): +0 palette resource (+2 = halfword count,
  rows 1-7), +4 4bpp graphics (tile $200+), +6 metatiles (8 bytes: TL, TR,
  BL, BR BG entries), +8 / +12 animation.
- Exits: 12 bytes at map +8 + 12·i: u16 map, x, y, facing, u16 location
  name, u16 ?.
- Objects: set e at 0x0DBA00 + 8e (u32 pointer, count); 12 bytes: type,
  sprite, x, y, facing, 3 bytes, u32 script ref. Type 0 entry script,
  2 fixed NPC, 3 moving NPC; 4/5/6/8 unknown.
- Treasure: set c at 0x0DC690 + 8c (pointer, count); 12 bytes: u16 flag,
  u16 9-bit item (FFFF gil, u32 at +4), +8 open metatile, +9 layer.
- Encounters (+24): 20-byte records, 8 u16 formations, u16 rate, u16 0;
  choice between records unknown.
- Scripts: id − 1 indexes the table; references are u32 (script << 16 |
  offset). Opcode sizes at 0x0F3AB0, handlers at 0x0F3B98. Known: 03 warp,
  1C native call, 1F goto, 2F/30 set/clear flag, 31 if flag, 5C fade in,
  65 place object, 76 music, 7F battle, 98 if not in party, 9B party swap,
  A5 end. Guessed: 0B/0D/0E/10 message, 0C yes/no, 37 wait, 97 party test.

### The new maps
- Cave of Trials: 423 (Mt. Ordeals entry with the extra exit), 424 entrance,
  425-432 B1-B8 (432 has the five role gates, formations 719-723, and the
  warp to 423). Encounters: formations 322-364 and 715/716/718, rate 8.
- Lunar Ruins: 422 entrance; hubs 351, 361, 377, 384, 390, 397, 413, 416,
  418, 420; trials 352-360 Kain, 362-376 Cecil, 378-383 Cid, 385-389 Edge,
  391-396 Edward, 398-412 Palom and Porom, 414-415 Rosa, 417 Rydia,
  419 FuSoYa.
- Others 433-495 (moon village, Megalixir rooms, quiz and Platinum Toad
  maps) are not identified one by one.
- Party change: Mysidia's Hall of Prayers (map 110), map script 471 and
  script 472 (flags 0x898-0x89C, 0x8FF).

### SNES vs GBA maps
Shared maps keep the layout but not the bytes: borders added (34×34) or
crops, all metatiles redrawn (best tile mapping covers 78-93% of cells),
8-bit metatile ids. The new maps are often larger than 32×32. So new maps
need either converted GBA tilesets or a GBA-to-SNES metatile mapping, and a
plan for sizes above 32×32.
