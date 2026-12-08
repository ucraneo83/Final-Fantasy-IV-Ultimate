# FF4 (J 1.1) survey: battle text and field small windows (P1 V1, 2026-12-08)

## Battle: one text engine
- `DrawText` (btlgfx/menu.asm ~2557): params $EF50 text ptr, $EF52 row-0
  buffer, $EF54 width (cells), $EF55 tile flags. Two tile rows per line
  (dakuten row above, kana row = row 0 + 2*width). Codes < $42 split via
  `DakutenTbl`; >= $42 are tiles (row 0 gets $FF).
- Escapes ($01-$0E, `TextCmdTbl`): 01 newline; 02/04 character name (RAM
  $1500+n*6, 6 cells); 03 raw tile; 05 n spaces; 06 variable ($80/$81 numbers
  at $359A/$359D, $82 char name, $83 item name (8), $84 magic (icon+5) or
  attack (8), $85 status); 07-0B party slot vars (name, HP, MP); 0C monster
  name (8, `MonsterName+id*8`); 0D monster count; 0E tile flags (palette
  $00/$04/$08, priority $20).
- Text routines (all build a string at $7E:74FD and call DrawText):
  commands `DrawCmdName` (5 cells, `BattleCmdName`), monster list
  `DrawMonsterNames` (8 + count), character names `UpdateCharNames` (6), HP
  `DrawHPText`, MP `DrawMPText` (BG2), inventory `DrawInventoryItemText`
  (icon+8, ':', qty), equipped items, spell lists `DrawMagicListName`
  (icon+5), status names `DrawStatusText` (8, direct to tilemap),
  `DrawPauseText`, battle message `ShowMsg_03` / battle dialogue
  `GfxScriptCmd_f1/f2` (1 line, <= 24 cells, window $DAE6 -> VRAM $78E0),
  attack name `DrawAttackNameWindow` (<= 8).
- Buffers: text buffers -> window tilemap buffers (`MenuTextUpdateTbl`) ->
  VRAM by the NMI (`TfrMenuTilesUpdate`: one entry/frame up to $4C0 bytes,
  message window one $40-byte row/frame). Word = tile + `vhopppcc`.
- VRAM (mode 1): sprites $0000-$1FFF; BG1/2 tiles $2000-$3FFF (monsters);
  battle bg $4010-; BG2 menu tiles $4DB0-$4FFF; **BG3 font $5000-$57FF**;
  BG2 map $5800; BG1 map $6000; BG3 map $7000-$7FFF. **BG3 tile ids cannot
  exceed $FF** (id $100 = $5800 = BG2 map): battle VWF must reuse kana ids.
  Unreferenced: $4530-$47FF, $4900-$4DAF.
- HDMA shows each 16 px menu line in 12 scanlines (row 0 px 3-7 + row 1
  px 0-6); the message window shows 13 px of text.
- Font ids (WindowGfx): $00 blank, $0B-$12 battle borders, $14 cursor,
  $16-$1D field borders, $21-$41 icons, $42-$75 A-Z a-z, $76-$78 small m/h/p,
  $79-$7F 『』をっゃゅょ, $80-$89 digits, $8A-$B6 hiragana, $B7-$BF small
  katakana, $C0 dakuten, $C2-$C9 ー‥！？％／：」, $CA-$F6 katakana, $F7-$FE
  window parts, $FF blank. Free for English: $7B-$7F, $8A-$C1, $CA-$F6.

## Field small windows
- Map title: `LoadMapTitle`/`TfrMapTitle` (window.asm), 12 cells centred,
  left screen rows 2-5 cols 8-23, BG3 tiles at $2000 (no IRQ).
- Yes/No: `ShowYesNoWindow`, rows 4-9 cols 2-9, text in field_data.asm;
  under the dialogue window (tiles $2000).
- Gil: `OpenGilWindow`, rows 4-7 cols 18-29, digits at $28D3.
- Item select: `ShowItemWindow`/`UpdateItemText`/`TfrItemWindow`: right
  screen $2C00 ring, cols 4-27, tile bytes only (VMAINC 0); own IRQ (no
  BG34NBA switch). It sets $EB, so in ff4u `TfrDlgWindow` must not send
  `DlgVwfMap` while the item window ($DA) is open.
- Field NMI order (sub-map): sprites, pal, BG1 map, chest/door, map title,
  hide title, hide dlg, TfrDlgWindow, IRQ init, TfrDlgText, TfrItemWindow.
