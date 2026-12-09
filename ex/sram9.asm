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
