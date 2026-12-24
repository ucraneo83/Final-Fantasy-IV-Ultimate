; +----------------------------------------------------------------------------+
; |                                                                            |
; |                          FINAL FANTASY IV ULTIMATE                         |
; |                                                                            |
; +----------------------------------------------------------------------------+
; | file: ex/fld_vwf.asm                                                       |
; |                                                                            |
; | description: field windows in the GBA 8-pixel font (P1 V6)                |
; +----------------------------------------------------------------------------+

; The field's small windows use BG3 with the 8x8 font at vram $2000; the
; kana tiles English does not use ($8a-$c1, $ca-$f6) take the proportional
; text: map title $8a-$9f.

FLD_TITLE_TILE  = $8a
FLD_TITLE_CELLS = 22
fld_n           = $ca80                 ; bank $7f: tiles of the map title

; ------------------------------------------------------------------------------

; [ load map title ] (in place of LoadMapTitle; field dp)

; (called from LocGlyph9's bank)
.a16
.i16
LoadNameFar:
        jsr     LoadName
        rtl
RenderFar:
        jsr     Render
        rtl

.pushseg
.segment "ex_ach"
.a8
.i16
.proc FldMapTitleLoad
        php
        phb
        shorta
        longi
        lda     $c5
        beq     :+
        stz     $c5
Quit:   jmp     Done
:       lda     $d1
        bne     Quit                    ; loading the previous map
        lda     f:$000fe6               ; map title
        bmi     Quit
        lda     f:F9_ON                 ; a new map: its own title (P4,
        beq     :+                      ; MapExt9 +23, 0: none)
        lda     f:F9_EXT+23
        beq     Quit
        longai
        and     #$00ff
        bra     Title
; Advance's name of the map, as in the menu (tools/gba_names.py); the SNES
; title where it has none (until 2026-12-23 always: "2F")
:       longai
        lda     f:$001701
        xba
        and     #$01ff
        tax
        lda     f:LocMap9,x
        and     #$00ff
        beq     Snes
        dec
        asl
        tax
        lda     f:LocGlyph9,x
        beq     Snes
        tax                             ; its glyphs -> mv_str
        shorta
        lda     #$7f
        pha
        plb
        longa
        ldy     #0
:       lda     f:LocGlyph9 & $ff0000,x
        and     #$00ff
        cmp     #$00ff
        beq     :+
        sta     mv_str,y
        inx
        iny
        iny
        bra     :-
:       tya
        lsr
        sta     mv_len
        bra     Name
Snes:   lda     f:$000fe6
        and     #$00ff
Title:  tay
        shorta
        lda     #$7f
        pha
        plb
        longa
        lda     #10                     ; map titles
        jsl     LoadNameFar
Name:
        stz     mv_px                   ; width -> tiles
        ldy     #0
:       cpy     mv_len
        bcs     :+
        tya
        asl
        tax
        lda     mv_str,x
        tax
        lda     f:FontThinWidth,x
        and     #$00ff
        clc
        adc     mv_px
        sta     mv_px
        iny
        bra     :-
:       lda     mv_px
        clc
        adc     #7
        lsr
        lsr
        lsr
        cmp     #FLD_TITLE_CELLS
        bcc     :+
        lda     #FLD_TITLE_CELLS
:       sta     mv_tiles
        sta     fld_n
        lda     #MV_POOL0
        sta     mv_tile
        jsl     RenderFar
        shorta
        lda     #1                      ; show the window
        sta     $e9
Done:   plb
        plp
        rtl
.endproc
.popseg

; ------------------------------------------------------------------------------

; [ map title window to vram ] (in place of TfrMapTitle; nmi, field dp)

.proc FldMapTitleTfr
        php
        phb
        shorta
        longi
        lda     $e9
        bne     :+
        jmp     Done
:       stz     $e9
        lda     #0
        pha
        plb
        stz     $2112
        stz     $2112
        lda     #$80
        sta     $2115
; the title's tiles
        ldx     #$2000 + FLD_TITLE_TILE * 8
        stx     $2116
        lda     #$01
        sta     $4300
        lda     #<hVMDATAL
        sta     $4301
        ldx     #.loword(MV_STAGE)
        stx     $4302
        lda     #.bankbyte(MV_STAGE)
        sta     $4304
        longa
        lda     f:$7f0000+fld_n
        asl
        asl
        asl
        asl
        tax
        shorta
        stx     $4305
        lda     #1
        sta     $420b
; the window: 26 x 4 at (2, 2) of the left screen (x 16-223: centred in
; Advance's 15 cells, the field masking x 240-255)
        ldx     #$2842
        stx     $2116
        ldx     #$2016
        stx     $2118
        ldy     #24
        ldx     #$2017
:       stx     $2118
        dey
        bne     :-
        ldx     #$2018
        stx     $2118
        ldx     #$2862
        jsr     Blank
        ldx     #$2882
        stx     $2116
        ldx     #$2019
        stx     $2118
        ldx     #$20ff
        stx     $2118
        longa
        lda     #FLD_TITLE_CELLS        ; first cell: centred
        sec
        sbc     f:$7f0000+fld_n
        lsr
        sta     f:$7f0000+fld_n+2
        ldy     #0
Cell:   tya
        sec
        sbc     f:$7f0000+fld_n+2
        bcc     Space
        cmp     f:$7f0000+fld_n
        bcs     Space
        clc
        adc     #$2000 + FLD_TITLE_TILE
        bra     :+
Space:  lda     #$20ff
:       sta     $2118
        iny
        cpy     #FLD_TITLE_CELLS
        bcc     Cell
        shorta
        ldx     #$20ff
        stx     $2118
        ldx     #$201a
        stx     $2118
        ldx     #$28a2
        stx     $2116
        ldx     #$201b
        stx     $2118
        ldy     #24
        ldx     #$201c
:       stx     $2118
        dey
        bne     :-
        ldx     #$201d
        stx     $2118
Done:   plb
        shorta
        lda     #0                      ; b = 0 for the caller
        xba
        plp
        rtl
; a row of spaces between the borders (x = vram)
Blank:  stx     $2116
        ldx     #$2019
        stx     $2118
        ldy     #24
        ldx     #$20ff
:       stx     $2118
        dey
        bne     :-
        ldx     #$201a
        stx     $2118
        rts
.endproc

; ------------------------------------------------------------------------------

; [ item select window: the 8 names of the page ] (after UpdateItemText)

; text buffer $0774: 13 bytes an item (icon, 8 name cells, ":", 2 digits,
; space); names get the tile ids of FldIds in turn, drawn into the stage
; and sent with the window (FldItemTiles).

fld_s           = $ca82                 ; stage tiles used
fld_k           = $ca84
fld_pend        = $ca86

.proc FldItemText
        php
        phb
        longai
        pha
        phx
        phy
        shorta
        lda     #$7f
        pha
        plb
        longa
        stz     fld_s
        stz     fld_k
Item:   lda     fld_k
        cmp     #8
        bcc     BrFix228
        jmp     Done
BrFix228:
        lda     f:$0006ba               ; scroll position * 4 + k * 2
        and     #$00ff
        asl
        asl
        sta     bv_tmp
        lda     fld_k
        asl
        clc
        adc     bv_tmp
        tax
        lda     f:$000712,x             ; item
        and     #$00ff
        beq     Next
        tay
        lda     #0                      ; items
        jsr     LoadName
        jsr     Width                   ; mv_tiles (<= 8)
        lda     fld_s
        clc
        adc     #MV_POOL0
        sta     mv_tile
        jsr     Render
        lda     fld_k                   ; cells: $0774 + k * 13 + 1
        asl
        sta     bv_tmp
        asl
        clc
        adc     bv_tmp
        asl
        clc
        adc     fld_k                   ; k * 13
        clc
        adc     #$0775
        sta     bv_tmp+2
        ldy     #0
Cell:   tya
        clc
        adc     bv_tmp+2
        tax
        cpy     mv_tiles
        bcs     :+
        phx
        tya
        clc
        adc     fld_s
        tax
        lda     f:FldIds,x
        plx
        bra     :++
:       lda     #$00ff
:       shorta
        sta     f:$000000,x
        longa
        iny
        cpy     #8
        bcc     Cell
        lda     fld_s
        clc
        adc     mv_tiles
        sta     fld_s
Next:   inc     fld_k
        brl     Item
Done:   lda     #1
        sta     fld_pend
        ply
        plx
        pla
        plb
        plp
        rtl
; mv_tiles = tiles of mv_str (at most 8)
Width:  stz     mv_px
        ldy     #0
:       cpy     mv_len
        bcs     :+
        tya
        asl
        tax
        lda     mv_str,x
        tax
        lda     f:FontThinWidth,x
        and     #$00ff
        clc
        adc     mv_px
        sta     mv_px
        iny
        bra     :-
:       lda     mv_px
        clc
        adc     #7
        lsr
        lsr
        lsr
        cmp     #8
        bcc     :+
        lda     #8
:       sta     mv_tiles
        rts
.endproc

; [ send the item names' tiles ] (nmi, before the window's text)
.proc FldItemTiles
        php
        phb
        shorta
        longi
        lda     #0
        pha
        plb
        lda     f:$7f0000+fld_pend
        beq     Done
        lda     #0
        sta     f:$7f0000+fld_pend
        lda     #$80
        sta     $2115
        lda     #$01
        sta     $4300
        lda     #<hVMDATAL
        sta     $4301
        lda     #.bankbyte(MV_STAGE)
        sta     $4304
        longa
        lda     f:$7f0000+fld_s         ; ids $8a-$c1: stage 0-55
        beq     Done
        cmp     #56
        bcc     :+
        lda     #56
:       asl
        asl
        asl
        asl
        sta     $4305
        lda     #$2000 + $8a * 8
        sta     $2116
        lda     #.loword(MV_STAGE)
        sta     $4302
        shorta
        lda     #1
        sta     $420b
        longa
        lda     f:$7f0000+fld_s         ; ids $ca-: stage 56-
        sec
        sbc     #56
        beq     Done
        bcc     Done
        asl
        asl
        asl
        asl
        sta     $4305
        lda     #$2000 + $ca * 8
        sta     $2116
        lda     #.loword(MV_STAGE) + 56 * 16
        sta     $4302
        shorta
        lda     #1
        sta     $420b
Done:   plb
        plp
        rtl
.endproc

; tile ids of the item names (kana English does not use; $e8-$ed: words)
FldIds:
        .repeat $c2 - $8a, i
        .byte   $8a + i
        .endrepeat
        .repeat $e8 - $ca, i
        .byte   $ca + i
        .endrepeat

        .include "../build/u/map_title.asm"
        .include "../build/u/item_desc.asm"

.export FldMapTitleLoad, FldMapTitleTfr, FldItemText, FldItemTiles
.export FldMapTitleTbl, FldMapTitleBrk, LocMap9, LocBrk9, LocWorld9, LocName9   ; (the menu's location window)
