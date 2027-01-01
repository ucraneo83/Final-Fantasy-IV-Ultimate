; +----------------------------------------------------------------------------+
; | file: ex/flash9.asm                                                        |
; |                                                                            |
; | description: a monster about to act, and one that dies, as on Advance      |
; |                                                                            |
; | Measured in its battles, frame by frame (2026-12-31): before it acts a     |
; | monster keeps its colours, only the outline (colour 1) turns to its        |
; | opposite, twice, 7 frames on and 7 off. The SNES shows it black with a     |
; | white outline, 4 and 4, for 16. One that dies takes one row of purples,    |
; | which stays as it goes; the SNES's were made for pictures of 8 colours     |
; | (the next 8 are some magic's blues) and went dark on the way.              |
; +----------------------------------------------------------------------------+

.import WaitFrame_far
.export FlashPre9, FlashMonster9, DeathPal9

.pushseg
.segment "ex_eff"

; [ which palettes the monster $48 has ] (db = $7e, d = 0)
; one: palette 7 is a copy of it, its outline turned -> carry clear
; several (bosses): $f10a has them, a bit each -> carry set

.a8
.i16
FlashPre9:
        lda     #0
        xba
        lda     $48
        and     #$07
        tax
        lda     a:$29bd,x               ; its type (_028a89 as well: none)
        cmp     #$ff
        bne     :+
        clc
        rtl
:       pha
        longa
        lda     a:$29a5,x               ; where it stands in the tilemap
        and     #$000f
        xba
        lsr2
        sta     $04
        lda     a:$29a5,x
        and     #$00f0
        lsr3
        clc
        adc     #4 + $6cfd + 1
        adc     $04
        tay
        shorta
        lda     1,s
        longa
        and     #$00ff
        asl
        tax
        lda     a:$6cc3,x               ; columns, rows
        sta     $00
        and     #$00ff
        cmp     #2
        bne     :+
        lda     #$0404
        sta     $00
        dey2
:       lda     #0
        shorta
        stz     $06
@row:   phy
        lda     $00
        sta     $02
@cell:  lda     a:$0000,y
        and     #$1c
        lsr2
        cmp     #3
        bcc     :+
        cmp     #7
        beq     :+
        tax
        lda     f:@bits,x
        tsb     $06
:       iny2
        dec     $02
        bne     @cell
        longa
        pla
        clc
        adc     #$0040
        tay
        lda     #0
        shorta
        dec     $01
        bne     @row
        pla                             ; its type
        sta     $00
        lda     $06
        bne     :+
        lda     $00                     ; (none seen: the type's)
        clc
        adc     #3
        bra     @one
:       dec
        and     $06
        beq     :+
        lda     $06                     ; several
        sta     $f10a
        sec
        rtl
:       ldx     #3
:       lda     f:@bits,x
        and     $06
        bne     :+
        inx
        bra     :-
:       txa
@one:   longa                           ; palette a
        and     #$00ff
        asl5
        tax
        ldy     #0
:       lda     a:$ed50,x
        sta     a:$ee30,y
        inx2
        iny2
        cpy     #32
        bne     :-
        lda     a:$ee32
        eor     #$7fff
        sta     a:$ee32
        lda     #0
        shorta
        clc
        rtl
@bits:  .byte   1, 2, 4, 8, $10, $20, $40, $80

; [ the monster flashes ] ($f10a 7: by the other screen; else these palettes)

.a8
.i16
FlashMonster9:
        stz     $4e
@frame: lda     $4e
        beq     @on
        cmp     #7
        beq     @off
        cmp     #14
        beq     @on
        cmp     #21
        bne     @wait
@off:   lda     #0
        jsr     @turn
        lda     $4e
        cmp     #21
        bne     @wait
        rtl
@on:    lda     #1
        jsr     @turn
@wait:  jsl     WaitFrame_far
        inc     $4e
        bra     @frame

@turn:  pha
        lda     $f10a
        cmp     #7
        beq     @swap
        sta     $06
        pla
        ldx     #2 + 3 * 32
        lsr     $06
        lsr     $06
        lsr     $06
:       lsr     $06
        bcc     :+
        longa
        lda     a:$ed50,x
        eor     #$7fff
        sta     a:$ed50,x
        shorta
:       longa
        txa
        clc
        adc     #32
        tax
        lda     #0
        shorta
        cpx     #2 + 7 * 32
        bcc     :--
        rts
@swap:  pla                             ; (as SwapMonsterScreen)
        ldx     #0
:       sta     a:$7613,x
        inx4
        cpx     #$0230
        bne     :-
        rts

; Advance's purples (read from its palette as a monster dies)
DeathPal9:
        .word   $0000,$2008,$280a,$280a,$300c,$300c,$380e,$380e
        .word   $4010,$4010,$4812,$4812,$5014,$5014,$5816,$6018

.popseg
