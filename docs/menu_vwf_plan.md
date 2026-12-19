# P1: menus, battle and field labels in the GBA font (plan)

Goal: every name and label outside the dialogue window drawn proportionally in
the GBA 8-pixel font (`build/gba/font_thin.*`) with the full FF4 Advance
names: field menus, battle, map titles, the small field windows (yes/no,
item select, gil). This is also the base of the GBA menu look (P5).

## Why proportional from the start (2026-12-08)

FF4's name fields are narrow: items an icon + 8 cells, spells an icon + 5,
monsters and monster attacks 8, commands 5, classes 6. In fixed 8-pixel cells
206 of 256 GBA item names, 134 of 224 monster names, 62 attacks and 28
spells would need abbreviations. Drawn proportionally in the thin GBA font
(about 5 px a character) every real GBA name fits its field's pixel width
(Mind Flayer 42 px in a 40 px spell field and Magnetic Radiation 67 px in 64
are the only two over; they get a short form). So FF3 Ultimate's two stages
(short names first, VWF later) collapse into one here.

## Names (GBA string index = base + SNES id, checked against the Japanese)

| Table | SNES | GBA |
|---|---|---|
| items | 256, icon + 8 | 3997 + id |
| spells | 72, icon + 5 | 4853 + id |
| monster attacks | 184 (116 real), 8 | 4925 + id |
| monsters | 224, 8 | 4395 + id |
| commands | 32, 5 | 4352-4392, by meaning (GBA order differs) |
| classes | 14, 6 | 3227-3240, by meaning (GBA character order) |
| statuses | 32 (19 used) | 4763-4780, by meaning |
| characters | 14, 6 | 244-256 (GBA order), Golbez/Anna by name |
| map titles | 121 | to align (GBA 1700-1796, 2390-2560) |
| battle messages / dialogue | 59 / 186 | to align (as the field dialogue) |
| item descriptions | 48 | GBA item descriptions |
| menu labels | `include/menu_text_jp.json` | GBA menu strings, by meaning |

## V1 result (2026-12-08): docs/notes/menu_text_survey.md, battle_text_survey.md

- Menu: no NMI (the loops DMA after polling vblank, ~5 KB/frame already);
  four 2bpp BGs share one character base $2000 (font = 256 tiles); every
  string is 2 rows (mark row + main row); `DrawTextString` covers the
  positioned strings, and the name routines (DrawCharName, DrawClassName,
  DrawItemName, DrawMagicName, naming screen, CopyText) need their own
  hooks. English frees ~105 kana tile ids; the 48-item list needs more, so
  the pool is tile ids 256-767 at VRAM $2800-$37FF, saved and restored
  around the menu (field data there), with the attribute writers keeping
  tile bits 8-9.
- Battle: one routine (`DrawText`, btlgfx) with variable codes for names;
  BG3 ids cannot pass $FF (font at $5000, BG2 map at $5800), so battle text
  reuses the kana ids ($7B-$7F, $8A-$C1, $CA-$F6) per window; lines show 12
  (lists) or 13 (messages) pixels.
- Field small windows draw directly to the BG3 map at $2800/$2C00 with the
  font at $2000 (title, yes/no, gil, item list).
- Fixed on the way: the item list window no longer gets the dialogue
  tilemap; the field re-sends its dialogue tiles after the menu (the menu's
  tilemaps use $6000-$7FFF).

## Design (from V1)

As FF3 Ultimate's `src/menu/vwf.asm`: the routine that draws positioned and
null-terminated strings (`DrawTextString`, `DrawPosText` in menu.asm; the
battle text routines in btlgfx) draws each string proportionally into its
own run of tiles from a pool of BG tiles that English does not need (the kana
tiles), writes those tile ids where the 8x8 characters went, and caches runs
per screen cell so redrawn screens send no tiles. Names keep their SNES
fields (an English short form, auto-truncated) for the engine, and the VWF
draws the full GBA name by id from a long-name table. Digits, icons and
gauges keep the 8x8 font (its Latin glyphs replaced by the GBA ones).

## V2 result (2026-12-08)

- `tools/gba_names.py`: names in English in the SNES fields (shortened),
  the full GBA names by id (`build/u/long_names.asm`), GBA glyphs on the
  8x8 font's Latin tiles; the ff4u build includes them (status names moved
  to bank $B5).
- `tools/text_map.json` (committed, reviewed by reading): battle messages
  0-58 = GBA 452-510 and battle dialogue 0-185 = GBA 266-451 (one to one),
  map titles and the 48 item descriptions (GBA index or our own English),
  menu labels (GBA index, or our wording where it is not the GBA's verbatim;
  cells = the Japanese width). The long texts are drawn by the VWF steps
  (V3-V6) from GBA-coded tables, not squeezed into the SNES fields.

## V3/V4 result (2026-12-08)

- `ex/menu_vwf.asm` (bank $B6): `DrawTextString` goes to `MenuVwfStr`.
  Strings are cut into pieces at double spaces; each piece is drawn in the
  GBA thin font into its own run of tiles and the run's tile ids go where
  the 8x8 characters were. Codes: `$00` end, `$01` newline + position,
  `$02 n` fit (cells the text may use: the Japanese width), `$03 n` label n
  (bank $B6), `$04 lo hi` a GBA glyph, `$05 n` tab (on at cell n), `$FF`
  space; digits and codes without a GBA glyph stay 8x8 tiles (numbers line
  up in columns).
- Pool: tile ids 256-767 (VRAM $2800-$37FF; $3000-$37FF saved and restored
  around the menu, $2800-$2FFF cleared on exit), 16 blocks of 32 tiles that
  a BG takes when it needs them and frees when its buffer is cleared. A
  cache per screen cell reuses runs. Tiles are staged in bank $7F and sent
  at the start of `TfrVRAM` (all with the screen off, else 512 bytes per
  vblank, waiting further vblanks if needed, so a tilemap never shows tiles
  that are not there yet).
- Labels (`build/u/menu_labels.asm`) live in bank $B6; bank $01 keeps a
  2-byte reference (`$03 n`) each, which frees ~600 bytes there. Shop
  names and handedness are 4-byte table entries; the naming grid stays raw.
- Names: `MenuVwfIconName` (items, spells: icon + full GBA name, the
  cell attributes first), `MenuVwfName` (by table and id),
  `MenuVwfCharName` (the 6 bytes in RAM); `CopyText` and the Lv/HP/MP labels
  use a one-row mode. Writers of whole attribute bytes (SetTextColor, the
  greyed Save, the magic type colours) keep tile bits 8-9.
- The naming screen uses the English layout (one alphabet, upper and lower
  case). `tools/label_fit.py` lists labels wider than their cells (only the
  unused Katakana label is left).
- Tested by screenshots (snes9x): main menu, items (48), magic, equip,
  status, config, save (overwrite, saved), load, shop (buy, quantity, not
  enough gil), Namingway, naming, Fat Chocobo. Not seen yet: the treasure
  exchange menu (after a battle or a chest with a full inventory).

## V5 design (battle, 2026-12-08)

- No free VRAM in battle (BG3 font $5000-$57FF, maps up to $7EFF); BG3 ids
  stop at $FF. The pool is the font ids English does not use: $7B-$7F,
  $8A-$C1, $CA-$F6 (106 tiles). A run need not be contiguous (each cell
  gets its own id), so tiles are allocated one by one; each id records the
  buffer cell that owns it, and when none is free, ids whose owner cell no
  longer holds them are reclaimed.
- `DrawText` (btlgfx) runs as before; afterwards a pass re-typesets the
  cells it wrote: runs of cells with GBA glyphs become pieces drawn in the
  GBA thin font (mark row blanked). The name escapes (item `06 83`, magic or
  attack `06 84`, monster `0C`) and the command names record spans, so the
  pass draws the full GBA name (`build/u/long_names.asm`) over those cells.
- Tiles go to VRAM in the battle NMI, before the window tilemaps.
- Lists (inventory 51 rows, spell lists, equipment) are whole tilemaps
  filled at battle start and scrolled: far more than 106 tiles. V5a keeps
  them in 8x8 short names; V5b draws only their visible rows (own sub-pool,
  redrawn on scroll).
- Battle messages and battle dialogue: the message window (24 cells, one
  line) draws the GBA text by index (text_map: messages 0-58 = GBA 452-510,
  dialogue 0-185 = GBA 266-451).

## V5 result (2026-12-08)

- `ex/btl_vwf.asm`: after the battle's `DrawText` (and at each newline),
  `BtlVwfPost` re-typesets the cells in the GBA thin font. Tile ids: BG3
  $300-$3FF (VRAM $6800-$6FFF, cleared at battle start and never used by the
  battle; to re-check in summon and boss battles in P7) and the 106 kana ids;
  each id belongs to the buffer cell it was written to and is reused once
  that cell no longer holds it. Tiles and tilemap rows go in the battle NMI
  (its own scratch: the main thread's must not be shared).
- Full GBA names through spans recorded by the escapes and builders:
  monsters, commands, items, spells, monster attacks, statuses, and the
  attack name window (`BtlNamePrep`). Battle messages and dialogue are the
  GBA texts (`build/u/battle_text.asm`, variables for numbers, names,
  items, spells), drawn proportionally into the 24-cell message window.
- Lists: the inventory draws the rows around the visible five and follows
  the scrolling (rows that leave get their 8x8 text back); spell lists and
  the equipped hands draw whole. A per-slot cache keeps names across the
  battle's periodic list refresh, valid only while every id still belongs
  to its cell.
- English BG2 labels (Need MP, Parry, Change, hands) from the US layout.
- Tested in a battle: commands, monster and character names, item list
  (scrolling both ways), spell lists, equipped items, attack name window,
  victory messages. Not seen yet: battle dialogue (scripted battles), the
  status window names. Left for the graphics step: the "Miss" damage sprite
  is still the Japanese one.

## V6 result (2026-12-08)

- `ex/fld_vwf.asm`: map titles (text_map: GBA or our English) drawn
  proportionally on the field font's unused kana tiles ($8A-$9F) and
  centred in the US-style 22-cell window; the item select window (US
  layout) draws the page's 8 full GBA names on kana tiles ($8A-$C1,
  $CA-$E7), sent with the window. Yes, No and Gil are drawn in the GBA font
  at build time on tiles $E8-$ED (tools/gba_names.py).
- Item descriptions (menu, items $CE-$E6) are the GBA texts
  (`build/u/item_desc.asm`, our short wording for Remedy, Tent/Cottage and
  the Magazine, which do not fit 17 cells), drawn by the menu VWF.
- The dialogue VWF now prints the inn's price (GBA code {181}).
- Tested: map title (Baron 1F), the inn's Yes/No and Gil windows, the item
  select window (scrolling), item descriptions.

## Steps (suggested model · effort)

| Step | Work | Test | Model |
|---|---|---|---|
| V1 ✓ | Survey: every menu/battle/field routine that writes text tiles; BG3 (and BG1) tile and VRAM layout of each module; free tile ranges for a pool | a list of routines and a tile map per module | Opus · high |
| V2 ✓ | Name and label data: tools/gba_names.py (tables above, short forms, long names, GBA 8x8 glyphs into the font) into build/u | every table built; Japanese vs English spot check | Sonnet · high |
| V3 ✓ | Menu VWF (pool, cache, NMI queue) hooked into the string routines | main menu, item list, magic list in English | Opus · high |
| V4 ✓ | Every menu screen: items, magic, equip, status, order, config, save/load, shops, naming (English alphabet) | screenshots of each screen | Opus · high |
| V5 ✓ | Battle: commands, monster list, names, messages and battle dialogue | a battle with each window | Opus · high |
| V6 ✓ | Field: map titles, yes/no, item select, gil windows | screenshots | Sonnet · high |

## Advance's Config screen (W3, 2026-12-18)

menu/config9.asm (in place of ConfigMenuSelect; the SNES screens, the
button mapping and multi-controller menus are left out of the ULTIMATE
build): Advance's rows and labels (GBA text 2738-2796 by index,
tools/text_map.json CFG9_*; a help text's lines by "line"), the value in
use white (palette 0) and the others grey (palette 1: attribute bits 2-4
only, the VWF tiles' bits 0-1 kept), help per row at the bottom. Window
Color shows Advance's levels 0-7 (component = round(level * 31 / 7), the
nearest level shown for an SNES colour); A opens Advance's Window Color
window (R, G, B with bars: sprites, tiles drawn for the port at OBJ
$170-$175, OBJ palette 7 kept and put back; A keeps, B restores). Scratch
is $7E:1B52-1B57, not the menu's direct page $42-$45: UpdateCtrl takes
$43-$44 as a 16-bit button-map index, so a value left in $44 scrambled
the buttons. B Button Dsh. is ex/dash9.asm's DASH9_CFG.
Test: test/v3/config_menu.py.
