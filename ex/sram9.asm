; +----------------------------------------------------------------------------+
; | file: ex/sram9.asm                                                         |
; |                                                                            |
; | description: FF4 Ultimate: 32 KB save ram with a 2 KB extension per slot   |
; |                                                                            |
; | $70:0000-$1FFF the four slots ($1000-$17FF, as vanilla); $70:2000-$3FFF   |
; | each slot's extension; $70:4000-$47FF the live extension (EXT9), read and |
; | written in place. Save copies the live extension to the slot's, load the |
; | other way (cleared if the slot has none: +$7FE = $1BE4); a new game       |
; | clears it. Layout of the extension: docs/notes/sram9.md.                  |
; +----------------------------------------------------------------------------+

EXT9            = $704000
EXT9_SLOTS      = $702000
EXT9_SIG        = $07fe

.a8
.i16

; [ save: live extension -> slot ] ($45 = (slot - 1) * $800)

.proc SaveExt9
        php
        longa
        longi
        phb
        lda     #$1be4
        sta     f:EXT9+EXT9_SIG
        lda     $45
        clc
        adc     #.loword(EXT9_SLOTS)
        tay
        ldx     #.loword(EXT9)
        lda     #$07ff
        mvn     #^EXT9,#^EXT9
        plb
        plp
        rtl
.endproc

; [ load: slot -> live extension ] ($45 = (slot - 1) * $800)

.proc LoadExt9
        php
        longa
        longi
        phb
        lda     $45
        clc
        adc     #.loword(EXT9_SLOTS)+EXT9_SIG
        tax
        lda     f:EXT9_SLOTS & $ff0000,x
        cmp     #$1be4
        bne     None
        txa
        sec
        sbc     #EXT9_SIG
        tax
        ldy     #.loword(EXT9)
        lda     #$07ff
        mvn     #^EXT9,#^EXT9
        plb
        plp
        rtl
None:   plb
        plp
        ; fall through: no extension in this slot
.endproc

; [ new game (or no extension): clear the live extension ]

.proc ClearExt9
        php
        longa
        longi
        lda     #0
        ldx     #0
:       sta     f:EXT9,x
        inx2
        cpx     #$0800
        bne     :-
        plp
        rtl
.endproc

.export SaveExt9, LoadExt9, ClearExt9

; ------------------------------------------------------------------------------

; Hall of Prayers party change (docs/p4_plan.md): EXT9 + id * $40 holds a
; character's party record ($1000 format) while the Hall keeps it; byte 0
; is 0 when empty.

; [ store character a: its party record -> EXT9, slot freed ] (special $F1)

.proc PartyStore9
        php
        shorta
        longi
        sta     $07
        ldy     #0
Find:   lda     $1000,y
        and     #$1f
        cmp     $07
        beq     Got
        longa
        tya
        clc
        adc     #$40
        tay
        shorta
        cpy     #$0140
        bne     Find
        bra     Done                    ; not in the party
Got:    lda     #0
        xba
        lda     $07
        longa
        asl6
        tax
        shorta
        lda     #$40
        sta     $07
:       lda     $1000,y
        sta     f:EXT9,x
        inx
        iny
        dec     $07
        bne     :-
        longa
        tya
        sec
        sbc     #$40
        tay
        shorta
        lda     #0
        sta     $1000,y                 ; the slot is free (as event $E8)
Done:   lda     #0
        xba
        plp
        rtl
.endproc

; [ event $E7 (add character): restore a record the Hall keeps ]

; x = the event buffer index of $E7 (its argument at $09d5 + x + 1). Carry
; set: done ($b3 moved on); clear: the vanilla $E7.

.proc PartyAdd9
        php
        shorta
        longi
        phx
        inx
        lda     $09d5,x                 ; character id
        sta     $07
        lda     #0
        xba
        lda     $07
        longa
        asl6
        tax
        shorta
        lda     f:EXT9,x
        beq     No                      ; not kept: the vanilla $E7
        ldy     #0
Find:   lda     $1000,y
        beq     Slot
        longa
        tya
        clc
        adc     #$40
        tay
        shorta
        cpy     #$0140
        bne     Find
        bra     No                      ; no free slot
Slot:   lda     #$40
        sta     $07
:       lda     f:EXT9,x
        sta     $1000,y
        inx
        iny
        dec     $07
        bne     :-
        longa
        txa
        sec
        sbc     #$40
        tax
        shorta
        lda     #0
        sta     f:EXT9,x                ; no longer kept
        plx
        inx
        stx     $b3
        lda     #0
        xba
        plp
        sec
        rtl
No:     plx
        lda     #0
        xba
        plp
        clc
        rtl
.endproc

.export PartyStore9, PartyAdd9
