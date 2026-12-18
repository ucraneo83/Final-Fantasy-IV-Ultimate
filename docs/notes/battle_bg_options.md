# GBA battle backgrounds on the SNES: what limits them and what to do (2026-12-15)

The battle backgrounds are the GBA's painted ones (user, 2026-12-15: the
GBA's, not the PSP's). They are imported in a reduced form (G4 / G4b,
docs/gba_graphics_plan.md, docs/notes/battle_gfx.md). This note measures
where the reduction loses quality and orders the options. The method
applies to FF5 Ultimate as well (same PPU budget questions).

## Measured (tools/dev/bbg_experiment.py, tools/dev/bbg_free_tiles.py)

Error = RMS of the brightness-weighted RGB difference to the GBA picture
(0-255 scale), mean over the 22 backgrounds. Each GBA picture is 32 x 16
cells with 452-512 *different* tiles (painted, almost nothing repeats) and
96 colours (6 palettes of 16).

| What is limited | Error |
|---|---|
| tiles only: 160 / 288 / 416 (all 96 colours kept) | 21.0 / 13.6 / 6.5 |
| colours only: 2 palettes of 15 (all 512 tiles kept) | 11.4 |
| colours only: 3 / 4 / 6 palettes | 9.6 / 9.2 / 8.2 (see note) |
| colours only: 2 palettes per band, 3 / 4 bands | 8.9 / 8.4 |
| **now**: 2 palettes with 160 / 288 / 416 tiles | 23.0 / 17.3 / 13.0 |
| 4 palettes with 288 tiles | 16.2 |

Note: 6 palettes should give 0 (it is what the GBA has); the 8.2 shows the
palette fitting itself (k-means on pixels from random starts) is weak. The
colour numbers are upper bounds.

How many tiles a battle could give the background: the monsters own tiles
`$000-$1FF` but a type only uses width x height tiles of its slot. Over
the 318 ordinary formations of the base game the monsters use 108 tiles on
average, so with the background's own 160:

| Background tiles available | Formations |
|---|---|
| all 512 | 73% |
| at least 416 | 88% |
| at least 288 | 96% |

Now the tier is chosen by the highest monster tile of the mold, which gives
most random battles 160 or 288.

## Conclusions

1. **The tile cap is the main loss**, not the colours: at 160 tiles the
   error is 23 and tiles alone account for 21. More palettes at the same
   tile count buy almost nothing (17.3 -> 16.2).
2. **Most battles can have the whole picture**: the free tiles exist, the
   loader does not use them.
3. Only once a battle has 416-512 tiles do colours become the limit (11.4
   with two palettes), and there the fitting can be improved before any
   new PPU trick.

## Done (W3b, 2026-12-15): options 1 and 2, and the rows

- **The picture is resampled to 18 rows.** The GBA picture has 128 lines
  and the SNES battle area about 140. Rows 16-17 used to repeat rows 14-15,
  which left a visible seam (user, 2026-12-15). Now the picture is
  resampled to 144 lines with a box filter: it averages neighbouring lines
  and adds no new colours. Lanczos ringing cost bg 9 5 points of colour
  error.
- **Palettes come from the GBA rows** (tools/gba_battle_bg2.py). The six
  GBA palette rows are split between SNES palettes 1 and 2, trying every
  split. Each side is fitted by weighted k-means on its unique colours,
  snapped to the 5-bit grid, and each tile then goes to its better palette.
- **One progressive tile set per background**, by greedy elimination. The
  tile whose cells lose least by moving to another surviving tile is
  removed, and that move (the tile and the flip) becomes its parent. The
  loader (ex/battle_bg9.asm) loads N = 160 + the free monster tiles, up to
  the background's count. Map entries whose tile is N or later follow
  their parents, so every N gives exactly the elimination's state. The
  longest chain is 66.
- **Free tiles are exact.** NoteTiles9 marks each type's (base, count) in a
  512-bit map, and FreeRuns turns the rest into up to 8 runs. Mold 0 with
  several types still falls back to 160.
- **ROM:** tiles are stored in chunks of 128 (4 KB) anywhere with room:
  ex_bbg0-11, plus free room in banks A9, A4, A3 and BF (ex_bbg12-15).
  That is 505-576 tiles a background, about 420 KB in all.

Measured with the 16-row picture (tools/dev/bbg_progressive.py, mean over
22):

| Tiles | 160 | 288 | 416 | all |
|---|---|---|---|---|
| before | 26.5 | 19.5 | 14.1 | - |
| W3b | 24.5 | 16.9 | 10.5 | 8.2 |

With 18 rows there are more cells for the same tiles: 576 is the full
picture, and most battles load 534-576 (formation 0: 576, Asura: 417).

2026-12-18 (play-test: the airship deck's rail looked blocky, dark
squares under it): the palette fit kept only the best split of the GBA
rows and refined it 3 times, so one palette could be spent on a plain area
(GBA 15: the lower deck) while the other drew sky, rail and deck top. Now
the best 6 splits are refined until the cells stay (tools/gba_battle_bg2.py
`palettes`): colours-only error 8.49 -> 8.03 (mean of the 22, none worse;
GBA 15 10.47 -> 9.76). test/v3/bbg_deck.py checks the deck's sky-and-rail
band on screen (rms 17.6 -> 16.1).

Left: option 5 (LZSS), which would give back about 150 KB. Options 3 and
4 only if banding is reported in play.

## Options, in order

| # | Change | Gain | Cost / risk |
|---|---|---|---|
| 1 | **Exact free tiles + a progressive tile set.** At load, note each monster type's (base, count) (NoteTiles9 already sees them), build the list of unused tiles in `$000-$1FF`, and give the background 160 + that many. Store each background as its 512 tiles in importance order with a parent table (tile j falls back to an earlier tile, with a flip) and one map: for any budget N a cell's tile is followed up the parents until it is below N. | error 23 / 17 -> about 11-13 in 9 of 10 battles | loader rewrite (ex/battle_bg9.asm), encoder: an ordering instead of three tiers; the tiles are no longer contiguous in VRAM (the map is written through the slot list). ROM per background about the same as now (17 KB), less with LZSS |
| 2 | **Fit the palettes from the GBA's own rows**: each tile already belongs to one of 6 GBA palettes; merge those six into the SNES palettes (which rows share, which colours merge) instead of clustering pixels | part of 11.4 -> toward 8 | encoder only |
| 3 | **Borrow free monster palettes** as the tiles are borrowed: a formation with one or two monster types leaves BG palettes 4-5 unused; lone bosses could have 4 background palettes | 11.4 -> about 9 where it applies | the darken / teleport / flash effects walk palettes 1-2 (and 1-6): they must cover the borrowed rows |
| 4 | **A sliding palette by HDMA**: the pictures are layered top to bottom (sky, horizon, ground). Two free HDMA channels (3 and 6; 0-2 are the BG scrolls, 7 colour math, 4-5 general DMA) can rewrite one colour a scanline, so each tile row can replace up to 8 of the 30 colours for the rows below it | toward the 4-band figure (8.4) and below, on every battle | the same effects must scale the HDMA table or switch it off while they run; timing to verify on hardware-accurate emulation |
| 5 | LZSS-pack the background data (22 x 17 KB = 374 KB of ROM now, raw) | about 150 KB of ROM back | the unpacker exists (Unpack9); load time to check |

Option 1 first: it is where the error is. Then 2 (free), then 5 (ROM), then
3 or 4 if the top tier still shows banding.

## For FF5 Ultimate (and any SNES port of GBA backgrounds)

- Measure before choosing: split the loss into "tiles only" and "colours
  only" against the source picture. Here the intuition (colours) was wrong.
- Painted GBA backgrounds do not repeat tiles: plan for the full 32 x 16
  (or the game's size) tile count, and find the tiles in VRAM the battle
  leaves unused rather than cutting the picture to a fixed budget.
- Nested or progressive tile sets let one stored picture serve every
  budget; choose the budget at load from what the monsters really use.
- Match tiles with their flips, weight differences by brightness, and start
  palettes from the source's own palette rows.
- Any effect that fades or flashes the background's palettes limits tricks
  like borrowed palettes and HDMA colour writes: list those effects first
  (docs/notes/battle_gfx.md has FF4's).
