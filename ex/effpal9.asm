; +----------------------------------------------------------------------------+
; | file: ex/effpal9.asm                                                       |
; |                                                                            |
; | description: FF4 Ultimate: colours of the SNES-drawn effect sprites        |
; |                                                                            |
; | The bombs and flames of Mist (special effects $02, $08), the healing       |
; | sparkles ($06) and the dragon's mist ($07) are still the SNES's 8-colour   |
; | tiles ($1c0-$1ff), but the OBJ palettes they used hold the GBA's 16-colour |
; | characters now: orange sparkles, grey flames. While one runs it borrows an |
; | OBJ palette no sprite on screen has, as a speaker's portrait does          |
; | (face9.asm; no box is open meanwhile).                                     |
; +----------------------------------------------------------------------------+

EFF_SAVE        = $7faf40               ; 16: the colours under it (VWF_NUMBER's)
EFF_ON          = $7faf59               ; 1: a palette is borrowed

.pushseg
.segment "ex_portail"
.a8
.i16

; [ a = the OBJ palette the effect had (2, or 4: the map's first npc palette) ]
; -> $91: its sprites' attributes (priority 3, tile bit 8). db = 0

.proc EffPal9
        php
        phx
        phy
        asl
        ora     #$31
        sta     $91
        ldx     #0
        lda     #0
        pha                             ; 1,s: bit n: palette n is used
Obj:    lda     $0301,x
        cmp     #$e0
        bcs     Next
        lda     $0303,x
        lsr
        and     #7
        phx
        longa
        and     #$00ff
        tax
        shorta
        lda     f:EffBits,x
        plx
        ora     1,s
        sta     1,s
Next:   inx4
        cpx     #$0200
        bne     Obj
        ldx     #7
        pla
:       asl
        bcc     Got
        dex
        bpl     :-
        lda     #0                      ; all used: as it was, no new colours
        sta     f:EFF_ON
        bra     Out
Got:    lda     #1
        sta     f:EFF_ON
        lda     $91
        pha                             ; 1,s: the palette asked for
        txa
        asl
        ora     #$31
        sta     $91
        pla
        cmp     #$39
        beq     Npc
        ldx     #2*16                   ; a party palette: MapSpritePal entry 2
        bra     Copy
Npc:    lda     $0fe1                   ; 13 + the map's pair * 2
        and     #$0f
        longa
        and     #$00ff
        asl5
        clc
        adc     #13*16
        tax
        shorta
Copy:   jsr     At
        lda     #16
        pha
:       lda     $0ddb,y
        phx
        tyx
        pha
        longa
        tya
        and     #$000f
        tax
        shorta
        pla
        sta     f:EFF_SAVE,x
        plx
        lda     f:MapSpritePal,x
        sta     $0ddb,y
        inx
        iny
        lda     1,s
        dec
        sta     1,s
        bne     :-
        pla
        jsr     At
        longa
        tya
        clc
        adc     #$0100
        tax
        shorta
        ldy     #8
        jsl     Tint9                   ; (in Mist's cave)
Out:    lda     #0
        xba
        ply
        plx
        plp
        rtl
.endproc

; [ y = the offset of $91's palette ] (x kept)

.proc At
        lda     $91
        and     #$0e
        longa
        and     #$00ff
        asl4
        tay
        shorta
        rts
.endproc

; [ the effect is over: the palette's own colours again ]

.proc EffEnd9
        php
        lda     f:EFF_ON
        beq     Out                     ; none was borrowed
        phx
        phy
        jsr     At
        ldx     #0
:       lda     f:EFF_SAVE,x
        sta     $0ddb,y
        inx
        iny
        cpx     #16
        bne     :-
        ply
        plx
Out:    lda     #0
        xba
        plp
        rtl
.endproc

EffBits:
        .byte   $01,$02,$04,$08,$10,$20,$40,$80

.popseg

.export EffPal9, EffEnd9
