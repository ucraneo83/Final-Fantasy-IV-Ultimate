; +----------------------------------------------------------------------------+
; | file: ex/grad9.asm                                                         |
; |                                                                            |
; | description: the windows' gradient, as on Advance                          |
; |                                                                            |
; | Advance fills each window with 16 shades of the Window Color, light at its |
; | top, dark at its bottom, over its own height (measured, 2026-12-26). A     |
; | channel at level L (0-7) has the base 4 L (blue 4 L + 3) and goes from     |
; | base + 7 (at most 30) down to base - 7 1/2 (at least 0). The SNES game has |
; | one flat colour. Here hdma rewrites the windows' colour as the screen is   |
; | drawn: colour 1 of the text palettes, one of a BG's four a line, in turn.  |
; |                                                                            |
; | Menus: DrawWindow tells which windows there are (GradWin9), ClearBGnTiles  |
; | takes them away; before a frame the lists are made again if they changed;  |
; | channels 1-4, one for each BG. Where two windows are side by side the      |
; | wider one's shades count for both.                                         |
; | Field and battle: below. The tables are in the save ram's last 6 KB, which |
; | nothing keeps ($70:6800-$7FFF).                                            |
; +----------------------------------------------------------------------------+

GR9_BLK         = $706800               ; 5 x 16 shades x 8 lines x 4 bytes: the BGs'
GR9_LINES       = 8                     ; palettes 0-3 and 5; palettes 0-3 twice
GR9_SH          = 4 * GR9_LINES
GR9_LOW         = GR9_BLK + 4 * 16 * GR9_SH     ; the last ones: the field, the battle,
GR9_TAB         = $707200               ; the bestiary's pictures (mode 1)
GR9_TSIZE       = $01a0                 ; 2 x 4 of them: the menus' tables
GR9_S           = $707f00               ; the rest: with db = $70
gr_key          = $7f00                 ; 2: the colour the blocks are for, eor $a55a
gr_shade        = $7f02                 ; 32: the 16 shades
gr_on           = $7f22                 ; $1e: the menus' channels run
gr_dirty        = $7f23                 ; 1: the windows changed
gr_half         = $7f24                 ; 2: which tables are shown: 0, 4 * GR9_TSIZE
gr_n            = $7f26                 ; 2: windows (x 6)
gr_l            = $7f28                 ; 3 x 2: scratch: a channel's light, x 32
gr_d            = $7f2e                 ; 3 x 2: its step
gr_t            = $7f34                 ; 2
gr_run          = $7f36                 ; 2: lines of this shade not written yet
gr_sh           = $7f38                 ; 2: this shade x 2
gr_out          = $7f3a                 ; 2: the table's end
gr_h            = $7f3c                 ; 2: the ramp's lines
gr_acc          = $7f3e                 ; 2
gr_from         = $7f40                 ; 2: the lines wanted of a window
gr_to           = $7f42                 ; 2
gr_i            = $7f44                 ; 2
gr_seg          = $7f46                 ; 2
gr_y            = $7fd0                 ; 2: the screen's line
gr_low          = $7fd2                 ; 1: mode 1: palettes 0-3 only
gr_al           = $7fd4                 ; 2: each shade begins with the first turn (tall windows)
gr_set          = $7fd6                 ; 1: the menus' channels have their lists
gr_win          = $7f48                 ; 12 x 6: first row, rows, width, BG (0-3)
gr_row          = $7f90                 ; 28: the window of each row (x 6; $ff none)
gr_wide         = $7fac                 ; 28: its width
GR9_WINS        = 12

.pushseg
.segment "ex_grad"

; [ the 16 shades of $16aa and the blocks, if it changed ] (all kept)

.a8
.i16
GradColor9:
        php
        phb
        longa
        longi
        pha
        phx
        phy
        ldx     #$7070
        phx
        plb
        plb
        lda     f:$0016aa               ; the SNES game's first colour, darker than
        cmp     #$3000                  ; Advance's: Advance's
        bne     :+
        lda     #$5800
        sta     f:$0016aa
:       eor     #$a55a
        cmp     gr_key
        bne     :+
        jmp     @done
:       sta     gr_key
        lda     f:$0016aa               ; the channels' levels
        ldy     #0
@chan:  pha
        and     #$001f
        phx
        tax
        lda     f:@level,x
        plx
        and     #$00ff
        asl2                            ; the base
        cpy     #4
        bne     :+
        inc
        inc
        inc
:       pha
        clc
        adc     #7
        cmp     #31
        bcc     :+
        lda     #30
:       asl5                            ; its light, its dark (x 32)
        sta     gr_l,y
        pla
        asl5
        sec
        sbc     #7 * 32 + 16
        bcs     :+
        lda     #0
:       sta     gr_t
        lda     gr_l,y
        sec
        sbc     gr_t
        lsr4                            ; a sixteenth of the way
        sta     gr_d,y
        lda     gr_l,y                  ; (rounded: + 1/2)
        clc
        adc     #15
        sta     gr_l,y
        pla
        lsr5
        iny2
        cpy     #6
        bne     @chan
        ldx     #0                      ; the shades
@shade: lda     gr_l+4
        and     #$03e0
        asl5
        sta     gr_t
        lda     gr_l+2
        and     #$03e0
        ora     gr_t
        sta     gr_t
        lda     gr_l
        lsr5
        and     #$001f
        ora     gr_t
        sta     gr_shade,x
        ldy     #4
:       lda     gr_l,y
        sec
        sbc     gr_d,y
        sta     gr_l,y
        dey2
        bpl     :-
        inx2
        cpx     #32
        bne     @shade
        ldx     #0                      ; the blocks: x
        stz     gr_i                    ; BG * 32
        stz     gr_h
@bg:    ldy     #0
@s:     lda     gr_shade,y
        sta     gr_t
        lda     #0
@line:  pha                             ; a line: colour 1, 5, 9 or 13 of the BG
        ora     gr_h                    ; (0: a BG's palettes, 8: 0-3 alone)
        phx
        tax
        lda     f:@turn,x
        plx
        and     #$00ff
        clc
        adc     gr_i
        sta     .loword(GR9_BLK),x
        shorta
        sta     .loword(GR9_BLK)+1,x
        longa
        lda     gr_t
        sta     .loword(GR9_BLK)+2,x
        inx4
        pla
        inc
        cmp     #GR9_LINES
        bne     @line
        iny2
        cpy     #32
        bne     @s
        lda     gr_i
        clc
        adc     #32
        sta     gr_i
        cmp     #128
        bcc     @bg
        stz     gr_i                    ; .. the fifth: palettes 0-3
        lda     gr_h
        bne     :+
        lda     #8
        sta     gr_h
        bra     @bg
:
        shorta
        lda     #1
        sta     gr_dirty
        longa
@done:  ply
        plx
        pla
        plb
        plp
        rtl
; whose turn it is on each line: the main text's every second one, then grey (5), palettes 2, 5, 3
@turn:  .byte   1,5,1,9,1,21,1,13, 1,5,9,13,1,5,9,13
; the level (0-7) nearest to a channel of the Window Color (menu/config9.asm)
@level: .byte   0,0,0,1,1,1,1,2,2,2,2,2,3,3,3,3,4,4,4,4,5,5,5,5,5,6,6,6,6,7,7,7

; ------------------------------------------------------------------------------

; [ the menus begin: no windows; nothing is shown yet ]

.a8
GradMenu9:
        php
        phb
        phx
        longi
        shorta
        pha
        lda     #$70
        pha
        plb
        ldx     #0
        stx     gr_n
        stx     gr_half
        stx     gr_low
        stz     gr_set
        lda     #1
        sta     gr_dirty
        lda     #$1e
        sta     gr_on
        pla
        plx
        plb
        plp
        jml     GradColor9

; [ a: 1: the bestiary's pictures: mode 1, the text has colours 0-15 alone; 0: over ] (all kept)

GradMode9:
        pha
        sta     f:GR9_S - .loword(GR9_S) + gr_low
        eor     #1                      ; the other BGs' channels
        beq     :+
        lda     #$1c
:       ora     #$02
        sta     f:GR9_S - .loword(GR9_S) + gr_on
        lda     #0
        sta     f:hHDMAEN
        inc
        sta     f:GR9_S - .loword(GR9_S) + gr_dirty
        pla
        rtl

; [ they end ]

GradOff9:
        pha
        lda     #0
        sta     f:GR9_S - .loword(GR9_S) + gr_on
        sta     f:hHDMAEN
        pla
        rtl

; [ DrawWindow: the window at $2b (2 * cell in its BG's map), $2d wide, $2e high, of the BG with
;   the buffer $29 ] (db $7e, dp the menu's; all kept)

GradWin9:
        php
        longa
        longi
        pha
        phx
        lda     f:GR9_S - .loword(GR9_S) + gr_n
        cmp     #GR9_WINS * 6
        bcc     :+
        lda     #(GR9_WINS - 1) * 6     ; (too many: the last one again)
:       tax
        clc
        adc     #6
        sta     f:GR9_S - .loword(GR9_S) + gr_n
        lda     $2b
        asl2
        xba
        and     #$001f
        sta     f:GR9_S - .loword(GR9_S) + gr_win,x
        lda     $2e
        and     #$00ff
        inc2                            ; (with its frame)
        sta     f:GR9_S - .loword(GR9_S) + gr_win+1,x
        shorta
        lda     $2d
        sta     f:GR9_S - .loword(GR9_S) + gr_win+2,x
        lda     $2a                     ; $a6, $b6, $c6, $d6
        sta     f:GR9_S - .loword(GR9_S) + gr_win+3,x
        lda     #1
        sta     f:GR9_S - .loword(GR9_S) + gr_dirty
        longa
        plx
        pla
        plp
        rtl

; [ ClearBGnTiles: x its buffer: its windows are gone ] (all kept)

.a8
GradClear9:
        php
        phb
        longa
        longi
        pha
        phx
        phy
        txa
        xba
        and     #$00ff
        ldy     #$7070
        phy
        plb
        plb
        sta     gr_t
        ldx     #0
        ldy     #0
@w:     cpx     gr_n
        bcs     @end
        lda     gr_win+3,x
        and     #$00ff
        cmp     gr_t
        beq     @next
        lda     gr_win,x                ; kept
        sta     gr_win,y
        lda     gr_win+2,x
        sta     gr_win+2,y
        iny4
        iny2
@next:  txa
        clc
        adc     #6
        tax
        bra     @w
@end:   sty     gr_n
        shorta
        lda     #1
        sta     gr_dirty
        longa
        ply
        plx
        pla
        plb
        plp
        rtl

; [ before the menus wait for the vertical blank: new tables if the windows changed ] (all kept)

.a8
GradMake9:
        pha
        lda     f:GR9_S - .loword(GR9_S) + gr_on
        beq     @x
        lda     f:GR9_S - .loword(GR9_S) + gr_dirty
        beq     @x
        php
        phb
        longa
        longi
        pha                             ; (its high byte too)
        phx
        phy
        ldx     #$7070
        phx
        plb
        plb
        jsr     GrRows
        lda     gr_half                 ; the tables not shown
        eor     #4 * GR9_TSIZE
        tax
        stx     gr_half
        jsr     GrTable
        shorta
        stz     gr_dirty
        longa
        ply
        plx
        pla
        plb
        plp
@x:     pla
        rtl

; [ colours were sent: the channels go on, if the picture has not begun ] (all kept)
; (not before GradVb9 has given them their lists: until then they are the opening film's, which
; put the menus in its picture mode for good)

GradAgain9:
        pha
        lda     f:hHVBJOY
        bpl     @x
        lda     f:GR9_S - .loword(GR9_S) + gr_set
        beq     @x
        lda     f:GR9_S - .loword(GR9_S) + gr_on
        beq     @x
        sta     f:hHDMAEN
@x:     pla
        rtl

; [ .. in it: the channels ] (all kept)

GradVb9:
        pha
        lda     f:GR9_S - .loword(GR9_S) + gr_on
        beq     @x
        php
        phb
        phx
        longi
        longa
        pha                             ; (its high byte too)
        ldx     #0
        phx
        plb
        plb
        lda     f:GR9_S - .loword(GR9_S) + gr_half
        clc
        adc     #.loword(GR9_TAB)
@ch:    sta     $4312,x
        pha
        lda     #$2143                  ; indirect, address twice and colour
        sta     $4310,x
        shorta
        lda     #^GR9_TAB
        sta     $4314,x
        sta     $4317,x
        longa
        txa
        clc
        adc     #16
        tax
        pla
        clc
        adc     #GR9_TSIZE
        cpx     #64
        bne     @ch
        shorta
        lda     #1
        sta     f:GR9_S - .loword(GR9_S) + gr_set
        lda     f:GR9_S - .loword(GR9_S) + gr_on
        sta     hHDMAEN
        longa
        pla
        shorta
        plx
        plb
        plp
@x:     pla
        rtl

; ------------------------------------------------------------------------------

; [ gr_row: each row's window: the widest, of equals the last drawn ] (db $70)

.a16
.i16
GrRows: ldx     #26
        lda     #$ffff
:       sta     gr_row,x
        stz     gr_wide,x
        dex2
        bpl     :-
        ldy     #0
@w:     cpy     gr_n
        bcs     @end
        lda     gr_win,y
        and     #$00ff
        tax
        lda     gr_win+1,y
        and     #$00ff
        sta     gr_i
@r:     cpx     #28
        bcs     @next
        shorta
        lda     gr_win+2,y
        cmp     gr_wide,x
        bcc     :+
        sta     gr_wide,x
        tya
        sta     gr_row,x
:       longa
        inx
        dec     gr_i
        bne     @r
@next:  iny6
        bra     @w
@end:   rts

; [ the four tables at GR9_TAB + x from gr_row ] (db $70)

GrTable:
        phx
        stx     gr_out
        stz     gr_y
        ldx     #0                      ; the row
@seg:   stx     gr_seg
        lda     gr_row,x
        and     #$00ff
        sta     gr_t
:       inx                             ; .. to the end of its window here
        cpx     #28
        bcs     :+
        lda     gr_row,x
        and     #$00ff
        cmp     gr_t
        beq     :-
:       phx
        lda     gr_t
        cmp     #$00ff
        beq     @none
        tay                             ; the window's lines: this many before the
        lda     gr_win,y                ; first row wanted, to the last one
        and     #$00ff
        sta     gr_i
        lda     gr_seg
        sec
        sbc     gr_i
        asl3
        sta     gr_from
        txa
        sec
        sbc     gr_i
        asl3
        sta     gr_to
        lda     gr_win+1,y
        and     #$00ff
        dec
        asl3
        sta     gr_h
        jsr     GrRamp
        bra     @n
@none:  stz     gr_al                   ; no window: one entry, any shade
        txa
        sec
        sbc     gr_seg
        asl3
        sta     gr_run
        lda     #30
        sta     gr_sh
        jsr     GrLong
@n:     plx
        cpx     #28
        bcc     @seg
        ldx     gr_out                  ; the end
        jsr     GrEnd
        plx
        rts

; [ the lines gr_from to gr_to of a window whose ramp is gr_h lines, 4 lines below its top ]

; A shade of six lines or more begins with the main text's turn, then the grey's: behind grey words the window is
; one line late. (Until w72 the turns went by the screen's lines alone, now only in low windows: up to five lines
; late, a patch of another blue behind them.)

GrRamp: stz     gr_acc
        stz     gr_sh
        stz     gr_run
        stz     gr_al
        lda     gr_h
        cmp     #6 * 16
        bcc     @low
        inc     gr_al
@low:   ldy     #0                      ; the line
@line:  cpy     gr_to
        bcs     @end
        cpy     gr_from
        bcc     :+
        inc     gr_run
        lda     gr_y                    ; (to the end of a block's 8 lines)
        ldx     gr_al
        beq     @abs
        lda     #0
@abs:   clc
        adc     gr_run
        and     #$0007
        bne     :+
        jsr     GrPut
:       iny
        cpy     #4
        bcc     @line
        lda     gr_acc                  ; the next line's shade
        clc
        adc     #16
@step:  cmp     gr_h
        bcc     @same
        sbc     gr_h
        pha
        jsr     GrPut
        lda     gr_sh
        cmp     #30
        beq     :+
        inc2
        sta     gr_sh
:       pla
        bra     @step
@same:  sta     gr_acc
        bra     @line
@end:   ; fall through

; [ an entry for gr_run lines of shade gr_sh, in the four tables ] (y kept)

GrPut:  lda     gr_run
        beq     GrPutX
        ora     #$0080                  ; a transfer each line
GrPutA: ldx     gr_out
        phy
        shorta
        sta     .loword(GR9_TAB),x
        sta     .loword(GR9_TAB)+GR9_TSIZE,x
        sta     .loword(GR9_TAB)+2*GR9_TSIZE,x
        sta     .loword(GR9_TAB)+3*GR9_TSIZE,x
        longa
        lda     gr_al                   ; its block: 32 bytes a shade, from the line
        bne     @first                  ; whose colour's turn it is
        lda     gr_y
        bra     @turn0
@first: lda     #0
@turn0: and     #$0007
        asl2
        sta     gr_t
        lda     gr_sh
        asl4
        adc     gr_t
        adc     #.loword(GR9_BLK)
        ldy     gr_low
        bne     @low
        sta     .loword(GR9_TAB)+1,x
        bra     :+
@low:   pha
        adc     #.loword(GR9_LOW) - .loword(GR9_BLK)
        sta     .loword(GR9_TAB)+1,x
        pla
        clc
:
        adc     #16 * GR9_SH
        sta     .loword(GR9_TAB)+GR9_TSIZE+1,x
        adc     #16 * GR9_SH
        sta     .loword(GR9_TAB)+2*GR9_TSIZE+1,x
        adc     #16 * GR9_SH
        sta     .loword(GR9_TAB)+3*GR9_TSIZE+1,x
        lda     .loword(GR9_TAB),x
        and     #$007f
        clc
        adc     gr_y
        sta     gr_y
        txa                             ; (never past the end)
        sec
        sbc     gr_half
        cmp     #GR9_TSIZE - 8
        bcs     :+
        inx3
:       stx     gr_out
        stz     gr_run
        ply
GrPutX: rts

; [ .. without a window: one transfer (each 119 lines) ]

GrLong: lda     gr_run
        cmp     #120
        bcs     :+
        jmp     GrPutA
:        sbc     #119
        pha
        lda     #119
        jsr     GrPutA
        pla
        sta     gr_run
        jmp     GrPutA

GrEnd:  shorta
        stz     .loword(GR9_TAB),x
        stz     .loword(GR9_TAB)+GR9_TSIZE,x
        stz     .loword(GR9_TAB)+2*GR9_TSIZE,x
        stz     .loword(GR9_TAB)+3*GR9_TSIZE,x
        longa
        rts
.a8

; ------------------------------------------------------------------------------

; [ the field's nmi, its colours sent: channel 1 while the text windows' colour is the plain one (no
;   fade, no flash); one of two lists: the dialogue box with what stands below it, or a place's name ]
; (d = the field's, db 0, a8 i16)

; [ no shades yet ] (the title, screen off: its colours are 0 as the setting is
; before a game, and GradFld9 took what a new save memory holds for its tables)
GradNone9:
        php
        longa
        longi
        lda     #0
        sta     f:GR9_S - .loword(GR9_S) + gr_key
        tax
:       sta     f:GR9_BLK,x
        inx2
        cpx     #5 * 16 * GR9_SH
        bne     :-
        plp
        rtl
        .a8
        .i16

GradFld9:
        ldx     $0cdd
        cpx     $16aa
        bne     @x
        lda     $1700
        cmp     #3
        bne     @x
        ldx     #.loword(GrItems)
        lda     $da
        bne     :+
        ldx     #.loword(GrBoxes)
        lda     $df
        bne     :+
        ldx     #.loword(GrPlace)
:       stx     $4312
        ldx     #$2143                  ; indirect; the address twice, the colour
        stx     $4310
        lda     #^GrBoxes
        sta     $4314
        lda     #^GR9_BLK
        sta     $4317
        lda     #$02
        sta     hHDMAEN
@x:     rtl

; [ the battle's: channel 6; a: the other channels -> with it ] (db 0, a8 i16)

GradBtl9:
        pha
        lda     #1                      ; no message yet: as if one had closed (GradTop9)
        sta     f:$7eef9c
        ldx     #.loword(GrBattleLow)
        stx     $4362
        ldx     #$2143
        stx     $4360
        lda     #^GrBattle
        sta     $4364
        lda     #^GR9_BLK
        sta     $4367
        ldx     #.loword(GrMonsters)    ; bg1's scroll: below line 144, behind the windows,
        stx     $4302                   ; one transfer and not 80: the time the gradient takes
        lda     #^GrMonsters            ; (without it a step of the battle's clock took 23
        sta     $4304                   ; frames, not 21: test/v3/turn_time.py)
        pla
        ora     #$40
        rtl

; [ .. before each picture: the messages' and PAUSE's lines only while one shows ] (the battle's nmi;
;   db $7e, a8; a lost)

GradTop9:
        lda     $ef9b                   ; one opens or closes
        bne     @all
        lda     $ef9c                   ; 0: one is open
        eor     #1
        ora     $7e13                   ; 1: PAUSE (its lines' h-scroll)
        bne     @all
        lda     #<GrBattleLow
        bra     :+
@all:   lda     #<GrBattle
:       sta     f:$004362
        rtl
.assert >GrBattle = >GrBattleLow, error, "GradTop9 changes the low byte alone"

GrMonsters:                             ; (as ScrollHDMATbl's first; bg1's lines from $7612)
        .byte   $f0
        .addr   $7612
        .byte   $80 | 32
        .addr   $7612 + 112 * 4
        .byte   80
        .addr   $7612 + 144 * 4
        .byte   0

; lines from `top`, `h` of them, in the 16 shades (the first line of a palette's turn: battle)
.macro gr_lines num, shade
        .if (num) > 0
        .byte   num
        .addr   .loword(GR9_LOW) + GR9_SH * (shade)
        .endif
.endmacro
.macro gr_ramp high
        .repeat 16, ii
        gr_lines (((ii + 1) * (high)) / 16 - (ii * (high)) / 16), ii
        .endrepeat
.endmacro
; battle: a transfer each line, the palettes in turn (one entry a shade, not one a line: hdma's
; own time slowed the battle's loop)
.macro gr_run4 line, num, shade
        .if (num) > 0
        .byte   $80 | (num)
        .addr   .loword(GR9_LOW) + GR9_SH * (shade) + 4 * ((line) & 3)
        .endif
.endmacro
.macro gr_ramp4 line, high
        .repeat 16, ii
        gr_run4 ((line) + (ii * (high)) / 16), (((ii + 1) * (high)) / 16 - (ii * (high)) / 16), ii
        .endrepeat
.endmacro

GrBoxes:                                ; the box 16-87
        gr_lines 16, 0
        gr_ramp 72
        gr_lines 7, 15
        gr_ramp 32                      ; YES / NO 95-126
        gr_lines 68, 15
        gr_ramp 22                      ; Gil 195-216
        .byte   0
GrItems:
        gr_lines 16, 0
        gr_ramp 72
        gr_lines 54, 15
        gr_ramp 72                      ; the items 142-
        .byte   0
GrPlace:
        gr_lines 21, 0
        gr_ramp 24
        .byte   0
GrBattleLow:
        gr_lines 120, 0
        gr_lines 20, 0
        gr_ramp4 140, 76                ; the commands, the lists 142-
        .byte   0
GrBattle:
        gr_lines 6, 0
        gr_ramp4 6, 24                  ; the messages 8-29
        gr_lines 31, 15
        gr_ramp4 61, 24                 ; PAUSE 64-85
        gr_lines 55, 15
        gr_ramp4 140, 76                ; the commands, the lists 142-
        .byte   0

.popseg
.export GradNone9, GradTop9, GradColor9, GradMenu9, GradOff9, GradWin9, GradClear9, GradMake9, GradVb9, GradFld9, GradBtl9, GradAgain9, GradMode9
