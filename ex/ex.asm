; +----------------------------------------------------------------------------+
; |                                                                            |
; |                          FINAL FANTASY IV ULTIMATE                         |
; |                                                                            |
; +----------------------------------------------------------------------------+
; | file: ex/ex.asm                                                            |
; |                                                                            |
; | description: code and data added by FF4 Ultimate (banks $A0-$FF)          |
; |                                                                            |
; | The GBA data is made at build time from the user's FF4 Advance ROM        |
; | (tools/gba_font.py -> build/gba); none of it is in the repository.         |
; +----------------------------------------------------------------------------+

.include "const.inc"

; ------------------------------------------------------------------------------

; GBA fonts: glyph codes are the GBA text codes ($000-$154)
; .wid: advance width of each glyph (pixels)
; .gly: <height> rows of two words (plane 0, plane 1), bit 15 = leftmost pixel

.segment "ex_font"

FontDlgWidth:
        .incbin "../build/gba/font_dlg.wid"
FontThinWidth:
        .incbin "../build/gba/font_thin.wid"
FontBoldWidth:
        .incbin "../build/gba/font_bold.wid"

        .align  $0100
FontDlgGfx:
        .incbin "../build/gba/font_dlg.gly"

; the 8-pixel fonts fill most of the next bank
.segment "ex_font2"

FontThinGfx:
        .incbin "../build/gba/font_thin.gly"
FontBoldGfx:
        .incbin "../build/gba/font_bold.gly"

.export FontDlgWidth, FontThinWidth, FontBoldWidth
.export FontDlgGfx, FontThinGfx, FontBoldGfx

; ------------------------------------------------------------------------------

; ------------------------------------------------------------------------------

; dialogue VWF (docs/dialogue_vwf_plan.md)
;
; The dialogue window shows BG3's right screen ($2C00) with BG3 tiles at
; $6000: tile ids $000-$0FF are a copy of the font, $100-$2BF the VWF tiles.
; The right screen is a ring of 4 page slots (8 tile rows each, as in the
; original); a slot has 4 lines of 2 tile rows, 28 tiles wide (columns 2-29,
; 224 px). Slots 0/2 use the first 224 VWF tiles, slots 1/3 the second
; 224, so the page that scrolls out keeps its tiles while the next is drawn.
; Tile of (half h, line l, row k, column c) = $100 + h*224 + l*56 + k*28 + c.

VWF_TILE0 = $0100
VWF_COLS = 28
VWF_HALF = 4 * 2 * VWF_COLS

.segment "ex_vwf"

; bg3 right screen, 32x32 (2 KB): frame sides from the font (tiles $19,
; $1A), everything else a VWF tile, priority set
DlgVwfMap:
.repeat 32, row
        .word   $2000, $2019
    .repeat VWF_COLS, col
        .word   $2000 | (VWF_TILE0 + ((row / 8) .mod 2) * VWF_HALF + ((row .mod 8) / 2) * (2 * VWF_COLS) + (row .mod 2) * VWF_COLS + col)
    .endrepeat
        .word   $201a, $2000
.endrepeat

; D2 test pattern for the 448 VWF tiles, on the window background (colour 1):
; white stripes (colour 3) in the first half, grey (colour 2) in the second;
; the direction alternates by line
VwfTestGfx:
.repeat 2 * VWF_HALF, tile
    .repeat 8, line
        vwf_down .set (((tile .mod VWF_HALF) / (2 * VWF_COLS)) .mod 2) = 0
        vwf_mask .set vwf_down * ($80 >> ((line + tile) .mod 8)) + (1 - vwf_down) * ($01 << ((line + tile) .mod 8))
        .byte   $ff ^ (((tile / VWF_HALF) = 1) * vwf_mask)
        .byte   vwf_mask
    .endrepeat
.endrepeat

.export DlgVwfMap, VwfTestGfx

; ------------------------------------------------------------------------------
