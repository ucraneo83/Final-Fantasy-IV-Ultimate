; +----------------------------------------------------------------------------+
; | file: ex/shade9.asm                                                        |
; |                                                                            |
; | description: a shadow under each figure of the party, as on Advance; the   |
; | signs over them                                                            |
; |                                                                            |
; | On Advance everybody stands on a flat shadow, 16 dots wide, 18 lines under |
; | the figure's top and behind it, but for the fallen; who floats or jumps    |
; | leaves it on the ground. Behind means a sprite after the figure's. Of the  |
; | eight sprites each has, six are the figure, one the weapon (before it or   |
; | after it) and the last one is now the shadow (16 x 16, the lower half      |
; | empty). The signs had two of the eight: they are noted here as the figures |
; | are drawn and shown at the end of the nmi in the last ten of the effects'  |
; | sprites (78-87), whenever no effect needs those.                           |
; +----------------------------------------------------------------------------+

SG_ID           = $7fce10               ; 5: each one's sign, 0: none
SG_FR           = $7fce15               ; 5: 0 or 8, its picture
SG_X            = $7fce1a               ; 5
SG_Y            = $7fce1f               ; 5
SG_ON           = $7fce24               ; they are shown
SG_S            = $7fce25               ; 3: the sizes of sprites 76-87 without them
SG_KN           = $7fce28               ; word: whose

.import StatusSpriteTbl: far
.export SignNote9, SignOff9, SignShow9, Shade9

.pushseg
.segment "ex_eff"

; [ the shadow of the figure that was just drawn ] (db = $7e, a, x, y lost)

.a8
.i16
Shade9:
        lda     $efba                   ; the pose
        cmp     #$1e                    ; nobody to be seen
        beq     @out
        cmp     #$24                    ; it takes all eight
        beq     @out
        cmp     #$09                    ; fallen
        beq     @out
        cmp     #$23
        beq     @out
        longa
        lda     $47
        and     #$00ff
        tax
        asl4
        tay
        shorta0
        lda     $f316,x                 ; he stands before another one
        ora     $f31b,x
        beq     :+
        lda     $efbc
        bra     :++
:       lda     $efc6,y                 ; the ground
:       clc
        adc     #18
        pha
        lda     f:@slot,x
        longa
        asl2
        tax
        shorta0
        pla
        sta     $0301,x
        lda     $efbb
        pha
        lda     $6cc0
        beq     :+
        pla
        eor     #$ff
        sec
        sbc     #16
        pha
:       pla
        sta     $0300,x
        lda     #$6e
        sta     $0302,x
        lda     #$3d
        sta     $0303,x
        longa
        txa
        lsr4                            ; the last one of a byte of four
        tax
        shorta0
        lda     $0500,x
        and     #$3f
        ora     #$80
        sta     $0500,x
@out:   rtl
@slot:  .byte   $6f,$7f,$5f,$77,$67

; [ a sign is to be over figure x ] (y: 4 x; a lost)

SignNote9:
        lda     $f078
        cmp     #6                      ; (the shadow of who floats)
        bne     :+
        lda     #0
:       sta     f:SG_ID,x
        lda     $f07d,y
        and     #$01
        asl3
        sta     f:SG_FR,x
        phx
        longa
        txa
        asl
        tax
        lda     $6cf3,x
        plx
        shorta
        sta     f:SG_X,x
        xba
        sta     f:SG_Y,x
        clr_a
        rtl

; [ the last frame's signs away ] (a, x lost)

SignOff9:
        lda     #0
        sta     f:SG_ID
        sta     f:SG_ID + 1
        sta     f:SG_ID + 2
        sta     f:SG_ID + 3
        sta     f:SG_ID + 4
        lda     f:SG_ON
        beq     @out
        lda     #0
        sta     f:SG_ON
        ldx     #36
:       lda     $043b,x                 ; still a sign's?
        and     #$0f
        cmp     #$0d
        bne     :+
        lda     #$f0
        sta     $0439,x
:       dex4
        bpl     :--
        lda     $0514                   ; the sizes as they were, if nobody set them since
        ora     $0515
        bne     @out
        lda     f:SG_S
        sta     $0513
        lda     f:SG_S + 1
        sta     $0514
        lda     f:SG_S + 2
        sta     $0515
@out:   rtl

; [ show them ] (in the nmi, after the effects' sprites and before it says that it is done, summon.asm:
; on 2026-12-31 it came after that, and in a frame that took too long the next nmi changed $0e below;
; the loop then went on through $0438-$1974, the party and the battle with it; a, x, y lost)

SignShow9:
        lda     f:SG_ID
        ora     f:SG_ID + 1
        ora     f:SG_ID + 2
        ora     f:SG_ID + 3
        ora     f:SG_ID + 4
        beq     @out
        ldx     #36
:       lda     $0439,x                 ; an effect has some of the ten
        cmp     #$f0
        bne     @out
        dex4
        bpl     :-
        lda     $0513
        sta     f:SG_S
        and     #$0f
        sta     $0513
        lda     $0514
        sta     f:SG_S + 1
        lda     $0515
        sta     f:SG_S + 2
        stz     $0514
        stz     $0515
        lda     #1
        sta     f:SG_ON
        ldx     #0
        txy                             ; y: the sprite
@one:   lda     f:SG_ID,x
        bne     :+
        iny8
        bra     @next
:       phx
        jsr     @two
        plx
@next:  inx
        cpx     #5
        bne     @one
@out:   rtl

@two:   pha                             ; (x: whose)
        lda     f:SG_X,x
        sta     $12
        lda     f:SG_Y,x
        sta     $13
        lda     f:SG_FR,x
        sta     $0f
        stz     $0e                     ; the first of its two
        pla
        pha
        asl4
        clc
        adc     $0f
        longa
        and     #$00ff
        tax
        shorta0
@piece: lda     f:StatusSpriteTbl,x
        clc
        adc     $12
        sta     $0f
        lda     $6cc0
        beq     :+
        lda     $0f
        eor     #$ff
        sec
        sbc     #8
        sta     $0f
:       lda     $0f
        sta     $0438,y
        lda     f:StatusSpriteTbl + 1,x
        clc
        adc     $13
        sta     $0439,y
        lda     1,s
        cmp     #9
        bne     :+                      ; the counter of doom
        phx
        lda     $0e
        longa
        and     #$00ff
        tax
        shorta0
        lda     $f079,x
        plx
        bra     :++
:       lda     f:StatusSpriteTbl + 2,x
        cmp     #$ff
        bne     :+
        lda     #$f0                    ; (nothing: it blinks)
        sta     $0439,y
        lda     #$ff
:       sta     $043a,y
        lda     f:StatusSpriteTbl + 3,x
        sta     $0f
        lda     $6cc0
        beq     :+
        lda     #$40
:       eor     $0f
        sta     $043b,y
        inx4
        iny4
        inc     $0e
        lda     $0e
        cmp     #2
        bcc     @piece
        pla
        rts

.popseg
