# GBA graphics assets (P4G step G0, 2026-12-08)

Offsets are file offsets in the USA ROM. Tables: map_gba_snes.csv (GBA map
-> SNES layout and maps, offset: GBA cell (x, y) = SNES (x + dx, y + dy),
confidence), gba_metatiles.csv ((A,B) pairs per GBA map).

| Asset | GBA | Format | SNES counterpart | Notes |
|---|---|---|---|---|
| World maps | 0x0F2560, 5 records x 0x54 | two affine layers (A overlay +0x14/+0xC/bank +0, B terrain +0x18/+0x10/bank +4), LZ77 8bpp tiles, 128-colour palette, raw byte tilemaps, size at +0x34; big sprites +0x1C (Babil, crystal palace), sky +0x28 | OverworldTilemap / Underground / Moon, WorldTileset, WorldBGGfx, WorldPal, WorldTileProp | overworld 161 metatiles / 284 tiles (> mode 7's 256); underground and moon fit; offsets overworld (5,-13), underground (10,6), moon (-6,12) mod 64; GBA passability not found |
| Battle backgrounds | tiles 0x0F6EB8, palettes 0x0F6F14, maps 0x0F6F70 (22 each) | LZ77 512 4bpp tiles, 96 colours, 32x16 tilemap | 17 + 6 alt palettes, 3bpp, 40 tiles on BG1 | battle VRAM/palette layout must be redesigned; id mapping visual only |
| Battle characters | 0x0F7B18, 20 sets x 16 pointers | 15 LZ77 frames, palette at +60 | BattleCharGfx, BattleCharPal | art identical to the SNES; import palettes and the new frames 13-14 |
| Field sprites, NPCs | 0x0D6CB8, 271 entries (palette resource, tiles/frame) | uncompressed 4bpp 16x16 frames, 10-14 frames | MapSpriteGfx (3bpp, 8 frames), MapSpritePal | 15 colours vs 7: sprite palettes must become 4bpp |
| Vehicles | resource 0x71A (sheet of 193 4bpp tiles), palette 0x719 | | VehicleGfx, WorldSpriteGfx | sprite layouts not decoded |
| Portraits | 0x0F2D48, 15 blocks x 0x60 | 12 LZ77 32x32 4bpp images (normal, stone, ..., toad/pig/mini) + palettes | PortraitGfx (3bpp) | menu already writes 4bpp: straight import |
| Menu graphics | 0x3CA6E4 (window pieces), 0x2E26A8 (gradient), 0x2E34EC (icons), 0x1E7E20 (battle digits) | partly decoded | WindowGfx, WindowPal | GBA windows are a gradient layer: a redesign |

Map table: 304 high, 12 medium, 27 low confidence (low: mountains, where
GBA layer B matches SNES BG1 and layer A the BG2 layout). Typical offsets:
interiors (-1,-1), caves (0,0). Many SNES maps share one layout (shops,
inns): pick by name in G2.

Metatiles: median 49 per map; 15 maps over 256 merged pairs (mountains,
Cave of Summons, a few new maps), but each layer alone has at most 74:
drawing layer B on BG1 and layer A on BG2 (both streamed) would keep every
map under 256 without merging.
