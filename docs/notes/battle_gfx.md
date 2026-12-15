# Battle graphics layout (survey for P4G G4, 2026-12-09)

From the disassembly (btlgfx/, battle/battle.asm InitHWRegs).

## PPU
- Mode 1, BG3 high priority ($2105 = $09). OBJ at VRAM $0000/$1000, 8x8/16x16.
- BG1 and BG2 graphics share base $2000 ($210b = $22): one 1024-tile space
  $2000-$5FFF. BG3 graphics at $5000.
- Maps: BG1 $6000 (64x64), BG2 $5800 (64x32), BG3 $7000.
- BG1 = monsters (tiles $000-$1FF, palettes 3-7). BG2 = battle background
  (tiles $201+, palettes 1-2, lowest layer) and the MP/row/defend windows
  (tiles $2DB-$2FF, palette 0). BG3 = menus and text. Sprites = characters,
  weapons, spells, summons, cursors, damage numbers.
- Window clips BG1/BG2/OBJ at x < 8 and x >= 248. Per-line scroll by HDMA
  (BG2 tables $7E:7992 / $7B52). Visible battle area: lines 0-139.

## Background now
- LoadBattleBGGfx (ppu.asm:1157): 40 3bpp tiles (bank $1C hard-coded) to
  VRAM $4010 (tiles $201-$228) via Tfr3bppGfx (plane 3 = 0: colours 0-7).
- LoadBattleBGTiles (btlgfx.asm:5454): 18 rows x 32 (top 8 rows from
  BattleBGTopTiles, bottom 2 rows x 5 from $16:F880, a middle map for id
  $10) into the shared buffer $6CFD, sent to $5800 and a mirrored copy to
  $5C00 (the final boss's wrapping scroll). Entry: tile $200+, palette 1 or
  2, vertical flip only.
- Palettes 1-2 ($ED70/$ED90), 8 colours each (LoadBattleBGPal; alt palettes
  by $1802 bit 5). Colours 8-15 of these rows are spare.

## Budget
- BG palettes: 0 windows, 1-2 background, 3-5 monsters, 6 shadows / toad /
  mini, 7 monster flash. None free.
- VRAM tiles free in the BG2 range: $253-$27F (45), $290-$2DA (75), plus the
  background's own 40: about 160 tiles. $6800-$6FFF is Ultimate's battle
  text (BG3 tiles $300-$3FF).
- Effects that touch the background: entry mosaic, final boss strip scroll
  (rows 14+ get the priority bit), screen shake (BG2 h-scroll), teleport
  (fades palettes 1-6), Odin, transparent monsters (BG2 on the sub screen),
  darkening for summons (DarkenBattleBG: palettes 1-2 only).

## GBA backgrounds (G0)
22 backgrounds: tiles 0x0F6EB8, palettes 0x0F6F14, maps 0x0F6F70; LZ77, up
to 512 4bpp tiles, 96 colours (6 rows), 32x16 map (256x128 px).

## Borrowed monster tiles (G4b)
LoadMonsterGfx (ppu.asm) puts each type at its mold's base: mold 0 $000;
1 $000/$100; 2 $000/$080/$100; 3 $000/$100/$180; 4 $000/$080/$100;
5 $000/$080/$180. Bosses take $FF or $7F tiles (BossTileCountTbl), enemy
characters 64. LoadMonsterGfx runs once (InitGfx) and nothing writes
tiles $000-$1FF later; BG1's empty cells are tile $200. Ultimate loads the
monsters before the background, and NoteTiles9 marks each type's tiles in
USED9 ($7F:CCC0, 512 bits). The background borrows every other tile
(W3b, docs/notes/battle_bg_options.md); before W3b it borrowed only the
tiles above the highest one. Mold 0 with several types (Magus sisters)
reads an out-of-range base: the background falls back to 160 tiles.
