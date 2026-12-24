; +----------------------------------------------------------------------------+
; | file: ex/yesno9.asm                                                        |
; |                                                                            |
; | description: the YES / NO box of the field, as on Advance: 40 x 36 pixels  |
; |              under the text's right corner, YES and NO in capitals, the    |
; |              hand before them; the inn's Gil at the lower right            |
; |                                                                            |
; | (Until 2026-12-24 the SNES's box: at the left, small letters, an arrow.)   |
; | Box, hand and Gil come in one frame and go in one, as there. The box is    |
; | BG3's left screen under the text (rows 4-8, columns 26-30; the font has    |
; | its letters: tools/gba_names.py). The hand is four sprites, 8 pixels left  |
; | of the box. BG3 with priority is before every sprite, so the box's left    |
; | cells beside the hand have none, and window 2 hides BG1 and BG2 there, as  |
; | under a portrait (face9.asm), between two more irqs (YnIrq9). The hand     |
; | has the portraits' tiles and the palette they look for as a text opens     |
; | (ScanPal): no question's last page has a portrait (test yesno).            |
; +----------------------------------------------------------------------------+

YN_ON           = $7faf36               ; 1: the box is up (DlgOpen9 clears it)
YN_GIL          = $7faf37               ; 1: with the Gil window
YN_GRP          = $7ff640               ; word: the hand's sprites' place, $0300 +
YN_HI           = $7ff642               ; their byte in $0500
YN_N            = $7ff644               ; word: sprites behind the box * 2
YN_PAL          = $7ff646               ; 16: the palette's colours before
YN_X            = $7ff656               ; 16 words: those sprites
YN_Y            = $7ff676               ; 16 words: and their y
YN_UNDER        = FACE_SAVE             ; 128: the tiles before (as a portrait does)

YN_CELLS        = $2800 + 32 * 4 + 26   ; bg3's left screen
YN_GCELLS       = $2800 + 32 * 17 + 18
YN_LINE         = 91                    ; the box's first cells on the screen
YN_LEFT         = 200
YN_HANDY        = YN_LINE + 12          ; the hand at YES; NO: 12 lines lower

.import MiscBattleGfx: far, MapSpritePal: far

.pushseg
.segment "ex_verse"
.a8
.i16

; [ the box comes: step $dc, 0-2, each in a vblank ] (db 0, d field_dp)

YnStep9:
        lda     #$80
        sta     hVMAINC
        ldx     #FACE_VRAM
        stx     hVMADDL
        lda     $dc
        beq     YnKeep
        dec
        beq     YnHand
        jmp     YnBox

; the tiles under the hand's
YnKeep: longa
        lda     hRVMDATAL
        ldx     #0
:       lda     hRVMDATAL
        sta     f:YN_UNDER,x
        inx2
        cpx     #128
        bne     :-
        shorta
        rtl

; the hand: its tiles (the menus', 3 bits), its colours and sprites, which go
; to the screen with the next nmi, as the box does
YnHand: ldx     #$0a * 24
        jsr     @two
        ldx     #$1a * 24
        jsr     @two
        longa
        lda     f:FACE_PAL
        tax
        ldy     #0
@pal:   lda     OBJ_PALS,x
        phx
        pha
        tyx
        lda     f:MapSpritePal + 12 * 16,x
        sta     $18
        pla
        sta     f:YN_PAL,x
        plx
        lda     $18
        cpy     #0                      ; (colour 0: as it is)
        beq     :+
        sta     OBJ_PALS,x
:       inx2
        iny2
        cpy     #16
        bne     @pal
        shorta
        jsr     YnHide
        jsr     YnPlace
        jmp     YnHand9
@two:   ldy     #2
@t:     phy
        longa
        ldy     #8
:       lda     f:MiscBattleGfx,x
        sta     hVMDATAL
        inx2
        dey
        bne     :-
        ldy     #8
:       lda     f:MiscBattleGfx,x
        and     #$00ff
        sta     hVMDATAL
        inx
        dey
        bne     :-
        shorta
        ply
        dey
        bne     @t
        rts

; the box, and the Gil window
YnBox:  ldx     #YN_CELLS
        ldy     #0
@row:   stx     hVMADDL
        longa
        lda     #5
        sta     $18
        phx
        tyx
:       lda     f:YnCells,x
        sta     hVMDATAL
        inx2
        dec     $18
        bne     :-
        txy
        pla
        clc
        adc     #32
        tax
        shorta
        cpy     #50
        bne     @row
        lda     #YN_LEFT
        sta     hWH2
        lda     #YN_LEFT + 7
        sta     hWH3
        lda     #1
        sta     f:YN_ON
        lda     f:YN_GIL
        beq     YnOut
        ldx     #YN_GCELLS
        stx     hVMADDL
        lda     #$20                    ; (every tile's high byte)
        xba
        ldy     #YN_GTL
        jsr     YnGilRow
        ldx     #YN_GCELLS + 32
        stx     hVMADDL
        longa
        lda     #$2019
        sta     hVMDATAL
        lda     #$20ec                  ; "Gil" (tools/gba_names.py)
        sta     hVMDATAL
        inc
        sta     hVMDATAL
        lda     #$20ff
        sta     hVMDATAL
        ldy     #0
        ldx     #0                      ; the eight digits, no zeros before
@digit: lda     $0634,x                 ; (event.asm: HexToDec)
        and     #$00ff
        cmp     #$0080
        bne     :+
        cpx     #7
        beq     :+
        cpy     #0
        bne     :+
        lda     #$00ff
        bra     @put
:       iny
@put:   ora     #$2000
        sta     hVMDATAL
        inx
        cpx     #8
        bne     @digit
        lda     #$201a
        sta     hVMDATAL
        shorta
        ldx     #YN_GCELLS + 64
        stx     hVMADDL
        lda     #$20
        xba
        ldy     #$1b
        jsr     YnGilRow
YnOut:  rtl

; a row of the Gil window's frame: tiles y, y + 1 (11 times), y + 2
YnGilRow:
        longa
        tya
        ora     #$2000
        sta     hVMDATAL
        inc
        ldx     #11
:       sta     hVMDATAL
        dex
        bne     :-
        inc
        sta     hVMDATAL
        shorta
        rts

; [ the hand at YES or NO ($8c) ] (the sprite buffer)

YnHand9:
        longa
        lda     f:YN_GRP
        tax
        shorta
        lda     #YN_HANDY
        ldy     $8c
        beq     :+                      ; ($8d is 0: field/window.asm)
        clc
        adc     #12
:       sta     $0301,x
        sta     $0305,x
        clc
        adc     #8
        sta     $0309,x
        sta     $030d,x
        rtl

; the hand's entries: the first four in a row that show nothing
YnPlace:
        ldx     #0
@g:     lda     $0301,x
        cmp     #$e0
        bcc     @n
        lda     $0305,x
        cmp     #$e0
        bcc     @n
        lda     $0309,x
        cmp     #$e0
        bcc     @n
        lda     $030d,x
        cmp     #$e0
        bcs     @ok
@n:     longa
        txa
        clc
        adc     #16
        tax
        shorta
        cpx     #$01f0
        bcc     @g
@ok:    longa
        txa
        sta     f:YN_GRP
        lsr4
        tay
        shorta
        lda     $0500,y
        sta     f:YN_HI
        lda     #0
        sta     $0500,y
        lda     #YN_LEFT - 8
        sta     $0300,x
        sta     $0308,x
        lda     #YN_LEFT
        sta     $0304,x
        sta     $030c,x
        lda     #<FACE_TILE
        sta     $0302,x
        inc
        sta     $0306,x
        inc
        sta     $030a,x
        inc
        sta     $030e,x
        lda     f:FACE_ATTR             ; priority 3, before the map
        sta     $0303,x
        sta     $0307,x
        sta     $030b,x
        sta     $030f,x
        rts

; those behind the box's left cells: they have no priority over sprites
YnHide: longa
        lda     #0
        sta     f:YN_N
        shorta
        ldx     #0
@o:     lda     $0300,x
        cmp     #YN_LEFT - 7            ; (one that stands: 200; in a step: any)
        bcc     @n
        cmp     #YN_LEFT + 8
        bcs     @n
        lda     $0301,x
        cmp     #YN_LINE + 1
        bcc     @n
        cmp     #YN_LINE + 40
        bcs     @n
        pha
        txy
        longa
        lda     f:YN_N
        tax
        cpx     #32
        bcs     @full
        tya
        sta     f:YN_X,x
        inx2
        txa
        sta     f:YN_N
        shorta
        pla
        sta     f:YN_Y-2,x
        lda     #$f0
        sta     $0301,y
        tyx
        bra     @n
@full:  shorta
        pla
        tyx
@n:     inx4
        cpx     #$0200
        bne     @o
        rts

; [ the box goes: first the sprites and colours (with the next nmi) ]

YnShut9:
        longa
        lda     f:YN_GRP
        tax
        shorta
        lda     #$f0
        sta     $0301,x
        sta     $0305,x
        sta     $0309,x
        sta     $030d,x
        longa
        txa
        lsr4
        tay
        shorta
        lda     f:YN_HI
        sta     $0500,y
        longa
        lda     f:YN_N
        beq     @pal
        tax
@o:     dex2
        lda     f:YN_X,x
        tay
        shorta
        lda     f:YN_Y,x
        sta     $0301,y
        longa
        cpx     #0
        bne     @o
@pal:   lda     f:FACE_PAL
        tay
        ldx     #0
:       lda     f:YN_PAL,x
        sta     OBJ_PALS,y
        iny2
        inx2
        cpx     #16
        bne     :-
        shorta
        rtl

; [ then, in the vblank, the box, and the tiles back ]

YnGone9:
        lda     #0
        sta     f:YN_ON
        sta     hWH2                    ; (as InitHWRegs)
        lda     #$ff
        sta     hWH3
        lda     #$33
        sta     hW12SEL
        lda     #$80
        sta     hVMAINC
        ldx     #YN_CELLS
        ldy     #5
        jsr     YnBlank
        ldx     #FACE_VRAM
        stx     hVMADDL
        longa
        ldx     #0
:       lda     f:YN_UNDER,x
        sta     hVMDATAL
        inx2
        cpx     #128
        bne     :-
        shorta
        rtl

; y rows of five cells at x
YnBlank:
        longa
@r:     stx     hVMADDL
        lda     #0
        sta     hVMDATAL
        sta     hVMDATAL
        sta     hVMDATAL
        sta     hVMDATAL
        sta     hVMDATAL
        txa
        clc
        adc     #32
        tax
        dey
        bne     @r
        shorta
        rts

; [ the Gil window goes (in the vblank) ]

YnGilGone9:
        lda     #0
        sta     f:YN_GIL
        lda     #$80
        sta     hVMAINC
        ldx     #YN_GCELLS
        ldy     #3
@r:     stx     hVMADDL
        longa
        lda     #0
        phx
        ldx     #13
:       sta     hVMDATAL
        dex
        bne     :-
        pla
        clc
        adc     #32
        tax
        shorta
        dey
        bne     @r
        rtl

; [ the third and fourth irq of a text with the box: $7f = 2, 3 ] -> carry set:
;   one more

YnIrq9: cmp     #2
        bne     :+
        lda     #$bb                    ; bg1, bg2: window 2 too (DlgIrqTop9)
        sta     hW12SEL
        lda     #YN_LINE + 40           ; the box's last line
        sta     hVTIMEL
        sec
        rtl
:       lda     #$33
        sta     hW12SEL
        clc
        rtl

; [ after the second: is there more? ] -> carry set: yes

YnMore9:
        lda     f:YN_ON
        lsr
        bcc     :+
        lda     #YN_LINE + 8            ; the row under the box's top
        sta     hVTIMEL
:       rtl

; the box: high bytes $20 with priority, $00 without (beside the hand)
YnCells:
        .word   $2016, $2017, $2017, $2017, $2018
        .word   $0019, $2000|YN_YES, $2000|(YN_YES+1), $2000|(YN_YES+2), $201a
        .word   $0019, $2000|(YN_YES+3), $2000|(YN_YES+4), $2000|(YN_YES+5), $201a
        .word   $0019, $2000|YN_NO, $2000|(YN_NO+1), $20ff, $201a
        .word   $001b, $201c, $201c, $201c, $201d

.popseg
.export YnStep9, YnHand9, YnShut9, YnGone9, YnGilGone9, YnIrq9, YnMore9
