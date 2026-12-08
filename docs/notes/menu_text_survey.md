# FF4 (J 1.1) menu module: text and VRAM survey (P1 V1, 2026-12-08)

## Text format and routines
- Every string is 2 tile rows: mark (dakuten) row at `pos`, main row at
  `pos+$40` (`GetDakuten` menu.asm:~2553: codes $0F-$41 split via
  `DakutenTbl` into kana + $C0/$C1 mark; codes >= $42 are tiles, mark $FF).
- `DrawTextString` (covers DrawMenuText, DrawText, DrawPosText,
  DrawWindowText): low bytes only, `$7E0000+x` / `$7E0040+x`.
- Own name routines (separate hooks needed): `DrawCharName` (RAM
  $1500+idx*6, 6 cells), `DrawClassName` (6, writes attributes),
  `DrawItemName`/`DrawEquipItemName` (icon + 8, attributes $DB/$34),
  `DrawMagicName` (magic.asm, icon + 5, attributes), `DrawNameLetters` /
  `DrawNameInput` (name.asm), `CopyText` (one raw row: time label, MP
  needed, battle speed digits, "EXPEND"). Numbers: DrawNum2/4/7, DrawHPMP,
  DrawTime (raw digit tiles $80+n).
- Screens: item list (item.asm `DrawInventoryList`, BG1, 48 slots in 2
  columns, scrolls), item description (`DrawItemDesc`, BG2, `ItemDesc`
  items $CE-$E6), spell lists (magic.asm, BG1, 8x3), equip (BG2), status
  (BG1, 19 labels), shop (BG4 + BG2), naming (BG4), save/load (BG2..),
  config (BG1/BG2), fat chocobo (BG3 + a 64-line virtual list), Namingway.

## Buffers and VRAM
- WRAM bank $7E: BG2 $A600, BG1 $B600, BG4 $C600, BG3 $D600 ($1000 each,
  32x64), palette $A000; field font saved at $7EE600 (SaveDlgGfx) and
  restored on exit; menu DP $0100, variables $1A00-$1BFF.
- Mode 0, four 2bpp BGs, **one character base $2000** (font, 256 tiles at
  $2000-$27FF); tilemaps BG1 $6000, BG2 $6800, BG3 $7000, BG4 $7800 (all of
  $6000-$7FFF). Sprites: base $4000 (cursors, portraits $4200-$46FF,
  characters $4800-$56FF). Free while the menu runs: $5700-$5FFF; also
  $0000-$1FFF and $2800-$3FFF, but those hold field data that
  `FadeInMenu` does not reload (save/restore needed to use them).
- **ff4u: the menu tilemaps overwrite the field's VWF area $6000-$7FFF**:
  the field must re-upload the font copy and the VWF tiles after the menu.
- Word: `vhopppcc tttttttt`; tile ids 256-1023 possible (bits 0-1), at
  $2800-$3FFF. Writers of the whole attribute byte (would clear bits 0-1):
  DrawWindow, SetTextColor, DrawClassName, DrawItemName, DrawMagicName,
  DrawStatusIcons, DrawItemSlot, the clears.

## Transfers
- No menu NMI: NMITIMEN $01; `WaitVblank` polls RDNMI, then the caller
  DMAs (OAM 544, BG map 4096, palette 512): ~5.0-5.2 KB per frame in the
  heaviest loops, so ~0.4-0.8 KB spare (25-50 tiles) unless the map DMAs
  shrink to the visible rows (rows 0-27 = $700 bytes) or tiles go in forced
  blank.

## Font ids (as battle_text_survey.md)
Free for English: $7B-$7F, $8A-$B8, $BA-$BF, $C0-$C1, $CA-$F6 (~105 tiles);
the 52 Latin tiles too if every Latin label goes through the VWF. Keep
$00-$41 (icons, frames, ticks), $80-$89 digits, $C2-$C9 punctuation,
$F7-$FF window frame.

## Pool options for a menu VWF
(a) tile ids 256-767 at $2800-$37FF with VRAM save/restore and the
attribute writers fixed; (b) smaller tilemaps for non-scrolling BGs with a
pool under another character base; (c) per-screen caching in the ~105 kana
tiles (too few for the 48-item inventory without per-visible-row reuse).
