# SNES monster graphics (P3 M1 survey, 2026-12-08)

Monsters are BG1 tiles, not sprites. 254 of 256 MonsterGfxProp entries
are 3bpp (the two 4bpp ones are bosses $C9, $D6).

## MonsterGfxProp (4 bytes x 256, $0F:CA00; btlgfx/ppu.asm LoadMonsterGfx)

| Byte | Bits | Meaning |
|---|---|---|
| 0 | 7 | boss: bits 0-5 = BossGfxProp index |
| 0 | 6 | enemy character (battle character graphics, 2x3, character palette) |
| 0 | 0-5 | normal: MonsterGfxSize index |
| 1 | | MonsterPal index (normal monsters) |
| 2-3 | word bits 0-11 | graphics offset in 8-byte units: address = n x 8 + $8000 |
| 3 | 4-6 | bank $09 + n (banks $09-$10 only) |
| 3 | 7 | 1 = 3bpp (24 bytes per tile), 0 = 4bpp |

ff4u: ids $100+ come from MonsterGfxProp9 through GfxPropBuf (GFXBUF);
graphics in other banks need the bank decode (ppu.asm, `adc #^MonsterGfx1`)
widened.

## Data

- MonsterGfx1-5: $09:8000, $0A:8000, $0B:8000, $0C:8000, $0D:8818 (the
  last inside the summon_gfx segment). No room to add there.
- 3bpp tile: 16 bytes of 2bpp planes 0/1 (interleaved per row), then 8
  bytes of plane 2; the loader writes plane 3 as 0 (colours 0-7).
- Normal monster: w x h tiles row-major, no deduplication or flips.
- MonsterPal: 240 x 8 colours (16 bytes), $1C:EE00, no free space after
  it; LoadMonsterPal copies two consecutive entries (16 colours) into the
  type slot's BG palette (slots 0-2 -> CGRAM palettes 3-5). Colour 0 clear.
- MonsterGfxSize: 43 x (width, height) in tiles, $0D:FF5E (followed by
  FlyingOffsetTbl): 0 2x2, 1 4x4, 2 4x6, 3 6x4, 4 6x6, 5 6x8, 6 8x6,
  7 8x8, 8 6x12, 9 12x6 (normal monsters use 0-9; 10+ bosses).

## VRAM molds (BattleProp +0 bits 0-2)

Per type slot: a VRAM region of 128 or 256 tiles (mold 0: one type, 256;
1: two types, 256 + 256; 2: three types, 128 each; 3-5: mixes). Normal
monsters' size is not checked against the region (the largest vanilla
one is 72 tiles).

## Bosses

BossGfxProp (64 x 5, $0F:CE00): +0 position $XY (overrides the
formation's), +1 bit 7 clear buffer, bit 6 tile bit 8, bits 0-5 size
index, +2 MonsterPal index, +3 bits 4-5 palette slot, +4 tilemap index
(BossTilemapPtrs, 57 tilemaps at $0E:CF00). Tilemap bytes fill w x h
row-major: $00-$FD tile offset (deduplicated tile set), $FF one blank,
$FE n blanks. The tile set is 127 or 255 tiles (BossTileCountTbl).

## Placement

- BattleProp +5: MonsterPos set (256 x 8 bytes, one per monster slot in
  slot order, $XY: top-left tile at column X + 2, row Y; $FF unused).
- BattleProp +6: flags (bit 6 flying, bit 4 enemy characters).
- BattleProp +7: MonsterCursor set (91 x 16 bytes: per slot, up/down and
  left/right target slots; $F = fall back to the sorted order).
- The target cursor is drawn 8 px left of the sprite, centred on its height.
