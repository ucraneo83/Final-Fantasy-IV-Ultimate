; +----------------------------------------------------------------------------+
; | file: ex/dmg9.asm                                                          |
; |                                                                            |
; | description: the numbers of damage and healing, as on Advance              |
; |                                                                            |
; | Measured in its battles, frame by frame (2026-12-30): a number stands in   |
; | the middle of the figure, 4 dots to the left a digit. Its first digit      |
; | jumps up at once, each other one comes 5 frames after the one before it,   |
; | on the same way (DmgWay9); all are gone 44 frames after the last came. The |
; | SNES has them all there from the start, in columns, 3 frames apart, for 42.|
; | "Miss" jumps in one piece, for 45.                                         |
; +----------------------------------------------------------------------------+

.export MiscGfx9, MiscGfx9Size, DmgNum9

.pushseg
.segment "ex_eff"

.include "../build/u/misc_gfx9.asm"

; [ the numbers of this frame ] (db = $7e; the sprites from $0340 on are cleared)

.a8
.i16
DmgNum9:
        inc     $f108
        stz     $0e                     ; somebody's is still there
        ldx     #0
        txy
        stx     $10                     ; whose digits
@who:   lda     $f0fa,y
        cmp     #1
        bne     :+
        jmp     @next                   ; nothing to show
:       sta     $14                     ; $ff: "Miss"
        phy
        ldy     $10
        stz     $0f
        lda     #4
        sta     $15
:       lda     $dbe7,y
        cmp     #$ff
        beq     :+
        inc     $0f                     ; its digits
:       iny
        dec     $15
        bne     :--
        ply
        lda     $0f
        bne     :+
        jmp     @next
:       dec
        sta     $15
        asl2
        clc
        adc     $15
        clc
        adc     #44
        bit     $14
        bpl     :+
        lda     #45                     ; "Miss"
:       cmp     $f108
        bcs     :+
        jmp     @next                   ; over
:       inc     $0e
        lda     $0f
        asl2
        sta     $12
        lda     $f0d3,y
        sec
        sbc     $12
        sta     $12                     ; x
        lda     $6cc0
        beq     :+                      ; a back attack: the other side
        lda     $0f
        asl3
        clc
        adc     $12
        eor     #$ff
        sta     $12
:       lda     $f0e0,y
        sec
        sbc     #8
        sta     $13                     ; y
        lda     $f0ed,y
        sta     $17
        lda     $f108
        dec
        sta     $15                     ; the frame of this digit's way
        lda     #4
        sta     $16
        phy
        ldy     $10
@digit: lda     $dbe7,y
        cmp     #$ff
        beq     @none
        lda     $15
        bmi     @later
        lda     $12
        sta     $0340,x
        lda     $dbe7,y
        sta     $0342,x
        lda     $17
        sta     $0343,x
        phx
        lda     $15
        cmp     #DmgWay9End - DmgWay9
        bcc     :+
        lda     #DmgWay9End - DmgWay9 - 1
:       longa
        and     #$00ff
        tax
        shorta0
        lda     f:DmgWay9,x
        clc
        adc     $13
        plx
        sta     $0341,x
        inx4
@later: lda     $12
        clc
        adc     #8
        sta     $12
        lda     $14
        cmp     #$ff
        beq     @none
        lda     $15
        sec
        sbc     #5
        sta     $15
@none:  iny
        dec     $16
        bne     @digit
        ply
@next:  longa
        lda     $10
        clc
        adc     #5
        sta     $10
        shorta0
        iny
        cpy     #13
        beq     :+
        jmp     @who
:       lda     $0e
        bne     :+
        stz     $f107                   ; all over
:       rtl

DmgWay9:
        .byte   <-3,<-6,<-8,<-10,<-13,<-14,<-15,<-16,<-17,<-17,<-17,<-16,<-14,<-13,<-12,<-10
        .byte   <-6,<-3,0,<-2,<-3,<-3,<-4,<-3,<-2,<-2,0
DmgWay9End:

.popseg
