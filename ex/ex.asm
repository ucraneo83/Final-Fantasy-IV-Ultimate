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
