; +----------------------------------------------------------------------------+
; | file: menu/achieve9.asm                                                    |
; |                                                                            |
; | description: FF4 Ultimate P8: the achievements' list, as FF6 Ultimate's    |
; |                                                                            |
; | The main menu's command between Config and Save, where Advance has        |
; | Quicksave. "Achievements" and how many are unlocked; five a page, each     |
; | with its icon (in colour once unlocked, grey before) and name; below, the |
; | description of the one at the cursor. Up / down move and turn the page at |
; | its ends, L / R and left / right turn it, B leaves. What unlocks them:    |
; | ex/achieve9.asm. Data: tools/gen_achievements.py.                          |
; +----------------------------------------------------------------------------+

AC_CUR          = $1b80                 ; the cursor's achievement
AC_TOP          = $1b81                 ; the page's first
AC_ROW          = $1b82                 ; the row being drawn
AC_N            = $1b84                 ; 2: scratch
AC_ROWS         = 5
AC_LINE         = 5                     ; the first name's line; three each
AC_ICON_X       = 32
AC_ICON_Y       = 31                    ; (a sprite shows a line lower)

.include "../build/u/achieve9.inc"      ; ACH_COUNT
.import AchAll9, AchGot9, AchCount9
.import AchName9: far, AchDesc9: far, AchGfx9: far, AchPal9: far

.pushseg
.segment "ex_menu2"

.a8
.i16
Achieve9:
        phb
        lda     #$7e
        pha
        plb
        jsr     AcRun
        plb
        rtl

AcRun:
        jsl     AchAll9
        stz     AC_CUR
        stz     AC_TOP
        jsr     I9Free
        jsr01   SelectClearBG1
        ldx     #.loword(AcWinTitle)
        jsr     B9Win
        ldx     #.loword(AcWinList)
        jsr     B9Win
        ldx     #.loword(AcWinDesc)
        jsr     B9Win
        longa                           ; the list's blank cell: (3, 19)
        lda     $29
        clc
        adc     #bg_pos 3,19
        tax
        lda     a:$0000,x
        sta     B9_BLANK
        shorta
        ldx     #bg_pos 3,1
        lda     #^AcTitle
        ldy     #.loword(AcTitle)
        jsr     B9RowFar
        ldx     #bg_pos 26,1            ; n/27
        lda     #^AcOf
        ldy     #.loword(AcOf)
        jsr     B9RowFar
        jsl     AchCount9
        longa
        and     #$00ff
        jsr     B9Digits3
        shorta                          ; (a8 out)
        ldy     #.loword(B9_STR)+1      ; (two digits)
        ldx     #bg_pos 24,1
        lda     #$7e
        jsr     B9RowFar
        jsr     AcPage
        jsr     I9Off
        jsr     I9SendFree
        jsr01   ClearBG2Tiles
        jsr01   TfrBG1Tiles
        jsr01   TfrBG2Tiles
        jsr01   ResetSprites
        jsr01   ResetBGScroll
        jsr     AcIcons
        lda     #$13                    ; BG1, BG2, sprites
        jsr     I9On
@loop:  lda     AC_CUR                  ; the cursor: beside the icon
        sec
        sbc     AC_TOP
        sta     AC_N
        asl
        adc     AC_N
        asl3
        adc     #AC_ICON_Y + 5
        xba
        lda     #12
        tax
        tdc
        ldy     #$0300
        jsl     B9W_Cursor
        jsl     B9W_TfrSpr
        jsl     B9W_TfrBG1
        jsl     B9W_Ctrl
        lda     $01
        and     #JOY_B
        beq     :+
        jsr     AcHide                  ; the party's portraits again
        jsl     B9W_TfrSpr
        jsr01   LoadPortraits
        jmp     I9Leave
:       lda     $01
        and     #JOY_DOWN
        beq     :+
        lda     AC_CUR                  ; (the last one: the first)
        inc
        cmp     #ACH_COUNT
        bcc     @to
        tdc
        bra     @to
:       lda     $01
        and     #JOY_UP
        beq     :+
        lda     AC_CUR
        dec
        bpl     @to
        lda     #ACH_COUNT - 1
        bra     @to
:       lda     $01
        and     #JOY_RIGHT
        bne     @next
        lda     $00
        and     #JOY_R
        beq     :+
@next:  lda     AC_TOP                  ; the next page's first
        clc
        adc     #AC_ROWS
        cmp     #ACH_COUNT
        bcc     @to
        tdc
        bra     @to
:       lda     $01
        and     #JOY_LEFT
        bne     @prev
        lda     $00
        and     #JOY_L
        bne     @prev
        jmp     @loop
@prev:  lda     AC_TOP
        sec
        sbc     #AC_ROWS
        bcs     @to
        lda     #(ACH_COUNT - 1) / AC_ROWS * AC_ROWS
@to:    sta     AC_CUR
        jsr     AcTopOf
        cmp     AC_TOP
        beq     :+
        sta     AC_TOP                  ; another page
        jsr     AcPage
        jsr     AcHide
        jsl     B9W_TfrSpr
        jsr     AcIcons
        jmp     @loop
:       jsr     AcDesc
        jmp     @loop

; a = the first of the page of achievement a
AcTopOf:
        sta     AC_N
        tdc
:       clc
        adc     #AC_ROWS
        cmp     AC_N
        beq     :-
        bcc     :-
        sec
        sbc     #AC_ROWS
        rts

; ------------------------------------------------------------------------------

; [ the page's names (grey: locked), and the description ]

AcPage:
        stz     AC_ROW
@row:   jsr     AcLine
        lda     #20
        jsr     AcBlank
        lda     AC_TOP
        clc
        adc     AC_ROW
        cmp     #ACH_COUNT
        bcs     @next
        pha
        jsr     AcTimes2
        lda     f:AchName9,x
        tay
        shorta
        jsr     AcLine
        lda     #^AchName9
        jsr     B9RowFar
        pla
        jsl     AchGot9
        bcs     @next
        lda     #20
        sta     B9_TCNT
        jsr     AcLine
        lda     #$04
        jsr     B9Tint
@next:  inc     AC_ROW
        lda     AC_ROW
        cmp     #AC_ROWS
        bcc     @row
AcDesc:
        ldx     #bg_pos 3,23
        lda     #26
        jsr     AcBlank
        ldx     #bg_pos 3,25
        lda     #26
        jsr     AcBlank
        lda     AC_CUR
        asl
        jsr     AcTimes2
        lda     f:AchDesc9+2,x
        pha
        lda     f:AchDesc9,x
        tay
        shorta
        ldx     #bg_pos 3,23
        lda     #^AchDesc9
        jsr     B9RowFar
        ply
        ldx     #bg_pos 3,25
        lda     #^AchDesc9
        jmp     B9RowFar

; x = a * 2; a16 out
AcTimes2:
        longa
        and     #$00ff
        asl
        tax
        rts

; x = bg_pos of row AC_ROW's name
.a8
AcLine:
        lda     AC_ROW
        asl
        adc     AC_ROW
        adc     #AC_LINE
        longa
        and     #$00ff
        asl6
        clc
        adc     #bg_pos 8,0
        tax
        shorta
        rts

; [ blank a cells from x (bg_pos) ]
AcBlank:
        sta     B9_TCNT
        phx
        longa
        txa
        clc
        adc     $29
        tax
@c:     lda     B9_BLANK
        sta     a:$0000,x
        inx
        inx
        shorta
        dec     B9_TCNT
        longa
        bne     @c
        shorta
        plx
        rts

; ------------------------------------------------------------------------------

; [ the page's icons in the portraits' place: tiles and palettes in vblank,
;   then the sprites, nine each ]

AcHide:
        ldx     #0
        lda     #$f0
:       sta     $0341,x
        inx4
        cpx     #AC_ROWS * 64
        bcc     :-
        rts

AcIcons:
        jsr     AcHide
        jsr01   WaitVblank
        stz     AC_ROW
@row:   lda     AC_TOP
        clc
        adc     AC_ROW
        cmp     #ACH_COUNT
        bcc     :+
        jmp     @next
:       pha
        sta     f:$004202               ; tiles: 288 bytes each
        lda     #144
        sta     f:$004203
        nop
        nop
        nop
        longa
        lda     f:$004216               ; n * 144
        asl
        clc
        adc     #.loword(AchGfx9)
        sta     f:$004302
        lda     #288
        sta     f:$004305
        lda     #$1801
        sta     f:$004300
        lda     AC_ROW
        and     #$00ff
        xba
        clc
        adc     #$4200
        sta     f:hVMADDL
        shorta
        lda     #^AchGfx9
        sta     f:$004304
        lda     #$80
        sta     f:hVMAINC
        lda     #$01
        sta     f:hMDMAEN
        lda     1,s                     ; its palette, or the grey one after it
        jsl     AchGot9
        pla
        longa
        php                             ; (carry: unlocked)
        and     #$00ff
        asl6
        plp
        bcs     :+
        ora     #32
:       clc
        adc     #.loword(AchPal9)
        pha
        lda     AC_ROW
        and     #$00ff
        asl5
        clc
        adc     #$a160
        tay
        plx
        lda     #31
        phb
        mvn     #^AchPal9,#$7e
        plb
        shorta
@next:  inc     AC_ROW
        lda     AC_ROW
        cmp     #AC_ROWS
        beq     :+
        jmp     @row
:       jsr01   TfrPal
; the sprites
        stz     AC_ROW
@icon:  lda     AC_TOP
        clc
        adc     AC_ROW
        cmp     #ACH_COUNT
        bcs     @done
        lda     AC_ROW                  ; y = its first entry
        longa
        and     #$00ff
        asl6
        tay
        shorta
        ldx     #0
@piece: lda     f:AcPieceX,x
        clc
        adc     #AC_ICON_X
        sta     $0340,y
        lda     AC_ROW
        asl
        adc     AC_ROW
        asl3
        adc     f:AcPieceY,x
        adc     #AC_ICON_Y
        sta     $0341,y
        lda     AC_ROW                  ; tile $20 + 16 * row + piece
        asl4
        adc     #$20
        stx     AC_N
        adc     AC_N
        sta     $0342,y
        lda     AC_ROW                  ; palettes 3-7, in front
        clc
        adc     #3
        asl
        ora     #$30
        sta     $0343,y
        iny4
        inx
        cpx     #9
        bne     @piece
        inc     AC_ROW
        lda     AC_ROW
        cmp     #AC_ROWS
        bne     @icon
@done:  rts

AcPieceX:       .byte   0,8,16,0,8,16,0,8,16
AcPieceY:       .byte   0,0,0,8,8,8,16,16,16

AcWinTitle:     .word   bg_pos 1,0
                .byte   28,1
AcWinList:      .word   bg_pos 1,3
                .byte   28,16
AcWinDesc:      .word   bg_pos 1,21
                .byte   28,5
AcTitle:        .byte   ACH_TITLE_STR,0
AcOf:           .byte   $c7,$82,$87,0   ; "/27"
.assert ACH_COUNT = 27, error, "AcOf"

.popseg
